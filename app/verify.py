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


def extract_claims(answer_text: str) -> list[str]:
    """Pecah jawaban menjadi klaim per kalimat.

    Label bagian ("Ringkasan Masalah:") dibuang, isinya dipertahankan: baris
    "Ringkasan Masalah: Pasal 156 mengatur pesangon." tetap memuat klaim yang
    harus diverifikasi. Sebelumnya seluruh baris dibuang sehingga klaim tidak
    pernah diperiksa sama sekali.
    """
    claims = []
    for line in answer_text.splitlines():
        stripped = _SECTION_LABEL_RE.sub("", line).strip()
        if not stripped:
            continue
        # Buang penanda daftar ("1. ", "- ", "• ").
        stripped = re.sub(r"^\s*(?:\d+[.)]|[-•*])\s*", "", stripped)
        for sentence in re.split(r"(?<=[.!?])\s+", stripped):
            sentence = sentence.strip()
            if sentence:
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
    """
    evidence_text = " ".join(evidence_texts)
    allowed_articles = {m.lower() for m in _ARTICLE_REF_RE.findall(evidence_text)}
    allowed_paragraphs = {m for m in _PARAGRAPH_REF_RE.findall(evidence_text)}

    offenders = []
    for article in _ARTICLE_REF_RE.findall(answer_text):
        if article.lower() not in allowed_articles:
            offenders.append(f"Pasal {article}")
    for paragraph in _PARAGRAPH_REF_RE.findall(answer_text):
        if paragraph not in allowed_paragraphs:
            offenders.append(f"Ayat ({paragraph})")
    return sorted(set(offenders))
