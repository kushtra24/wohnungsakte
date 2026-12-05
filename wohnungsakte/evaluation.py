"""Eval of the intake model on labelled photos.

Labels live in the data folder (real documents, never in the repo):
    $WOHNUNGSAKTE_DATA/eval/labels.yaml   - [{pages: [file, ...], item_id: kaufvertrag}, ...]
    $WOHNUNGSAKTE_DATA/eval/results/*.json - one file per run, for comparing models and prompts

Run:  uv run --env-file .env python -m wohnungsakte.evaluation [--model gemini-...]
"""

import argparse
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

import yaml

from . import llm, store
from .checkliste import load_rules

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
    options = {r.id: r.title for r in load_rules()}
    results = []
    for i, doc in enumerate(labels, 1):
        images = [(photos_dir() / p).read_bytes() for p in doc["pages"]]
        q = llm.check_quality(images)
        c = llm.classify(images, options)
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
