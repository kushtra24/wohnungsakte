"""The only module that talks to the model. It looks at documents, it never calculates."""

import io
import os

from google import genai
from google.genai import types
from PIL import Image, ImageOps
from pydantic import BaseModel

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
MAX_SIDE = 1600  # px; phone photos are ~3 MB, this keeps requests small and cheap
CLASSIFY_PAGES = 3  # the first pages are enough to tell what a document is

_client: genai.Client | None = None


def client() -> genai.Client:
    global _client
    _client = _client or genai.Client()  # reads GOOGLE_API_KEY from the environment
    return _client


def _part(img: bytes) -> types.Part:
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(img))).convert("RGB")
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    return types.Part.from_bytes(data=buf.getvalue(), mime_type="image/jpeg")


def _ask[T: BaseModel](images: list[bytes], prompt: str, schema: type[T]) -> T:
    resp = client().models.generate_content(
        model=MODEL,
        contents=[*map(_part, images), prompt],
        config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=schema),
    )
    return resp.parsed


class PageQuality(BaseModel):
    page: int  # 1-based
    ok: bool
    problem: str  # German, empty if ok


class Quality(BaseModel):
    pages: list[PageQuality]


def check_quality(images: list[bytes]) -> Quality:
    return _ask(images, (
        f"These are {len(images)} photos of the pages of one Austrian document, in order. "
        "For each page decide if it is good enough to read every word: not blurry, not cut off, "
        "no glare over text, not too dark. Rotation is fine. "
        "If not ok, describe the problem in one short German sentence for the user, e.g. "
        "'Seite unscharf, bitte neu fotografieren.'"
    ), Quality)


class Classification(BaseModel):
    item_id: str
    confidence: float  # 0..1
    reason: str  # German, one sentence


def classify(images: list[bytes], options: dict[str, str]) -> Classification:
    """options: checklist item id -> title. Returns an id from options, or 'sonstiges'."""
    listing = "\n".join(f"- {k}: {v}" for k, v in options.items())
    result = _ask(images[:CLASSIFY_PAGES], (
        "These are the first pages of one Austrian document belonging to a private person who "
        "owns and rents out a flat. Which of these document types is it?\n"
        f"{listing}\n- sonstiges: none of the above\n"
        "Answer with the id, your confidence 0..1, and one short German sentence why "
        "(name what you see, e.g. the issuer and the title of the document)."
    ), Classification)
    if result.item_id not in options:
        result.item_id = "sonstiges"
    return result
