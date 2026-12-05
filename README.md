# RAG-SLCM

An AI-powered study assistant that uses Retrieval-Augmented Generation (RAG) to answer questions based on uploaded academic materials.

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