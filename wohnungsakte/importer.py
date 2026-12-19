"""Bring existing paperwork into the Akte in one go.

    --photos   every photo group labelled at /labels becomes a document and runs through the intake:
               quality check, full transcription (for the chat), your label as the confirmed type,
               and for Kaufvertrag/Kaufnebenkosten the values to check on the document page
    --emails DIR  every .eml in DIR becomes a note in one chat conversation, attachments (PDF, photo)
               transcribed; searchable in the chat, no answer is generated

Running it again skips what was already imported.
Run:  uv run --env-file .env python -m wohnungsakte.importer --photos [--year 2025]
      uv run --env-file .env python -m wohnungsakte.importer --emails ~/Downloads/mails
"""

import argparse
import hashlib
import json
import sqlite3
from datetime import date
from pathlib import Path

from . import evaluation, intake, notes, rag, store


def import_photos(db, graph, year: int) -> None:
    labels = evaluation.load_labels()
    labelled = {p for d in labels for p in d["pages"]}
    unlabelled = [p for p in evaluation.photos() if p not in labelled]
    counts = {"neu": 0, "schon da": 0, "Werte prüfen": 0, "neu fotografieren": 0, "Fehler": 0}
    for i, label in enumerate(labels, 1):
        source = "photos:" + json.dumps(label["pages"], ensure_ascii=False)
        if db.execute("SELECT 1 FROM documents WHERE source = ?", (source,)).fetchone():
            counts["schon da"] += 1
            continue
        files = [(evaluation.photos_dir() / p).read_bytes() for p in label["pages"]]
        doc_id = store.add_document(db, year, files)
        store.update(db, doc_id, source=source)
        intake.start(graph, db, doc_id)
        if store.get(db, doc_id)["status"] == "review":  # your label is the confirmed type
            intake.resume(graph, db, doc_id, {"accept": True, "item_id": label["item_id"]})
        d = store.get(db, doc_id)
        state = ("Fehler" if "error" in (d["status"], d["fields_status"]) else
                 "neu fotografieren" if d["status"] == "retake" else
                 "Werte prüfen" if d["fields_status"] == "review" else "neu")
        counts[state] += 1
        print(f"{i:>3}/{len(labels)} Dokument #{doc_id} {label['item_id']}: {state}"
              + (f" ({d['note']})" if state in ("Fehler", "neu fotografieren") else ""))
    print("\n" + ", ".join(f"{k}: {v}" for k, v in counts.items()))
    if counts["Werte prüfen"]:
        print("Werte prüfen: auf der Checkliste das Dokument öffnen, Werte mit dem Zitat vergleichen, bestätigen.")
    if unlabelled:
        print(f"{len(unlabelled)} Fotos ohne Label wurden nicht importiert: unter /labels zuordnen, dann nochmal starten.")


def import_emails(db, folder: Path) -> None:
    files = sorted(folder.expanduser().glob("*.eml"))
    if not files:
        raise SystemExit(f"Keine .eml-Dateien in {folder}")
    conversation = None
    new = 0
    for f in files:
        data = f.read_bytes()
        source = "eml:" + hashlib.sha256(data).hexdigest()
        if db.execute("SELECT 1 FROM messages WHERE source = ?", (source,)).fetchone():
            continue  # imported before (checked before transcribing, so a rerun costs nothing)
        text = f"[Anhang: {f.name}]\n{notes.attachment_text(f.name, data)}"
        conversation = conversation or store.new_conversation(db, f"E-Mail-Import {date.today():%d.%m.%Y}")
        msg_id = store.add_message(db, "user", text, (f.name, data), conversation)
        db.execute("UPDATE messages SET source = ? WHERE id = ?", (source, msg_id))
        db.commit()
        rag.index(db, "msg", msg_id, text)
        new += 1
        print(f"{f.name}: importiert")
    print(f"\n{new} neu, {len(files) - new} schon da"
          + (f". Im Chat unter Verlauf: E-Mail-Import {date.today():%d.%m.%Y}" if new else ""))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--photos", action="store_true", help="import the photo groups labelled at /labels")
    ap.add_argument("--year", type=int, help="tax year for imported photos (default: year of rental_start)")
    ap.add_argument("--emails", type=Path, metavar="DIR", help="import all .eml files in DIR")
    args = ap.parse_args()
    if not (args.photos or args.emails):
        ap.error("--photos or --emails")
    db = store.connect()
    if args.emails:
        import_emails(db, args.emails)
    if args.photos:
        profile = store.profile()
        if profile is None:
            raise SystemExit(f"Kein Profil: {store.data_dir() / 'profile.yaml'} anlegen (Vorlage profile.example.yaml)")
        graph = intake.build(db, sqlite3.connect(store.data_dir() / "checkpoints.db", check_same_thread=False))
        import_photos(db, graph, args.year or profile.rental_start.year)


if __name__ == "__main__":
    main()
