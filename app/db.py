"""SQLite + FTS5 core storage (stdlib only).

ponytail: FTS5 keyword search is the ceiling for the MVP slice; upgrade path
is PostgreSQL + pgvector (semantic/hybrid retrieval) when the corpus outgrows
a single file or needs embedding search.
"""

from __future__ import annotations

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
    source_url TEXT
);
CREATE VIRTUAL TABLE IF NOT EXISTS legal_chunks_fts USING fts5(
    chunk_id UNINDEXED, article, topic, content
);
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    complaint_state TEXT NOT NULL DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(id),
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    citations TEXT,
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
    return conn
