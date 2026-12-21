# Woonaktis

A local-first assistant for a private person in Austria who owns and rents out a flat.
It collects the paperwork (photos or PDFs), tells you which documents the income tax return
(E1/E1b) needs, reads the important values out of them, calculates the AfA (depreciation), and
answers questions about your documents and about Austrian rental and tax law, with sources.

It prepares and organises. It does not replace a Steuerberater. Scope and decisions: [SPEC.md](SPEC.md).
The UI is in German.

## Features

- **Checkliste:** your profile → the documents your return needs, each with why and an official source.
- **Document intake:** upload photos from the phone or PDFs. A LangGraph flow checks the photo quality,
  transcribes the text, suggests the document type and pauses until you confirm it. For the
  Kaufvertrag and Kaufnebenkosten it reads the values (with page and quote), and you check each one.
- **AfA:** depreciation basis and yearly AfA from your confirmed values. Plain Python, rules in
  `rules/afa.yaml`; the model never calculates.
- **Chat:** ask about your documents or add notes, e-mails (`.eml`), PDFs and photos. Answers combine
  what your documents say with the general law (MRG, EStG, ...) and name their sources.
- **Eval:** label your own photos and measure how well the model classifies them.

## Install

Needs Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone <repo-url> wohnungsakte
cd wohnungsakte
uv sync
```

### API keys

Create `.env` in the repo folder (it is git-ignored):

```
GOOGLE_API_KEY=...        # required: Gemini reads, transcribes, extracts and embeds documents
CLAUDE_API_KEY=...        # optional: first choice for chat answers, web search on official sites
DEEP_SEEK_API_KEY=...     # optional: chat answers if Claude fails or has no key
```

Chat answers try Claude, then DeepSeek, then Gemini. A model without a key is skipped. If one fails,
the next one answers, and the label under the answer says why.

Optional settings: `GEMINI_MODEL`, `ANTHROPIC_MODEL`, `DEEPSEEK_MODEL`, `ANSWER_ORDER`
(e.g. `deepseek,gemini`), and `WOHNUNGSAKTE_DATA` (see below).

### Data folder and profile

Your documents and the database live outside the repo, in `$WOHNUNGSAKTE_DATA`
(default `~/work/wohnungsakte-data`). Create it and copy the example profile:

```bash
mkdir -p ~/work/wohnungsakte-data
cp profile.example.yaml ~/work/wohnungsakte-data/profile.yaml
```

Then fill in your own values (purchase date, rental start, employment years, children, municipality size,
units in the building).

## Run

```bash
uv run --env-file .env uvicorn wohnungsakte.app:app --reload --reload-dir wohnungsakte --host 0.0.0.0
```

The new Vue interface needs Node 22+ and one build, then it is at
<http://localhost:8000/app>:

```bash
cd frontend && npm install && npm run build
```

Its login is a demo: any input works and it does not protect anything.

Open <http://localhost:8000>. `--host 0.0.0.0` lets your phone reach the app on the same Wi-Fi at
`http://<your-computer-ip>:8000`, so you can photograph documents directly. Leave it out to keep the app
on this computer only.

## Use

1. **Checkliste** (`/`): choose the tax year and see which documents you still need.
2. **Upload:** pick all photos (or a PDF) of one document at once; they become its pages, in order.
3. **Review:** on the document page confirm or correct the suggested type. If the photo is unreadable you
   are asked to retake it. For a Kaufvertrag or Kaufnebenkosten, check the values that were read out;
   each shows the page and the quote it came from.
   A document confirmed before value reading existed shows a "Werte auslesen" button instead.
4. **Einnahmen & Ausgaben** (`/app/buchungen`): enter rent and costs, or take over the amount of a receipt. The sums
   fill the E1b; an amount you typed there yourself stays until you replace it.
5. **AfA** (`/afa`): the depreciation basis and the yearly AfA, from your confirmed values.
6. **Chat** (`/app/chat`): ask things like "Wann ist die Übergabe?" or "Kann ich die Miete erhöhen, wann und
   um wie viel?". Attach e-mails or notes to remember them. A photo or PDF also goes through the intake
   as a document, unless you untick "Foto/PDF auch als Dokument erfassen".
   Each chat is a conversation: "Verlauf" lists the earlier ones, click one to read it and ask follow-ups
   there (the model sees its recent turns), or search all past questions and answers. Notes from every
   conversation are searched for each question, also in a new one.
7. **E1b and E1** (`/e1b`, `/e1`): answer the questions the app can't fill itself (name, SV number, address of
   the flat, rent received, costs, number of employers). Answers are shared by both forms; personal data is
   saved once and reused next year. The app adds the AfA, the purchase costs and the rental result (KZ 370).
   Save the blank forms from the BMF as `<data>/E1.pdf` and `<data>/E1b.pdf` to download them pre-filled;
   the table on each page also works for FinanzOnline.
8. **Eval** (`/labels`): label photos in `<data>/photos/`, then run

   ```bash
   uv run --env-file .env python -m wohnungsakte.evaluation
   ```

   Results go to `<data>/eval/results/`.

Bring existing paperwork in at once (running it again skips what is already there):

```bash
uv run --env-file .env python -m wohnungsakte.importer --photos   # all photo groups labelled at /labels
uv run --env-file .env python -m wohnungsakte.importer --emails ~/mails       # all .eml files in a folder
```

Documents and notes added before the chat search existed can be indexed once with:

```bash
uv run --env-file .env python -m wohnungsakte.rag --backfill
```

## Deadlines and year folder

**Fristen** (`/app/fristen`) shows the dates of a tax year, marks what is overdue and adds reminders to
Google Calendar (or .ics), 2 months and 1 month before. They repeat every year, so you add them once. "Jahresordner" is a ZIP with the receipts, entries, forms and an overview of the year (only on the
computer the app runs on, not encrypted).

## Backup

Menu (top right) → "Backup herunterladen", on the computer the app runs on. The ZIP holds the whole data folder and how to
restore it. It is not encrypted, so keep it somewhere safe.

## Privacy

Everything is stored locally in the data folder. Document images go to Google Gemini (use the paid
tier, which does not train on your data). Chat questions, with the matching excerpts of your documents,
go to whichever answer model is used (Anthropic, DeepSeek or Google). None of these is EU-only.

## Development

```bash
uv run pytest
```

Tests never call a real API. Tax rules live in `rules/*.yaml`, each with an official source.
Notes for coding agents: [CLAUDE.md](CLAUDE.md).
