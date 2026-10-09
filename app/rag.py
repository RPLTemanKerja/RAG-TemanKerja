"""Grounded RAG engine with backend citation reconciliation (stdlib only).

ponytail: subprocess nine-api CLI is the ceiling here; upgrade path to direct
HTTP client/OpenAI SDK when a standalone service (retries, timeouts, pooling) is needed.
"""

from __future__ import annotations

import json
import re
import subprocess

from app.retriever import search_law

MODEL = "ag/gemini-3.8-flash-high"

INSUFFICIENT = (
    "Saya belum menemukan dasar hukum yang sesuai dalam regulasi yang tersedia "
    "saat ini (PP 35/2021) untuk pertanyaan Anda. Disarankan berkonsultasi "
    "langsung ke serikat pekerja atau LBH setempat."
)

_CITE_RE = re.compile(r"\[CITED_CHUNKS:\s*([^\]]*)\]", re.IGNORECASE)


def ask_llm(prompt: str, model: str = MODEL) -> str:
    out = subprocess.run(["nine-api", "chat", model, prompt],
                         capture_output=True, text=True, check=True).stdout.strip()
    try:  # nine-api returns a JSON envelope; unwrap to plain answer text
        return json.loads(out)["choices"][0]["message"]["content"].strip()
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        return out


def _build_prompt(user_message: str, chunks: list[dict]) -> str:
    ctx = "\n\n".join(
        f"[ID: {c['chunk_id']}] {c['document_title']} — {c['article']} "
        f"({c['topic']}): {c['content']}" for c in chunks)
    return (
        'Kamu adalah asisten informasi ketenagakerjaan Indonesia "Teman Kerja".\n'
        "Jawab HANYA berdasarkan bukti konteks yang diberikan di bawah.\n"
        "Wajib gunakan format 3 bagian: Ringkasan Masalah, Dasar Hukum Resmi, "
        "dan Langkah Konkret.\n"
        "Pada baris paling akhir, tulis tag: [CITED_CHUNKS: chunk_id_1, chunk_id_2] "
        "yang hanya mengambil ID dari konteks yang benar-benar relevan.\n\n"
        f"KONTEKS:\n{ctx}\n\nPERTANYAAN PENGGUNA:\n{user_message}"
    )


def generate_grounded_answer(user_message: str, history: list[dict] = None,
                             db_path: str = "data/teman_kerja.db",
                             llm_fn=None) -> dict:
    chunks = search_law(user_message, limit=3, db_path=db_path)
    if not chunks:
        return {"answer_kind": "insufficient_evidence", "assistant_message": INSUFFICIENT,
                "citations": [], "needs_clarification": False}
    raw = (llm_fn or ask_llm)(_build_prompt(user_message, chunks))
    m = _CITE_RE.search(raw)
    cited = [i.strip() for i in (m.group(1) if m else "").replace(";", ",").split(",") if i.strip()]
    clean = _CITE_RE.sub("", raw).strip()
    cmap = {c["chunk_id"]: c for c in chunks}
    verified = [{"chunk_id": c["chunk_id"], "document_title": c["document_title"],
                 "article": c["article"], "paragraph": c.get("paragraph", ""),
                 "topic": c["topic"], "official_url": c.get("official_url"),
                 "source_url": c.get("source_url"), "verified_in_corpus": True}
                for i in cited if (c := cmap.get(i)) is not None]
    if not verified:  # LLM cited nothing usable but evidence exists: attach top-1
        c = chunks[0]
        verified = [{"chunk_id": c["chunk_id"], "document_title": c["document_title"],
                     "article": c["article"], "paragraph": c.get("paragraph", ""),
                     "topic": c["topic"], "official_url": c.get("official_url"),
                     "source_url": c.get("source_url"), "verified_in_corpus": True}]
    return {"answer_kind": "grounded_answer", "assistant_message": clean,
            "citations": verified, "needs_clarification": False}
