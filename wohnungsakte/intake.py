"""Document intake as a LangGraph flow:

    check_quality ──bad──> retake (END)
         │ok
    classify ──> review (pauses with interrupt() until the user confirms) ──> save (END)

The pause is persisted by the SQLite checkpointer, so a review survives an app restart.
thread_id = document id.
"""

import sqlite3
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from . import llm, store
from .checkliste import load_rules


class State(TypedDict, total=False):
    doc_id: int
    suggestion: str
    confidence: float
    reason: str


def _images(doc_id: int, db) -> list[bytes]:
    n = store.get(db, doc_id)["pages"]
    return [store.page_path(doc_id, i).read_bytes() for i in range(n)]


def build(db: sqlite3.Connection, checkpoints: sqlite3.Connection):
    def check_quality(s: State):
        q = llm.check_quality(_images(s["doc_id"], db))
        bad = [p.problem or f"Seite {p.page} nicht lesbar." for p in q.pages if not p.ok]
        if bad:
            store.update(db, s["doc_id"], status="retake", note=" ".join(bad))
            return Command(goto=END)
        return Command(goto="classify")

    def classify(s: State):
        options = {r.id: r.title for r in load_rules()}
        c = llm.classify(_images(s["doc_id"], db), options)
        store.update(db, s["doc_id"], status="review", item_id=c.item_id, note=c.reason)
        return {"suggestion": c.item_id, "confidence": c.confidence, "reason": c.reason}

    def review(s: State):
        # Pauses here. Resumed with {"accept": bool, "item_id": str} from the review page.
        answer = interrupt({"suggestion": s["suggestion"], "reason": s["reason"]})
        if answer["accept"]:
            store.update(db, s["doc_id"], status="confirmed", item_id=answer["item_id"])
        else:
            store.update(db, s["doc_id"], status="rejected")
        return {}

    g = StateGraph(State)
    g.add_node("check_quality", check_quality, destinations=("classify", END))
    g.add_node("classify", classify)
    g.add_node("review", review)
    g.add_edge(START, "check_quality")
    g.add_edge("classify", "review")
    g.add_edge("review", END)
    return g.compile(checkpointer=SqliteSaver(checkpoints))


def _config(doc_id: int) -> dict:
    return {"configurable": {"thread_id": str(doc_id)}}


def start(graph, db, doc_id: int, retry: bool = False) -> None:
    """Run until the review pause (or retake). retry=True continues a run that failed midway."""
    try:
        graph.invoke(None if retry else {"doc_id": doc_id}, _config(doc_id))
    except Exception as e:  # model/API error: keep the document, let the user retry
        store.update(db, doc_id, status="error", note=f"Fehler bei der Verarbeitung: {e}")


def resume(graph, doc_id: int, accept: bool, item_id: str) -> None:
    graph.invoke(Command(resume={"accept": accept, "item_id": item_id}), _config(doc_id))
