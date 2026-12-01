"""Generator dokumen domain murni untuk FR-004 dan FR-008.

Tidak ada I/O, persistence, provider, atau evaluasi dukungan semantik sitasi.
"""


def build_bipartite_draft(facts: dict, citations: list[dict], consent: bool = False) -> dict:
    """Bangun draf bipartit dari fakta eksplisit dan sitasi backend terkurasi hanya setelah consent eksplisit."""
    # ponytail: consent binary per-call; upgrade path: consent audit trail jika ada event store terpisah.
    if consent is not True:
        return {
            "status": "consent_required",
            "text": "Draf perundingan bipartit tidak dibuat: persetujuan eksplisit per artefak belum diberikan.",
            "consent": False,
            "questions": ["Apakah Anda memberikan persetujuan eksplisit untuk pembuatan draf perundingan bipartit?"],
            "delivery": "user_download_or_share_only",
            "retention": "none",
        }
    facts = facts if isinstance(facts, dict) else {}
    citations = citations if isinstance(citations, list) else []
    required = (
        ("pekerja", "nama atau alias pekerja"),
        ("pemberi_kerja", "nama atau alias pemberi kerja"),
        ("pokok_masalah", "pokok masalah"),
        ("kronologi", "kronologi"),
        ("permintaan", "permintaan perundingan/tuntutan pengguna"),
    )
    known_facts = {key: facts.get(key) for key, _ in required if facts.get(key)}
    unknown = list(facts.get("unknown", [])) if isinstance(facts.get("unknown", []), list) else []
    questions = list(facts.get("questions", [])) if isinstance(facts.get("questions", []), list) else []
    for key, label in required:
        if not facts.get(key):
            unknown.append(label)
            questions.append(f"Mohon lengkapi {label}.")
    contradictions = list(facts.get("contradictions", [])) if isinstance(facts.get("contradictions", []), list) else []
    for contradiction in contradictions:
        questions.append(f"Mohon klarifikasi kontradiksi: {contradiction}.")

    legal_basis = []
    invalid_citation_ids = []
    required_citation_fields = ("chunk_id", "content", "document_title", "article", "version", "provenance")
    for citation in citations:
        if not isinstance(citation, dict):
            continue
        source_url = citation.get("official_url") or citation.get("source_url")
        if (citation.get("verified_in_corpus") is True
                and source_url
                and all(citation.get(field) for field in required_citation_fields)):
            legal_basis.append({
                "backend_id": citation["chunk_id"],
                "document_title": citation["document_title"],
                "article": citation["article"],
                "paragraph": citation.get("paragraph", ""),
                "version": citation["version"],
                "provenance": citation["provenance"],
                "url": source_url,
                "verbatim": citation["content"],
                "verification": "diteruskan_dari_backend; dukungan_semantik_tidak_dinilai",
            })
        elif citation.get("chunk_id"):
            invalid_citation_ids.append(citation["chunk_id"])

    legal_status = "grounded" if legal_basis else "insufficient_evidence"
    status = "incomplete" if unknown or contradictions else ("complete" if legal_basis else "partial")
    lines = [
        "DRAF PERMINTAAN PERUNDINGAN BIPARTIT — BELUM DITINJAU",
        "",
        "Pihak dan tujuan",
        f"Pekerja (menurut pengguna): {facts.get('pekerja', '[belum diketahui]')}",
        f"Pemberi kerja (menurut pengguna): {facts.get('pemberi_kerja', '[belum diketahui]')}",
        "Tujuan: permintaan perundingan bipartit.",
        "",
        "Pokok masalah (menurut pengguna)",
        str(facts.get("pokok_masalah", "[belum diketahui]")),
        "",
        "Kronologi (menurut pengguna)",
        str(facts.get("kronologi", "[belum diketahui]")),
        "",
        "Permintaan perundingan/tuntutan pengguna",
        str(facts.get("permintaan", "[belum diketahui]")),
        "",
        "Daftar bukti (menurut pengguna)",
    ]
    evidence = facts.get("bukti", [])
    if isinstance(evidence, list) and evidence:
        lines.extend(f"- {item}" for item in evidence)
    else:
        lines.append("- [belum diketahui]")
    lines.extend(["", "Dasar hukum (opsional; kutipan backend, tanpa simpulan baru)"])
    if legal_basis:
        for item in legal_basis:
            lines.extend((
                f"- {item['document_title']} {item['article']} {item['paragraph']} "
                f"(versi: {item['version']}; provenance: {item['provenance']}; "
                f"URL: {item['url']}; ID backend: {item['backend_id']})",
                f"  Kutipan verbatim: {item['verbatim']}",
                "  Penanda: diteruskan dari backend; dukungan semantik tidak dinilai.",
            ))
    else:
        lines.append("[kosong — insufficient_evidence untuk klaim hukum]")
    lines.extend((
        "",
        "Tanggal: [belum diketahui]",
        "Tempat: [belum diketahui]",
        "",
        "Tanda tangan pekerja: ____________________",
        "Tanda tangan pemberi kerja: ______________",
        "",
        "DRAF BELUM DITINJAU. Untuk diunduh atau dibagikan sendiri oleh pengguna; tidak terkirim otomatis.",
    ))
    return {
        "status": status,
        "text": "\n".join(lines),
        "consent": True,
        "facts": known_facts,
        "unknown": unknown,
        "questions": questions,
        "contradictions": contradictions,
        "evidence": evidence if isinstance(evidence, list) else [],
        "legal_basis": legal_basis,
        "legal_status": legal_status,
        "invalid_citation_ids": invalid_citation_ids,
        "delivery": "user_download_or_share_only",
        "retention": "none",
    }


def build_lbh_summary(facts: dict, unknown: list | None = None, consent: bool = False) -> dict:
    """Bangun ringkasan LBH hanya setelah consent eksplisit untuk artefak ini."""
    if consent is not True:
        return {
            "status": "consent_required",
            "text": "Ringkasan LBH tidak dibuat: persetujuan eksplisit per artefak belum diberikan.",
            "consent": False,
            "retention": "none",
        }
    facts = facts if isinstance(facts, dict) else {}
    unknown_items = list(unknown) if isinstance(unknown, list) else []
    questions = list(facts.get("questions", [])) if isinstance(facts.get("questions", []), list) else []
    fields = (
        ("alias", "alias"),
        ("wilayah", "wilayah"),
        ("masalah", "masalah"),
        ("kronologi", "kronologi"),
        ("status_kerja", "status/masa kerja"),
        ("upaya_sebelumnya", "upaya sebelumnya"),
        ("kebutuhan_bantuan", "kebutuhan bantuan"),
    )
    summary_facts = {}
    for key, label in fields:
        value = facts.get(key)
        if value:
            summary_facts[key] = value
        else:
            unknown_items.append(label)
            if key not in {"wilayah", "status_kerja"}:
                questions.append(f"Mohon jelaskan {label} untuk pendamping.")
    contradictions = list(facts.get("contradictions", [])) if isinstance(facts.get("contradictions", []), list) else []
    for contradiction in contradictions:
        unknown_items.append(f"kontradiksi: {contradiction}")
        questions.append(f"Mohon klarifikasi kontradiksi: {contradiction}.")
    for pii in ("NIK", "kontak", "alamat"):
        if not facts.get(pii.lower()) and not facts.get(pii):
            unknown_items.append(f"{pii} tidak dicantumkan (opsional; tidak diminta)")

    evidence = facts.get("bukti", [])
    evidence = evidence if isinstance(evidence, list) else []
    lines = [
        "RINGKASAN UNTUK PENDAMPING LBH — MENURUT PENGGUNA",
        "",
        f"Alias: {facts.get('alias', '[belum diketahui]')}",
        f"Wilayah: {facts.get('wilayah', '[belum diketahui]')}",
        "Masalah:", str(facts.get("masalah", "[belum diketahui]")),
        "Kronologi:", str(facts.get("kronologi", "[belum diketahui]")),
        f"Status/masa kerja: {facts.get('status_kerja', '[belum diketahui]')}",
        "Upaya sebelumnya:", str(facts.get("upaya_sebelumnya", "[belum diketahui]")),
        "Kebutuhan bantuan:", str(facts.get("kebutuhan_bantuan", "[belum diketahui]")),
        "Daftar bukti:",
    ]
    lines.extend((f"- {item}" for item in evidence) if evidence else ("- [belum diketahui]",))
    lines.extend(("", "Unknown/kontradiksi:"))
    lines.extend(f"- {item}" for item in unknown_items) if unknown_items else lines.append("- tidak ada yang dicatat")
    lines.extend(("", "Pertanyaan pendamping:"))
    lines.extend(f"- {item}" for item in questions) if questions else lines.append("- tidak ada")
    lines.extend((
        "",
        "Ringkasan ini hanya untuk diunduh atau dibagikan sendiri oleh pengguna; tidak terkirim atau diterima otomatis oleh LBH.",
        "NIK, kontak, dan alamat tidak dicantumkan atau diminta secara default.",
    ))
    return {
        "status": "incomplete" if unknown_items or contradictions else "complete",
        "text": "\n".join(lines),
        "consent": True,
        "facts": summary_facts,
        "evidence": evidence,
        "unknown": unknown_items,
        "questions": questions,
        "contradictions": contradictions,
        "delivery": "user_download_or_share_only",
        "retention": "none",
    }
