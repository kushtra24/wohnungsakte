# Wohnungsakte

Local-first assistant for an Austrian rental-flat owner's paperwork and E1/E1b. Read `SPEC.md` first;
it holds the scope and the decisions.

## Commands

- Run tests: `uv run pytest`
- Run the app: `uv run --env-file .env uvicorn wohnungsakte.app:app --reload --host 0.0.0.0`
  (`0.0.0.0` so the phone can reach it on the local Wi-Fi)
- Run the eval (sends the labelled real photos to Gemini; only the user runs it on real data):
  `uv run --env-file .env python -m wohnungsakte.evaluation [--model gemini-...]`

## Layout

- `wohnungsakte/` – app code
  - `checkliste.py`: profile → applicable checklist items
  - `store.py`: SQLite documents + page images in the data folder; which items are ticked
  - `llm.py`: the only module that calls Gemini (`GEMINI_MODEL` env, default in the file)
  - `intake.py`: LangGraph flow quality → classify → review (interrupt) → confirmed
  - `evaluation.py`: labels (`/labels` page) + eval runner, results in `<data>/eval/results/`
  - `app.py`: FastAPI routes, `templates/`
- Tests never call the model: monkeypatch `llm.check_quality` / `llm.classify` (see `tests/test_intake.py`).
- `rules/` – tax rules as YAML. Every rule needs an official `source` URL. German content, English keys.
- `tests/` – pytest
- Data folder (outside the repo): `$WOHNUNGSAKTE_DATA`, default `~/work/wohnungsakte-data`
  (`profile.yaml`, `photos/`, later the SQLite DB)

## Rules

- **Privacy:** never open, read, copy or commit anything from the data folder or `.env`
  unless the user explicitly asks in that message. Never put real personal data in the repo,
  tests or fixtures; use made-up values.
- The LLM never calculates. Money and tax logic is plain Python with a test.
- Every new tax rule goes in `rules/*.yaml` with a source, not hard-coded.
- Dependencies are added when a feature needs them, not before.
