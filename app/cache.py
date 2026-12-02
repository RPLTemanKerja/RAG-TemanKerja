"""Lapisan cache RAG (stdlib only), semuanya sadar versi korpus.

Prinsip untuk domain hukum
--------------------------
Cache hanya aman bila TIDAK bisa menyajikan hukum basi atau jawaban orang lain.
Karena itu setiap kunci memuat `corpus_version` (counter di tabel `corpus_meta`
yang dinaikkan trigger pada SETIAP tulis ke legal_chunks/legal_documents, dari
koneksi mana pun). Korpus berubah -> kunci berubah -> entri lama tak pernah
terpakai lagi, tanpa perlu invalidasi manual.

Lapisan:

  CorpusCache      kosakata, katalog, indeks hybrid, per (db, versi). Aman.
  RetrievalCache   hasil search_law per (db, versi, kueri, parameter). Aman:
                   hasil retrieval murni fungsi korpus + kueri.
  EmbeddingCache   vektor dari provider embedding eksternal (opsional).
  FAQ response     jawaban LLM terverifikasi. SANGAT dibatasi: opt-in
                   (TEMAN_KERJA_ENABLE_RESPONSE_CACHE=1), hanya giliran pertama
                   tanpa riwayat, tanpa PII, hanya `grounded_answer` penuh.
                   Cerita pekerja unik dan nuansa satu kata membalik hukum,
                   sehingga semantic caching sengaja TIDAK dipakai: kunci
                   adalah teks ternormalisasi yang IDENTIK.
"""

from __future__ import annotations

import copy
import os
import re
import threading
import time
from collections import OrderedDict
from typing import Any, Callable


class TTLLRUCache:
    """LRU + TTL thread-safe. Nilai disimpan apa adanya; pemanggil menyalin."""

    def __init__(self, max_size: int, ttl_seconds: float) -> None:
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._data: OrderedDict[Any, tuple[float, Any]] = OrderedDict()
        self._lock = threading.RLock()
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def get(self, key: Any) -> Any | None:
        with self._lock:
            item = self._data.get(key)
            if item is None:
                self.misses += 1
                return None
            stored_at, value = item
            if time.monotonic() - stored_at > self.ttl_seconds:
                del self._data[key]
                self.misses += 1
                return None
            self._data.move_to_end(key)
            self.hits += 1
            return value

    def set(self, key: Any, value: Any) -> None:
        with self._lock:
            self._data[key] = (time.monotonic(), value)
            self._data.move_to_end(key)
            while len(self._data) > self.max_size:
                self._data.popitem(last=False)
                self.evictions += 1

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

    def stats(self) -> dict:
        with self._lock:
            return {"hits": self.hits, "misses": self.misses, "size": len(self._data),
                    "max_size": self.max_size, "evictions": self.evictions}


def db_identity(db_path: str) -> tuple[str, int]:
    """(path absolut, inode): DB baru di path yang sama tidak mewarisi cache lama."""
    path = os.path.abspath(db_path)
    try:
        return path, os.stat(path).st_ino
    except OSError:
        return path, 0


class CorpusCache:
    """Artefak turunan korpus, dibangun sekali per (db, versi korpus)."""

    def __init__(self, max_entries: int = 8) -> None:
        self._store = TTLLRUCache(max_entries * 8, ttl_seconds=3600)

    def get_or_build(self, db_path: str, version: str, name: str,
                     builder: Callable[[], Any]) -> Any:
        key = (db_identity(db_path), version, name)
        value = self._store.get(key)
        if value is None:
            value = builder()
            self._store.set(key, value)
        return value

    def clear(self) -> None:
        self._store.clear()

    def stats(self) -> dict:
        return self._store.stats()


class RetrievalCache:
    def __init__(self) -> None:
        self._store = TTLLRUCache(max_size=256, ttl_seconds=300)

    def get(self, key: tuple) -> list[dict] | None:
        value = self._store.get(key)
        return copy.deepcopy(value) if value is not None else None

    def set(self, key: tuple, results: list[dict]) -> None:
        self._store.set(key, copy.deepcopy(results))

    def clear(self) -> None:
        self._store.clear()

    def stats(self) -> dict:
        return self._store.stats()


corpus_cache = CorpusCache()
retrieval_cache = RetrievalCache()
embedding_cache = TTLLRUCache(max_size=512, ttl_seconds=86400)
faq_cache = TTLLRUCache(max_size=128, ttl_seconds=900)

_NIK_RE = re.compile(r"\b\d{16}\b")
_EMAIL_RE = re.compile(r"\S+@\S+")
_PHONE_RE = re.compile(r"(?:\+62|\b0)8\d{7,}|\+62\d{7,}")
FAQ_MAX_CHARS = 160


def response_cache_enabled() -> bool:
    return os.environ.get("TEMAN_KERJA_ENABLE_RESPONSE_CACHE", "") == "1"


def normalize_query(text: str) -> str:
    return " ".join((text or "").lower().split())


def contains_pii(text: str) -> bool:
    compact = re.sub(r"[\s.\-]", "", text or "")
    return bool(_NIK_RE.search(compact) or _EMAIL_RE.search(text or "")
                or _PHONE_RE.search(compact))


def is_eligible_query_for_faq_cache(message: str, history: list | None) -> bool:
    """Boleh DIBACA/ditulis ke cache jawaban? Hanya pertanyaan mandiri, pendek, tanpa PII."""
    if history:
        return False
    text = (message or "").strip()
    return bool(text) and len(text) <= FAQ_MAX_CHARS and not contains_pii(text)


def is_eligible_result_for_faq_cache(result: dict) -> bool:
    """Hanya jawaban penuh terverifikasi yang boleh disimpan."""
    return (result.get("answer_kind") == "grounded_answer"
            and not result.get("needs_clarification")
            and not result.get("removed_claims")
            and not result.get("format_missing"))


def faq_key(db_path: str, version: str, model: str, response_format: str,
            message: str) -> tuple:
    return (db_identity(db_path), version, model, response_format,
            normalize_query(message))


def faq_get(key: tuple) -> dict | None:
    value = faq_cache.get(key)
    if value is None:
        return None
    hit = copy.deepcopy(value)
    hit["cache_hit"] = True
    return hit


def faq_set(key: tuple, result: dict) -> None:
    faq_cache.set(key, copy.deepcopy(result))


def get_cache_stats() -> dict:
    return {"corpus": corpus_cache.stats(), "retrieval": retrieval_cache.stats(),
            "embedding": embedding_cache.stats(), "faq_response": faq_cache.stats(),
            "faq_response_enabled": response_cache_enabled()}


def clear_all_caches() -> None:
    corpus_cache.clear()
    retrieval_cache.clear()
    embedding_cache.clear()
    faq_cache.clear()
