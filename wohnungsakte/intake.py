"""Document intake as a LangGraph flow:

    check_quality ──bad──> retake (END)
         │ok
    transcribe (full text, indexed for the chat search)
         │
    classify ──> review_type (pause: user confirms the type)
                     │confirmed, and the type has values to read
                 extract ──> review_fields (pause: user checks every value) ──> END

The pauses are persisted by the SQLite checkpointer, so a review survives an app restart.
thread_id = document id.
"""

import json
import sqlite3
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from . import afa, llm, rag, store
from .checkliste import document_types, owner_hint

# Values to read per document type: name -> description for the model (German, like the documents).
EXTRACT = {
    "kaufvertrag": {
        "kaufpreis": "Kaufpreis in EUR",
        "vertragsdatum": "Datum des Kaufvertrags",
        "inventar": "Im Kaufpreis enthaltener Betrag für Inventar oder Möbel in EUR, nur wenn ausdrücklich genannt",
    },
    "versteigerung": {
        "meistbot": "Meistbot in EUR für die eine Wohnung des Eigentümers. Wurden mehrere Objekte versteigert, "
                    "der Betrag für dieses eine Objekt, nicht die Summe aller Objekte",
        "zuschlagsdatum": "Datum des Zuschlags",
    },
    "mietvertrag": {  # page Miete (rules/miete.yaml)
        "hauptmietzins": "Monatlicher Hauptmietzins in EUR, ohne Betriebskosten und ohne USt",
        "abschluss": "Datum des Vertragsabschlusses (Unterschrift), nicht der Mietbeginn",
        "wertsicherung": "Die Wertsicherungsklausel (Index, Basismonat, Schwellenwert), wörtlich. Leer, wenn es keine gibt",
    },
    "kaufnebenkosten": {
        name: f"{title}: zu zahlender Betrag in EUR (brutto)"
        for name, title in afa.load_rules()["capitalised_costs"].items()
    },
    # receipts that can become an entry in Einnahmen & Ausgaben (rules/buchungen.yaml: documents)
    "reparaturen": {
        "betrag": "Rechnungsbetrag gesamt in EUR (brutto, inkl. USt)",
        "datum": "Rechnungsdatum",
        "firma": "Name der Firma, die die Rechnung stellt",
    },
    "versicherung": {
        "betrag": "Zu zahlende Prämie in EUR (inkl. Steuern)",
        "datum": "Datum der Vorschreibung bzw. Polizze",
        "firma": "Name der Versicherung",
    },
    "grundsteuerbescheid": {
        "jahresbetrag": "Grundsteuer für das ganze Jahr in EUR",
        "datum": "Datum des Bescheids",
    },
    "hv_vorschreibungen": {  # rules/buchungen.yaml: monthly. The code subtracts the Rücklage, not the model
        "monatsbetrag": "Monatlich zu zahlender Gesamtbetrag in EUR (inkl. USt)",
        "ruecklagen": "Monatliche Beiträge zu Rücklagen (z.B. Reparaturrücklage, Rücklage Lift) in EUR. Jeden Betrag "
                      "wie gedruckt, mehrere mit ; getrennt, nicht zusammenzählen. Leer, wenn es keine gibt",
        "gueltig_ab": "Datum oder Monat, ab dem diese Vorschreibung gilt",
    },
    "betriebskostenabrechnung": {
        "nachzahlung": "Nachzahlung des Eigentümers in EUR, leer wenn es ein Guthaben gibt",
        "guthaben": "Guthaben des Eigentümers in EUR, leer wenn es eine Nachzahlung gibt",
        "datum": "Datum der Abrechnung",
    },
}


class State(TypedDict, total=False):
    doc_id: int
    suggestion: str
    confidence: float
    reason: str
    item_id: str


def _images(doc_id: int, db) -> list[bytes]:
    n = store.get(db, doc_id)["pages"]
    return [store.page_path(doc_id, i).read_bytes() for i in range(n)]


def transcribe_document(db, doc_id: int) -> str:
    """Transcribe every file of a document and store the text (also used by the backfill)."""
    files = _images(doc_id, db)
    text = "\n\n".join(f"--- Datei {i + 1} ---\n{llm.transcribe(f)}" if len(files) > 1 else llm.transcribe(f)
                       for i, f in enumerate(files))
    store.update(db, doc_id, text=text)
    return text


def save_values(db, doc_id: int, values: dict[str, str]) -> None:
    """The user's checked values; a changed value is marked corrected. Also used to fix confirmed values later."""
    fields = json.loads(store.get(db, doc_id)["fields"])
    for f in fields:
        if values.get(f["name"], f["value"]) != f["value"]:
            f["value"], f["corrected"] = values[f["name"]], True
    store.update(db, doc_id, fields=json.dumps(fields, ensure_ascii=False), fields_status="confirmed")


def build(db: sqlite3.Connection, checkpoints: sqlite3.Connection):
    def check_quality(s: State):
        q = llm.check_quality(_images(s["doc_id"], db))
        bad = [p.problem or f"Seite {p.page} nicht lesbar." for p in q.pages if not p.ok]
        if bad:
            store.update(db, s["doc_id"], status="retake", note=" ".join(bad))
            return Command(goto=END)
        return Command(goto="transcribe")

    def transcribe(s: State):
        # Full text once, so the chat can search it later (cheap model, see llm.py).
        # A document sent in the chat already has its text: reuse it instead of transcribing again.
        text = store.get(db, s["doc_id"])["text"] or transcribe_document(db, s["doc_id"])
        rag.index(db, "doc", s["doc_id"], text)
        return {}

    def classify(s: State):
        p = store.profile()
        c = llm.classify(_images(s["doc_id"], db), document_types(p), owner_hint(p))
        store.update(db, s["doc_id"], status="review", item_id=c.item_id, note=c.reason)
        return {"suggestion": c.item_id, "confidence": c.confidence, "reason": c.reason}

    def review_type(s: State):
        # Pause. Resumed with {"accept": bool, "item_id": str} from the review page.
        answer = interrupt({"suggestion": s["suggestion"], "reason": s["reason"]})
        if not answer["accept"]:
            store.update(db, s["doc_id"], status="rejected")
            return Command(goto=END)
        store.update(db, s["doc_id"], status="confirmed", item_id=answer["item_id"])
        return Command(update={"item_id": answer["item_id"]},
                       goto="extract" if answer["item_id"] in EXTRACT else END)

    def extract(s: State):
        found = llm.extract(_images(s["doc_id"], db), EXTRACT[s["item_id"]])
        store.update(db, s["doc_id"], fields=json.dumps([f.model_dump() for f in found], ensure_ascii=False),
                     fields_status="review")
        return {}

    def review_fields(s: State):
        # Pause. Resumed with {"values": {name: value}} as checked/corrected by the user.
        # (Wrapped: LangGraph ignores an empty dict as resume value.)
        save_values(db, s["doc_id"], interrupt({"doc_id": s["doc_id"]})["values"])
        return {}

    g = StateGraph(State)
    g.add_node("check_quality", check_quality, destinations=("transcribe", END))
    g.add_node("transcribe", transcribe)
    g.add_node("classify", classify)
    g.add_node("review_type", review_type, destinations=("extract", END))
    g.add_node("extract", extract)
    g.add_node("review_fields", review_fields)
    g.add_edge(START, "check_quality")
    g.add_edge("transcribe", "classify")
    g.add_edge("classify", "review_type")
    g.add_edge("extract", "review_fields")
    g.add_edge("review_fields", END)
    return g.compile(checkpointer=SqliteSaver(checkpoints))


def _config(doc_id: int) -> dict:
    return {"configurable": {"thread_id": str(doc_id)}}


def _run(graph, db, doc_id: int, payload) -> None:
    try:
        graph.invoke(payload, _config(doc_id))
    except Exception as e:  # model/API error: keep everything so far, let the user retry
        d = store.get(db, doc_id)
        if d["status"] == "confirmed":  # failed while reading values; the type stays confirmed
            store.update(db, doc_id, fields_status="error", note=f"Fehler beim Auslesen: {e}")
        else:
            store.update(db, doc_id, status="error", note=f"Fehler bei der Verarbeitung: {e}")


def start(graph, db, doc_id: int, retry: bool = False) -> None:
    """Run until the next pause. retry=True continues a run that failed midway."""
    _run(graph, db, doc_id, None if retry else {"doc_id": doc_id})


def resume(graph, db, doc_id: int, answer: dict) -> None:
    _run(graph, db, doc_id, Command(resume=answer))


def can_read_values(d) -> bool:
    """Confirmed before its type had values to read (or before extraction existed): no values yet."""
    return d["status"] == "confirmed" and d["item_id"] in EXTRACT and d["fields_status"] is None


def read_values(graph, db, doc_id: int) -> None:
    """Restart the flow at extract; it then pauses for the value review like a new upload."""
    item_id = store.get(db, doc_id)["item_id"]
    _run(graph, db, doc_id, Command(goto="extract", update={"doc_id": doc_id, "item_id": item_id}))
