"""The whole data folder as one ZIP, with consistent copies of the databases while the app is running."""

import sqlite3
import tempfile
import zipfile
from contextlib import closing
from datetime import datetime
from pathlib import Path

from . import store

STAMP = "last_backup.txt"
RESTORE = """So stellst du die Daten wieder her:
1. Die App beenden.
2. Diese ZIP-Datei in einen leeren Ordner entpacken.
3. In der .env WOHNUNGSAKTE_DATA auf diesen Ordner setzen (oder ihn als ~/work/wohnungsakte-data ablegen).
4. Die App starten.

Die ZIP-Datei ist nicht verschlüsselt und enthält deine echten Unterlagen. Die API-Schlüssel (.env) sind nicht dabei.
"""


def create() -> Path:
    """Writes the ZIP to a temporary file (only readable by this user); the caller deletes it."""
    data = store.data_dir()
    with tempfile.NamedTemporaryFile(prefix="wohnungsakte-", suffix=".zip", delete=False) as out:
        target = Path(out.name)
    try:
        # photos and PDFs are compressed already
        with zipfile.ZipFile(target, "w", zipfile.ZIP_STORED) as z, tempfile.TemporaryDirectory() as tmp:
            z.writestr("WIEDERHERSTELLEN.txt", RESTORE)
            for f in sorted(data.rglob("*")):
                name = f.relative_to(data)
                if not f.is_file() or f.name.endswith(("-wal", "-shm", "-journal")):
                    continue
                if f.suffix == ".db":  # copying the file could catch it in the middle of a write
                    copy = Path(tmp) / f.name
                    with closing(sqlite3.connect(f)) as src, closing(sqlite3.connect(copy)) as dst:
                        src.backup(dst)
                    z.write(copy, name)
                else:
                    z.write(f, name)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    (data / STAMP).write_text(datetime.now().isoformat(timespec="seconds"), encoding="utf-8")
    return target


def last() -> str | None:
    f = store.data_dir() / STAMP
    return f.read_text(encoding="utf-8").strip() if f.exists() else None
