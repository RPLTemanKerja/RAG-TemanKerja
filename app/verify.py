"""Verifikasi dukungan klaim terhadap bukti (P2.1 & P2.2).

Batas modul ini -- baca sebelum mempercayainya
----------------------------------------------
Ini **bukan** entailment semantik. Tidak ada model NLI di sini, hanya
pencocokan leksikal. Artinya:

  BISA ditangkap : klaim yang tidak punya satu pun kata isi dari bukti
                   (mis. klaim tentang Putusan MK yang disitasi dengan
                   pasal upah minimum).
  BISA ditangkap : nomor pasal di narasi yang tidak ada di konteks.
  TIDAK ditangkap: klaim yang memakai kata dari bukti tetapi dibalik
                   maknanya.

Contoh yang LOLOS (jujur, jangan diklaim tertutup):
    Bukti : "Pengusaha wajib membayar uang pesangon ..."
    Klaim : "Pengusaha tidak wajib membayar uang pesangon ..."
    -> kata isinya sama, jadi lolos. Deteksi negasi/entailment sejati
       memerlukan model NLI (lihat docs/ROADMAP.md F2).

Karena itu modul ini dipakai sebagai **gerbang penolakan** (fail-open untuk
kasus ambigu): hanya klaim yang jelas tidak bersandar pada bukti yang
dibuang. Klaim diragukan tetap diteruskan, tetapi ditandai.
"""

from __future__ import annotations

import re

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")

# Klaim dengan kata isi lebih sedikit dari ini tidak dinilai dukungannya.
MIN_CLAIM_WORDS = 3
# "Pasal 999", "Pasal 88C", "Ayat (7)"
_ARTICLE_REF_RE = re.compile(r"\bPasal\s+(\d+[A-Za-z]?)\b", re.IGNORECASE)
_PARAGRAPH_REF_RE = re.compile(r"\bAyat\s*\(?(\d+)\)?", re.IGNORECASE)

# --- A1: angka dan identitas peraturan -------------------------------------
# Angka 1-2 digit DULU terbuang oleh `len(token) > 2`, sehingga "40 bulan upah"
# dan "4 bulan upah" menghasilkan skor identik. Sekarang angka diperiksa sebagai
# PASANGAN (angka, satuan), bukan token lepas.
#
# Kenapa pasangan, bukan token angka saja: isi tabel pasal 40 memuat angka 1..24,
# sehingga "8 bulan" akan lolos bila hanya dicek keberadaan angka 8 -- padahal
# untuk masa kerja 3 tahun nilainya 4. Pasangan (8, bulan) mempersempit celah itu.
#
# BATAS YANG TETAP ADA (jangan diklaim tertutup):
#   bukti : "...3 tahun sampai kurang dari 4 tahun sebesar 4 bulan Upah;
#            7 tahun sampai kurang dari 8 tahun sebesar 8 bulan Upah..."
#   klaim : "masa kerja 3 tahun sebesar 8 bulan upah"
#   -> angka 8 DAN satuan "bulan" keduanya ada di bukti, jadi LOLOS.
#   Menutup ini memerlukan ekstraksi tabel terstruktur atau NLI (ROADMAP F2).
# Teks hukum Indonesia menulis angka DENGAN EJAAN dalam kurung:
#   "sebesar 0,5 (nol koma lima) kali ketentuan Pasal 40 ayat (2)"
#   "paling lama 6 (enam) bulan"
# Pola lama (`\d+\s*satuan`) gagal pada SEMUA bentuk itu, sehingga jawaban yang
# MENGUTIP PERSIS teks pasal justru ditolak sebagai "angka tidak ada di bukti".
# Terukur pada provider nyata: pertanyaan pesangon ditolak karena "0.5 kali".
_NUM_UNIT_RE = re.compile(
    r"\b(\d+(?:[.,]\d+)?)"
    r"(?:\s*\([^)]{1,30}\))?"      # ejaan dalam kurung: (nol koma lima), (enam)
    r"\s*(bulan|tahun|hari|jam|kali|persen|%|rupiah|orang)\b",
    re.IGNORECASE)
_UNIT_CANON = {"%": "persen"}
# "Nomor 21 Tahun 2017" adalah IDENTITAS PERATURAN, bukan durasi 21 tahun.
# Tanpa pengecualian ini, "Putusan MK Nomor 21 Tahun 2017" terbaca sebagai
# pasangan ("21","tahun") dan ditolak sebagai angka yang tidak ada di bukti.
_NUM_UNIT_SKIP_RE = re.compile(
    r"\b(?:nomor|no\.?|pasal|ayat|huruf)\s*\(?\s*(\d+(?:[.,]\d+)?)\s*"
    r"(bulan|tahun|hari|jam|kali|persen|%|rupiah|orang)\b",
    re.IGNORECASE)
# "PP 35 Tahun 2021", "UU 6 Tahun 2023", "UU 6/2023": nomor peraturan diikuti
# kata "Tahun" + tahun 4 digit. Tahun 4 digit membedakannya dari durasi.
_REGULATION_NUM_RE = re.compile(
    r"\b(?:(?:undang[- ]undang|uu|peraturan pemerintah|pp|perppu|permenaker|"
    r"putusan\s+(?:mahkamah\s+konstitusi|mk))\s+)"
    r"(?:nomor\s+)?(\d+)\s*(?:tahun|/)\s*(\d{4})\b",
    re.IGNORECASE)
# Angka yang berdiri sendiri (mis. "Pasal 40", "UU 6/2023") tetap diperiksa
# keberadaannya sebagai token agar tidak lolos tanpa jejak.
_NUMBER_TOKEN_RE = re.compile(r"\b\d+(?:[.,]\d+)?\b")

# Identitas peraturan: "UU Nomor 6 Tahun 2023", "PP 35/2021", "Putusan MK 168".
_REGULATION_RE = re.compile(
    r"\b(undang[- ]undang|uu|peraturan pemerintah|pp|perppu|permenaker|"
    r"putusan\s+(?:mahkamah\s+konstitusi|mk))\b"
    r"[^0-9]{0,20}?(?:nomor\s+)?(\d+)\s*(?:tahun|/)\s*(\d{4})",
    re.IGNORECASE)
_REGULATION_CANON = {
    "undang-undang": "uu", "undang undang": "uu", "uu": "uu",
    "peraturan pemerintah": "pp", "pp": "pp", "perppu": "perppu",
    "permenaker": "permenaker",
    "putusan mahkamah konstitusi": "putusan mk", "putusan mk": "putusan mk",
}

# Kata yang muncul di hampir semua klaim/bukti sehingga tidak membuktikan apa pun.
_GENERIC = frozenset("""
pasal ayat huruf angka nomor tahun berdasarkan menurut bahwa adalah ialah
merupakan yang dan atau untuk dari ke di pada dalam dengan tanpa oleh sebagai
ini itu tersebut bisa dapat akan sudah telah belum tidak bukan juga saja hanya
lebih paling sangat harus wajib boleh perlu ada
pekerja pekerja buruh pengusaha perusahaan ketenagakerjaan hukum ketentuan
mengatur memuat berisi menjelaskan menyebutkan sesuai mengacu
""".split())

# Label bagian pada format jawaban. Labelnya dibuang, ISI barisnya tetap
# diperiksa sebagai klaim -- jangan sampai seluruh baris terbuang.
_SECTION_LABEL_RE = re.compile(
    r"^\s*(?:Ringkasan Masalah|Dasar Hukum Resmi|Langkah Konkret|Catatan|Sumber)\s*:\s*",
    re.IGNORECASE)


def _content_words(text: str) -> set[str]:
    return {token for token in _TOKEN_RE.findall(text.lower())
            if token not in _GENERIC and len(token) > 2}


# Judul/heading bukan klaim: tidak menyatakan fakta hukum apa pun.
#   "### Ringkasan Masalah"
#   "**Pahami Komponen Hak yang Menjadi Dasar Pembayaran:**"
#   "1. **Undang-Undang Nomor 6 Tahun 2023 Pasal 156**:"
# Sebelumnya semuanya dinilai sebagai klaim dan ditandai lemah, sehingga
# jawaban nyata dari provider kehilangan 7-8 kalimat hanya karena formatnya.
_HEADING_ONLY_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?(?:\*\*|__)?[^*_:]{1,80}(?:\*\*|__)?\s*:?\s*$")

# Kalimat SARAN PRAKTIS / LANGKAH bukan klaim hukum: ia tidak menyatakan apa
# yang diatur, melainkan apa yang sebaiknya dilakukan pengguna. Menilai
# dukungannya terhadap teks pasal tidak bermakna.
_ADVICE_RE = re.compile(
    r"^\s*(?:[-*•]\s*)?(?:"
    r"mintalah?|minta|cek|cek\s|periksa|pastikan|hubungi|laporkan|"
    r"konsultasikan|ajukan|catat|simpan|siapkan|dokumentasikan|tanyakan|"
    r"pertimbangkan|gunakan|ambil|bawa|"
    # kata kerja langkah yang lazim di bagian "Langkah Konkret"
    r"identifikasi|kumpulkan|lakukan|susun|hitung|bandingkan|negosiasikan|"
    r"komunikasikan|tindak\s*lanjuti|urus|datangi|sampaikan|tetapkan|"
    # penanda daftar langkah
    r"langkah\s+\d|tahap\s+\d"
    r")\b",
    re.IGNORECASE)
# Frasa yang menandai bagian saran meski di awal kalimatnya ada kata lain.
_ADVICE_PHRASE_RE = re.compile(
    r"\b(?:sebaiknya|disarankan|alangkah|hendaknya|agar\s+lebih|"
    r"langkah\s+konkret|langkah\s+berikut|saran\s+praktis)\b",
    re.IGNORECASE)


_INLINE_HEADING_RE = re.compile(
    r"^\s*(?:\*\*|__)([^*_]{1,80}?)(?:\*\*|__)\s*:\s*")


def _is_advice(sentence: str) -> bool:
    """True bila kalimat ini saran/langkah, bukan pernyataan hukum.

    Judul sebaris ("**Klarifikasi Alasan PHK:** Minta surat resmi ...") harus
    dilepas dulu; tanpa itu pola saran yang berjangkar di awal kalimat tidak
    pernah cocok, dan saran tetap dinilai sebagai klaim hukum.
    """
    body = _INLINE_HEADING_RE.sub("", sentence).strip()
    return bool(_ADVICE_RE.match(body) or _ADVICE_RE.match(sentence)
                or _ADVICE_PHRASE_RE.search(sentence))


def _is_heading_only(text: str) -> bool:
    """True bila baris ini hanya judul/bagian, bukan pernyataan."""
    stripped = text.strip()
    if not stripped:
        return True
    if stripped.startswith("#"):
        return True
    # Baris yang seluruhnya dibungkus **bold** dan diakhiri ":" adalah judul.
    if re.fullmatch(r"\*\*[^*]+\*\*:?", stripped):
        return True
    if re.fullmatch(r"__[^_]+__:?", stripped):
        return True
    # Judul bernomor: "1. **Undang-Undang ...**:"
    if re.match(r"^\d+[.)]\s*\*\*", stripped) and stripped.endswith((":", "：", "**")):
        return True
    return False


def extract_claims(answer_text: str) -> list[str]:
    """Pecah jawaban menjadi klaim per kalimat.

    Label bagian ("Ringkasan Masalah:") dibuang, isinya dipertahankan: baris
    "Ringkasan Masalah: Pasal 156 mengatur pesangon." tetap memuat klaim yang
    harus diverifikasi. Sebelumnya seluruh baris dibuang sehingga klaim tidak
    pernah diperiksa sama sekali.

    Judul dan saran praktis DILEWATI: keduanya bukan pernyataan hukum, sehingga
    menilai dukungannya terhadap teks pasal tidak bermakna. Tanpa ini, jawaban
    nyata dari provider kehilangan sebagian besar isinya hanya karena format.
    """
    claims = []
    for line in answer_text.splitlines():
        if _is_heading_only(line):
            continue
        stripped = _SECTION_LABEL_RE.sub("", line).strip()
        if not stripped:
            continue
        stripped = re.sub(r"^\s*(?:\d+[.)]|[-•*])\s*", "", stripped)
        if _is_heading_only(stripped):
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", stripped):
            sentence = sentence.strip()
            if not sentence:
                continue
            if _is_heading_only(sentence):
                continue
            if _is_advice(sentence):
                continue
            claims.append(sentence)
    return claims


def claim_support(claim: str, evidence_texts: list[str]) -> float:
    """Proporsi kata isi klaim yang muncul di bukti (0..1).

    Klaim tanpa kata isi (mis. "Hal ini penting.") mengembalikan 1.0 karena
    tidak menyatakan apa pun yang dapat diperiksa -- jangan menghukumnya.
    """
    words = _content_words(claim)
    if not words:
        return 1.0
    evidence_words: set[str] = set()
    for text in evidence_texts:
        evidence_words |= set(_TOKEN_RE.findall(text.lower()))
    matched = sum(1 for word in words
                  if word in evidence_words
                  or any(candidate.startswith(word) for candidate in evidence_words))
    return matched / len(words)


def unsupported_claims(answer_text: str, evidence_texts: list[str],
                       threshold: float = 0.34) -> list[dict]:
    """Klaim yang tidak bersandar pada bukti sama sekali.

    `threshold` sengaja rendah: hanya klaim yang hampir tidak punya kata
    bersandar yang dilaporkan. Batas ini konservatif karena penilai leksikal
    tidak cukup kuat untuk memutuskan dukungan halus.

    Kalimat dengan kurang dari MIN_CLAIM_WORDS kata isi tidak dinilai: kalimat
    seperti "Jawaban." atau "Lanjut." tidak menyatakan klaim hukum apa pun,
    sehingga menghukumnya akan menolak jawaban yang sebenarnya baik.
    """
    results = []
    for claim in extract_claims(answer_text):
        if len(_content_words(claim)) < MIN_CLAIM_WORDS:
            continue
        support = claim_support(claim, evidence_texts)
        if support < threshold:
            results.append({"claim": claim, "support": round(support, 3)})
    return results


def substantive_claims(answer_text: str) -> list[str]:
    """Klaim yang cukup panjang untuk diperiksa dukungannya."""
    return [claim for claim in extract_claims(answer_text)
            if len(_content_words(claim)) >= MIN_CLAIM_WORDS]


def unsupported_article_references(answer_text: str, evidence_texts: list[str]) -> list[str]:
    """Nomor pasal/ayat di narasi yang tidak ada di bukti terpilih.

    Menutup celah rekonsiliasi sitasi lama: `citations[]` dibersihkan terhadap
    database, tetapi NARASI dikirim utuh. Model dapat menulis "Pasal 999 ayat
    (7)" di paragraf sambil menyematkan chunk_id yang sah di tag.

    A2: `_PARAGRAPH_REF_RE` tidak mengenali rentang seperti "ayat (1)-(5)", jadi
    bukti yang menulis "ayat (1)-(5)" tidak pernah mengizinkan kutipan "ayat (3)".
    `expand_paragraph_refs` menutup itu.
    """
    evidence_text = " ".join(evidence_texts)
    allowed_articles = {m.lower() for m in _ARTICLE_REF_RE.findall(evidence_text)}
    allowed_paragraphs = expand_paragraph_refs(evidence_text)

    offenders = []
    for article in _ARTICLE_REF_RE.findall(answer_text):
        if article.lower() not in allowed_articles:
            offenders.append(f"Pasal {article}")
    for paragraph in _PARAGRAPH_REF_RE.findall(answer_text):
        if paragraph not in allowed_paragraphs:
            offenders.append(f"Ayat ({paragraph})")
    return sorted(set(offenders))


_RANGE_RE = re.compile(
    r"ayat\s*\(?(\d+)\)?\s*(?:-|–|sampai|s\.d\.|hingga)\s*\(?(\d+)\)?", re.IGNORECASE)
_AYAT_LIST_RE = re.compile(r"ayat\s*\(?(\d+)\)?(?:\s*(?:,|dan|serta|&)\s*\(?(\d+)\)?)?", re.IGNORECASE)


def expand_paragraph_refs(text: str) -> set[str]:
    """Kumpulkan semua nomor ayat yang disebut teks, termasuk RENTANG.

    "ayat (1)-(5)" -> {"1","2","3","4","5"}; "ayat (1) dan (2)" -> {"1","2"}.
    Tanpa ini, kutipan ayat yang SAH dari chunk dengan `paragraph` rentang
    ditolak sebagai referensi fiktif (terukur: 28/33 chunk punya `paragraph`
    yang tidak muncul di `content`).
    """
    allowed: set[str] = set()
    for start, end in _RANGE_RE.findall(text):
        lo, hi = int(start), int(end)
        if 0 < lo <= hi and hi - lo <= 50:  # batasi agar "ayat (1)-(9999)" tak meledak
            allowed |= {str(n) for n in range(lo, hi + 1)}
    for first, second in _AYAT_LIST_RE.findall(text):
        if first:
            allowed.add(first)
        if second:
            allowed.add(second)
    return allowed


def extract_number_units(text: str) -> set[tuple[str, str]]:
    """Pasangan (angka, satuan) yang dinormalisasi: ("40", "bulan").

    Angka yang mengikuti "Nomor"/"No."/"Pasal"/"Ayat"/"Huruf" DIKECUALIKAN:
    itu identitas peraturan, bukan kuantitas. Tanpa pengecualian ini,
    "Putusan MK Nomor 21 Tahun 2017" terbaca sebagai durasi 21 tahun.
    """
    skipped: set[tuple[str, str]] = set()
    for number, unit in _NUM_UNIT_SKIP_RE.findall(text):
        skipped.add((number.replace(",", "."), _UNIT_CANON.get(unit.lower(), unit.lower())))
    for number, _year in _REGULATION_NUM_RE.findall(text):
        skipped.add((number.replace(",", "."), "tahun"))
    pairs: set[tuple[str, str]] = set()
    for number, unit in _NUM_UNIT_RE.findall(text):
        canon = _UNIT_CANON.get(unit.lower(), unit.lower())
        pair = (number.replace(",", "."), canon)
        if pair in skipped:
            continue
        pairs.add(pair)
    return pairs


def extract_regulation_ids(text: str) -> set[tuple[str, str, str]]:
    """Identitas peraturan: (jenis, nomor, tahun) -> ("uu", "6", "2023")."""
    ids: set[tuple[str, str, str]] = set()
    for kind, number, year in _REGULATION_RE.findall(text):
        key = " ".join(kind.lower().split())
        canon = _REGULATION_CANON.get(key)
        if canon:
            ids.add((canon, number, year))
    return ids


# Angka yang muncul setelah penanda NOMINAL adalah klaim tentang besaran hukum
# dan wajib ada di bukti. Angka lain (masa kerja pengguna, "2 tahun") adalah
# FAKTA PENGGGUNA yang boleh dihitung ulang oleh model dari rumus pasal, sehingga
# tidak akan pernah ada di teks chunk dan tidak boleh dianggap karangan.
_NOMINAL_MARKER_RE = re.compile(
    r"\b(?:sebesar|senilai|sejumlah|berjumlah|mendapat|menerima|dibayarkan|"
    r"diberikan|berhak atas)\s+(?:Rp\.?\s*)?$",
    re.IGNORECASE)


def unsupported_nominal_numbers(answer_text: str, evidence_texts: list[str]) -> list[dict]:
    """Angka bersatuan yang muncul sebagai NOMINAL dan tidak ada di bukti.

    Ini versi sempit dari `unsupported_numbers`, dipakai pada jawaban LLM nyata.
    Alasannya terukur: untuk "Saya PKWT 2 tahun, apa hak kompensasi saya?", model
    menulis "masa kerja 2 tahun ... sebesar 2 bulan upah". Angka "2 tahun" adalah
    fakta pengguna, bukan kutipan pasal. Menolak seluruh jawaban karena itu
    membuang penjelasan yang benar.
    """
    evidence_pairs: set[tuple[str, str]] = set()
    for text in evidence_texts:
        evidence_pairs |= extract_number_units(text)
    offenders = []
    for match in _NUM_UNIT_RE.finditer(answer_text):
        prefix = answer_text[max(0, match.start() - 24):match.start()]
        if not _NOMINAL_MARKER_RE.search(prefix):
            continue
        number = match.group(1).replace(",", ".")
        unit = _UNIT_CANON.get(match.group(2).lower(), match.group(2).lower())
        if (number, unit) not in evidence_pairs:
            offenders.append({"value": f"{number} {unit}", "kind": "angka nominal"})
    return sorted(offenders, key=lambda item: item["value"])


def unsupported_numbers(answer_text: str, evidence_texts: list[str]) -> list[dict]:
    """Angka bersatuan di klaim yang tidak punya pasangan sama di bukti.

    Menutup K-1: "40 bulan upah" untuk masa kerja 3 tahun sebelumnya terbit
    sebagai `grounded_answer` tanpa peringatan, karena angka tidak ikut dihitung
    (`len(token) > 2` membuang semua angka 1-2 digit).

    Yang diperiksa HANYA pasangan (angka, satuan) yang muncul di klaim.
    Angka tanpa satuan ("Pasal 40") tidak dinilai di sini -- itu tugas
    `unsupported_article_references`.

    Batas: lihat docstring bagian A1 di atas modul (pemetaan baris tabel).
    """
    evidence_pairs: set[tuple[str, str]] = set()
    for text in evidence_texts:
        evidence_pairs |= extract_number_units(text)
    offenders = []
    for number, unit in extract_number_units(answer_text):
        if (number, unit) not in evidence_pairs:
            offenders.append({"value": f"{number} {unit}", "kind": "angka"})
    return sorted(offenders, key=lambda item: item["value"])


def unsupported_regulations(answer_text: str, evidence_texts: list[str],
                            citation_meta: list[dict] | None = None) -> list[dict]:
    """Peraturan yang disebut klaim tetapi tidak ada di bukti/sitasi.

    Menutup K-2b: `unsupported_article_references` hanya memeriksa `Pasal` dan
    `Ayat`, sehingga "UU Nomor 999 Tahun 2099 Pasal 88C" lolos mulus karena
    kata "undang"/"nomor"/"tahun" ada di `_GENERIC`.

    Bukti yang sah dapat berasal dari dua tempat, keduanya diperiksa:
      1. teks bukti yang disitasi, dan
      2. metadata sitasi (`document_type`/`document_number`/`document_year`),
         karena identitas peraturan biasanya tidak ditulis ulang di isi chunk.
    """
    allowed = extract_regulation_ids(" ".join(evidence_texts))
    for meta in citation_meta or []:
        kind = str(meta.get("document_type") or "").lower()
        number = str(meta.get("document_number") or "")
        year = str(meta.get("document_year") or "")
        if not (number and year):
            continue
        canon = _REGULATION_CANON.get(" ".join(kind.split()))
        if canon:
            allowed.add((canon, number, year))
    offenders = []
    for kind, number, year in extract_regulation_ids(answer_text):
        if (kind, number, year) not in allowed:
            offenders.append({"value": f"{kind.upper()} {number}/{year}", "kind": "peraturan"})
    return sorted(offenders, key=lambda item: item["value"])


# --- Polarity / negation guard & table-row tenure->multiplier guard ---------
_POLARITY_PAIRS = (
    (re.compile(r"\b(?:tidak\s+wajib|bukan\s+wajib|tidak\s+perlu\s+membayar|tidak\s+harus)\b", re.IGNORECASE),
     re.compile(r"\bwajib\b", re.IGNORECASE)),
    (re.compile(r"\btidak\s+berhak\b", re.IGNORECASE),
     re.compile(r"\bberhak\b", re.IGNORECASE)),
    (re.compile(r"\btidak\s+dilarang\b", re.IGNORECASE),
     re.compile(r"\bdilarang\b", re.IGNORECASE)),
)
_CORE_LEGAL_NOUNS = frozenset({
    "pesangon", "kompensasi", "upah", "lembur", "cuti", "phk",
    "pengusaha", "pekerja", "buruh", "upmk", "uph", "bipartit",
})


def unsupported_polarity_claims(answer_text: str, evidence_texts: list[str]) -> list[dict]:
    """Deteksi pembalikan negasi (mis. 'tidak wajib' padahal bukti 'wajib').

    Jika bukti memang memuat frasa negasi yang sama (mis. Pasal 81 'tidak wajib
    bekerja' atau Pasal 58 'tidak dapat mensyaratkan'), klaim tetap LOLOS.
    """
    joined_evidence = " ".join(evidence_texts)
    evidence_words = set(_TOKEN_RE.findall(joined_evidence.lower()))
    offenders: list[dict] = []
    for sentence in extract_claims(answer_text):
        claim_words = _content_words(sentence) | (
            set(_TOKEN_RE.findall(sentence.lower())) & _CORE_LEGAL_NOUNS
        )
        if len(claim_words) < 2:
            continue
        for neg_re, pos_re in _POLARITY_PAIRS:
            if not neg_re.search(sentence):
                continue
            if any(neg_re.search(ev) for ev in evidence_texts):
                continue
            if pos_re.search(joined_evidence) and len(claim_words & evidence_words) >= 2:
                offenders.append({
                    "claim": sentence,
                    "support": 0.0,
                    "reason": "pembalikan negasi tidak didukung bukti",
                })
                break
    return offenders


_RULE_RANGE_RE = re.compile(
    r"(\d+)\s+tahun\s+sampai\s+kurang\s+dari\s+(\d+)\s+tahun\s+sebesar\s+(\d+)\s+bulan\s+upah",
    re.IGNORECASE,
)
_RULE_LT1_RE = re.compile(
    r"kurang\s+dari\s+1\s+tahun\s+sebesar\s+1\s+bulan\s+upah",
    re.IGNORECASE,
)
_RULE_GE_RE = re.compile(
    r"(\d+)\s+tahun\s+atau\s+lebih\s+sebesar\s+(\d+)\s+bulan\s+upah",
    re.IGNORECASE,
)
_CLAIM_TENURE_YR_RE = re.compile(r"(?:masa\s+kerja\s+)?(\d+)\s+tahun\b", re.IGNORECASE)
_CLAIM_MULT_RE = re.compile(
    r"(?:sebesar|dibayarkan|berhak\s+atas)\s+(\d+(?:[.,]\d+)?)\s+bulan\s+upah\b",
    re.IGNORECASE,
)


def _extract_tenure_rules(evidence_texts: list[str]) -> list[tuple[int, int, float]]:
    rules: list[tuple[int, int, float]] = []
    joined = " ".join(evidence_texts)
    if _RULE_LT1_RE.search(joined):
        rules.append((0, 1, 1.0))
    for lo, hi, mult in _RULE_RANGE_RE.findall(joined):
        rules.append((int(lo), int(hi), float(mult)))
    for lo, mult in _RULE_GE_RE.findall(joined):
        rules.append((int(lo), 999, float(mult)))
    return rules


def unsupported_table_mappings(answer_text: str, evidence_texts: list[str]) -> list[dict]:
    """Deteksi salah pemetaan baris tabel masa kerja -> pengali bulan upah."""
    rules = _extract_tenure_rules(evidence_texts)
    if len(rules) < 3:
        return []
    joined = " ".join(evidence_texts).lower()
    has_half = ("0,5" in joined or "0.5" in joined)
    offenders: list[dict] = []
    for sentence in extract_claims(answer_text):
        tenures = _CLAIM_TENURE_YR_RE.findall(sentence)
        mults = _CLAIM_MULT_RE.findall(sentence)
        if len(tenures) != 1 or len(mults) != 1:
            continue
        years = int(tenures[0])
        claimed = float(mults[0].replace(",", "."))
        matched_mults = [m for lo, hi, m in rules if lo <= years < hi]
        if not matched_mults:
            continue
        allowed = set(matched_mults)
        if has_half:
            allowed |= {0.5 * m for m in matched_mults}
        if any(tok in sentence.lower() for tok in ("total", "gabungan", "ditambah")):
            if len(matched_mults) >= 2:
                allowed.add(sum(matched_mults))
        if not any(abs(claimed - a) < 1e-6 for a in allowed):
            offenders.append({
                "claim": sentence,
                "support": 0.0,
                "reason": "pemetaan baris tabel masa kerja tidak cocok dengan bukti",
            })
    return offenders
