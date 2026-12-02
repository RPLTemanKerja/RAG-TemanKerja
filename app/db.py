"""SQLite + FTS5 core storage (stdlib only).

ponytail: FTS5 keyword search is the ceiling for the MVP slice; upgrade path
is PostgreSQL + pgvector (semantic/hybrid retrieval) when the corpus outgrows
a single file or needs embedding search.
"""

from __future__ import annotations

import secrets
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "data/teman_kerja.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS legal_documents (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    type TEXT NOT NULL,
    number TEXT NOT NULL,
    year INTEGER NOT NULL,
    official_url TEXT,
    status TEXT NOT NULL DEFAULT 'berlaku'
);
CREATE TABLE IF NOT EXISTS legal_chunks (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES legal_documents(id),
    article TEXT NOT NULL,
    paragraph TEXT NOT NULL DEFAULT '',
    topic TEXT NOT NULL,
    content TEXT NOT NULL,
    source_url TEXT,
    -- P0.3: metadata kurasi dipersist agar tidak hilang di runtime. Semua kolom
    -- memiliki DEFAULT supaya INSERT lama (7 kolom) tetap valid.
    verified_at TEXT NOT NULL DEFAULT '',
    text_version TEXT NOT NULL DEFAULT '',
    related_decisions TEXT NOT NULL DEFAULT '[]',
    verification_note TEXT NOT NULL DEFAULT '',
    content_hash TEXT NOT NULL DEFAULT ''
);
-- Penghitung versi korpus: dinaikkan oleh trigger pada SETIAP tulis ke
-- legal_chunks/legal_documents, dari koneksi mana pun. Dipakai sebagai kunci
-- invalidasi cache (PRAGMA data_version tidak cocok: ia per-koneksi).
CREATE TABLE IF NOT EXISTS corpus_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
INSERT OR IGNORE INTO corpus_meta (key, value) VALUES ('version', '1');
CREATE VIRTUAL TABLE IF NOT EXISTS legal_chunks_fts USING fts5(
    chunk_id UNINDEXED, article, topic, content
);
-- C5: FTS dijaga oleh TRIGGER, bukan hanya oleh seeder.
-- Sebelum ini `legal_chunks_fts` hanya diisi ulang di scripts/seed_corpus.py,
-- sehingga begitu ada jalur lain yang menulis ke `legal_chunks` (panel admin
-- FR-010), index akan diam-diam menyimpang: chunk baru tidak pernah ditemukan,
-- dan chunk yang dihapus tetap "hantu" di hasil pencarian.
CREATE TRIGGER IF NOT EXISTS legal_chunks_ai AFTER INSERT ON legal_chunks BEGIN
    INSERT INTO legal_chunks_fts (chunk_id, article, topic, content)
    VALUES (new.id, new.article, new.topic, new.content);
    UPDATE corpus_meta SET value = CAST(CAST(value AS INTEGER) + 1 AS TEXT) WHERE key = 'version';
END;
CREATE TRIGGER IF NOT EXISTS legal_chunks_ad AFTER DELETE ON legal_chunks BEGIN
    DELETE FROM legal_chunks_fts WHERE chunk_id = old.id;
    UPDATE corpus_meta SET value = CAST(CAST(value AS INTEGER) + 1 AS TEXT) WHERE key = 'version';
END;
CREATE TRIGGER IF NOT EXISTS legal_chunks_au AFTER UPDATE ON legal_chunks BEGIN
    DELETE FROM legal_chunks_fts WHERE chunk_id = old.id;
    INSERT INTO legal_chunks_fts (chunk_id, article, topic, content)
    VALUES (new.id, new.article, new.topic, new.content);
    UPDATE corpus_meta SET value = CAST(CAST(value AS INTEGER) + 1 AS TEXT) WHERE key = 'version';
END;
CREATE TRIGGER IF NOT EXISTS legal_documents_ai AFTER INSERT ON legal_documents BEGIN
    UPDATE corpus_meta SET value = CAST(CAST(value AS INTEGER) + 1 AS TEXT) WHERE key = 'version';
END;
CREATE TRIGGER IF NOT EXISTS legal_documents_ad AFTER DELETE ON legal_documents BEGIN
    UPDATE corpus_meta SET value = CAST(CAST(value AS INTEGER) + 1 AS TEXT) WHERE key = 'version';
END;
CREATE TRIGGER IF NOT EXISTS legal_documents_au AFTER UPDATE ON legal_documents BEGIN
    UPDATE corpus_meta SET value = CAST(CAST(value AS INTEGER) + 1 AS TEXT) WHERE key = 'version';
END;
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    complaint_state TEXT NOT NULL DEFAULT '{}',
    token TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(id),
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    citations TEXT,
    -- A3: klaim yang DIBUANG dari jawaban. Tanpa kolom ini, klaim yang ditolak
    -- verifikasi hilang tanpa jejak dan tidak dapat diaudit setelah terbit.
    removed_claims TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


def get_db(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = get_db(db_path)
    conn.executescript(SCHEMA)
    if "token" not in {row[1] for row in conn.execute("PRAGMA table_info(sessions)")}:
        conn.execute("ALTER TABLE sessions ADD COLUMN token TEXT")
    # Migrasi A3: DB lama belum punya kolom ini. `CREATE TABLE IF NOT EXISTS`
    # di SCHEMA tidak menambah kolom pada tabel yang sudah ada.
    if "removed_claims" not in {row[1] for row in conn.execute("PRAGMA table_info(messages)")}:
        conn.execute("ALTER TABLE messages ADD COLUMN removed_claims TEXT")
    # Migrasi P0.3: kolom metadata kurasi untuk DB lama.
    chunk_cols = {row[1] for row in conn.execute("PRAGMA table_info(legal_chunks)")}
    for name, ddl in _CHUNK_MIGRATIONS:
        if name not in chunk_cols:
            conn.execute(f"ALTER TABLE legal_chunks ADD COLUMN {name} {ddl}")
    conn.execute("INSERT OR IGNORE INTO corpus_meta (key, value) VALUES ('version', '1')")
    conn.commit()
    return conn


_CHUNK_MIGRATIONS = (
    ("verified_at", "TEXT NOT NULL DEFAULT ''"),
    ("text_version", "TEXT NOT NULL DEFAULT ''"),
    ("related_decisions", "TEXT NOT NULL DEFAULT '[]'"),
    ("verification_note", "TEXT NOT NULL DEFAULT ''"),
    ("content_hash", "TEXT NOT NULL DEFAULT ''"),
)


def get_corpus_version(conn: sqlite3.Connection) -> str:
    """Versi korpus saat ini (O(1)); "0" bila tabel belum ada."""
    try:
        row = conn.execute("SELECT value FROM corpus_meta WHERE key = 'version'").fetchone()
    except sqlite3.Error:
        return "0"
    return str(row[0]) if row else "0"


def create_session(db_path: str = DEFAULT_DB_PATH, session_id: str | None = None,
                   token: str | None = None) -> tuple[str, str]:
    session_id = session_id or secrets.token_hex(16)
    token = token or secrets.token_hex(16)
    conn = init_db(db_path)
    try:
        with conn:
            conn.execute("INSERT INTO sessions (id, user_id, token) VALUES (?, ?, ?)",
                         (session_id, "anonymous", token))
        return session_id, token
    finally:
        conn.close()


def verify_session_token(db_path: str, session_id: str, token: str | None) -> bool:
    """Verifikasi kepemilikan sesi. Gagal tertutup (fail-closed).

    Sesi dengan token NULL (warisan skema lama) dan permintaan tanpa token
    SELALU ditolak. Sebelumnya `row["token"] is None or ...` membuat sesi
    warisan dapat diakses siapa pun yang mengetahui `session_id` saja.
    """
    if not token:
        return False
    conn = get_db(db_path)
    try:
        row = conn.execute("SELECT token FROM sessions WHERE id = ?", (session_id,)).fetchone()
        stored = row["token"] if row else None
        return bool(stored) and secrets.compare_digest(stored, token)
    finally:
        conn.close()
