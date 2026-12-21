import csv
import json
import sqlite3
import tempfile
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Literal
from urllib.parse import quote, urlencode

import httpx
from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from . import (afa, backup, bank, bookings, deadlines, e1, evaluation, finanzonline, intake, miete, notes, overview, store,
               year_folder)
from .checkliste import Profile, checklist, document_types

app = FastAPI(title="Woonaktis")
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
        # written under another name first: a second request must never be sent half a file
        with tempfile.NamedTemporaryFile(dir=thumb.parent, suffix=".tmp", delete=False) as part:
            im.save(part, "JPEG", quality=80)
        Path(part.name).replace(thumb)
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


def _save_fields(doc_id: int, values: dict[str, str]) -> None:
    status = _doc(doc_id)["fields_status"]
    if status not in ("review", "confirmed"):
        raise HTTPException(409, "Dokument hat keine Werte")
    if status == "review":
        intake.resume(graph, db, doc_id, {"values": values})  # first check: the paused flow finishes
    else:
        intake.save_values(db, doc_id, values)  # correcting confirmed values later


@app.post("/documents/{doc_id}/fields")
async def confirm_fields(request: Request, doc_id: int):
    form = await request.form()
    _save_fields(doc_id, {k[2:]: str(v).strip() for k, v in form.items() if k.startswith("f_")})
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
        return _form_page(request, form, year, list(errors.values()))
    return RedirectResponse(f"/{form}?year={year}&saved=1", status_code=303)


@app.get("/e1/pdf")
@app.get("/e1b/pdf")
def form_pdf(request: Request, year: int):
    return _pdf(request.url.path.split("/")[1], year)


def _pdf(form: str, year: int) -> Response:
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


def _to_intake(year: int):
    def to_intake(data: bytes, text: str) -> int:
        doc_id = store.add_document(db, year, [data])
        store.update(db, doc_id, text=text)  # already transcribed for the chat; intake reuses it
        intake.start(graph, db, doc_id)
        return doc_id
    return to_intake


@app.post("/chat")
def chat_send(text: str = Form(""), file: UploadFile | None = None,
              as_document: bool = Form(False), year: int = Form(date.today().year),
              conversation_id: int | None = Form(None)):
    attachment = (file.filename, file.file.read()) if file and file.filename else None

    try:
        c = notes.send(db, _profile(), text, attachment, _to_intake(year) if as_document else None, conversation_id)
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
    try:
        return FileResponse(_make_thumb(evaluation.photos_dir() / name, evaluation.eval_dir() / "thumbs" / name))
    except UnidentifiedImageError:  # a broken file: the app shows an icon
        raise HTTPException(404) from None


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


def _doc_json(d, titles: dict[str, str]) -> dict:
    return {
        "id": d["id"], "year": d["year"], "files": d["pages"], "note": d["note"],
        # what waits for the user (values | type | retake | error), else processing | confirmed | rejected
        "state": next(iter(store.todo([d])), d["status"]),
        "type": titles.get(d["item_id"], "Sonstiges") if d["item_id"] else None,
        "values": len(json.loads(d["fields"])) if d["fields"] else 0,
        "has_thumb": store.page_path(d["id"], 0).suffix != ".pdf",
    }


@app.get("/api/dashboard")
def api_dashboard(year: int = date.today().year):
    profile = _profile()
    if profile is None:
        return {"year": year, "profile_missing": True, "items": [], "documents": [], "todo": [], "deadlines": []}
    items = checklist(profile, year)
    docs = store.all_documents(db)
    done = store.ticked(items, docs, year)
    titles = document_types()
    out = {d["id"]: _doc_json(d, titles) for d in docs}
    return {
        "year": year, "profile_missing": False,
        "items": [{**i.model_dump(include={"id", "title", "why", "kind", "optional", "source", "help"}), "done": i.id in done}
                  for i in items],
        "documents": list(out.values()),
        "todo": [out[d["id"]] for ds in store.todo(docs).values() for d in ds],
        "deadlines": deadlines.urgent(db, profile),  # of every year, not only the one shown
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


@app.get("/api/documents/{doc_id}")
def api_document(doc_id: int):
    d = _doc(doc_id)
    labels = intake.EXTRACT.get(d["item_id"], {})
    return _doc_json(d, document_types()) | {
        "item_id": d["item_id"],
        "fields_status": d["fields_status"],
        "can_read_values": intake.can_read_values(d),
        "can_book": bookings.can_book(d),
        "pages": [{"url": f"/documents/{doc_id}/pages/{n}", "pdf": store.page_path(doc_id, n).suffix == ".pdf"}
                  for n in range(d["pages"])],
        "fields": [{"corrected": False, **f, "label": labels.get(f["name"], f["name"])}
                   for f in (json.loads(d["fields"]) if d["fields"] else [])],
        "options": [{"id": i, "title": t} for i, t in document_types(_profile()).items()]
                   + [{"id": "sonstiges", "title": "Sonstiges"}],
    }


# The document actions below do the same as the template page's, but answer with the updated document.

class YearBody(BaseModel):
    year: int = Field(ge=2000, le=2100)


class TypeBody(YearBody):
    item_id: str


class ValuesBody(BaseModel):
    values: dict[str, str]


@app.post("/api/documents/{doc_id}/type")
def api_confirm_type(doc_id: int, body: TypeBody):
    if body.item_id not in {*document_types(_profile()), "sonstiges"}:
        raise HTTPException(400, "Unbekannter Dokumenttyp")
    if _doc(doc_id)["status"] != "review":
        raise HTTPException(409, "Dokument wartet nicht auf Prüfung")
    store.update(db, doc_id, year=body.year)
    review(doc_id, "confirm", body.item_id)
    return api_document(doc_id)


@app.post("/api/documents/{doc_id}/year")
def api_change_year(doc_id: int, body: YearBody):
    change_year(doc_id, body.year)
    return api_document(doc_id)


@app.post("/api/documents/{doc_id}/values")
def api_save_values(doc_id: int, body: ValuesBody):
    _save_fields(doc_id, {k: v.strip() for k, v in body.values.items()})
    return api_document(doc_id)


@app.post("/api/documents/{doc_id}/read-values")
def api_read_values(doc_id: int):
    read_values(doc_id)
    return api_document(doc_id)


@app.post("/api/documents/{doc_id}/retry")
def api_retry(doc_id: int):
    retry(doc_id)
    return api_document(doc_id)


@app.post("/api/documents/{doc_id}/reject")
def api_reject(doc_id: int):
    if _doc(doc_id)["status"] == "review":
        review(doc_id, "reject", "")  # ends the paused flow
    else:
        reject(doc_id)
    return api_document(doc_id)


@app.get("/api/documents/{doc_id}/thumb")
def api_thumb(doc_id: int):
    _doc(doc_id)
    src = store.page_path(doc_id, 0)
    try:
        return FileResponse(_make_thumb(src, src.parent / "thumb.jpg"))
    except (UnidentifiedImageError, FileNotFoundError):  # a PDF or a broken file: the app shows an icon
        raise HTTPException(404) from None


@app.get("/api/afa")
def api_afa(year: int = date.today().year):
    """The AfA overview for the page. Amounts and rates are strings, so nothing is rounded on the way."""
    profile = _profile()
    if profile is None:
        return {"year": year, "profile_missing": True, "missing": [], "warnings": [], "price_docs": [],
                "result": None, "rules": []}
    o = overview.afa_overview(db, profile, year)
    rules = o["rules"]
    notes = [("AfA-Satz", rules["rate"]["why"], rules["rate"]["source"])]
    if profile.purchase_date > rules["accelerated"]["acquired_after"]:
        notes.append(("Beschleunigte AfA", rules["accelerated"]["why"], rules["accelerated"]["source"]))
    notes += [("Grundanteil", rules["land_share"]["why"], rules["land_share"]["source"]),
              (o["price_label"], rules["purchase_price_why"], rules["purchase_price_source"]),
              ("Nebenkosten", rules["capitalised_costs_why"], rules["capitalised_costs_source"])]
    result = None
    if "basis" in o:
        b = o["basis"]
        rows = [{"label": o["price_label"], "amount": str(o["price"]),
                 "sources": [{"id": o["kv_doc"], "label": f"{o['price_title']} #{o['kv_doc']}"}]}]
        if o["furniture"]:
            rows.append({"label": "Inventar (wird abgezogen)", "amount": str(-o["furniture"]), "sources": []})
        rows += [{"label": rules["capitalised_costs"].get(name, name), "amount": str(v),
                  "sources": [{"id": i, "label": f"Beleg #{i}"} for i in o["cost_sources"][name]]}
                 for name, v in o["costs"].items()]
        row = next((r for r in o["plan"] if r["first"] <= year <= r["last"]), {"amount": 0, "rate": 0})
        result = {
            "building": str(b["building"]), "land": str(b["land"]), "total": str(b["total"]),
            "land_share": str(o["share"]), "building_share": str(Decimal(1) - o["share"]),
            "amount": str(row["amount"]), "rate": str(row["rate"]), "first_year": profile.rental_start.year,
            "costs": rows,
            "plan": [{**r, "amount": str(r["amount"]), "rate": str(r["rate"])} for r in o["plan"]],
        }
    return {"year": year, "profile_missing": False, "missing": o["missing"], "warnings": o["warnings"],
            "price_docs": o["price_docs"], "result": result,
            "rules": [{"title": t, "why": w, "source": s} for t, w, s in notes]}


TaxForm = Literal["e1", "e1b"]


class AnswersBody(BaseModel):
    values: dict[str, str]  # only the answers that changed


@app.get("/api/forms/{form}")
def api_form(form: TaxForm, year: int = date.today().year - 1):
    """Questions, answers and calculated values of a tax form (default: last year, the one you file now)."""
    profile, s = _profile(), e1.spec(year, form)
    out = {"form": form, "year": year, "years": e1.years(form), "profile_missing": profile is None,
           "available": s is not None, "sections": []}
    if profile is None or s is None:
        return out
    sections: dict[str, list] = {}
    for r in e1.rows(db, profile, year, form, optional=True):
        choice = r["type"] == "choice"
        sections.setdefault(r["section"], []).append({
            "key": r["key"], "label": r["label"], "question": r.get("ask") or r["label"], "type": r["type"],
            "kz": r.get("kz"), "hint": r.get("hint"), "required": r.get("required", False),
            "choices": [{"value": v, "label": t} for v, t in r["choices"].items()] if choice else [],
            "only_if": r.get("only_if", {}), "applies": r["applies"],
            "helper": r.get("helper", False),  # not on the official form
            "readonly": "computed" in r or "const" in r, "origin": r["origin"],
            "value": r["value"] if choice else r["shown"],  # as it is edited
            "shown": r["shown"],                            # as it is read and copied
            "booked": r["booked"],                          # sum of the entries in Einnahmen & Ausgaben, or None
        })
    return out | {
        "name": s["form"], "title": s["title"], "source": s["source"], "help": s.get("help"),
        "has_template": e1.template(year, form) is not None, "template_path": str(store.data_dir() / f"{s['form']}_{year}.pdf"),
        "sections": [{"title": t, "fields": f} for t, f in sections.items()],
    }


@app.post("/api/forms/{form}")
def api_save_form(form: TaxForm, year: int, body: AnswersBody):
    """Saves every valid answer; `errors` has a message for each one that was not saved."""
    if _profile() is None or e1.spec(year, form) is None:
        raise HTTPException(404, f"Kein Profil oder keine Felder für {year}")
    errors = e1.save(db, year, {f"a_{k}": v for k, v in body.values.items()}, form)
    return api_form(form, year) | {"errors": errors}


@app.get("/api/forms/{form}/pdf")
def api_form_pdf(form: TaxForm, year: int):
    return _pdf(form, year)


@app.get("/api/bookings")
def api_bookings(year: int = date.today().year):
    """Einnahmen & Ausgaben of a tax year and what they add up to in the E1b."""
    profile = _profile()
    form = e1.spec(year, "e1b") or e1.spec(e1.years("e1b")[-1], "e1b")
    typed, sums, total = store.answers(db, year), bookings.sums(db, year), bookings.totals(db, year)
    return {
        "year": year, "categories": list(bookings.categories().values()), "source": bookings.rules()["source"],
        "bookings": [{k: b[k] for k in ("id", "date", "year", "category", "amount", "text", "document_id")}
                     for b in bookings.all_of(db, year)],
        "income": str(total["income"]), "costs": str(total["cost"]), "difference": str(total["income"] - total["cost"]),
        "fields": [{"key": f["key"], "label": f["label"], "kz": f.get("kz"), "sum": str(sums[f["key"]][0]),
                    "count": sums[f["key"]][1], "typed": typed.get(f["key"])}
                   for f in form["fields"] if f["key"] in sums],
        "suggestions": bookings.suggestions(db, year),
        "rent_gaps": bookings.rent_gaps(db, profile, year) if profile else [],
    }


class BookingBody(BaseModel):
    date: date
    category: str
    amount: str = Field(max_length=30)
    text: str = Field("", max_length=300)
    year: int | None = None  # tax year, default: the year of the date
    document_id: int | None = None
    months: int = Field(1, ge=1, le=12)  # the same payment in this many months in a row


def _booking(booking_id: int):
    if db.execute("SELECT 1 FROM bookings WHERE id = ?", (booking_id,)).fetchone() is None:
        raise HTTPException(404, "Diesen Eintrag gibt es nicht mehr")


# The actions answer with the updated list of the year shown on the page.

@app.post("/api/bookings", status_code=201)
def api_add_booking(year: int, body: BookingBody):
    try:
        bookings.add(db, body.date, body.category, body.amount, body.text, body.year, body.document_id, body.months)
    except ValueError as e:
        raise HTTPException(400, str(e)) from None
    return api_bookings(year)


@app.put("/api/bookings/{booking_id}")
def api_change_booking(booking_id: int, year: int, body: BookingBody):
    _booking(booking_id)
    try:
        bookings.change(db, booking_id, body.date, body.category, body.amount, body.text,
                        body.year or body.date.year, body.document_id)
    except ValueError as e:
        raise HTTPException(400, str(e)) from None
    return api_bookings(year)


@app.delete("/api/bookings/{booking_id}")
def api_delete_booking(booking_id: int, year: int):
    _booking(booking_id)
    bookings.delete(db, booking_id)
    return api_bookings(year)


@app.post("/api/bookings/use")
def api_use_bookings(year: int, key: str):
    """Drop the amount typed into the E1b, so the sum of the entries is used."""
    if key not in bookings.sums(db, year):
        raise HTTPException(400, "Für dieses Feld gibt es keine Einträge")
    store.save_answer(db, key, year, "")
    return api_bookings(year)


@app.get("/api/bank")
def api_banks():
    return [{"id": i, "label": label, "ready": i in bank.READERS} for i, label in bank.BANKS.items()]


@app.post("/api/bank/preview")
def api_bank_preview(file: UploadFile, name: str = Form(...), year: int = Form(...)):
    """The payments of a bank export to choose from. Nothing is stored and no model is called."""
    data = file.file.read(10_000_001)
    if len(data) > 10_000_000:
        raise HTTPException(400, "Die Datei ist zu groß für einen Kontoexport")
    try:
        return bank.preview(db, name, data, year)
    except (ValueError, csv.Error) as e:
        raise HTTPException(400, str(e)) from None


class PaymentBody(BaseModel):
    source: str = Field(min_length=10, max_length=80)
    date: date
    partner: str
    partner_key: str
    reference: str
    amount: str
    category: str
    reserve: str = ""


class ImportBody(BaseModel):
    payments: list[PaymentBody]


@app.post("/api/bank/import")
def api_bank_import(year: int, body: ImportBody):
    try:
        bank.save(db, [p.model_dump() for p in body.payments])
    except ValueError as e:
        raise HTTPException(400, str(e)) from None
    return api_bookings(year)


def _is_local(request: Request) -> bool:
    return request.client is not None and request.client.host in ("127.0.0.1", "::1")


@app.get("/api/deadlines")
def api_deadlines(request: Request, year: int = date.today().year):
    profile = _profile()
    return {"year": year, "profile_missing": profile is None, "folder_allowed": _is_local(request),
            "prepayments": bool(store.answers(db, year).get(deadlines.PREPAYMENTS)),
            "reminders": deadlines.reminders(db, profile) if profile else [],  # the same for every year
            "deadlines": deadlines.of_year(db, profile, year) if profile else []}


class TickBody(BaseModel):
    done: bool


# Both answer with the updated page.

@app.post("/api/deadlines/prepayments")
def api_prepayments(request: Request, year: int, body: TickBody):
    """Whether the user pays income tax in advance, for every year."""
    store.save_answer(db, deadlines.PREPAYMENTS, 0, "1" if body.done else "")
    return api_deadlines(request, year)


@app.post("/api/deadlines/{deadline_id}")
def api_tick_deadline(request: Request, deadline_id: str, year: int, body: TickBody):
    try:
        deadlines.tick(db, deadline_id, year, body.done)
    except ValueError as e:
        raise HTTPException(400, str(e)) from None
    return api_deadlines(request, year)


def _need_profile() -> Profile:
    if (profile := _profile()) is None:
        raise HTTPException(404, "Kein Profil gefunden")
    return profile


@app.get("/api/finanzonline")
def api_finanzonline(year: int = date.today().year):
    """Steps in FinanzOnline with the values to copy from the E1/E1b pages."""
    profile = _profile()
    return {"year": year, "profile_missing": profile is None, "available": e1.spec(year) is not None,
            "steps": finanzonline.steps(db, profile, year) if profile and e1.spec(year) else []}


@app.post("/api/finanzonline/{step_id}")
def api_tick_step(step_id: str, year: int, body: TickBody):
    try:
        finanzonline.tick(db, step_id, year, body.done)
    except ValueError as e:
        raise HTTPException(400, str(e)) from None
    return api_finanzonline(year)


RENT = ("miete.art", "miete.hauptmietzins", "miete.basis", "miete.klausel")  # answers for every year


def _rent_settings() -> dict[str, str]:
    """Saved answers, else what the confirmed Mietvertrag says."""
    saved = store.answers(db, 0)
    contract = next((f for _, f in store.confirmed_fields(db, "mietvertrag")), {})
    value = lambda n: (contract.get(n) or {}).get("value", "")  # noqa: E731
    found = {"miete.hauptmietzins": value("hauptmietzins"),
             "miete.basis": "{1:02d}.{0}".format(*m) if (m := bookings.month_of(value("abschluss"))) else "",
             "miete.klausel": "ja" if value("wertsicherung") else ""}
    return {k: saved.get(k) or found.get(k, "") for k in RENT} | {"clause": value("wertsicherung")}


@app.get("/api/miete")
def api_rent(year: int = date.today().year):
    """Rent increase on 1 April of the year, what the law says and the last news check."""
    s, r = _rent_settings(), miete.rules()
    kind = r["kinds"].get(s["miete.art"])
    result, problem = None, ""
    base = bookings.month_of(s["miete.basis"])
    try:
        rent = afa.parse_eur(s["miete.hauptmietzins"])
    except InvalidOperation:
        rent = None
    if s["miete.klausel"] == "nein":
        problem = "Ohne Wertsicherungsklausel im Mietvertrag darf die Miete nicht erhöht werden."
    elif kind and kind.get("none"):
        problem = kind["why"]
    elif not (kind and rent and base and s["miete.klausel"]):
        problem = "Für die Berechnung fehlen noch Angaben oben."
    else:
        result = miete.increase(rent, base, year, kind["capped"])
        if result["missing"]:
            problem = f"Der Jahresdurchschnitt des VPI für {result['missing']} ist noch nicht da. Index aktualisieren."
            result = None
        elif not result["years"]:
            problem = (f"Für {year} ist die Anpassung schon eingetragen. Die nächste ist am 1. April {year + 1}."
                       if base == (year - 1, 12) else
                       f"Am 1. April {year} gibt es noch keine Anpassung: erst im vollen Kalenderjahr nach dem Vertragsabschluss.")
            result = None
    idx = miete.index()
    pct = lambda d: f"{d * 100:.2f}".replace(".", ",")  # noqa: E731
    return {
        "year": year, "settings": s, "kinds": [{"id": k, **v} for k, v in r["kinds"].items()],
        "result": result and {"rent": str(result["rent"]), "new": str(result["new"]), "difference": str(result["difference"]),
                              "years": [{"year": y["year"], "change": pct(y["change"]), "counted": pct(y["counted"]),
                                         "months": y["months"]} for y in result["years"]]},
        "problem": problem, "index": [{"year": y, "value": str(v)} for y, v in sorted(idx.items())],
        "check": miete.last_check(db, year), "source": r["source"], "explained": r["explained"],
        "vpi_source": r["vpi_source"], "mrg_source": r["mrg_source"],
    }


class RentBody(BaseModel):
    values: dict[str, str]


@app.post("/api/miete/settings")
def api_rent_settings(year: int, body: RentBody):
    v = {k: body.values.get(k, "").strip() for k in RENT}
    if v["miete.art"] and v["miete.art"] not in miete.rules()["kinds"]:
        raise HTTPException(400, "Unbekannte Art der Wohnung")
    if v["miete.klausel"] not in ("", "ja", "nein"):
        raise HTTPException(400, "Wertsicherungsklausel: ja oder nein")
    if v["miete.basis"] and not bookings.month_of(v["miete.basis"]):
        raise HTTPException(400, "Monat als MM.JJJJ eingeben, z.B. 10.2024")
    try:
        if v["miete.hauptmietzins"] and not afa.parse_eur(v["miete.hauptmietzins"]):
            raise InvalidOperation
    except InvalidOperation:
        raise HTTPException(400, f"„{v['miete.hauptmietzins']}“ ist kein Betrag") from None
    for k, value in v.items():
        store.save_answer(db, k, 0, value)
    return api_rent(year)


@app.post("/api/miete/applied")
def api_rent_applied(year: int):
    """The increase was done: the new rent is the base for the next one, from December of the year before."""
    page = api_rent(year)
    if not page["result"]:
        raise HTTPException(400, page["problem"] or "Keine Anpassung")
    store.save_answer(db, "miete.hauptmietzins", 0, page["result"]["new"])
    store.save_answer(db, "miete.basis", 0, f"12.{year - 1}")
    return api_rent(year)


@app.post("/api/miete/index")
def api_rent_index(year: int):
    try:
        miete.update_index()
    except (httpx.HTTPError, ValueError) as e:
        raise HTTPException(502, f"Statistik Austria nicht erreichbar oder Datei geändert: {e}") from None
    return api_rent(year)


@app.post("/api/miete/check")
def api_rent_check(year: int):
    try:
        miete.check(db, year)
    except RuntimeError as e:
        raise HTTPException(502, str(e)) from None
    return api_rent(year)


@app.get("/api/deadlines/calendar")
def api_calendar():
    text = deadlines.calendar(deadlines.reminders(db, _need_profile()))
    return Response(text, media_type="text/calendar; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="woonaktis-fristen.ics"'})


@app.get("/api/year-folder")
def api_year_folder(request: Request, year: int):
    """Receipts, entries and forms of a year as a ZIP. Only on the computer itself, like the backup."""
    if not _is_local(request):
        raise HTTPException(403, "Den Jahresordner gibt es nur am Computer, auf dem die App läuft")
    path = year_folder.create(db, _need_profile(), year)
    return FileResponse(path, filename=f"woonaktis-jahresordner-{year}.zip", media_type="application/zip",
                        headers={"Cache-Control": "no-store"}, background=BackgroundTask(path.unlink, missing_ok=True))


@app.get("/api/backup/info")
def api_backup_info(request: Request):
    return {"last": backup.last(), "allowed": _is_local(request)}


@app.get("/api/backup")
def api_backup(request: Request):
    """All data as a ZIP. Only on the computer itself: the app has no real login, and this is everything at once."""
    if not _is_local(request):
        raise HTTPException(403, "Das Backup geht nur am Computer, auf dem die App läuft")
    path = backup.create()
    return FileResponse(path, filename=f"woonaktis-backup-{date.today():%Y-%m-%d}.zip", media_type="application/zip",
                        headers={"Cache-Control": "no-store"}, background=BackgroundTask(path.unlink, missing_ok=True))


def _run_json(run: dict, titles: dict[str, str]) -> dict:
    s = run["summary"]
    try:
        when = datetime.strptime(run["file"][:15], "%Y%m%d-%H%M%S").isoformat()
    except ValueError:
        when = None
    confusions = [(*k.split(" -> "), n) for k, n in s.get("confusions", {}).items()]
    return {"file": run["file"], "when": when, "model": run["model"], "documents": s["documents"],
            "accuracy": s["accuracy"], "false_retakes": s["false_retakes"],
            "confusions": [{"expected": titles.get(a, a), "predicted": titles.get(b, b), "count": n}
                           for a, b, n in confusions]}


@app.get("/api/eval")
def api_eval():
    """Photos with their label or the model's suggestion, and the results of past eval runs."""
    names = evaluation.photos()
    state = {n: {"type": t, "split": False, "suggested": True} for n, t in evaluation.load_suggestions().items()}
    state |= {n: {"type": evaluation.IGNORE, "split": False, "suggested": False} for n in evaluation.load_ignored()}
    labels = evaluation.load_labels()
    state |= {p: {"type": d["item_id"], "split": False, "suggested": False} for d in labels for p in d["pages"]}
    first_pages = {d["pages"][0] for d in labels}
    for before, name in zip(names, names[1:]):  # "new document" only says something between two equal types
        b = state.get(before)
        if name in first_pages and b and not b["suggested"] and b["type"] == state[name]["type"]:
            state[name]["split"] = True
    titles = document_types() | {"sonstiges": "Sonstiges"}
    # also types that the profile rules out today but that were used before, so saving keeps them
    used = {s["type"] for s in state.values()} - {evaluation.IGNORE}
    options = document_types(_profile()) | {"sonstiges": "Sonstiges"}
    options |= {t: titles.get(t, t) for t in sorted(used - options.keys())}
    return {
        "photos": [{"name": n, **state.get(n, {"type": "", "split": False, "suggested": False})} for n in names],
        "options": [{"id": i, "title": t} for i, t in options.items()], "ignore": evaluation.IGNORE,
        "photos_path": str(evaluation.photos_dir()),
        "runs": [_run_json(r, titles) for r in evaluation.history()],
    }


class PhotoLabel(BaseModel):
    name: str
    type: str  # "" = open
    split: bool = False


class LabelsBody(BaseModel):
    photos: list[PhotoLabel]  # every photo of the page


@app.post("/api/eval/labels")
def api_save_labels(body: LabelsBody):
    """Replaces all labels. Photos the page did not know yet (copied in meanwhile) stay open."""
    names = evaluation.photos()
    sent = {p.name: p for p in body.photos}
    allowed = {o["id"] for o in api_eval()["options"]} | {evaluation.IGNORE, ""}
    if unknown := {p.type for p in body.photos} - allowed:
        raise HTTPException(400, f"Unbekannter Dokumenttyp: {', '.join(sorted(unknown))}")
    types = [sent[n].type if n in sent else "" for n in names]
    evaluation.save_labels(evaluation.to_documents(names, types, [n in sent and sent[n].split for n in names]))
    evaluation.save_ignored({n for n, t in zip(names, types, strict=True) if t == evaluation.IGNORE})
    return api_eval()


@app.post("/api/eval/suggest")
def api_suggest():
    new, failed = evaluation.suggest()
    return api_eval() | {"suggested": new, "failed": failed}


@app.get("/api/eval/photos/{name}")
def api_eval_photo(name: str):
    if name not in evaluation.photos():  # also blocks path tricks like ../
        raise HTTPException(404)
    return FileResponse(evaluation.photos_dir() / name)


@app.get("/api/eval/photos/{name}/thumb")
def api_eval_thumb(name: str):
    return thumb(name)


def _message_json(m, docs: dict) -> dict:
    text, attached = m["text"], ""
    if m["file"]:  # stored as "<own text>\n\n[Anhang: <name>]\n<text of the file>"
        text, _, rest = text.partition("[Anhang: ")
        attached = rest.partition("]\n")[2]
    d = docs.get(m["document_id"])
    return {"id": m["id"], "role": m["role"], "created": m["created"], "text": text.strip(), "model": m["model"],
            "file": {"name": m["file"].split("_", 1)[1], "url": f"/notes/{quote(m['file'])}", "text": attached}
            if m["file"] else None,
            "document": {"id": d["id"], "state": next(iter(store.todo([d])), d["status"])} if d else None}


def _conversation(c: int):
    conv = db.execute("SELECT * FROM conversations WHERE id = ?", (c,)).fetchone()
    if conv is None:
        raise HTTPException(404, "Dieses Gespräch gibt es nicht")
    return conv


def _conversation_json(c: int, error: str = "") -> dict:
    """error: why the last message has no answer."""
    conv = _conversation(c)
    docs = {d["id"]: d for d in store.all_documents(db)}
    return {"id": c, "title": conv["title"], "error": error,
            "messages": [_message_json(m, docs) for m in store.messages(db, c)]}


def _reply(c: int) -> dict:
    try:
        notes.reply(db, _profile(), c)
    except Exception as e:  # noqa: BLE001  the message is stored, only the answer is missing: the page offers a retry
        return _conversation_json(c, str(e) or type(e).__name__)
    return _conversation_json(c)


@app.get("/api/chat")
def api_chat():
    return {"accept": notes.ACCEPT, "document_types": notes.MODEL_TYPES,
            "conversations": [{"id": c["id"], "title": c["title"], "last": c["last"], "messages": c["n"]}
                              for c in store.conversations(db)]}


@app.get("/api/chat/search")
def api_chat_search(q: str):
    return [{"id": h["id"], "conversation_id": h["conversation_id"], "title": h["title"], "role": h["role"],
             "created": h["created"], "snippet": snippet(h["text"], q)} for h in store.search_messages(db, q)]


@app.get("/api/chat/{c}")
def api_conversation(c: int):
    return _conversation_json(c)


@app.post("/api/chat")
def api_chat_send(text: str = Form(""), file: UploadFile | None = None, as_document: bool = Form(False),
                  year: int = Form(date.today().year, ge=2000, le=2100), conversation_id: int | None = Form(None)):
    if conversation_id is not None:
        _conversation(conversation_id)
    attachment = (file.filename, file.file.read()) if file and file.filename else None
    try:
        c = notes.add(db, text, attachment, _to_intake(year) if as_document else None, conversation_id)
    except ValueError as e:  # unsupported file or empty message
        raise HTTPException(400, str(e)) from None
    except Exception as e:  # noqa: BLE001  the model could not read the attachment
        raise HTTPException(502, f"Der Anhang konnte nicht gelesen werden: {e}") from None
    return _reply(c)


@app.post("/api/chat/{c}/answer")
def api_chat_answer(c: int):
    """Once more after a model error, without sending the message again."""
    messages = _conversation_json(c)["messages"]
    return _reply(c) if messages and messages[-1]["role"] == "user" else _conversation_json(c)


app.mount("/app/assets", StaticFiles(directory=DIST / "assets", check_dir=False))


@app.get("/app")
@app.get("/app/{path:path}")
def vue_app(path: str = ""):
    """Every other /app address is a page of the Vue router."""
    if not (DIST / "index.html").exists():
        raise HTTPException(404, "Frontend nicht gebaut: cd frontend && npm install && npm run build")
    return FileResponse(DIST / "index.html")
