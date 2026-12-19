"""Eval of the intake model on labelled photos.

Labels live in the data folder (real documents, never in the repo):
    $WOHNUNGSAKTE_DATA/eval/labels.yaml   - [{pages: [file, ...], item_id: kaufvertrag}, ...]
    $WOHNUNGSAKTE_DATA/eval/results/*.json - one file per run, for comparing models and prompts

Run:  uv run --env-file .env python -m wohnungsakte.evaluation [--model gemini-...]
"""

import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import yaml

from . import llm, store
from .checkliste import document_types, owner_hint

IGNORE = "ignorieren"
PHOTO_TYPES = (".jpg", ".jpeg", ".png", ".webp")


def photos_dir() -> Path:
    return store.data_dir() / "photos"


def eval_dir() -> Path:
    return store.data_dir() / "eval"


def photos() -> list[str]:
    """Photo file names in shooting order (phone names start with the timestamp)."""
    d = photos_dir()
    return sorted(p.name for p in d.iterdir() if p.suffix.lower() in PHOTO_TYPES) if d.exists() else []


def to_documents(names: list[str], types: list[str], splits: list[bool]) -> list[dict]:
    """One label per photo -> documents. A new document starts when the type changes
    or when the photo is marked as the first page of a new document."""
    docs: list[dict] = []
    prev = None
    for name, t, split in zip(names, types, splits, strict=True):
        if t == IGNORE or not t:
            prev = None
            continue
        if t != prev or split:
            docs.append({"item_id": t, "pages": []})
        docs[-1]["pages"].append(name)
        prev = t
    return docs


def load_labels() -> list[dict]:
    f = eval_dir() / "labels.yaml"
    if not f.exists():
        return []
    return yaml.safe_load(f.read_text(encoding="utf-8")) or []


def save_labels(docs: list[dict]) -> None:
    eval_dir().mkdir(parents=True, exist_ok=True)
    (eval_dir() / "labels.yaml").write_text(yaml.safe_dump(docs, allow_unicode=True, sort_keys=False), encoding="utf-8")


def load_ignored() -> set[str]:
    f = eval_dir() / "ignored.yaml"
    return set(yaml.safe_load(f.read_text(encoding="utf-8")) or []) if f.exists() else set()


def save_ignored(names: set[str]) -> None:
    eval_dir().mkdir(parents=True, exist_ok=True)
    (eval_dir() / "ignored.yaml").write_text(yaml.safe_dump(sorted(names), allow_unicode=True), encoding="utf-8")


def load_suggestions() -> dict[str, str]:
    f = eval_dir() / "suggestions.yaml"
    return (yaml.safe_load(f.read_text(encoding="utf-8")) or {}) if f.exists() else {}


def suggest(workers: int = 8) -> tuple[int, int]:
    """Model's type for every photo without label or suggestion, one photo at a time, saved to
    <data>/eval/suggestions.yaml. Only prefills /labels: the user still checks every photo.
    Returns (new suggestions, failed photos)."""
    done = load_suggestions()
    labelled = {p for d in load_labels() for p in d["pages"]}
    todo = [n for n in photos() if n not in labelled and n not in done and n not in load_ignored()]
    p = store.profile()
    options, hint = document_types(p), owner_hint(p)

    def one(name: str) -> str | None:
        try:
            return llm.classify([(photos_dir() / name).read_bytes()], options, hint).item_id
        except Exception:  # noqa: BLE001  one bad photo must not stop the rest; it just stays open
            return None

    with ThreadPoolExecutor(workers) as pool:
        got = dict(zip(todo, pool.map(one, todo)))
    done |= {n: t for n, t in got.items() if t}
    eval_dir().mkdir(parents=True, exist_ok=True)
    (eval_dir() / "suggestions.yaml").write_text(yaml.safe_dump(done, allow_unicode=True), encoding="utf-8")
    failed = sum(t is None for t in got.values())
    return len(got) - failed, failed


def score(results: list[dict]) -> dict:
    """results: [{expected, predicted, quality_ok, ...}] -> summary numbers."""
    n = len(results)
    correct = sum(r["expected"] == r["predicted"] for r in results)
    per_type: dict[str, dict] = {}
    for r in results:
        t = per_type.setdefault(r["expected"], {"n": 0, "correct": 0})
        t["n"] += 1
        t["correct"] += r["expected"] == r["predicted"]
    return {
        "documents": n,
        "accuracy": round(correct / n, 3) if n else None,
        # the labelled photos are good ones, so every rejected document is a false alarm
        "false_retakes": sum(not r["quality_ok"] for r in results),
        "per_type": per_type,
        "confusions": dict(Counter(f'{r["expected"]} -> {r["predicted"]}'
                                   for r in results if r["expected"] != r["predicted"])),
    }


def run(model: str | None = None) -> Path:
    if model:
        llm.MODEL = model
    labels = load_labels()
    if not labels:
        raise SystemExit(f"No labels yet: label your photos at /labels (saved to {eval_dir() / 'labels.yaml'})")
    p = store.profile()
    options, hint = document_types(p), owner_hint(p)
    results = []
    for i, doc in enumerate(labels, 1):
        images = [(photos_dir() / p).read_bytes() for p in doc["pages"]]
        q = llm.check_quality(images)
        c = llm.classify(images, options, hint)
        r = {"pages": doc["pages"], "expected": doc["item_id"], "predicted": c.item_id,
             "confidence": c.confidence, "reason": c.reason,
             "quality_ok": all(p.ok for p in q.pages),
             "quality_problems": [p.problem for p in q.pages if not p.ok]}
        results.append(r)
        print(f"{i:>3}/{len(labels)} {'OK  ' if r['expected'] == r['predicted'] else 'MISS'} "
              f"{r['expected']:<26} -> {r['predicted']:<26} ({c.confidence:.2f})"
              f"{'' if r['quality_ok'] else '  [quality: ' + '; '.join(r['quality_problems']) + ']'}")

    summary = score(results)
    out = eval_dir() / "results" / f"{datetime.now():%Y%m%d-%H%M%S}-{llm.MODEL}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"model": llm.MODEL, "summary": summary, "results": results},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nmodel {llm.MODEL}: accuracy {summary['accuracy']} on {summary['documents']} documents, "
          f"{summary['false_retakes']} false retakes")
    for k, v in summary["confusions"].items():
        print(f"  {v}x {k}")
    print(f"saved {out}")
    return out


def history() -> list[dict]:
    d = eval_dir() / "results"
    if not d.exists():
        return []
    return [{"file": f.name, **json.loads(f.read_text(encoding="utf-8"))} for f in sorted(d.glob("*.json"), reverse=True)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", help="override GEMINI_MODEL for this run")
    run(ap.parse_args().model)
