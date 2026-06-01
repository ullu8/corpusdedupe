'''SQLite-backed paragraph and shingle index.'''
from __future__ import annotations

import hashlib
import sqlite3
from collections.abc import Iterable
from pathlib import Path

SCHEMA = '''
CREATE TABLE IF NOT EXISTS paragraphs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    text TEXT NOT NULL,
    digest TEXT NOT NULL,
    UNIQUE(source, ordinal)
);
CREATE TABLE IF NOT EXISTS shingles (
    paragraph_id INTEGER NOT NULL REFERENCES paragraphs(id) ON DELETE CASCADE,
    hash INTEGER NOT NULL,
    PRIMARY KEY (paragraph_id, hash)
);
CREATE INDEX IF NOT EXISTS idx_shingles_hash ON shingles(hash);
'''


class ParagraphStore:
    def __init__(self, path: str | Path):
        self.path = str(path)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute('PRAGMA foreign_keys = ON')
        self.connection.executescript(SCHEMA)

    def __enter__(self) -> 'ParagraphStore':
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()

    def close(self) -> None:
        self.connection.close()

    def add_paragraph(self, source: str, ordinal: int, text: str, shingle_hashes: Iterable[int]) -> int:
        digest = hashlib.sha1(text.encode('utf-8')).hexdigest()
        cursor = self.connection.execute(
            'INSERT INTO paragraphs (source, ordinal, text, digest) VALUES (?, ?, ?, ?)',
            (source, ordinal, text, digest),
        )
        paragraph_id = int(cursor.lastrowid)
        self.connection.executemany(
            'INSERT OR IGNORE INTO shingles (paragraph_id, hash) VALUES (?, ?)',
            ((paragraph_id, value) for value in shingle_hashes),
        )
        self.connection.commit()
        return paragraph_id

    def candidate_ids(self, shingle_hashes: Iterable[int]) -> list[int]:
        values = list(dict.fromkeys(shingle_hashes))
        if not values:
            return []
        placeholders = ','.join('?' for _ in values)
        query = (
            'SELECT paragraph_id, COUNT(*) AS shared '
            'FROM shingles WHERE hash IN (' + placeholders + ') '
            'GROUP BY paragraph_id ORDER BY shared DESC, paragraph_id ASC'
        )
        rows = self.connection.execute(query, values).fetchall()
        return [int(row['paragraph_id']) for row in rows]

    def get_paragraph(self, paragraph_id: int) -> sqlite3.Row | None:
        return self.connection.execute(
            'SELECT id, source, ordinal, text, digest FROM paragraphs WHERE id = ?',
            (paragraph_id,),
        ).fetchone()

    def get_shingles(self, paragraph_id: int) -> set[int]:
        rows = self.connection.execute(
            'SELECT hash FROM shingles WHERE paragraph_id = ?',
            (paragraph_id,),
        ).fetchall()
        return {int(row['hash']) for row in rows}

    def count_paragraphs(self) -> int:
        row = self.connection.execute('SELECT COUNT(*) AS total FROM paragraphs').fetchone()
        return int(row['total'])
