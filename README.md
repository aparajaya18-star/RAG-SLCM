# OffBook (RAG-SLCM)

OffBook is an AI study assistant. Upload your lecture notes, slides and past papers as PDFs, then ask questions and get answers that quote the exact page they came from. The same material can be turned into quizzes, practice papers, flashcards and revision sheets.

Live demo: https://rag-slcm-production-a6e2f52a.up.railway.app/

## Preview

![OffBook landing page](docs/landing.png)

## Features

**Study from your own material**
- Upload PDFs (up to 20 MB each) and mark them as study material or as past exam papers.
- Group documents, chats and practice sets into subjects.
- Add a course plan PDF to a subject and tick topics off as you cover them.
- Ask questions in chat. Every answer lists the passages it used and links to the page in the built-in PDF reader.
- Choose General, Tutor (step-by-step explanations) or Socratic (guiding questions) at Beginner, Intermediate or Advanced level.

**Practice**
- MCQ quizzes with explanations and saved scores.
- Question papers, optionally shaped by the structure and style of your past papers. Written answers are marked by the AI with feedback.
- Flashcards with a flip-card study mode, "got it" and "still learning" tracking, and saved rounds.
- Printable revision sheets: overview, sections, key terms, formulas, common mistakes and self-check questions.

**Accounts and limits**
- Register and sign in with a username and password. Passwords are hashed and every account only ever sees its own data.
- Guest mode needs no sign-up. Guest data is deleted after 12 hours or when the session ends.
- 50 AI messages per account per day, with a warning from 45. Guests get 10 per day. The count resets at midnight UTC.

## How it works

1. PDFs are read page by page with PyMuPDF.
2. The text is split into overlapping chunks (1000 characters, 200 overlap). Each chunk keeps its page number.
3. Chunks are embedded with `gemini-embedding-001` and stored in ChromaDB (cosine similarity).
4. A question is embedded and matched against the chunks of the documents you selected. Only your own documents are ever searched.
5. The best passages are sent to Gemini with strict instructions to answer from them. Each answer comes back with the passages it relied on.
6. Practice material is generated from your own passages in the same way, using structured output so the app can render quizzes, papers, cards and sheets reliably.

Gemini calls are retried when the service is busy and then fall back to a second model. If both are unavailable, the user sees a plain message and the daily message is not counted.

## Tech stack

| Part | Tools |
| --- | --- |
| Frontend | React 19, Vite, React Router, Axios, React Markdown |
| Backend | Python 3.13, FastAPI, SQLAlchemy, SQLite |
| AI and retrieval | Google Gemini API (generation and embeddings), ChromaDB |
| PDF processing | PyMuPDF |
| Hosting | Docker, Railway |

## Project structure

```
backend/
  app/
    main.py            API entry point, documents, health
    web.py             Serves the API and the built frontend together
    access.py          Current user lookup
    security.py        Password hashing, throttling
    quota.py           Daily message limits
    guests.py          Guest data cleanup
    routers/           auth, subjects, sessions, practice
    generation/        Answers, practice generators, marking, Gemini calls
    ingestion/         PDF reading and chunking
    embeddings/        Gemini embeddings
    storage/           ChromaDB storage and retrieval
  tests/
frontend/
  src/
    pages/             Home, Chat, Library, Subjects, Practice, Reader
    components/        Landing, Sidebar, quiz, paper, flashcard and sheet views
Dockerfile
log.md                 Change log
```

## Run it locally

You need Python 3.13, Node 22 and a Gemini API key.

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env`:

```env
GEMINI_API_KEY=your_api_key_here
AUTH_DISABLED=1
```

`AUTH_DISABLED=1` skips sign-in so you can work as a single local user. Leave it out to test accounts and guest mode.

```bash
uvicorn app.main:app --reload
```

The API runs at `http://localhost:8000`.

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

The app runs at `http://localhost:5173`.

## Configuration

All settings are environment variables. Only `GEMINI_API_KEY` is required.

| Variable | Default | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | none | Gemini API key |
| `GEMINI_GENERATION_MODEL` | `gemini-3.1-flash-lite` | Main generation model |
| `GEMINI_FALLBACK_MODEL` | `gemini-3.5-flash-lite` | Used when the main model is busy |
| `DATA_DIR` | `backend/` | Where the database, vectors and uploads are stored |
| `APP_USERS` | empty | Reserved accounts as `name:key,name2:key2`. Sign in with the name and the key as the password |
| `AUTH_DISABLED` | `0` | Set to `1` to skip sign-in (local development only) |
| `DAILY_LIMIT` | `50` | AI messages per account per day |
| `GUEST_LIMIT` | `10` | AI messages per guest network per day |
| `GUEST_HOURS` | `12` | How long guest data is kept |
| `MAX_DOCS` | `30` | Documents per account |
| `GUEST_DOCS` | `3` | Documents per guest |
| `TOKEN_DAYS` | `30` | How long a sign-in lasts |

## Tests

```bash
cd backend
GEMINI_API_KEY=test python3 -m pytest -q tests/test_accounts.py tests/test_isolation.py tests/test_plan_and_modes.py tests/test_study.py tests/test_upload_endpoint.py tests/test_generation_errors.py tests/test_flashcards_revision.py
```

The tests use stand-in Gemini responses, so they need no real key or network.

## Deploy

The repository builds into a single container: the Dockerfile builds the frontend and serves it from the same FastAPI server that hosts the API under `/api`.

On Railway:

1. Create a service from this repository. It picks up the Dockerfile and the `/api/health` health check.
2. Add a volume mounted at `/data` and set `DATA_DIR=/data`. Without it, uploads and accounts are lost on every deploy.
3. Set `GEMINI_API_KEY`.
4. Set `APP_USERS` to reserve your own username, for example `yourname:a-long-random-key`.
5. Generate a public domain, with the target port matching the container port (8000 by default).

Run a single server process. ChromaDB and SQLite are embedded and are not safe across multiple workers.

## Limits

- Only PDFs with selectable text are supported. Scanned pages are not read.
- Answers are only as good as the uploaded material. Check anything important against the cited page.
- Storage is small on the free hosting plan, so document counts are capped per account.

## Contributing

Each contributor works on their own branch and opens a pull request into `main`. Changes are recorded in `log.md`.