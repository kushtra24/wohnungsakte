# Woonaktis (code and data folder: `wohnungsakte`)

Local-first assistant for an Austrian rental-flat owner's paperwork and E1/E1b. Read `SPEC.md` first;
it holds the scope and the decisions.

## Commands

- Run tests: `uv run pytest`; frontend: `cd frontend && npm test`
- Run the app: `uv run --env-file .env uvicorn wohnungsakte.app:app --reload --reload-dir wohnungsakte --host 0.0.0.0`
  (`0.0.0.0` so the phone can reach it on the local Wi-Fi)
- Frontend (`cd frontend`, once `npm install`): `npm run build` → served by the app at `/app`;
  `npm run dev` → <http://localhost:5173/app/> with live reload, needs the app running on :8000
- Run the eval (sends the labelled real photos to Gemini; only the user runs it on real data):
  `uv run --env-file .env python -m wohnungsakte.evaluation [--model gemini-...]`
- Import labelled photos / an .eml folder (the user runs it on real data): `uv run --env-file .env python -m wohnungsakte.importer --photos [--year Y] | --emails DIR`
- Index documents/notes added before the chat search existed: `uv run --env-file .env python -m wohnungsakte.rag --backfill`

## Layout

- `wohnungsakte/` – app code
  - `checkliste.py`: profile → applicable checklist items; `help` in `rules/checkliste.yaml` is the text behind the question mark
  - `store.py`: SQLite documents + page images in the data folder; which items are ticked
  - `llm.py`: the only module that calls Gemini (`GEMINI_MODEL` env, default in the file): quality, classify,
    extract, transcribe, embeddings, and `chat` (last-resort answer model with Google search).
    `CHAT_RULES` is the chat's system prompt (documents vs. general law kept apart, formulas not results)
  - `intake.py`: LangGraph flow quality → classify → review type (interrupt) → extract values →
    review values (interrupt). `EXTRACT` lists the values read per document type.
  - `afa.py`: AfA basis, yearly AfA and the whole plan until the building is written off (pure, rules from `rules/afa.yaml`); `overview.py` feeds it
    the confirmed document values for the `/afa` page
  - `bookings.py`: Einnahmen & Ausgaben (`/app/buchungen`), one entry per payment, categories and their E1b field in
    `rules/buchungen.yaml`. Receipts there become suggestions; a Vorschreibung (`monthly`) suggests its cost minus the
    Rücklage for each month without an entry and gives the bank import its Rücklage. `e1.answers_with_bookings` puts the sums into empty E1b fields; a typed amount always wins
  - `bank.py`: bank CSV → payments to choose from → entries; no model involved. Only N26 works, the other banks in
    `BANKS` are placeholders (`TODO(bank)`)
  - `deadlines.py`: dates of a tax year from `rules/fristen.yaml` (moved to the next working day where the law says so),
    ticks in `answers` as `frist.<id>`; yearly repeating reminders months before (`remind`) as Google Calendar links
    and .ics (`/api/deadlines/calendar`); page `/app/fristen`
  - `finanzonline.py`: steps in FinanzOnline from `rules/finanzonline.yaml` with the E1/E1b values to copy, what is
    still missing, ticks as answers `fo.<id>` per year; page `/app/finanzonline`
  - `miete.py`: rent increase on 1 April (Mieten-Wertsicherungsgesetz, `rules/miete.yaml`), page `/app/miete`. Rent,
    base month and kind of flat are answers `miete.*` (year 0), else from the confirmed Mietvertrag. VPI 2020 annual
    averages from the YAML plus `<data>/vpi.json` (`update_index` reads Statistik Austria's PDF, no model). `check`
    asks the answer model once a year what changed (stored as answer `miete.check` of the year); it never calculates
  - `year_folder.py`: receipts, entries, forms and an overview of one tax year as a ZIP (`/api/year-folder`, only from 127.0.0.1)
  - `backup.py`: the data folder as a ZIP (`/api/backup`, only from 127.0.0.1)
  - `notes.py`: Akte chat (`/chat`): attachments → text (eml/txt parsed, pdf/photo transcribed once),
    the whole Akte as text context, `send()` stores both sides of the chat; photo/PDF attachments
    can also become documents (`to_intake`), linked via `messages.document_id`. Messages belong to a
    conversation (`conversations` table, `/chat?c=id`); the model gets the last turns of that conversation,
    `rag.search` covers notes of all conversations; `store.search_messages` is the history search
  - `rag.py`: chat search over document texts and user notes: ~1200-char chunks, SQLite FTS5 + Gemini
    embeddings (brute-force cosine), merged by reciprocal rank fusion; rejected/retake documents excluded
  - `answer.py`: picks the answer model, API keys only: Claude (`CLAUDE_API_KEY`, web search limited to
    `rules/quellen.yaml`) → DeepSeek (`DEEP_SEEK_API_KEY`, no web search) → Gemini. `ANSWER_ORDER` overrides;
    on failure it falls through and the label under the answer says why
  - Documents hold photos or PDFs (`store.page_path` finds `<n>.*`); PDFs go to Gemini as they are
  - `importer.py`: labelled photo groups → documents through the intake (label = confirmed type);
    .eml folder → notes in one conversation; both skip what was imported before (`source` columns)
  - `e1.py`: E1 (`/e1`) and Beilage E1b (`/e1b`), one page template: fields per form and year in
    `rules/<form>_<year>.yaml` (question, KZ, PDF field, `computed`/`const`), answers in the `answers` table shared
    by both forms (year 0 = personal data for every year). Computed: AfA (KZ 9135 if accelerated, else 9500),
    Anschaffungskosten 9409/9410, Gebäudeanteil, result (KZ 370). Fills `<data>/E1.pdf` / `<data>/E1b.pdf` with pypdf
  - `family.py`: children and partner (Absetzbeträge, Familienbonus Plus) from the E1 answers `fam.*`; those fields are
    `helper: true`: not on the official form, not in the PDF or the copy list
  - `evaluation.py`: labels (`/labels` page) + eval runner, results in `<data>/eval/results/`
  - `app.py`: FastAPI routes, `templates/`
- `frontend/` – Vue 3 (plain JS, JSDoc types, `@` = `src/`), Vite, Tailwind 4 (design tokens in `src/style.css`).
  Mobile first. Replaces the templates page by page
  - `components/base/` used by any page, `components/layout/` header, side menu (hamburger, all screen sizes), page shell
  - `pages/<page>/`: the page, its `sections/` and its own `components/`; move a component to `base/` when a
    second page needs it
  - `utils/documentStates.js`: label and colour of every document state; `utils/format.js`: amounts and percentages;
    `utils/copy.js`: copying that also works over http on the phone
  - `pages/tax-form/`: E1 and E1b are the same form component, all fields come from `rules/<form>_<year>.yaml`
  - `pages/chat/`: `answer.js` splits an answer into the parts asked for in `CHAT_RULES` and renders its Markdown
    without HTML or images (tested with `npm test`); after a model error only the answer is fetched again
  - `pages/eval/`: photo labels and eval results; a suggestion becomes a label only when the user confirms it
  - The tax year is one app-wide setting (`composables/useYear.js`, dropdown in the header on routes with `meta.year`);
    pages load with `useYearData` and only show the year in their title
  - `api/`: all calls to `/api/*` (JSON routes at the end of `app.py`, tested in `tests/test_api.py`;
    document actions call the same functions as the template page and answer with the updated document)
  - Icons: add the import in `components/base/icons.js`. Fonts and icons are bundled, no CDN
  - Placeholders: `useAuth` (fake login, protects nothing), `useFlats` (made-up flats, no effect on the data)
- Tests never call a real API: `tests/conftest.py` clears the keys, fakes `llm.transcribe`/`llm.embed`
  and the Claude/DeepSeek providers; patch `llm.check_quality` / `llm.classify` / `llm.chat` as needed.
- `rules/` – tax rules as YAML. Every rule needs an official `source` URL. German content, English keys.
  `quellen.yaml` lists the sites the chat may search for general law.
- `tests/` – pytest
- Data folder (outside the repo): `$WOHNUNGSAKTE_DATA`, default `~/work/wohnungsakte-data`
  (`profile.yaml`, `photos/`, `documents/`, `notes/`, `wohnungsakte.db`, `checkpoints.db`)

## Rules

- **Privacy:** never open, read, copy or commit anything from the data folder or `.env`
  unless the user explicitly asks in that message. Never put real personal data in the repo,
  tests or fixtures; use made-up values.
- The LLM never calculates. Money and tax logic is plain Python with a test.
- Every new tax rule goes in `rules/*.yaml` with a source, not hard-coded.
- Dependencies are added when a feature needs them, not before.
