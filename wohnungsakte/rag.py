"""Search over everything the Akte holds as text: transcribed documents and the user's chat notes.

Hybrid: SQLite FTS5 (exact German terms like "Rücklage", "Grunderwerbsteuer") + Gemini embeddings
(meaning: "Kosten beim Kauf" finds "Grunderwerbsteuer"), merged with reciprocal rank fusion.
If the embedding call fails, the chunk is still found by keywords.

Backfill (transcribe old documents, index everything):
    uv run --env-file .env python -m wohnungsakte.rag --backfill
"""

import argparse
import math
import re
import struct

from . import llm, store

CHUNK = 1200   # characters per chunk
OVERLAP = 200
TOP_K = 8


def create_tables(db) -> None:
    db.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY,
            source TEXT NOT NULL,       -- doc | msg
            source_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            embedding BLOB              -- float32 vector, NULL if the embedding call failed
        )""")
    db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(text, tokenize='unicode61 remove_diacritics 2')")
    db.commit()


def chunk(text: str, size: int = CHUNK, overlap: int = OVERLAP) -> list[str]:
    """Pack paragraphs into chunks of about `size` characters; split longer paragraphs with overlap."""
    parts = []
    for para in (p.strip() for p in re.split(r"\n\s*\n", text)):
        while len(para) > size:
            parts.append(para[:size])
            para = para[size - overlap:]
        if para:
            parts.append(para)
    out: list[str] = []
    for p in parts:
        if out and len(out[-1]) + len(p) + 2 <= size:
            out[-1] += "\n\n" + p
        else:
            out.append(p)
    return out


def _pack(v: list[float]) -> bytes:
    return struct.pack(f"{len(v)}f", *v)


def _unpack(b: bytes) -> list[float]:
    return list(struct.unpack(f"{len(b) // 4}f", b))


def index(db, source: str, source_id: int, text: str) -> None:
    """(Re)index one document or note."""
    old = [r[0] for r in db.execute("SELECT id FROM chunks WHERE source = ? AND source_id = ?", (source, source_id))]
    db.executemany("DELETE FROM chunks_fts WHERE rowid = ?", [(i,) for i in old])
    db.execute("DELETE FROM chunks WHERE source = ? AND source_id = ?", (source, source_id))
    parts = chunk(text)
    try:
        vectors = [_pack(v) for v in llm.embed(parts)] if parts else []
    except Exception:  # keyword search still works; backfill can add vectors later
        vectors = [None] * len(parts)
    for p, v in zip(parts, vectors, strict=True):
        cur = db.execute("INSERT INTO chunks (source, source_id, text, embedding) VALUES (?, ?, ?, ?)",
                         (source, source_id, p, v))
        db.execute("INSERT INTO chunks_fts (rowid, text) VALUES (?, ?)", (cur.lastrowid, p))
    db.commit()


def _keyword_ranks(db, query: str, limit: int = 30) -> list[int]:
    words = {w for w in re.findall(r"\w{3,}", query.lower())}
    if not words:
        return []
    match = " OR ".join(f'"{w}"*' for w in words)  # prefix match: "rücklage" finds "Rücklagenbeitrag"
    return [r[0] for r in db.execute(
        "SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY bm25(chunks_fts) LIMIT ?", (match, limit))]


def _vector_ranks(db, query: str, limit: int = 30) -> list[int]:
    try:
        q = llm.embed([query], query=True)[0]
    except Exception:
        return []
    qn = math.sqrt(sum(x * x for x in q)) or 1.0
    scored = []
    # ponytail: brute-force cosine over all chunks in Python; fine for thousands of chunks,
    # move to sqlite-vec or numpy when the Akte grows past that.
    for cid, blob in db.execute("SELECT id, embedding FROM chunks WHERE embedding IS NOT NULL"):
        v = _unpack(blob)
        vn = math.sqrt(sum(x * x for x in v)) or 1.0
        scored.append((sum(a * b for a, b in zip(q, v, strict=False)) / (qn * vn), cid))
    return [cid for _, cid in sorted(scored, reverse=True)[:limit]]


def search(db, query: str, k: int = TOP_K) -> list[dict]:
    """Top-k chunks for a question, each with a label to cite. Rejected or unreadable documents are left out."""
    fused: dict[int, float] = {}
    for ranks in (_keyword_ranks(db, query), _vector_ranks(db, query)):
        for rank, cid in enumerate(ranks):
            fused[cid] = fused.get(cid, 0) + 1 / (60 + rank)  # reciprocal rank fusion
    out = []
    for cid in sorted(fused, key=fused.get, reverse=True):
        row = db.execute("""
            SELECT c.source, c.source_id, c.text, d.status, d.item_id, d.year, m.created
            FROM chunks c
            LEFT JOIN documents d ON c.source = 'doc' AND d.id = c.source_id
            LEFT JOIN messages m ON c.source = 'msg' AND m.id = c.source_id
            WHERE c.id = ?""", (cid,)).fetchone()
        if row is None or row["status"] in ("rejected", "retake"):
            continue
        label = (f"Dokument #{row['source_id']} ({row['item_id'] or 'Typ offen'}, Steuerjahr {row['year']})"
                 if row["source"] == "doc" else f"Notiz vom {row['created'][:10]}")
        out.append({"id": cid, "source": row["source"], "source_id": row["source_id"], "label": label, "text": row["text"]})
        if len(out) == k:
            break
    return out


def backfill() -> None:
    from .intake import transcribe_document  # noqa: PLC0415  (intake imports rag)

    db = store.connect()
    for d in store.all_documents(db):
        if d["status"] in ("rejected", "retake"):
            continue
        text = d["text"]
        if not text:
            print(f"transcribing document #{d['id']} ...")
            text = transcribe_document(db, d["id"])
        index(db, "doc", d["id"], text)
    for m in store.messages(db):
        if m["role"] == "user":
            index(db, "msg", m["id"], m["text"])
    n, missing = db.execute("SELECT count(*), count(*) - count(embedding) FROM chunks").fetchone()
    print(f"indexed {n} chunks, {missing} without vector (keyword search only)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--backfill", action="store_true", help="transcribe old documents and index everything")
    if ap.parse_args().backfill:
        backfill()
