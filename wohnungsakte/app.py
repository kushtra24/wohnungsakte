import sqlite3
from datetime import date
from pathlib import Path

import yaml
from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from PIL import Image, ImageOps

from . import evaluation, intake, store
from .checkliste import Profile, checklist, load_rules

app = FastAPI(title="Wohnungsakte")
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")

db = store.connect()
graph = intake.build(db, sqlite3.connect(store.data_dir() / "checkpoints.db", check_same_thread=False))
# ponytail: requests run the model synchronously (a few seconds per upload); fine for one user,
# move to a background task when uploads get slow.


def _doc(doc_id: int):
    d = store.get(db, doc_id)
    if d is None:
        raise HTTPException(404)
    return d


@app.get("/")
def index(request: Request, year: int = date.today().year):
    profile_file = store.data_dir() / "profile.yaml"
    if not profile_file.exists():
        return templates.TemplateResponse(request, "index.html", {"missing": profile_file})
    profile = Profile(**yaml.safe_load(profile_file.read_text(encoding="utf-8")))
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
    return templates.TemplateResponse(request, "document.html", {
        "d": _doc(doc_id), "options": {r.id: r.title for r in load_rules()},
    })


@app.get("/documents/{doc_id}/pages/{n}")
def page(doc_id: int, n: int):
    if not 0 <= n < _doc(doc_id)["pages"]:
        raise HTTPException(404)
    return FileResponse(store.page_path(doc_id, n))


@app.post("/documents/{doc_id}/review")
def review(doc_id: int, action: str = Form(...), item_id: str = Form("")):
    if _doc(doc_id)["status"] != "review":
        raise HTTPException(409, "Dokument wartet nicht auf Prüfung")
    intake.resume(graph, doc_id, accept=action == "confirm", item_id=item_id)
    return RedirectResponse("/", status_code=303)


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


@app.post("/documents/{doc_id}/retry")
def retry(doc_id: int):
    if _doc(doc_id)["status"] != "error":
        raise HTTPException(409)
    intake.start(graph, db, doc_id, retry=True)
    return RedirectResponse(f"/documents/{doc_id}", status_code=303)
