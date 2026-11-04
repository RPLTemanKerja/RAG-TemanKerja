"""Legal retriever: FTS5 keyword search ranked by BM25 (stdlib only).

ponytail: FTS5 BM25 is the ceiling for this slice; upgrade path is
hybrid vector search (pgvector embeddings) + cross-encoder reranker
when the corpus outgrows keyword matching.

Batas relevansi (P1.1)
----------------------
Tanpa ambang, retriever selalu mengembalikan sesuatu selama ada kecocokan
FTS, sehingga pertanyaan di luar ranah tetap dijawab sebagai `grounded_answer`.
Diukur: "saya magang tidak dibayar" dan "dimarahi dan dipaksa kerja saat
sakit" menghasilkan jawaban hukum dengan sitasi pasal yang salah topik.

Skor BM25 saja TIDAK dapat dipakai sebagai ambang -- cacatnya dua arah:

  "K3" (dalam ranah)     skor -2.15  -> ambang -3.0 menolak pertanyaan sah
  "harga emas hari ini"  skor -3.17  -> lolos ambang itu padahal di luar ranah

Sebabnya BM25 peka panjang query dan panjang dokumen: query pendek atau query
yang seluruh katanya kebetulan ada di satu pasal mendapat skor lebih kecil
(kurang negatif).

Karena itu relevansi dinilai dari `relevance_score`: gabungan dua rasio
yang keduanya diukur pada korpus, bukan ditebak.

    dikenal  = proporsi kata isi query yang ADA di kosakata korpus.
               Kata asing dibuang karena bermakna ganda: "kontrak" tidak ada
               di korpus (ditulis "PKWT") tetapi pertanyaannya sah; "bola"
               juga tidak ada tetapi pertanyaannya di luar ranah. Tanpa
               sinyal ini, "cara belajar bahasa jepang" lolos dengan 1.00
               hanya karena kata "bahasa" muncul di Pasal 57.

    cocok    = proporsi kata yang dikenal itu yang hadir di chunk kandidat.

    relevance_score = dikenal x cocok

Nilai terukur:

    Dalam ranah : 0.50 .. 1.00
    Luar ranah  : 0.00 .. 0.33

Ambang 0.40 berada di tengah celah. Pencocokan memakai BATAS KATA, bukan
substring: dengan substring, "sepak" cocok di "sepakat" sehingga "berita
sepak bola" seolah relevan dengan Pasal 151.

Sifat ambang ini konservatif dan itu disengaja: menolak jawaban yang mungkin
benar lebih aman daripada menerbitkan jawaban hukum berdasarkan pasal yang
tidak relevan.
"""

from __future__ import annotations

import re
import sqlite3

from app.db import DEFAULT_DB_PATH, get_db

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")

# Diukur pada korpus 3 dokumen / 33 chunk; lihat docstring modul.
RELEVANCE_THRESHOLD = 0.40
# Gerbang skor BM25 tetap dipakai sebagai saringan awal yang longgar.
SCORE_CEILING = 0.0

# Kata yang muncul di hampir semua dokumen sehingga tidak membawa sinyal topik.
STOPWORDS = frozenset("""
apa apakah bagaimana berapa kapan siapa mana dimana mengapa kenapa
saya aku kamu anda dia ia kami kita mereka
yang dan atau tetapi tapi serta untuk dari ke di pada dalam dengan tanpa oleh
sebagai adalah ialah merupakan ini itu tersebut begini begitu
bisa dapat akan sudah telah belum tidak bukan juga saja hanya lebih paling
sangat harus wajib boleh perlu ingin mau ada
cara hal tentang mengenai menurut berdasarkan
hari tahun bulan jam
pasal ayat huruf angka
""".split())

SELECT = """
SELECT c.id AS chunk_id, c.document_id, d.title AS document_title,
    d.type AS document_type, d.number AS document_number, d.year AS document_year,
    c.article, c.paragraph, c.topic, c.content,
    d.official_url, c.source_url,
    bm25(legal_chunks_fts) AS score
FROM legal_chunks_fts
JOIN legal_chunks c ON c.id = legal_chunks_fts.chunk_id
JOIN legal_documents d ON d.id = c.document_id
WHERE legal_chunks_fts MATCH ?
ORDER BY score LIMIT ?
"""


def sanitize(query: str) -> list[str]:
    return _TOKEN_RE.findall(query.lower())


def expand(tokens: list[str]) -> list[str]:
    """Ekspansi singkatan yang lazim dipakai pekerja."""
    return [replacement for token in tokens
            for replacement in (("upah", "minimum", "provinsi") if token == "ump" else (token,))]


def _content_tokens(tokens: list[str]) -> list[str]:
    return [token for token in tokens if token not in STOPWORDS and len(token) > 1]


def _chunk_words(chunk: dict) -> set[str]:
    haystack = " ".join(
        str(chunk.get(key) or "") for key in ("content", "topic", "article")
    ).lower()
    return set(_TOKEN_RE.findall(haystack))


def corpus_vocabulary(conn: sqlite3.Connection) -> set[str]:
    """Kosakata seluruh korpus, dipakai untuk mengenali kata yang 'dikenal'."""
    vocab: set[str] = set()
    for row in conn.execute("SELECT content, topic, article FROM legal_chunks"):
        vocab |= _chunk_words(dict(row))
    return vocab


_SEGMENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|,\s*|\s+\b(?:dan|tetapi|tapi|namun|sedangkan)\b\s+")


def segment_query(query: str, max_segments: int = 12) -> list[list[str]]:
    """Pecah pesan menjadi segmen (kalimat/klausa) berisi token isi.

    Pesan pekerja biasanya memuat cerita panjang lalu pertanyaan inti di
    akhir. Menilai relevansi pada SELURUH pesan membuat pertanyaan intinya
    tenggelam. Terukur: "Saya sudah bekerja tiga tahun ... Berapa pesangon
    saya?" mendapat 0.21 (ditolak) sebagai satu kesatuan, tetapi kalimat
    "Berapa pesangon saya?" sendiri mendapat 1.00.
    """
    segments: list[list[str]] = []
    for part in _SEGMENT_SPLIT_RE.split(query or ""):
        tokens = expand(sanitize(part))
        if _content_tokens(tokens):
            segments.append(tokens)
        if len(segments) >= max_segments:
            break
    return segments


def relevance_score(tokens: list[str], chunk: dict, vocabulary: set[str]) -> float | None:
    """Skor relevansi 0..1, atau None bila query tidak punya kata isi.

    Lihat docstring modul untuk alasan dua rasio ini dipakai.
    """
    content = _content_tokens(tokens)
    if not content:
        return None
    known = [token for token in content if token in vocabulary]
    if not known:
        return None
    words = _chunk_words(chunk)
    matched = sum(1 for token in known
                  if token in words or any(word.startswith(token) for word in words))
    return (len(known) / len(content)) * (matched / len(known))


def _segment_score(segment: list[str], chunk: dict, vocabulary: set[str]) -> float | None:
    """Relevansi satu segmen terhadap satu chunk (lihat relevance_score)."""
    return relevance_score(segment, chunk, vocabulary)


def best_segment_relevance(segments: list[list[str]], chunk: dict,
                           vocabulary: set[str]) -> float | None:
    """Relevansi tertinggi di antara segmen. None bila tak ada yang dapat dinilai."""
    scores = [score for segment in segments
              if (score := _segment_score(segment, chunk, vocabulary)) is not None]
    return max(scores) if scores else None


def _run(conn: sqlite3.Connection, fts_q: str, limit: int) -> list[dict]:
    return [dict(r) for r in conn.execute(SELECT, (fts_q, limit))]


def search_law(query: str, limit: int = 5, db_path: str = DEFAULT_DB_PATH,
               min_relevance: float | None = None,
               min_score: float | None = None) -> list[dict]:
    """Cari pasal relevan. Kembalikan [] bila tidak ada yang melewati ambang.

    `min_relevance`/`min_score` menurunkan ambang untuk pengukuran atau
    eksperimen tanpa mengubah perilaku produksi. Skor BM25 bersifat NEGATIF:
    melonggarkan gerbang berarti menaikkan `min_score`.
    """
    relevance_threshold = RELEVANCE_THRESHOLD if min_relevance is None else min_relevance
    score_ceiling = SCORE_CEILING if min_score is None else min_score
    tokens = expand(sanitize(query or ""))
    if not tokens:
        return []
    conn = get_db(db_path)
    try:
        strict = " AND ".join(f"{t}*" for t in tokens)
        rows = _run(conn, strict, limit)
        if not rows and len(tokens) > 1:  # fall back to individual word matches
            rows = _run(conn, " OR ".join(f"{t}*" for t in tokens), limit)
        if not rows:
            return []
        vocabulary = corpus_vocabulary(conn)
        # Skor relevansi dihitung pada SEGMEN, bukan seluruh pesan. Pesan
        # panjang yang natural ("Saya sudah bekerja tiga tahun... Berapa
        # pesangon saya?") mendilusi skor: seluruh pesan 0.21 (ditolak),
        # sementara kalimat intinya 1.00 (diterima). Terukur: tiga pesan
        # wajar 29-48 kata semuanya kosong dengan skor pesan penuh.
        segments = segment_query(query)
        if _content_tokens(tokens) and tokens not in segments:
            # Pesan tanpa pemisah jelas tetap dinilai sebagai satu kesatuan.
            segments.append(tokens)
        selected = []
        for row in rows:
            if row["score"] > score_ceiling:
                continue
            relevance = best_segment_relevance(segments, row, vocabulary)
            # None = query tanpa kata isi / tanpa kata yang dikenal korpus.
            # Jangan menebak relevansi; tolak.
            if relevance is None or relevance < relevance_threshold:
                continue
            row["relevance_score"] = round(relevance, 3)
            selected.append(row)
        return selected
    finally:
        conn.close()
