"""Retrieval semantik/morfologis tanpa dependensi (stdlib only) + fusi peringkat.

Isi modul
---------
CharWordTfidfIndex   indeks TF-IDF ternormalisasi L2 atas unigram kata, bigram kata
                     dan n-gram karakter 3-5 di dalam kata. Menangkap salah ketik
                     ("pesanggon"), imbuhan, dan tumpang-tindih frasa yang tidak
                     ditangkap pencocokan awalan FTS5. BUKAN embedding neural:
                     tidak menangkap sinonim yang berbeda bentuk ("dipecat" ~ "PHK");
                     itu tugas leksikon dan, untuk produksi, provider embedding.
OpenAICompatibleEmbeddingProvider
                     adapter opsional ke server embedding kompatibel OpenAI
                     (BGE-M3 via Ollama/vLLM/TEI dsb.). Aktif hanya bila
                     TEMAN_KERJA_EMBED_URL diset; gagal -> jatuh ke TF-IDF.
reciprocal_rank_fusion
                     RRF berbobot (Cormack et al., 2009).
trigram_jaccard      kemiripan ejaan untuk gerbang koreksi salah ketik.

Peran dalam keselamatan
-----------------------
Indeks ini TIDAK PERNAH memutuskan sendiri bahwa sebuah pasal relevan. Gerbang
relevansi leksikal di retriever.py tetap berlaku untuk semua kandidat FTS5;
kandidat yang hanya ditemukan indeks ini wajib lolos gerbang koreksi ejaan yang
ketat (lihat retriever.rescue_candidates).
"""

from __future__ import annotations

import json
import math
import os
import re
import urllib.error
import urllib.request
from collections import Counter

_WORD_RE = re.compile(r"[a-z0-9]+")

UNIGRAM_WEIGHT = 1.0
BIGRAM_WEIGHT = 0.8
CHAR_WEIGHT = 0.5


def _features(text: str) -> Counter:
    words = _WORD_RE.findall((text or "").lower())
    feats: Counter = Counter()
    for word in words:
        feats[("w", word)] += UNIGRAM_WEIGHT
        if len(word) >= 4:
            padded = f"^{word}$"
            for size in (3, 4, 5):
                for i in range(len(padded) - size + 1):
                    feats[("c", padded[i:i + size])] += CHAR_WEIGHT
    for first, second in zip(words, words[1:]):
        feats[("b", first + " " + second)] += BIGRAM_WEIGHT
    return feats


def trigram_set(word: str) -> set[str]:
    return {word[i:i + 3] for i in range(len(word) - 2)}


def trigram_jaccard(a: str, b: str) -> float:
    ta, tb = trigram_set(a), trigram_set(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


class CharWordTfidfIndex:
    """Indeks TF-IDF sparse; dibangun sekali per versi korpus."""

    def __init__(self, docs: list[tuple[str, str]]) -> None:
        self.ids = [doc_id for doc_id, _ in docs]
        feats = [_features(text) for _, text in docs]
        total = len(docs)
        df: Counter = Counter()
        for counter in feats:
            df.update(counter.keys())
        self.idf = {key: math.log((1 + total) / (1 + n)) + 1.0 for key, n in df.items()}
        self.vectors = [self._normalize(counter) for counter in feats]

    def _normalize(self, counter: Counter) -> dict:
        vec = {key: (1 + math.log(value)) * self.idf.get(key, 1.0)
               for key, value in counter.items() if key in self.idf}
        norm = math.sqrt(sum(v * v for v in vec.values()))
        return {key: v / norm for key, v in vec.items()} if norm else {}

    def search(self, query: str, top_k: int = 20) -> list[tuple[str, float]]:
        q = self._normalize(_features(query))
        if not q:
            return []
        scored = []
        for doc_id, vec in zip(self.ids, self.vectors):
            small, large = (q, vec) if len(q) <= len(vec) else (vec, q)
            score = sum(v * large.get(key, 0.0) for key, v in small.items())
            if score > 0:
                scored.append((doc_id, score))
        scored.sort(key=lambda item: -item[1])
        return scored[:top_k]


class OpenAICompatibleEmbeddingProvider:
    """Embedding eksternal opsional. Mengirim TEKS PASAL PUBLIK dan teks kueri."""

    def __init__(self, url: str, model: str, api_key: str = "", timeout: int = 10) -> None:
        self.url = url.rstrip("/") + "/embeddings"
        self.model = model
        self.api_key = api_key
        self.timeout = timeout

    @classmethod
    def from_env(cls) -> "OpenAICompatibleEmbeddingProvider | None":
        url = os.environ.get("TEMAN_KERJA_EMBED_URL", "").strip()
        if not url:
            return None
        return cls(url, os.environ.get("TEMAN_KERJA_EMBED_MODEL", "bge-m3"),
                   os.environ.get("TEMAN_KERJA_EMBED_API_KEY", ""))

    def embed(self, texts: list[str]) -> list[list[float]]:
        from app.cache import embedding_cache

        out: list[list[float] | None] = []
        missing: list[tuple[int, str]] = []
        for i, text in enumerate(texts):
            cached = embedding_cache.get((self.model, text))
            out.append(cached)
            if cached is None:
                missing.append((i, text))
        if missing:
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            body = json.dumps({"model": self.model,
                               "input": [text for _, text in missing]}).encode("utf-8")
            request = urllib.request.Request(self.url, data=body, headers=headers)
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))["data"]
            for (i, text), item in zip(missing, sorted(data, key=lambda d: d.get("index", 0))):
                vec = [float(x) for x in item["embedding"]]
                embedding_cache.set((self.model, text), vec)
                out[i] = vec
        return out  # type: ignore[return-value]


class DenseEmbeddingIndex:
    """Indeks vektor padat dari provider eksternal; antarmuka sama dengan TF-IDF."""

    def __init__(self, provider: OpenAICompatibleEmbeddingProvider,
                 docs: list[tuple[str, str]]) -> None:
        self.provider = provider
        self.ids = [doc_id for doc_id, _ in docs]
        self.vectors = [self._unit(v) for v in provider.embed([text for _, text in docs])]

    @staticmethod
    def _unit(vec: list[float]) -> list[float]:
        norm = math.sqrt(sum(x * x for x in vec))
        return [x / norm for x in vec] if norm else vec

    def search(self, query: str, top_k: int = 20) -> list[tuple[str, float]]:
        q = self._unit(self.provider.embed([query])[0])
        scored = [(doc_id, sum(a * b for a, b in zip(q, vec)))
                  for doc_id, vec in zip(self.ids, self.vectors)]
        scored = [item for item in scored if item[1] > 0]
        scored.sort(key=lambda item: -item[1])
        return scored[:top_k]


def build_index(docs: list[tuple[str, str]]):
    """Indeks padat bila provider dikonfigurasi dan sehat; selain itu TF-IDF lokal."""
    provider = OpenAICompatibleEmbeddingProvider.from_env()
    if provider is not None:
        try:
            return DenseEmbeddingIndex(provider, docs)
        except (urllib.error.URLError, OSError, ValueError, KeyError, TimeoutError):
            pass
    return CharWordTfidfIndex(docs)


def reciprocal_rank_fusion(ranked_lists: list[list[str]], k: int = 60,
                           weights: list[float] | None = None) -> dict[str, float]:
    """Skor RRF berbobot: sum(weight / (k + rank)), rank mulai dari 1."""
    weights = weights or [1.0] * len(ranked_lists)
    scores: dict[str, float] = {}
    for ranking, weight in zip(ranked_lists, weights):
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + weight / (k + rank)
    return scores
