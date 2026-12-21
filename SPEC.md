# Woonaktis – Spec

A local-first assistant for a private individual in Austria who owns and rents out a flat.
It collects the documents, tells you what the tax return needs, and (later) prepares the
rental figures for the E1/E1b. It prepares and organises. It does not replace a Steuerberater.

## Goals

1. **Personal use first.** The owner's own flat and tax returns, starting with the 2026 return (filed in 2027).
2. **CV piece.** A public demo with synthetic documents only shows the engineering: document intake,
   agentic workflow with human review, rules as data, evals.

## Persona and scope

In scope:
- A private individual, long-term rental of one flat (Vorsorgewohnung), no VAT option (no Vorsteuer).
- Income tax: E1 + E1b. The Checkliste covers the whole return (Lohnzettel, L1k, ...);
  calculations cover the rental part (E1b) only.
- Data is stored per tax year. 2025 is entered as a record after filing by hand; its AfA basis carries over.

Out of scope (say so in the UI, don't guess):
- VAT option / Vorsteuer, short-term rentals (Airbnb), flipping, GmbH-owned property,
  inherited or gifted flats, sale (ImmoESt), owner-occupiers.
- Calculating salary tax, Familienbonus Plus or any non-rental part of the return.
- Free-form tax advice from the LLM. Hints come from rules with a source; the LLM may only explain them.

## Principles

- **The LLM never does the math.** Calculations are plain Python with tests.
- **Rules are data.** `rules/*.yaml`, each rule with an official source URL and validity years.
  Sources: BMF, USP, RIS, oesterreich.gv.at, plus the owner's own notes (marked as such).
- **Human in the loop.** Nothing extracted or classified is used until the owner confirms it.
- **Privacy.** Real documents and the database live in a data folder outside the repo
  (default `~/work/wohnungsakte-data`). The public demo uses synthetic documents only.
  Real documents only go to the Gemini API on the **paid** tier.
- **Chat answers** (`answer.py`): API keys only. Claude if `CLAUDE_API_KEY` is set, else/then DeepSeek
  if `DEEP_SEEK_API_KEY` is set, then Gemini. For every question the matching excerpts of real documents
  and notes (top 8) plus profile, checklist and AfA numbers go to whichever answers. Decision of the
  owner (2026-12-05): none of Anthropic, DeepSeek or Google is EU-only, and that is accepted.
  Reading, extraction, transcription and embeddings always stay on Gemini.
- **General questions** ("Darf ich die Miete erhöhen?"): the answer keeps the owner's documents and the
  general Austrian law apart, with sources. Claude searches the web only on the sites in
  `rules/quellen.yaml`; Gemini uses Google search (can't be limited, so it may cite other sites);
  DeepSeek has no web search and marks general law as "nicht live geprüft". The LLM gives formulas, not results.

## Stack

Python 3.12, uv, pydantic, FastAPI, Vue 3 + Vite + Tailwind (`frontend/`, replacing the Jinja2 pages one by one), SQLite, pytest, LangGraph (intake flow with
`interrupt` for review and a SQLite checkpointer), Gemini via one module (`wohnungsakte/llm.py`).
UI language German, code and README English.

## Roadmap

1. **Checkliste** (feature 1)
   - a. Profile (purchase date, rental start, employment years, children) → personal Checkliste
     from `rules/checkliste.yaml`. *No AI.*
   - b. Upload page photos from the phone (local Wi-Fi) → group into one document.
   - c. LangGraph intake: quality check → classify document type → match checklist item →
     pause for confirmation → tick item. Original images are always kept.
   - d. Eval: labelled set of the owner's photos → classification accuracy.
2. **Field extraction** from Kaufvertrag and purchase invoices (page + quoted source text per field,
   review form) → AfA basis calculation with tests.
3. Rent and Hausverwaltung payments (manual entry) → Werbungskosten → E1b field summary.
4. Hints with citations (RAG over official sources).
5. Bank CSV import: N26 works. TODO: Erste/George, Raiffeisen, Bank Austria, BAWAG and ING are placeholders in the list
   (`TODO(bank)` in `wohnungsakte/bank.py`).
6. Deadlines with calendar export (.ics) and the year folder (ZIP): done.
7. Later: repairs over 15 years, rent increase check, synthetic demo dataset + public demo.
