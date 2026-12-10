# RAG-SLCM

An AI-powered study assistant that uses Retrieval-Augmented Generation (RAG) to answer questions based on uploaded academic materials.

Live link: slcm.freedev.app

## Features

- Upload and process PDF lecture materials.
- Generate embeddings and store document chunks using ChromaDB.
- Ask questions grounded in uploaded documents.
- Retrieve relevant passages using semantic search.
- Generate answers with source references.
- Manage uploaded documents and filter queries by selected documents.

## Tech Stack

**Frontend:** React, Vite, Axios

**Backend:** Python, FastAPI

**AI & RAG:** Google Gemini API, Gemini Embeddings, ChromaDB

**PDF Processing:** PyMuPDF

## Setup

### Backend

```bash
cd backend
pip install -r requirements.txt
```

Create a `.env` file in the `backend/` directory:

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_GENERATION_MODEL=gemini-3.1-flash-lite
```

Start the backend:

```bash
uvicorn app.main:app --reload
```

### Frontend

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

The frontend runs at `http://localhost:5173` and the backend at `http://localhost:8000`.

## Project Status

Currently under development. More study and assessment features are planned.
## Accounts and private workspaces

Create an account on the login screen (unique, case-insensitive ID; password of
10–128 characters). Accounts, salted scrypt password hashes, expiring sessions,
resource ownership, and saved chats/workspace settings are stored in
`backend/accounts.sqlite3`. PDFs and embeddings remain in their existing storage,
with access authorized against the account database on every resource request.
Back up all three stores together. Never expose the uploads or database folders
as public static files.

Previously uploaded PDFs/course plans and browser-only chats have no verified
owner and are not automatically assigned to new accounts. Existing data is kept,
but users must re-upload their PDFs after signing in. Old browser storage is no
longer loaded or used for new chats.

The frontend uses `/api` on its own origin; Vite proxies this to port 8000 during
development. In deployment, configure the web server to proxy `/api/*` to the
backend with `/api` removed. Serve over HTTPS and set `COOKIE_SECURE=true` in the
backend environment. Set `ALLOWED_ORIGINS` to your exact frontend origin(s), comma
separated. `AUTH_DB_PATH` can override the SQLite file location. Restart the
backend and Vite after updating configuration. Login/register are limited to 20
attempts per client address per five minutes; configure trusted proxy handling
appropriately when deployed behind a reverse proxy.

Sessions expire after seven days and are revoked on logout. Every browser write
request includes `X-Requested-With: RAG-SLCM` for CSRF protection. Resource IDs and
client-supplied user IDs never grant access. Saved chats are read and written only
under the server-authenticated account. Concurrent tabs use last-save-wins for
each workspace field.

Run the isolated regression suites from `backend`:

```bash
python -m unittest discover -s tests -p 'test_auth.py' -v
python -m unittest discover -s tests -p 'test_upload_endpoint.py' -v
python -m unittest discover -s tests -p 'test_study.py' -v
```
