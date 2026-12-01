"""Verification for pure FR-004/FR-008 document domain functions. Stdlib only."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.documents import build_bipartite_draft, build_lbh_summary  # noqa: E402


FACTS = {
    "pekerja": "Pekerja A",
    "pemberi_kerja": "Perusahaan Contoh",
    "pokok_masalah": "Upah bulan sintetis belum dibayar.",
    "kronologi": "Menurut pengguna, pembayaran belum diterima pada periode sintetis.",
    "permintaan": "Menurut pengguna, meminta perundingan bipartit.",
    "bukti": ["slip sintetis", "pesan sintetis"],
}
CITATIONS = [
    {
        "chunk_id": "legal-1", "document_title": "Regulasi Sintetis", "article": "Pasal Sintetis 1",
        "paragraph": "Ayat (1)", "version": "v-sintetis", "provenance": "korpus terkurasi",
        "official_url": "https://example.invalid/legal-1", "content": "Kutipan verbatim sintetis satu.",
        "verified_in_corpus": True,
    },
    {
        "chunk_id": "legal-2", "document_title": "Regulasi Sintetis", "article": "Pasal Sintetis 2",
        "version": "v-sintetis", "provenance": "korpus terkurasi",
        "source_url": "https://example.invalid/legal-2", "content": "Kutipan verbatim sintetis dua.",
        "verified_in_corpus": True,
    },
]


def main() -> None:
    normal = build_bipartite_draft(FACTS, CITATIONS, consent=True)
    assert normal["status"] == "complete", normal
    for text in ("Pekerja A", FACTS["kronologi"], FACTS["permintaan"],
                 CITATIONS[0]["content"], CITATIONS[1]["content"], "BELUM DITINJAU"):
        assert text in normal["text"], text
    assert normal["delivery"] == "user_download_or_share_only"
    print("1) draf lengkap meneruskan fakta dan dua kutipan backend")

    incomplete = build_bipartite_draft(
        {key: value for key, value in FACTS.items() if key != "kronologi"}, [], consent=True
    )
    assert incomplete["status"] == "incomplete" and "kronologi" in incomplete["unknown"], incomplete
    assert incomplete["questions"] and incomplete["legal_status"] == "insufficient_evidence", incomplete
    assert "[kosong — insufficient_evidence" in incomplete["text"], incomplete["text"]
    print("2) draf kurang kronologi abstain hukum dan meminta klarifikasi")

    no_citation = build_bipartite_draft(FACTS, [], consent=True)
    assert no_citation["legal_basis"] == [] and no_citation["legal_status"] == "insufficient_evidence", no_citation
    assert FACTS["pokok_masalah"] in no_citation["text"] and "menurut pengguna" in no_citation["text"]
    print("3) tanpa sitasi, fakta administratif tetap sebagai menurut pengguna")

    invalid = dict(CITATIONS[0], chunk_id="invalid-id", verified_in_corpus=False)
    valid_but_unassessed = dict(CITATIONS[0], chunk_id="valid-not-semantic", content="Kutipan backend tanpa evaluasi semantik.")
    citation_case = build_bipartite_draft(FACTS, [invalid, valid_but_unassessed], consent=True)
    assert "invalid-id" not in citation_case["text"] and "invalid-id" in citation_case["invalid_citation_ids"], citation_case
    assert "Kutipan backend tanpa evaluasi semantik." in citation_case["text"], citation_case
    assert "dukungan semantik tidak dinilai" in citation_case["text"]  # known-limit: tidak menilai dukungan semantik.
    print("4) ID invalid disaring; sitasi valid diteruskan tanpa penilaian semantik")

    denied_missing = build_lbh_summary({}, consent=False)
    denied_default = build_lbh_summary({})
    assert denied_missing["status"] == denied_default["status"] == "consent_required", (denied_missing, denied_default)
    lbh = build_lbh_summary({
        "alias": "Pekerja B", "wilayah": "Wilayah Sintetis", "masalah": "Masalah sintetis",
        "kronologi": "Kronologi sintetis", "status_kerja": "Status sintetis",
        "upaya_sebelumnya": "Belum ada", "kebutuhan_bantuan": "Konsultasi", "bukti": ["dokumen sintetis"],
    }, unknown=["tanggal kejadian belum jelas"], consent=True)
    assert lbh["consent"] is True and "Pekerja B" in lbh["text"], lbh
    assert "tanggal kejadian belum jelas" in lbh["text"] and "Pertanyaan pendamping" in lbh["text"], lbh
    assert "tidak terkirim atau diterima otomatis" in lbh["text"], lbh
    print("5) LBH menolak tanpa consent; consent eksplisit menghasilkan ringkasan lokal")

    pii = build_lbh_summary({"alias": "Alias Sintetis"}, consent=True)
    assert all(any(item.startswith(f"{key} tidak dicantumkan") for item in pii["unknown"])
               for key in ("NIK", "kontak", "alamat")), pii
    assert "tidak dicantumkan atau diminta secara default" in pii["text"], pii
    print("6) PII opsional tidak diminta secara default")

    contradictory = build_bipartite_draft(
        dict(FACTS, contradictions=["status kerja tidak konsisten"]), CITATIONS, consent=True
    )
    assert contradictory["status"] == "incomplete" and contradictory["questions"], contradictory
    assert "kontradiksi" in contradictory["text"] or contradictory["contradictions"], contradictory
    print("7) kontradiksi ditandai dan tidak menghasilkan draf final")

    denied_bipartite_default = build_bipartite_draft(FACTS, CITATIONS)
    denied_bipartite_explicit = build_bipartite_draft(FACTS, CITATIONS, consent=False)
    assert denied_bipartite_default["status"] == denied_bipartite_explicit["status"] == "consent_required", (
        denied_bipartite_default,
        denied_bipartite_explicit,
    )
    assert denied_bipartite_default["consent"] is False and denied_bipartite_explicit["consent"] is False
    assert "DRAF PERMINTAAN PERUNDINGAN BIPARTIT" not in denied_bipartite_default["text"]
    assert "DRAF PERMINTAAN PERUNDINGAN BIPARTIT" not in denied_bipartite_explicit["text"]
    assert denied_bipartite_default.get("questions"), denied_bipartite_default
    print("8) bipartit menolak tanpa consent: status consent_required tanpa teks draf")

    consented_bipartite = build_bipartite_draft(FACTS, CITATIONS, consent=True)
    assert consented_bipartite["status"] == "complete" and consented_bipartite["consent"] is True, consented_bipartite
    assert "DRAF PERMINTAAN PERUNDINGAN BIPARTIT" in consented_bipartite["text"]
    assert consented_bipartite["delivery"] == "user_download_or_share_only"
    print("9) bipartit dengan consent=True menghasilkan draf normal")
    print("DOCUMENT DOMAIN VERIFICATION: PASS")


if __name__ == "__main__":
    main()
