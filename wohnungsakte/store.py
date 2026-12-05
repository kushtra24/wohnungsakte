"""Documents and their page images, in the data folder (never in the repo)."""

import os
import sqlite3
from datetime import datetime
from pathlib import Path

from .checkliste import Item


def data_dir() -> Path:
    return Path(os.environ.get("WOHNUNGSAKTE_DATA", "~/work/wohnungsakte-data")).expanduser()


def connect() -> sqlite3.Connection:
    data_dir().mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(data_dir() / "wohnungsakte.db", check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY,
            year INTEGER NOT NULL,
            created TEXT NOT NULL,
            pages INTEGER NOT NULL,
            -- processing | error | retake | review | confirmed | rejected
            status TEXT NOT NULL DEFAULT 'processing',
            item_id TEXT,            -- confirmed checklist item, or suggestion while in review
            note TEXT                -- LLM reason or quality problem, shown to the user
        )""")
    return db


def page_path(doc_id: int, n: int) -> Path:
    return data_dir() / "documents" / str(doc_id) / f"{n}.jpg"


def add_document(db: sqlite3.Connection, year: int, images: list[bytes]) -> int:
    """Store the original page images as uploaded."""
    cur = db.execute(
        "INSERT INTO documents (year, created, pages) VALUES (?, ?, ?)",
        (year, datetime.now().isoformat(timespec="seconds"), len(images)),
    )
    doc_id = cur.lastrowid
    for n, img in enumerate(images):
        p = page_path(doc_id, n)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(img)
    db.commit()
    return doc_id


def update(db: sqlite3.Connection, doc_id: int, **fields) -> None:
    cols = ", ".join(f"{k} = ?" for k in fields)
    db.execute(f"UPDATE documents SET {cols} WHERE id = ?", (*fields.values(), doc_id))
    db.commit()


def get(db: sqlite3.Connection, doc_id: int) -> sqlite3.Row | None:
    return db.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()


def all_documents(db: sqlite3.Connection) -> list[sqlite3.Row]:
    return db.execute("SELECT * FROM documents ORDER BY id DESC").fetchall()


def ticked(items: list[Item], docs: list, year: int) -> set[str]:
    """Checklist items covered by a confirmed document.
    Permanent items count from any year, yearly items only from the same tax year."""
    kinds = {i.id: i.kind for i in items}
    return {
        d["item_id"] for d in docs
        if d["status"] == "confirmed" and d["item_id"] in kinds
        and (kinds[d["item_id"]] == "permanent" or d["year"] == year)
    }
