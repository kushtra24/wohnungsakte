import json
import sqlite3
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

import yaml
from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from PIL import Image, ImageOps

from . import evaluation, intake, notes, overview, store
from .checkliste import Profile, checklist, load_rules

app = FastAPI(title="Wohnungsakte")
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


def snippet(text: str, q: str, width: int = 160) -> str:
    """The part of a long message around the first search word."""
    first = q.split()[0].lower() if q.split() else ""
    i = max(text.lower().find(first), 0)
    start = max(i - width // 3, 0)
    return ("…" if start else "") + text[start:start + width].replace("\n", " ") + ("…" if start + width < len(text) else "")


templates.env.filters["snippet"] = snippet

db = store.connect()
graph = intake.build(db, sqlite3.connect(store.data_dir() / "checkpoints.db", check_same_thread=False))
# ponytail: requests run the model synchronously (a few seconds per upload); fine for one user,
# move to a background task when uploads get slow.


def _doc(doc_id: int):
    d = store.get(db, doc_id)
    if d is None:
        raise HTTPException(404)
    return d


def _profile() -> Profile | None:
    f = store.data_dir() / "profile.yaml"
    return Profile(**yaml.safe_load(f.read_text(encoding="utf-8"))) if f.exists() else None


@app.get("/")
def index(request: Request, year: int = date.today().year):
    profile = _profile()
    if profile is None:
        return templates.TemplateResponse(request, "index.html", {"missing": store.data_dir() / "profile.yaml"})
    items = checklist(profile, year)
    docs = store.all_documents(db)
    return templates.TemplateResponse(request, "index.html", {
        "year": year, "items": items, "docs": docs,
        "done": store.ticked(items, docs, year),
        "titles": {r.id: r.title for r in load_rules()},
    })


@app.post("/upload")
def upload(pages: list[UploadFile], year: int = Form(...)):
    """All photos of one upload are the pages of one document, in the order chosen."""
    images = [p.file.read() for p in pages if p.filename]
    if not images:
        raise HTTPException(400, "Keine Fotos ausgewählt")
    doc_id = store.add_document(db, year, images)
    intake.start(graph, db, doc_id)
    return RedirectResponse(f"/documents/{doc_id}", status_code=303)


@app.get("/documents/{doc_id}")
def document(request: Request, doc_id: int):
    d = _doc(doc_id)
    return templates.TemplateResponse(request, "document.html", {
        "d": d, "options": {r.id: r.title for r in load_rules()},
        "fields": json.loads(d["fields"]) if d["fields"] else [],
        "field_labels": intake.EXTRACT.get(d["item_id"], {}),
        "can_read_values": intake.can_read_values(d),
        "pdf_pages": [n for n in range(d["pages"]) if store.page_path(doc_id, n).suffix == ".pdf"],
    })


@app.post("/documents/{doc_id}/fields")
async def confirm_fields(request: Request, doc_id: int):
    if _doc(doc_id)["fields_status"] != "review":
        raise HTTPException(409, "Werte warten nicht auf Prüfung")
    form = await request.form()
    intake.resume(graph, db, doc_id, {"values": {k[2:]: str(v).strip() for k, v in form.items() if k.startswith("f_")}})
    return RedirectResponse(f"/documents/{doc_id}", status_code=303)


@app.get("/afa")
def afa_page(request: Request, year: int = date.today().year):
    profile = _profile()
    if profile is None:
        return RedirectResponse("/")
    return templates.TemplateResponse(request, "afa.html", overview.afa_overview(db, profile, year))


@app.get("/documents/{doc_id}/pages/{n}")
def page(doc_id: int, n: int):
    if not 0 <= n < _doc(doc_id)["pages"]:
        raise HTTPException(404)
    return FileResponse(store.page_path(doc_id, n))


@app.post("/documents/{doc_id}/review")
def review(doc_id: int, action: str = Form(...), item_id: str = Form("")):
    if _doc(doc_id)["status"] != "review":
        raise HTTPException(409, "Dokument wartet nicht auf Prüfung")
    intake.resume(graph, db, doc_id, {"accept": action == "confirm", "item_id": item_id})
    # with values to check, stay on the document; otherwise back to the checklist
    return RedirectResponse(f"/documents/{doc_id}" if _doc(doc_id)["fields_status"] else "/", status_code=303)


@app.get("/chat")
def chat_page(request: Request, c: int | None = None, q: str = "", error: str = ""):
    """c: the conversation to show and continue; without c a new one starts. q: search all past messages."""
    conv = db.execute("SELECT * FROM conversations WHERE id = ?", (c,)).fetchone() if c else None
    if c and conv is None:
        raise HTTPException(404)
    return templates.TemplateResponse(request, "chat.html", {
        "conv": conv, "messages": store.messages(db, c) if conv else [],
        "conversations": store.conversations(db), "q": q, "hits": store.search_messages(db, q),
        "error": error, "accept": notes.ACCEPT, "year": date.today().year})


@app.post("/chat")
def chat_send(text: str = Form(""), file: UploadFile | None = None,
              as_document: bool = Form(False), year: int = Form(date.today().year),
              conversation_id: int | None = Form(None)):
    attachment = (file.filename, file.file.read()) if file and file.filename else None

    def to_intake(data: bytes, text: str) -> int:
        doc_id = store.add_document(db, year, [data])
        store.update(db, doc_id, text=text)  # already transcribed for the chat; intake reuses it
        intake.start(graph, db, doc_id)
        return doc_id

    try:
        c = notes.send(db, _profile(), text, attachment, to_intake if as_document else None, conversation_id)
    except Exception as e:  # unsupported file, empty message or model error: show it, keep the page usable
        params = {"error": str(e), **({"c": conversation_id} if conversation_id else {})}
        return RedirectResponse(f"/chat?{urlencode(params)}#ende", status_code=303)
    return RedirectResponse(f"/chat?c={c}#ende", status_code=303)


@app.get("/notes/{name}")
def note_file(name: str):
    if not store.db_has_file(db, name):
        raise HTTPException(404)
    return FileResponse(store.data_dir() / "notes" / name)


@app.get("/labels")
def labels(request: Request):
    names = evaluation.photos()
    prefill = {}
    for doc in evaluation.load_labels():
        for n, p in enumerate(doc["pages"]):
            prefill[p] = {"type": doc["item_id"], "split": n == 0}
    return templates.TemplateResponse(request, "labels.html", {
        "names": names, "prefill": prefill, "runs": evaluation.history(),
        "options": {r.id: r.title for r in load_rules()} | {"sonstiges": "Sonstiges"},
        "ignore": evaluation.IGNORE, "labels_file": evaluation.eval_dir() / "labels.yaml",
    })


@app.post("/labels")
async def save_labels(request: Request):
    form = await request.form()
    names = evaluation.photos()
    docs = evaluation.to_documents(
        names,
        [str(form.get(f"type_{i}", "")) for i in range(len(names))],
        [f"split_{i}" in form for i in range(len(names))],
    )
    evaluation.save_labels(docs)
    return RedirectResponse("/labels?saved=1", status_code=303)


@app.get("/photos/{name}/thumb")
def thumb(name: str):
    if name not in evaluation.photos():  # also blocks path tricks like ../
        raise HTTPException(404)
    t = evaluation.eval_dir() / "thumbs" / name
    if not t.exists():
        t.parent.mkdir(parents=True, exist_ok=True)
        im = ImageOps.exif_transpose(Image.open(evaluation.photos_dir() / name)).convert("RGB")
        im.thumbnail((400, 400))
        im.save(t, "JPEG", quality=80)
    return FileResponse(t)


@app.post("/documents/{doc_id}/year")
def change_year(doc_id: int, year: int = Form(...)):
    _doc(doc_id)
    if not 2000 <= year <= 2100:
        raise HTTPException(400, "Steuerjahr zwischen 2000 und 2100")
    store.update(db, doc_id, year=year)  # only the label: no model call, nothing read again
    return RedirectResponse(f"/documents/{doc_id}", status_code=303)


@app.post("/documents/{doc_id}/read-values")
def read_values(doc_id: int):
    if not intake.can_read_values(_doc(doc_id)):
        raise HTTPException(409, "Dokument hat schon Werte oder keinen Typ mit Werten")
    intake.read_values(graph, db, doc_id)
    return RedirectResponse(f"/documents/{doc_id}", status_code=303)


@app.post("/documents/{doc_id}/retry")
def retry(doc_id: int):
    d = _doc(doc_id)
    if d["status"] != "error" and d["fields_status"] != "error":
        raise HTTPException(409)
    intake.start(graph, db, doc_id, retry=True)
    return RedirectResponse(f"/documents/{doc_id}", status_code=303)
