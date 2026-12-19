"""Documents and their page images, in the data folder (never in the repo)."""

import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

from .checkliste import Item


def data_dir() -> Path:
    # `or`: an empty WOHNUNGSAKTE_DATA= in .env means the default, not the current folder
    return Path(os.environ.get("WOHNUNGSAKTE_DATA", "").strip() or "~/work/wohnungsakte-data").expanduser()


def profile():
    """The owner's profile from <data>/profile.yaml, or None if there is none yet."""
    import yaml  # noqa: PLC0415

    from .checkliste import Profile  # noqa: PLC0415

    f = data_dir() / "profile.yaml"
    return Profile(**yaml.safe_load(f.read_text(encoding="utf-8"))) if f.exists() else None


def connect() -> sqlite3.Connection:
    data_dir().mkdir(parents=True, exist_ok=True)
    # Requests run in threads and share this connection. A cached statement used by two threads at once
    # fails ("bad parameter or other API misuse") or returns the wrong row, so no statement cache.
    db = sqlite3.connect(data_dir() / "wohnungsakte.db", check_same_thread=False, cached_statements=0)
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
    db.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY,
            created TEXT NOT NULL,
            role TEXT NOT NULL,      -- user | assistant
            text TEXT NOT NULL,      -- for attachments: the user's text plus the file's text
            file TEXT                -- stored attachment name in <data>/notes/, if any
        )""")
    db.execute("""
        CREATE TABLE IF NOT EXISTS answers (
            key TEXT NOT NULL,       -- e.g. person.svnr, vuv.einnahmen (rules/e1_<year>.yaml)
            year INTEGER NOT NULL,   -- tax year, 0 = for every year (personal data)
            value TEXT NOT NULL,
            updated TEXT NOT NULL,
            PRIMARY KEY (key, year)
        )""")
    db.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY,
            created TEXT NOT NULL,
            title TEXT NOT NULL      -- start of the first message
        )""")
    db.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY,
            created TEXT NOT NULL,
            date TEXT NOT NULL,      -- day of the payment, ISO
            year INTEGER NOT NULL,   -- tax year it counts for
            category TEXT NOT NULL,  -- rules/buchungen.yaml
            amount TEXT NOT NULL,    -- decimal; negative = money back
            text TEXT NOT NULL,
            document_id INTEGER      -- the receipt, if any
        )""")
    for table, col in (("documents", "fields TEXT"),          # JSON list of {name, value, page, quote}
                       ("documents", "fields_status TEXT"),   # NULL (none) | review | confirmed | error
                       ("documents", "text TEXT"),            # full transcription, for the chat search
                       ("documents", "source TEXT"),          # where an imported document came from (no double import)
                       ("messages", "document_id INTEGER"),   # attachment sent to intake
                       ("messages", "model TEXT"),            # which model wrote an assistant answer
                       ("messages", "conversation_id INTEGER"),
                       ("bookings", "source TEXT"),           # payment in a bank export, no double import
                       ("bookings", "partner TEXT"),          # who it came from, to suggest the same category again
                       ("messages", "source TEXT")):         # imported file (hash), no double import
        try:
            db.execute(f"ALTER TABLE {table} ADD COLUMN {col}")
        except sqlite3.OperationalError:
            pass  # column exists
    if db.execute("SELECT 1 FROM messages WHERE conversation_id IS NULL").fetchone():
        # messages from before conversations existed become one conversation
        c = new_conversation(db, "Bisheriger Chat")
        db.execute("UPDATE messages SET conversation_id = ? WHERE conversation_id IS NULL", (c,))
        db.commit()
    from . import rag  # rag imports store, so import here
    rag.create_tables(db)
    return db


def file_ext(data: bytes) -> str:
    """A document file is a photo or a PDF (one PDF file can hold many pages)."""
    if data.startswith(b"%PDF"):
        return ".pdf"
    if data.startswith(b"\x89PNG"):
        return ".png"
    return ".jpg"


def page_path(doc_id: int, n: int) -> Path:
    """The n-th uploaded file of a document, whatever its type."""
    d = data_dir() / "documents" / str(doc_id)
    return next(d.glob(f"{n}.*"), d / f"{n}.jpg")


def add_document(db: sqlite3.Connection, year: int, files: list[bytes]) -> int:
    """Store the original files (photos or PDFs) as uploaded. `pages` counts files."""
    cur = db.execute(
        "INSERT INTO documents (year, created, pages) VALUES (?, ?, ?)",
        (year, datetime.now().isoformat(timespec="seconds"), len(files)),
    )
    doc_id = cur.lastrowid
    d = data_dir() / "documents" / str(doc_id)
    d.mkdir(parents=True, exist_ok=True)
    for n, data in enumerate(files):
        (d / f"{n}{file_ext(data)}").write_bytes(data)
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


def new_conversation(db: sqlite3.Connection, title: str) -> int:
    title = " ".join(title.split())
    cur = db.execute("INSERT INTO conversations (created, title) VALUES (?, ?)",
                     (datetime.now().isoformat(timespec="seconds"), title[:80] + ("…" if len(title) > 80 else "")))
    db.commit()
    return cur.lastrowid


def conversations(db: sqlite3.Connection) -> list[sqlite3.Row]:
    """Newest activity first, with the time of the last message and the number of messages."""
    return db.execute("""SELECT c.*, max(m.created) AS last, count(m.id) AS n FROM conversations c
                         JOIN messages m ON m.conversation_id = c.id
                         GROUP BY c.id ORDER BY last DESC""").fetchall()


def search_messages(db: sqlite3.Connection, query: str, limit: int = 50) -> list[sqlite3.Row]:
    """Questions and answers containing every word of the query, any case (also Ü/ü), newest first."""
    # ponytail: scans all messages in Python (SQLite LIKE only folds ASCII); use FTS5 if it gets slow
    words = query.casefold().split()
    if not words:
        return []
    rows = db.execute("""SELECT m.*, c.title FROM messages m JOIN conversations c ON c.id = m.conversation_id
                         ORDER BY m.id DESC""").fetchall()
    return [r for r in rows if all(w in r["text"].casefold() for w in words)][:limit]


def add_message(db: sqlite3.Connection, role: str, text: str, file: tuple[str, bytes] | None = None,
                conversation_id: int | None = None) -> int:
    cur = db.execute("INSERT INTO messages (created, role, text, conversation_id) VALUES (?, ?, ?, ?)",
                     (datetime.now().isoformat(timespec="seconds"), role, text, conversation_id))
    msg_id = cur.lastrowid
    if file:
        name = f"{msg_id}_{Path(file[0]).name}"  # Path().name drops any directory part
        (data_dir() / "notes").mkdir(parents=True, exist_ok=True)
        (data_dir() / "notes" / name).write_bytes(file[1])
        db.execute("UPDATE messages SET file = ? WHERE id = ?", (name, msg_id))
    db.commit()
    return msg_id


def db_has_file(db: sqlite3.Connection, name: str) -> bool:
    """Only serve attachment names that are in the database (blocks path tricks)."""
    return db.execute("SELECT 1 FROM messages WHERE file = ?", (name,)).fetchone() is not None


def messages(db: sqlite3.Connection, conversation_id: int | None = None) -> list[sqlite3.Row]:
    """All messages, or only those of one conversation."""
    return db.execute("""SELECT m.*, d.status AS doc_status FROM messages m
                         LEFT JOIN documents d ON d.id = m.document_id
                         WHERE ? IS NULL OR m.conversation_id = ? ORDER BY m.id""",
                      (conversation_id, conversation_id)).fetchall()


def confirmed_fields(db: sqlite3.Connection, item_id: str) -> list[tuple[int, dict]]:
    """[(doc_id, {name: field}), ...] of confirmed documents of one type with confirmed values."""
    rows = db.execute(
        "SELECT id, fields FROM documents WHERE status = 'confirmed' AND item_id = ? AND fields_status = 'confirmed'",
        (item_id,),
    ).fetchall()
    return [(r["id"], {f["name"]: f for f in json.loads(r["fields"])}) for r in rows]


def ticked(items: list[Item], docs: list, year: int) -> set[str]:
    """Checklist items covered by a confirmed document whose values (if any) are confirmed too.
    Permanent items count from any year, yearly items only from the same tax year."""
    kinds = {i.id: i.kind for i in items}
    return {
        d["item_id"] for d in docs
        if d["status"] == "confirmed" and d["fields_status"] in (None, "confirmed") and d["item_id"] in kinds
        and (kinds[d["item_id"]] == "permanent" or d["year"] == year)
    }


def todo(docs: list) -> dict[str, list]:
    """Documents waiting for the user, by what to do. Empty lists are left out."""
    docs = [d for d in docs if d["status"] != "rejected"]
    groups = {
        "values": [d for d in docs if d["status"] == "confirmed" and d["fields_status"] == "review"],
        "type": [d for d in docs if d["status"] == "review"],
        "retake": [d for d in docs if d["status"] == "retake"],
        "error": [d for d in docs if "error" in (d["status"], d["fields_status"])],
    }
    return {k: v for k, v in groups.items() if v}


def answers(db: sqlite3.Connection, year: int) -> dict[str, str]:
    """Saved form answers for a tax year: the ones for every year, overridden by the year's own."""
    rows = db.execute("SELECT key, value FROM answers WHERE year IN (0, ?) ORDER BY year", (year,)).fetchall()
    return {r["key"]: r["value"] for r in rows}


def save_answer(db: sqlite3.Connection, key: str, year: int, value: str) -> None:
    """year 0 = for every year. An empty value removes the answer."""
    if value:
        db.execute("INSERT OR REPLACE INTO answers (key, year, value, updated) VALUES (?, ?, ?, ?)",
                   (key, year, value, datetime.now().isoformat(timespec="seconds")))
    else:
        db.execute("DELETE FROM answers WHERE key = ? AND year = ?", (key, year))
    db.commit()
