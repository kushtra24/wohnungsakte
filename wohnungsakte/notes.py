"""Chat with the Akte: attachments to text, and the context for the answer model.

Each answer gets: the structured Akte (profile, checklist, documents with confirmed values, AfA numbers),
the top matching excerpts from documents and notes of all conversations (rag.search), and the last
RECENT_TURNS messages of the current conversation.
"""

import email
import email.policy
import json
from collections.abc import Callable
from datetime import date

from . import answer as answer_mod
from . import e1, llm, overview, rag, store
from .checkliste import Profile, checklist, document_types

RECENT_TURNS = 6

TEXT_TYPES = (".txt", ".md", ".csv")
MODEL_TYPES = (".pdf", ".jpg", ".jpeg", ".png", ".webp")  # transcribed by the model; can also be documents
ACCEPT = ",".join((*TEXT_TYPES, ".eml", *MODEL_TYPES))


def attachment_text(name: str, data: bytes) -> str:
    ext = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext in TEXT_TYPES:
        return data.decode("utf-8", errors="replace")
    if ext == ".eml":
        msg = email.message_from_bytes(data, policy=email.policy.default)
        body = msg.get_body(preferencelist=("plain", "html"))
        head = "\n".join(f"{h}: {msg[h]}" for h in ("From", "To", "Date", "Subject") if msg[h])
        out = f"{head}\n\n{body.get_content() if body else ''}"
        for part in msg.iter_attachments():  # e.g. the PDF invoice in a Hausverwaltung mail
            fname = part.get_filename() or ""
            if fname.lower().endswith((*TEXT_TYPES, *MODEL_TYPES)):
                out += f"\n\n[Anhang der E-Mail: {fname}]\n{attachment_text(fname, part.get_payload(decode=True))}"
        return out
    if ext in MODEL_TYPES:
        return llm.transcribe(data)
    raise ValueError(f"Dateityp {ext or '(ohne Endung)'} wird nicht unterstützt. Erlaubt: {ACCEPT}")


def is_document_file(name: str) -> bool:
    return name.lower().endswith(MODEL_TYPES)


def send(db, profile: Profile | None, text: str, file: tuple[str, bytes] | None = None,
         to_intake: Callable[[bytes, str], int] | None = None, conversation_id: int | None = None) -> int:
    """add() + reply(): store the user's message and the assistant's answer. Returns the conversation id."""
    conversation_id = add(db, text, file, to_intake, conversation_id)
    reply(db, profile, conversation_id)
    return conversation_id


def add(db, text: str, file: tuple[str, bytes] | None = None,
        to_intake: Callable[[bytes, str], int] | None = None, conversation_id: int | None = None) -> int:
    """Store the user's message with the attachment's text.
    The attachment is checked first, so an unsupported file stores nothing.
    to_intake: if given and the attachment is a photo/PDF, it also becomes a document
    (quality check, classification, waiting for the user's confirmation); returns the document id.
    conversation_id: continue that conversation; None starts a new one. Returns the conversation id."""
    own_text = text = text.strip()
    file_text = attachment_text(*file) if file else ""  # transcribed once, used for the note and the document
    if file:
        text = f"{text}\n\n[Anhang: {file[0]}]\n{file_text}".strip()
    if not text:
        raise ValueError("Leere Nachricht")
    if conversation_id is None:
        conversation_id = store.new_conversation(db, own_text or file[0])
    msg_id = store.add_message(db, "user", text, file, conversation_id)
    if file and to_intake and is_document_file(file[0]):
        db.execute("UPDATE messages SET document_id = ? WHERE id = ?", (to_intake(file[1], file_text), msg_id))
        db.commit()
    else:
        own_text = text  # no document: the attachment's text is only searchable through this note
    if own_text.strip():
        rag.index(db, "msg", msg_id, own_text)
    return conversation_id


def reply(db, profile: Profile | None, conversation_id: int) -> None:
    """Answer the conversation's last message. Can be repeated after a model error: the message is stored already."""
    msgs = store.messages(db, conversation_id)
    history = [(m["role"], m["text"]) for m in msgs[-RECENT_TURNS:]]
    # search with this question first, plus the previous one for follow-ups like "und 2027?"
    query = "\n".join(m["text"][:1000] for m in [m for m in msgs if m["role"] == "user"][-1:-3:-1])
    hits = rag.search(db, query)
    answer, model = answer_mod.answer(context(db, profile, hits), history)
    answer_id = store.add_message(db, "assistant", answer, conversation_id=conversation_id)
    db.execute("UPDATE messages SET model = ? WHERE id = ?", (model, answer_id))
    db.commit()


def context(db, profile: Profile | None, hits: list[dict]) -> str:
    """System prompt: rules + the small structured part (always fits) + only the matching excerpts."""
    excerpts = "\n\n".join(f"[{h['label']}]\n{h['text']}" for h in hits) or "(keine passenden Auszüge gefunden)"
    return f"{llm.CHAT_RULES}\nAKTE:\n{akte_text(db, profile)}\n\nRELEVANTE AUSZÜGE (Suche in Dokumenten und Notizen):\n{excerpts}"


def akte_text(db, profile: Profile | None, year: int | None = None) -> str:
    """Everything the app knows, as plain text. Numbers come from the app's own calculation."""
    year = year or date.today().year
    out = [f"Heute: {date.today().isoformat()}"]
    if profile is None:
        return "\n".join(out + ["Kein Profil angelegt."])
    out.append(f"PROFIL: {profile.model_dump_json()}")

    docs = store.all_documents(db)
    titles = document_types()
    out.append("\nDOKUMENTE:")
    for d in docs:
        line = f"- Dokument #{d['id']}: {titles.get(d['item_id'], d['item_id'] or '?')}, Steuerjahr {d['year']}, Status {d['status']}"
        if d["fields"] and d["fields_status"] == "confirmed":
            line += "; bestätigte Werte: " + "; ".join(
                f"{f['name']}={f['value']}" for f in json.loads(d["fields"]) if f["value"])
        out.append(line)

    items = checklist(profile, year)
    done = store.ticked(items, docs, year)
    out.append(f"\nCHECKLISTE {year}:")
    out.append("(Erledigt erst, wenn der Nutzer Typ und Werte eines Dokuments bestätigt hat.)")
    out += [f"- {'erledigt' if i.id in done else 'fehlt'}: {i.title}{' (falls zutreffend)' if i.optional else ''}"
            f" | Hinweis: {i.why} | Quelle: {i.source}" for i in items]

    for y in (year - 1, year):  # answers from the E1 questions (without tax/SV number, phone)
        if text := e1.chat_text(db, y):
            out += [f"\nANGABEN DES NUTZERS FÜR {y} (Seiten /e1 und /e1b):", text]

    o = overview.afa_overview(db, profile, year)
    out.append("\nAFA (berechnet von der App, Seite /afa):")
    if "basis" in o:
        out.append(f"- Anschaffungskosten {o['basis']['total']} €, Grundanteil {o['share']}, "
                   f"AfA-Basis Gebäude {o['basis']['building']} €")
        out += [f"- AfA {y}: {v} €" for y, v in o["schedule"].items()]
    out += [f"- fehlt: {m}" for m in o["missing"]] + [f"- Hinweis: {w}" for w in o["warnings"]]
    return "\n".join(out)
