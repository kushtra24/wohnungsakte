import json
import sqlite3
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from PIL import Image, ImageOps, UnidentifiedImageError

from . import e1, evaluation, intake, notes, overview, store
from .checkliste import Profile, checklist, document_types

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


def _make_thumb(src: Path, thumb: Path) -> Path:
    """Small JPEG of a photo, made once."""
    if not thumb.exists():
        thumb.parent.mkdir(parents=True, exist_ok=True)
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        im.thumbnail((400, 400))
        im.save(thumb, "JPEG", quality=80)
    return thumb


def _profile() -> Profile | None:
    return store.profile()


@app.get("/")
def index(request: Request, year: int = date.today().year):
    profile = _profile()
    if profile is None:
        return templates.TemplateResponse(request, "index.html", {"missing": store.data_dir() / "profile.yaml"})
    items = checklist(profile, year)
    docs = store.all_documents(db)
    return templates.TemplateResponse(request, "index.html", {
        "year": year, "items": items, "docs": docs,
        "done": store.ticked(items, docs, year), "todo": store.todo(docs),
        "titles": document_types(),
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
        "d": d, "options": document_types(_profile()),
        "fields": json.loads(d["fields"]) if d["fields"] else [],
        "field_labels": intake.EXTRACT.get(d["item_id"], {}),
        "can_read_values": intake.can_read_values(d),
        "pdf_pages": [n for n in range(d["pages"]) if store.page_path(doc_id, n).suffix == ".pdf"],
    })


@app.post("/documents/{doc_id}/fields")
async def confirm_fields(request: Request, doc_id: int):
    status = _doc(doc_id)["fields_status"]
    if status not in ("review", "confirmed"):
        raise HTTPException(409, "Dokument hat keine Werte")
    form = await request.form()
    values = {k[2:]: str(v).strip() for k, v in form.items() if k.startswith("f_")}
    if status == "review":
        intake.resume(graph, db, doc_id, {"values": values})  # first check: the paused flow finishes
    else:
        intake.save_values(db, doc_id, values)  # correcting confirmed values later
    return RedirectResponse(f"/documents/{doc_id}", status_code=303)


@app.get("/afa")
def afa_page(request: Request, year: int = date.today().year):
    profile = _profile()
    if profile is None:
        return RedirectResponse("/")
    return templates.TemplateResponse(request, "afa.html", overview.afa_overview(db, profile, year))


def _form_page(request: Request, form: str, year: int, errors: list[str] | None = None):
    profile = _profile()
    s = e1.spec(year, form)
    if profile is None or s is None:
        raise HTTPException(404, f"Kein Profil oder keine Felder für {year} (rules/{form}_{year}.yaml)")
    rows = e1.rows(db, profile, year, form)
    sections: dict[str, list] = {}
    for r in rows:
        sections.setdefault(r["section"], []).append(r)
    return templates.TemplateResponse(request, "e1.html", {
        "form": form, "year": year, "spec": s, "sections": sections, "rows": rows, "errors": errors or [],
        "open": [r for r in rows if r["missing"]], "template": e1.template(year, form), "data_dir": store.data_dir()})


# /e1 and /e1b: same page, questions from rules/<form>_<year>.yaml, answers shared
@app.get("/e1")
@app.get("/e1b")
def form_page(request: Request, year: int = date.today().year - 1):
    """Questions for a tax form of a year (default: last year, the one you file now)."""
    return _form_page(request, request.url.path.strip("/"), year)


@app.post("/e1")
@app.post("/e1b")
async def form_save(request: Request, year: int):
    form = request.url.path.strip("/")
    errors = e1.save(db, year, {k: str(v) for k, v in (await request.form()).items()}, form)
    if errors:  # the other values are saved; show what was not
        return _form_page(request, form, year, errors)
    return RedirectResponse(f"/{form}?year={year}&saved=1", status_code=303)


@app.get("/e1/pdf")
@app.get("/e1b/pdf")
def form_pdf(request: Request, year: int):
    form = request.url.path.split("/")[1]
    path, profile = e1.template(year, form), _profile()
    if path is None or profile is None:
        raise HTTPException(404, f"Formular {form.upper()} {year} fehlt im Datenordner")
    name = e1.spec(year, form)["form"]
    return Response(e1.fill_pdf(path, year, e1.rows(db, profile, year, form), form), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{name}_{year}_vorausgefuellt.pdf"'})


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
    # saved labels win; photos without a label get the model's suggestion (marked on the page)
    prefill = {n: {"type": t, "suggested": True} for n, t in evaluation.load_suggestions().items()}
    prefill |= {n: {"type": evaluation.IGNORE} for n in evaluation.load_ignored()}
    for doc in evaluation.load_labels():
        for n, p in enumerate(doc["pages"]):
            prefill[p] = {"type": doc["item_id"], "split": n == 0}
    return templates.TemplateResponse(request, "labels.html", {
        "names": names, "prefill": prefill, "runs": evaluation.history(),
        "options": document_types(_profile()) | {"sonstiges": "Sonstiges"},
        "ignore": evaluation.IGNORE, "labels_file": evaluation.eval_dir() / "labels.yaml",
    })


@app.post("/labels/suggest")
def suggest_labels():
    new, failed = evaluation.suggest()
    return RedirectResponse(f"/labels?{urlencode({'suggested': new, 'failed': failed})}", status_code=303)


@app.post("/labels")
async def save_labels(request: Request):
    form = await request.form()
    names = evaluation.photos()
    types = [str(form.get(f"type_{i}", "")) for i in range(len(names))]
    docs = evaluation.to_documents(names, types, [f"split_{i}" in form for i in range(len(names))])
    evaluation.save_labels(docs)
    evaluation.save_ignored({n for n, t in zip(names, types, strict=True) if t == evaluation.IGNORE})
    return RedirectResponse("/labels?saved=1", status_code=303)


@app.get("/photos/{name}/thumb")
def thumb(name: str):
    if name not in evaluation.photos():  # also blocks path tricks like ../
        raise HTTPException(404)
    return FileResponse(_make_thumb(evaluation.photos_dir() / name, evaluation.eval_dir() / "thumbs" / name))


@app.post("/documents/{doc_id}/year")
def change_year(doc_id: int, year: int = Form(...)):
    _doc(doc_id)
    if not 2000 <= year <= 2100:
        raise HTTPException(400, "Steuerjahr zwischen 2000 und 2100")
    store.update(db, doc_id, year=year)  # only the label: no model call, nothing read again
    return RedirectResponse(f"/documents/{doc_id}", status_code=303)


@app.post("/documents/{doc_id}/reject")
def reject(doc_id: int):
    # any status: the file stays, but checklist, AfA, E1 and chat search ignore rejected documents
    if _doc(doc_id)["status"] == "processing":
        raise HTTPException(409, "Dokument wird gerade verarbeitet")
    store.update(db, doc_id, status="rejected")
    return RedirectResponse("/", status_code=303)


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


# --- Vue frontend (frontend/, built with `npm run build`): JSON under /api, the app itself under /app.
# The template pages above stay until each one has its Vue page.

DIST = Path(__file__).parent.parent / "frontend" / "dist"


def _doc_json(d, state: str, titles: dict[str, str]) -> dict:
    return {
        "id": d["id"], "year": d["year"], "files": d["pages"], "state": state, "note": d["note"],
        "type": titles.get(d["item_id"], d["item_id"]),
        "values": len(json.loads(d["fields"])) if d["fields"] else 0,
        "has_thumb": store.page_path(d["id"], 0).suffix != ".pdf",
    }


@app.get("/api/dashboard")
def api_dashboard(year: int = date.today().year):
    profile = _profile()
    if profile is None:
        return {"year": year, "profile_missing": True, "items": [], "documents": [], "todo": []}
    items = checklist(profile, year)
    docs = store.all_documents(db)
    done = store.ticked(items, docs, year)
    todo = store.todo(docs)
    states = {d["id"]: key for key, ds in todo.items() for d in ds}  # values | type | retake | error
    titles = document_types()
    out = {d["id"]: _doc_json(d, states.get(d["id"], d["status"]), titles) for d in docs}
    return {
        "year": year, "profile_missing": False,
        "items": [{**i.model_dump(include={"id", "title", "why", "kind", "optional", "source"}), "done": i.id in done}
                  for i in items],
        "documents": list(out.values()),
        "todo": [out[d["id"]] for ds in todo.values() for d in ds],
    }


@app.post("/api/documents", status_code=201)
def api_upload(pages: list[UploadFile], year: int = Form(..., ge=2000, le=2100)):
    """All files of one upload are the pages of one document, in the order chosen."""
    files = [data for p in pages if (data := p.file.read())]
    if not files:
        raise HTTPException(400, "Keine Dateien ausgewählt")
    doc_id = store.add_document(db, year, files)
    intake.start(graph, db, doc_id)
    return {"id": doc_id}


@app.get("/api/documents/{doc_id}/thumb")
def api_thumb(doc_id: int):
    _doc(doc_id)
    src = store.page_path(doc_id, 0)
    try:
        return FileResponse(_make_thumb(src, src.parent / "thumb.jpg"))
    except (UnidentifiedImageError, FileNotFoundError):  # a PDF or a broken file: the app shows an icon
        raise HTTPException(404) from None


app.mount("/app/assets", StaticFiles(directory=DIST / "assets", check_dir=False))


@app.get("/app")
@app.get("/app/{path:path}")
def vue_app(path: str = ""):
    """Every other /app address is a page of the Vue router."""
    if not (DIST / "index.html").exists():
        raise HTTPException(404, "Frontend nicht gebaut: cd frontend && npm install && npm run build")
    return FileResponse(DIST / "index.html")
