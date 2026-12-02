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

import json
import os
import re
import sqlite3

from app.cache import corpus_cache, retrieval_cache
from app.db import DEFAULT_DB_PATH, get_corpus_version, get_db

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")

# Diukur pada korpus 3 dokumen / 33 chunk; lihat docstring modul.
RELEVANCE_THRESHOLD = 0.40
# Gerbang skor BM25 tetap dipakai sebagai saringan awal yang longgar.
SCORE_CEILING = 0.0
# B4: kebijakan untuk dokumen yang status hukumnya BUKAN 'berlaku'.
# Diukur sebelum perbaikan: dokumen berstatus 'dicabut' tetap muncul dan tetap
# disitasi sebagai dasar hukum, tanpa penanda apa pun. Kolom `status` sudah ada
# di skema sejak awal tetapi tidak pernah ikut di-SELECT.
#
# Nilai:
#   "warn"  -> tetap disajikan, tetapi `status_warning` ikut pada hasil dan sitasi
#   "exclude" -> dokumen non-berlaku tidak pernah muncul
# Default "warn" karena riwayat hukum yang dicabut tetap relevan untuk kasus
# lama; mengubahnya ke "exclude" cukup mengganti satu nilai ini.
#
# CATATAN: efektivitas bergantung pada data status yang benar (ROADMAP P0.3/P0.6,
# keputusan tim D-2). Kode ini hanya menegakkan apa pun yang tercatat.
REVOKED_POLICY = "warn"
_STATUS_OK = "berlaku"
# Awalan nilai status yang dianggap berlaku (data kurasi memakai variasi panjang,
# mis. "Berlaku; beberapa pasal diubah UU 6/2023 ...").
_STATUS_OK_PREFIX = "berlaku"


def _status_is_current(status: str | None) -> bool:
    return bool(status) and str(status).strip().lower().startswith(_STATUS_OK_PREFIX)


# B2: jumlah kandidat yang diambil dari FTS SEBELUM disaring ambang. Potongan ke
# `limit` dilakukan setelah penyaringan. Diukur: menaikkan pool 3 -> 20 hanya
# menambah ~0.1 ms (p50 1.09 -> 1.18 ms), tidak berarti dibanding latensi LLM.
CANDIDATE_POOL = 20

# Kata yang muncul di hampir semua dokumen sehingga tidak membawa sinyal topik.
#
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

# B3: kata ranah generik yang boleh DIPAKAI untuk pencocokan FTS (agar
# "hak pekerja" tetap menemukan sesuatu) tetapi TIDAK boleh memberi skor
# relevansi. Inilah yang membedakan perbaikan ini dari sekadar menambah
# STOPWORDS: kalau kata ini masuk STOPWORDS biasa, "perusahaan" dan
# "perjanjian kerja" kehilangan seluruh token isi dan kueri sah mati total
# (terukur saat mencoba versi pertama).
#
# Diukur DF-nya pada korpus 33 chunk: kerja 85%, pekerja 67%, buruh 55%,
# peraturan 52%, wajib 52%, perusahaan 48%, pengusaha 45%. Kata dengan DF
# rendah (undang 3%, indonesia 3%, ketenagakerjaan 3%) SENGAJA tidak masuk --
# kata itu diskriminatif dan berguna untuk membedakan dokumen.
DOMAIN_GENERIC = frozenset("""
kerja pekerja buruh perusahaan pengusaha perkara peraturan perjanjian waktu
""".split())

SELECT = """
SELECT c.id AS chunk_id, c.document_id, d.title AS document_title,
    d.type AS document_type, d.number AS document_number, d.year AS document_year,
    d.status AS document_status,
    c.article, c.paragraph, c.topic, c.content,
    c.verified_at, c.text_version, c.related_decisions, c.verification_note,
    c.content_hash,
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


# --- B1: normalisasi morfologi Bahasa Indonesia ---------------------------
# Kegagalannya terjadi di FTS5, BUKAN di relevance_score: `MATCH 'pesangonnya*'`
# mengembalikan 0 chunk sebelum skor relevansi pernah dihitung. Karena itu
# stemming harus terjadi SEBELUM query FTS5 dibuat (di sini), bukan sesudahnya.
#
# Sufiks yang selalu aman dibuang: klitika/partikel tidak mengubah makna dasar.
_SAFE_SUFFIXES = ("nya", "lah", "kah", "pun")
# Sufiks yang hanya boleh dibuang bila BENTUK DASAR hasil pemangkasan benar-benar
# ada di kosakata korpus. Tanpa syarat ini, "perusahaan" -> "perusah" dan
# "pekerjaan" -> "pekerja" akan merusak kueri yang sekarang berhasil.
_CONDITIONAL_SUFFIXES = ("kan", "an", "i")

_SYNONYMS = {
    "gaji": ("upah",),
    "dipecat": ("phk",),
    "pecat": ("phk",),
    "karyawan": ("pekerja",),
    "kontrak": ("pkwt",),
    "thr": ("tunjangan", "hari", "raya"),
    "dirumahkan": ("phk",),
}


def stem_token(token: str, vocabulary: set[str] | None = None) -> str:
    """Pangkas sufiks Bahasa Indonesia secara konservatif.

    Urutan: klitika (selalu) -> sufiks turunan (hanya bila dasar ada di kosakata).
    `vocabulary=None` berarti hanya klitika yang dipangkas; ini dipakai saat
    kosakata korpus belum tersedia.
    """
    for suffix in _SAFE_SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            token = token[: -len(suffix)]
            break
    if vocabulary is None:
        return token
    for suffix in _CONDITIONAL_SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            candidate = token[: -len(suffix)]
            if candidate in vocabulary:
                return candidate
    if token not in vocabulary:
        # Leksikon sinonim hanya dipakai bila kata aslinya tidak dikenal korpus,
        # agar tidak menimpa kata yang sudah tepat.
        for replacement in _SYNONYMS.get(token, ()):
            if replacement in vocabulary:
                return replacement
    return token


def expand(tokens: list[str], vocabulary: set[str] | None = None) -> list[str]:
    """Ekspansi singkatan + normalisasi sufiks yang lazim dipakai pekerja."""
    expanded: list[str] = []
    for token in tokens:
        if token == "ump":
            expanded.extend(("upah", "minimum", "provinsi"))
        else:
            expanded.append(stem_token(token, vocabulary))
    return expanded


def _content_tokens(tokens: list[str]) -> list[str]:
    return [token for token in tokens if token not in STOPWORDS and len(token) > 1]


def _chunk_words(chunk: dict) -> set[str]:
    haystack = " ".join(
        str(chunk.get(key) or "") for key in ("content", "topic", "article")
    ).lower()
    return set(_TOKEN_RE.findall(haystack))


def _build_vocabulary(conn: sqlite3.Connection) -> set[str]:
    vocab: set[str] = set()
    for row in conn.execute("SELECT content, topic, article FROM legal_chunks"):
        vocab |= _chunk_words(dict(row))
    return vocab


def corpus_vocabulary(conn: sqlite3.Connection, db_path: str | None = None,
                      version: str | None = None) -> set[str] | frozenset[str]:
    """Kosakata seluruh korpus, dipakai untuk mengenali kata yang 'dikenal'.

    Dengan `db_path`, hasil di-cache per versi korpus (B-6: sebelumnya full table
    scan di SETIAP kueri). Versi berubah pada tulis apa pun -> kosakata dibangun ulang.
    """
    if db_path is None:
        return _build_vocabulary(conn)
    version = version if version is not None else get_corpus_version(conn)
    # frozenset: tidak dapat dimutasi pemanggil, jadi aman dibagi tanpa disalin.
    return corpus_cache.get_or_build(db_path, version, "vocabulary",
                                     lambda: frozenset(_build_vocabulary(conn)))


_SEGMENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|,\s*|\s+\b(?:dan|tetapi|tapi|namun|sedangkan)\b\s+")


def segment_query(query: str, max_segments: int = 12,
                  vocabulary: set[str] | None = None) -> list[list[str]]:
    """Pecah pesan menjadi segmen (kalimat/klausa) berisi token isi.

    Pesan pekerja biasanya memuat cerita panjang lalu pertanyaan inti di
    akhir. Menilai relevansi pada SELURUH pesan membuat pertanyaan intinya
    tenggelam. Terukur: "Saya sudah bekerja tiga tahun ... Berapa pesangon
    saya?" mendapat 0.21 (ditolak) sebagai satu kesatuan, tetapi kalimat
    "Berapa pesangon saya?" sendiri mendapat 1.00.
    """
    segments: list[list[str]] = []
    for part in _SEGMENT_SPLIT_RE.split(query or ""):
        tokens = expand(sanitize(part), vocabulary)
        if _content_tokens(tokens):
            segments.append(tokens)
        if len(segments) >= max_segments:
            break
    return segments


def relevance_score(tokens: list[str], chunk: dict, vocabulary: set[str]) -> float | None:
    """Skor relevansi 0..1, atau None bila query tidak punya kata isi.

    B3: `DOMAIN_GENERIC` dibuang dari pembilang agar kata yang ada di hampir
    semua dokumen tidak memberi sinyal topik palsu. Kata itu TETAP dipakai untuk
    pencocokan FTS, sehingga kueri sah seperti "hak pekerja" masih menemukan
    pasal; yang dihilangkan hanya kontribusinya terhadap SKOR.

    Lihat docstring modul untuk alasan dua rasio ini dipakai.
    """
    content = _content_tokens(tokens)
    discriminating = [token for token in content if token not in DOMAIN_GENERIC]
    # DOMAIN_GENERIC hanya boleh MENURUNKAN bobot bila ada kata lain yang
    # membedakan. Bila seluruh kueri memang terdiri atas kata ranah generik
    # ("perusahaan", "perjanjian kerja"), kata itulah pertanyaannya -- bukan
    # klausa pembuka. Tanpa aturan ini, kueri sah tersebut mati total.
    if discriminating:
        content = discriminating
    # CATATAN (dicoba lalu DIBATALKAN): fallback ke kata yang dikenal korpus
    # saat semua kata pembeda asing. Terukur, aturan itu membuka kembali
    # kebocoran B3 -- "Saya buruh pabrik, berapa harga bitcoin sekarang?"
    # kembali menghasilkan 3 chunk karena "pabrik"/"harga"/"bitcoin" semuanya
    # asing sehingga fallback memakai kata generik. Tidak ada sinyal yang
    # membedakan "shift/aturan" (kata awam untuk topik yang ADA di korpus) dari
    # "bitcoin/kue" (topik yang TIDAK ada). Karena itu kueri seperti ini tetap
    # ditolak: menolak pertanyaan sah lebih aman daripada menerbitkan jawaban
    # hukum dari pasal yang tidak berhubungan. Batas ini tercatat di ROADMAP F1.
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
    """Relevansi tertinggi di antara segmen. None bila tak ada yang dapat dinilai.

    B3: segmen yang hanya punya SATU kata isi (setelah `DOMAIN_GENERIC` dibuang)
    tidak boleh memberi skor sendirian. Satu kata yang kebetulan ada di korpus
    selalu menghasilkan 1.00, dan itu cukup untuk meloloskan pertanyaan apa pun:

        "Pengusaha saya baik, bagaimana resep membuat kue bolu?"
        segmen 1 = ["baik"]  -> 1.00  -> LOLOS   <-- kebocoran
        segmen 2 = ["resep","membuat","kue","bolu"] -> 0.00

    Aturan sekarang: nilai HANYA segmen dengan >= 2 kata isi bila ada segmen
    seperti itu. Bila seluruh query memang pendek ("Berapa pesangonnya?"),
    aturan itu tidak berlaku dan segmen satu kata tetap dinilai -- tanpa ini,
    pertanyaan pendek yang sah akan ikut tertolak.
    """
    scored = [(segment, score) for segment in segments
              if (score := _segment_score(segment, chunk, vocabulary)) is not None]
    if not scored:
        return None
    def _discriminating(segment: list[str]) -> list[str]:
        content = _content_tokens(segment)
        narrowed = [t for t in content if t not in DOMAIN_GENERIC]
        return narrowed or content

    substantial = [(segment, score) for segment, score in scored
                   if len(_discriminating(segment)) >= 2]
    pool = substantial or scored
    return max(score for _segment, score in pool)


def parse_decisions(raw) -> list[str]:
    """Daftar putusan terkait dari kolom JSON; aman terhadap data rusak."""
    if isinstance(raw, list):
        return [str(item) for item in raw if str(item).strip()]
    try:
        value = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return []
    return [str(item) for item in value if str(item).strip()] if isinstance(value, list) else []


def _run(conn: sqlite3.Connection, fts_q: str, limit: int) -> list[dict]:
    rows = [dict(r) for r in conn.execute(SELECT, (fts_q, limit))]
    for row in rows:
        row["related_decisions"] = parse_decisions(row.get("related_decisions"))
    return rows


def search_law(query: str, limit: int = 5, db_path: str = DEFAULT_DB_PATH,
               min_relevance: float | None = None,
               min_score: float | None = None) -> list[dict]:
    """Cari pasal relevan. Kembalikan [] bila tidak ada yang melewati ambang.

    B2: kandidat diambil LEBAR dulu (`CANDIDATE_POOL`), disaring ambang, baru
    dipotong ke `limit`. Sebelumnya `LIMIT ?` ada di SQL sehingga kandidat
    dipotong SEBELUM disaring -- terukur, `pp35-2021-pasal-40` (tabel pesangon)
    berada di rank 4-11 dan tidak pernah masuk konteks untuk kueri wajar seperti
    "Berapa pesangon saya?" atau "saya di PHK".

    `min_relevance`/`min_score` menurunkan ambang untuk pengukuran atau
    eksperimen tanpa mengubah perilaku produksi. Skor BM25 bersifat NEGATIF:
    melonggarkan gerbang berarti menaikkan `min_score`.
    """
    relevance_threshold = RELEVANCE_THRESHOLD if min_relevance is None else min_relevance
    score_ceiling = SCORE_CEILING if min_score is None else min_score
    if limit <= 0:
        return []
    conn = get_db(db_path)
    try:
        # Kosakata dibutuhkan SEBELUM tokenisasi agar stemming kondisional bisa
        # memeriksa apakah bentuk dasar hasil pemangkasan ada di korpus.
        corpus_version = get_corpus_version(conn)
        # Kunci memuat parameter yang dapat berubah saat uji/eksperimen.
        cache_key = (os.path.abspath(db_path), corpus_version,
                     " ".join((query or "").lower().split()), limit,
                     relevance_threshold, score_ceiling, REVOKED_POLICY)
        cached = retrieval_cache.get(cache_key)
        if cached is not None:
            return cached
        vocabulary = corpus_vocabulary(conn, db_path, corpus_version)
        tokens = expand(sanitize(query or ""), vocabulary)
        if not tokens:
            return []
        pool = max(CANDIDATE_POOL, limit)
        strict = " AND ".join(f"{t}*" for t in tokens)
        rows = _run(conn, strict, pool)
        if not rows and len(tokens) > 1:  # longgarkan ke pencocokan per kata
            rows = _run(conn, " OR ".join(f"{t}*" for t in tokens), pool)
        if not rows:
            return []
        # Skor relevansi dihitung pada SEGMEN, bukan seluruh pesan. Pesan
        # panjang yang natural ("Saya sudah bekerja tiga tahun... Berapa
        # pesangon saya?") mendilusi skor: seluruh pesan 0.21 (ditolak),
        # sementara kalimat intinya 1.00 (diterima).
        segments = segment_query(query, vocabulary=vocabulary)
        if _content_tokens(tokens) and tokens not in segments:
            # Pesan tanpa pemisah jelas tetap dinilai sebagai satu kesatuan.
            segments.append(tokens)
        selected = []
        for row in rows:
            if row["score"] > score_ceiling:
                continue
            # B4: tegakkan status keberlakuan hukum.
            if not _status_is_current(row.get("document_status")):
                if REVOKED_POLICY == "exclude":
                    continue
                row["status_warning"] = (
                    f"Status peraturan: {row.get('document_status') or 'tidak tercatat'}. "
                    "Periksa keberlakuannya sebelum dipakai sebagai dasar hukum.")
            relevance = best_segment_relevance(segments, row, vocabulary)
            # None = query tanpa kata isi / tanpa kata yang dikenal korpus.
            # Jangan menebak relevansi; tolak.
            if relevance is None or relevance < relevance_threshold:
                continue
            row["relevance_score"] = round(relevance, 3)
            selected.append(row)
            # Potong SETELAH penyaringan, bukan sebelumnya.
            if len(selected) >= limit:
                break
        retrieval_cache.set(cache_key, selected)
        return selected
    finally:
        conn.close()
