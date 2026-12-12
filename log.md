# Website Change Log — RAG-SLCM

All timestamps are in local time (`+05:30`). This log records the changes made to diagnose and fix startup, crash, and functional issues in the RAG-SLCM website and backend, along with why each change was necessary and its impact on site stability.

---

## Summary Matrix

| Timestamp (`+05:30`) | Area | Impact Classification | Files Changed |
|---|---|---|---|
| `2026-12-07T01:06:23+05:30` | Workspace Tooling | Non-runtime (Tooling) | `.agents/skills/gravitas/` |
| `2026-12-07T01:12:11+05:30` – `01:13:06+05:30` | Frontend Dev/Build | **Hard Crash** (Vite failed to start) | `frontend/node_modules/`, `frontend/package-lock.json` |
| `2026-12-07T01:37:41+05:30` – `01:38:30+05:30` | PDF Upload Pipeline (Backend + Frontend) | **Abnormal Functioning / 500 Errors** | `backend/app/main.py`, `backend/app/ingestion/pdf_loader.py`, `backend/app/embeddings/embedder.py`, `backend/app/storage/chroma_store.py`, `frontend/src/App.jsx`, `backend/tests/test_upload_endpoint.py` |
| `2026-12-07T01:42:35+05:30` | Backend Startup (`uvicorn`) | **Hard Crash** (Backend crashed on boot) | `backend/app/main.py`, `backend/tests/test_storage.py`, `backend/tests/test_upload_endpoint.py` |
| `2026-12-07T01:54:17+05:30` – `2026-12-07T01:54:28+05:30` | Study Workspace Redesign | **Visual redesign** | `frontend/src/App.jsx`, `frontend/src/App.css`, `frontend/index.html`, `frontend/src/index.css` |
| `2026-12-07T02:02:27+05:30` – `2026-12-07T02:05:10+05:30` | Grounded Study Tools, Subjects and Progress | **Feature addition** | `frontend/src/App.jsx`, `frontend/src/App.css`, `backend/app/main.py`, `frontend/src/api.js`, `backend/app/generation/answer_generator.py`, `frontend/src/Study.jsx`, `frontend/src/useSaved.js`, `backend/tests/test_study.py` |
| `2026-12-07T02:28:15+05:30` – `2026-12-07T02:29:07+05:30` | Subject Navigation, Source Panel and Activity Launch | **Workflow change** | `frontend/src/App.jsx`, `frontend/src/App.css` |
| `2026-12-07T02:32:39+05:30` – `2026-12-07T02:32:43+05:30` | Subject Renaming | **Feature addition** | `frontend/src/App.jsx` |
| `2026-12-07T02:36:42+05:30` – `2026-12-07T02:36:45+05:30` | Subject History Disclosure | **Navigation change** | `frontend/src/App.jsx` |
| `2026-12-07T02:38:45+05:30` – `2026-12-07T02:38:53+05:30` | Resizable and Collapsible Sidebars | **Layout change** | `frontend/src/App.jsx`, `frontend/src/App.css` |
| `2026-12-07T02:58:29+05:30` – `2026-12-07T02:59:03+05:30` | Course Plan PDFs, Source Actions and Composer Guidance | **Feature and workflow change** | `frontend/src/App.jsx`, `frontend/src/App.css`, `backend/app/main.py`, `frontend/src/api.js`, `frontend/src/Study.jsx`, `frontend/src/Modes.jsx` |
| `2026-12-07T03:08:57+05:30` – `2026-12-07T03:09:06+05:30` | Tabbed Reader and Corrected Sidebar Controls | **Interaction fix** | `frontend/src/App.jsx`, `frontend/src/App.css` |
| `2026-12-07T03:15:44+05:30` – `2026-12-07T03:15:53+05:30` | Subject Click Behavior and Confirmed Deletion | **Interaction fix and destructive action safeguards** | `frontend/src/App.jsx`, `frontend/src/App.css`, `backend/app/main.py`, `frontend/src/api.js` |
| `2026-12-07T03:18:50+05:30` | Documentation | Non-runtime (Logging) | `log.md` |
| `2026-12-08T19:00:00+05:30` | Study Modes in Chat, Course Plan Checklist and Upload Progress | **Feature addition** | `backend/app/models.py`, `backend/app/routers/subjects.py`, `backend/app/routers/sessions.py`, `backend/app/generation/answer_generator.py`, `backend/tests/test_plan_and_modes.py`, `frontend/src/api.js`, `frontend/src/components/UploadBox.jsx`, `frontend/src/components/CoursePlan.jsx`, `frontend/src/pages/Chat.jsx`, `frontend/src/pages/SubjectDetail.jsx`, `frontend/src/App.css` |
| `2026-12-09T03:00:00+05:30` | Deployment Preparation | **Configuration and feature addition** | `backend/app/config.py`, `backend/app/security.py`, `backend/app/web.py`, `backend/app/main.py`, `backend/app/db.py`, `backend/app/storage/chroma_store.py`, `backend/app/routers/practice.py`, `backend/app/routers/subjects.py`, `backend/requirements.txt`, `frontend/src/api.js`, `frontend/src/AppProvider.jsx`, `frontend/src/App.jsx`, `frontend/src/App.css`, `frontend/src/components/Login.jsx`, `Dockerfile`, `.dockerignore`, `railway.json` |
---

## Detailed Chronological Entries

### 1. Installed Gravitas Core Skill
- **Timestamp:** `2026-12-07T01:06:23+05:30`
- **Impact Classification:** Non-runtime (did not cause the website to crash or malfunction).
- **Files Changed:** `.agents/skills/gravitas/` (`SKILL.md`, `agents/`, `references/`, `resources/`, `scripts/`, `PROMPT-TEMPLATE.md`, `SESSION_FAILURES.md`).
- **What Changed:** Installed the Gravitas Core skill from `https://github.com/udaysharmadev/Gravitas.git` into the workspace skills directory and verified it via `python3 .agents/skills/gravitas/scripts/doctor.py`.
- **Why & Necessity:** Requested to enable the `/gravitas` structured engineering and verification workflow for debugging and fixing issues in this repository.

---

### 2. Reinstalled Corrupted Frontend Dependencies (`npm ci`)
- **Timestamp:** `2026-12-07T01:12:11+05:30` – `2026-12-07T01:13:06+05:30`
- **Impact Classification:** **Hard Crash** — the frontend site could not start or build at all.
- **Files Changed:** `frontend/node_modules/` (reinstalled cleanly via `npm ci`), `frontend/package-lock.json` (4 `"peer": true` entries removed by `npm ci`).
- **What Changed:**
  - Removed and cleanly reinstalled all 151 frontend packages with Node `v24.18.0`.
  - Diagnosed a system symlink defect (`/usr/local/bin/node -> /home/indubrata/.nvm/versions/node/v24.18.0/bin/npx`) that caused `node`/`npm` invocations to recurse infinitely unless nvm's `bin` directory appeared earlier in `PATH`.
- **Why & Necessity:**
  - Native binaries inside `frontend/node_modules` were truncated on disk (`@rolldown/binding-linux-x64-gnu/rolldown-binding.linux-x64-gnu.node` was 8.2 MB instead of ~22.3 MB, along with truncated `rolldown-binding.linux-x64-musl.node` and `oxlint.linux-x64-musl.node`).
  - Whenever `npm run dev` or `npm run build` executed, Vite crashed immediately with `Bus error (core dumped)` (`SIGBUS`, exit code `135`). Without reinstalling clean native binaries, the React website could not be served or built.
- **Verification:** `vite --version` (`vite/8.4.1 linux-x64 node-v24.18.0`), `npm run build` (`✓ built in 181ms`), `npm run lint` (`0 errors`), and `npm run dev` (`VITE v8.4.1 ready in 120 ms` on `http://localhost:5173/`).

---

### 3. Hardened PDF Upload Pipeline & Error Reporting
- **Timestamp:** `2026-12-07T01:37:41+05:30` – `2026-12-07T01:38:30+05:30`
- **Impact Classification:** **Abnormal Functioning** (silent CORS blocks, unhandled `500` errors on valid/edge-case PDFs, leaked upload files, missing retry resilience, and misleading UI error messages).
- **Files Changed:**
  - `backend/app/main.py`
  - `backend/app/ingestion/pdf_loader.py`
  - `backend/app/embeddings/embedder.py`
  - `backend/app/storage/chroma_store.py`
  - `frontend/src/App.jsx`
  - `backend/tests/test_upload_endpoint.py` (new)
- **What Changed:**
  1. **`backend/app/main.py`:**
     - Expanded `CORSMiddleware` to allow `http://localhost:5173`, `http://127.0.0.1:5173`, and `allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"`.
     - Normalized Windows-style backslashes in uploaded filenames before taking basename (`replace("\\", "/")`).
     - Added an explicit `422` guard when `split_pages(pages)` produces zero chunks, mapped `PDFProcessingError` to HTTP `422`, and deleted `file_path` in error handlers (`file_path.unlink(missing_ok=True)`) whenever processing fails after writing to disk.
  2. **`backend/app/ingestion/pdf_loader.py`:**
     - Added `PDFProcessingError`, explicitly checked `pdf.needs_pass` to reject password-protected PDFs with a clear message, and wrapped `pymupdf.open`/extraction exceptions in `PDFProcessingError`.
  3. **`backend/app/embeddings/embedder.py`:**
     - Changed `load_dotenv()` to explicitly load `backend/.env` (`Path(__file__).resolve().parents[2] / ".env"`).
     - Added `_embed_batch_with_retry` with exponential backoff (`MAX_EMBED_RETRIES = 3`) for transient Gemini API errors (`429`, `500`, `502`, `503`, `504`) and `OSError`/`TimeoutError`, set `batch_size = 20`, and validated returned embedding counts.
  4. **`backend/app/storage/chroma_store.py`:**
     - Returned `0` early on empty chunk lists and batched `collection.upsert(...)` in slices of `CHROMA_BATCH_SIZE = 500`.
  5. **`frontend/src/App.jsx`:**
     - Updated `handleUpload` and `loadDocuments` error handling to distinguish an unreachable backend (`err.request` → `"Cannot reach the backend server (http://localhost:8000). Make sure the backend is running."`) from server-returned validation errors (`err.response?.data?.detail`), and resolved an `oxlint` unused-variable warning.
  6. **`backend/tests/test_upload_endpoint.py`:**
     - Added 7 isolated `unittest` cases covering valid upload + delete cleanup, non-PDF/empty rejections, scanned/corrupt/encrypted PDF cleanup, empty chunks/embed failure cleanup, `localhost`/`127.0.0.1` CORS preflight, retry/fail-fast embedding logic, and batched ChromaDB upserts.
- **Why & Necessity:**
  - Opening the frontend via `127.0.0.1` or any fallback Vite port (e.g., `5174`) previously caused browser CORS failures on upload.
  - Starting the backend outside `backend/` failed to locate `backend/.env` (`GEMINI_API_KEY`).
  - Large multi-page PDFs could fail mid-upload on transient Gemini `429`/5xx rate limits or ChromaDB batch limits, while empty/corrupt/encrypted PDFs triggered `500` errors or left orphaned files in `backend/uploads/`.
  - The frontend hid connectivity failures behind a generic `"Document upload failed."` banner, making backend outages look like upload bugs.
- **Verification:** Frontend `oxlint` (`0 warnings and 0 errors`), `vite build` (`✓ built in 145ms`), `unittest` (`7/7` tests passed), and live end-to-end `TestClient` upload + delete against `gemini-embedding-001` (`200 OK`).

---

### 4. Fixed Backend Startup Crash (`CXXABI_1.3.15` / `libstdc++.so.6` Mismatch)
- **Timestamp:** `2026-12-07T01:42:35+05:30`
- **Impact Classification:** **Hard Crash** — the backend API crashed immediately on startup (`Process SpawnProcess-1` died during `uvicorn app.main:app --reload`), preventing the website from loading documents, uploading PDFs, or answering questions.
- **Files Changed:**
  - `backend/app/main.py`
  - `backend/tests/test_storage.py`
  - `backend/tests/test_upload_endpoint.py`
- **What Changed:**
  - Moved `from app.storage.chroma_store import (...)` (which imports `chromadb` → `grpc`) ahead of `from app.ingestion.pdf_loader import ...` (which imports `pymupdf`) in `backend/app/main.py` (with a comment explaining the constraint) and reordered imports consistently in `backend/tests/test_storage.py` and `backend/tests/test_upload_endpoint.py`.
- **Why & Necessity:**
  - When `pymupdf` (a pip wheel) was imported first, it loaded the older system `/lib/x86_64-linux-gnu/libstdc++.so.6` into the process dynamic linker cache.
  - When `chromadb` subsequently loaded `grpc._cython.cygrpc` → `libgrpc.so.56`, the process failed with `ImportError: /lib/x86_64-linux-gnu/libstdc++.so.6: version 'CXXABI_1.3.15' not found` because `libgrpc.so.56` requires miniconda's newer `libstdc++.so.6.0.34`.
  - Importing `chroma_store` (`chromadb`) before `pymupdf` allows `libgrpc.so.56` to bind miniconda's `libstdc++.so.6` first without requiring `LD_LIBRARY_PATH` workarounds in the user's terminal.
- **Verification (without `LD_LIBRARY_PATH`):**
  - `python -m py_compile app/main.py tests/test_storage.py tests/test_upload_endpoint.py` → exit `0`.
  - `python -m unittest tests/test_upload_endpoint.py -v` → `Ran 7 tests in 0.310s`, `OK`.
  - `uvicorn app.main:app --reload --port 8001` → `Application startup complete.` cleanly with no `ImportError`.


## Study Assistant Changes — 7 December 2026

These entries cover the feature work referenced in the preceding workspace note. Timestamps use the first recorded edit and the end of each chat task, including verification, in local time (`+05:30`).

---

### 5. Study Workspace Redesign
- **Timestamp:** `2026-12-07T01:54:17+05:30` – `2026-12-07T01:54:28+05:30`
- **Impact Classification:** **Visual redesign**
- **Files Changed:**
  - `frontend/src/App.jsx`
  - `frontend/src/App.css`
  - `frontend/index.html`
  - `frontend/src/index.css`
- **What Changed:**
  - Applied a cream and green palette, serif headings and an open-book illustration. Removed decorative sparkles, repeated headings, generic onboarding text, the static readiness message and the default favicon. Updated the page title and composer.
- **Why & Necessity:**
  - Moved PDF upload into the library and adjusted the responsive layout so tablet users could still upload documents. Entry 7 records the subsequent move to the right panel.
- **Verification:** Frontend lint and production build passed.

---

### 6. Grounded Study Tools, Subjects and Progress
- **Timestamp:** `2026-12-07T02:02:27+05:30` – `2026-12-07T02:05:10+05:30`
- **Impact Classification:** **Feature addition**
- **Files Changed:**
  - `frontend/src/App.jsx`
  - `frontend/src/App.css`
  - `backend/app/main.py`
  - `frontend/src/api.js`
  - `backend/app/generation/answer_generator.py`
  - `frontend/src/Study.jsx`
  - `frontend/src/useSaved.js`
  - `backend/tests/test_study.py`
- **What Changed:**
  - Added an original-PDF endpoint, page-linked citations, a split reader, transfer percentages and extraction/indexing status. Added structured study responses using retrieved passages and recent chat context. Missing evidence, unknown passage IDs or unmatched quotations trigger an insufficient-evidence response.
  - Added Tutor, Quiz, Flashcards, Mock exam, Revision sheet, Concept map and Socratic modes with three explanation depths. Included answer reveals, hints, exam marking guides, concept relationships, card ratings and scheduled reviews.
  - Added subject folders, saved chats, a separate syllabus checklist per subject, completion percentages and topic shortcuts. Browser storage retains subject assignments, sessions, plans and review schedules.
- **Why & Necessity:**
  - Students can check supporting passages, resume study sessions and track syllabus coverage separately from recall. Quote matching verifies text presence, not whether a conclusion follows from it.
- **Verification:** Frontend lint and production build passed. Seven upload tests and three study tests passed. The study checks covered valid and invented quotes, original PDF access and missing evidence across modes. Generation was mocked.

---

### 7. Subject Navigation, Source Panel and Activity Launch
- **Timestamp:** `2026-12-07T02:28:15+05:30` – `2026-12-07T02:29:07+05:30`
- **Impact Classification:** **Workflow change**
- **Files Changed:**
  - `frontend/src/App.jsx`
  - `frontend/src/App.css`
- **What Changed:**
  - Replaced the subject selector and separate history control with vertical subject rows, nested chats, expansion controls and hover actions. Added multi-PDF upload during subject creation and later uploads from the right panel.
  - Removed source checkboxes and the selection count. All active-subject PDFs became eligible for retrieval. Clicking a filename opens the reader.
  - Moved mode and explanation controls into the composer. Quiz and Flashcards ask for a portion and submit a generated request in a fresh subject chat, displaying the activity inline.
- **Why & Necessity:**
  - Keeps each subject’s history and source material together and prevents earlier chat context from steering a new quiz or deck.
- **Verification:** Frontend lint and production build passed. Inspected the three-panel workspace in the running browser. Live activity generation was not exercised.

---

### 8. Subject Renaming
- **Timestamp:** `2026-12-07T02:32:39+05:30` – `2026-12-07T02:32:43+05:30`
- **Impact Classification:** **Feature addition**
- **Files Changed:**
  - `frontend/src/App.jsx`
- **What Changed:**
  - Added a hover pencil, rename dialog, blank and duplicate name checks, persistent display labels and stable identifiers for new subjects. General can also be renamed.
- **Why & Necessity:**
  - Changing a label preserves linked PDFs, chats, plans and review schedules.
- **Verification:** Frontend lint and production build passed.

---

### 9. Subject History Disclosure
- **Timestamp:** `2026-12-07T02:36:42+05:30` – `2026-12-07T02:36:45+05:30`
- **Impact Classification:** **Navigation change**
- **Files Changed:**
  - `frontend/src/App.jsx`
- **What Changed:**
  - Removed the separate arrow and put the expanded state on the subject name. Clicking the current subject toggled its chat list. Entry 13 covers the later fix for inactive subjects.
- **Why & Necessity:**
  - Reduced visual clutter while keeping the active conversation open during history collapse.
- **Verification:** Frontend lint and production build passed.

---

### 10. Resizable and Collapsible Sidebars
- **Timestamp:** `2026-12-07T02:38:45+05:30` – `2026-12-07T02:38:53+05:30`
- **Impact Classification:** **Layout change**
- **Files Changed:**
  - `frontend/src/App.jsx`
  - `frontend/src/App.css`
- **What Changed:**
  - Truncated long subject names with an ellipsis and exposed full names on hover. Added independent collapse controls, draggable desktop dividers, keyboard resizing and saved panel settings, including a separate PDF reading width.
- **Why & Necessity:**
  - Keeps long names on one line and lets students allocate space between chat, navigation and reading.
- **Verification:** Frontend lint and production build passed.

---

### 11. Course Plan PDFs, Source Actions and Composer Guidance
- **Timestamp:** `2026-12-07T02:58:29+05:30` – `2026-12-07T02:59:03+05:30`
- **Impact Classification:** **Feature and workflow change**
- **Files Changed:**
  - `frontend/src/App.jsx`
  - `frontend/src/App.css`
  - `backend/app/main.py`
  - `frontend/src/api.js`
  - `frontend/src/Study.jsx`
  - `frontend/src/Modes.jsx`
- **What Changed:**
  - Moved Course plan and Review to the right panel with clickable headings. Added a separate single-PDF plan upload and read endpoint, latest-version guidance, replacement confirmation and validation before replacing the stored file. Extracted lines populate an editable checklist that retains completion for matching topics when saved.
  - Replaced per-file subject selectors with a right-click menu and the large upload area with a plus beside Sources. Replaced panel icons with text toggles, initially mapped to opposite panels and corrected in entry 12.
  - Added hover and keyboard descriptions for study modes, Mode and Level labels and an arrow send button.
- **Why & Necessity:**
  - Keeps course plans separate from study sources, protects existing plans from invalid replacements and reduces repeated controls.
- **Verification:** Frontend lint and production build passed. Temporary PDF checks verified extraction, replacement, rejection of invalid uploads, preservation of the previous file and one stored plan per key.

---

### 12. Tabbed Reader and Corrected Sidebar Controls
- **Timestamp:** `2026-12-07T03:08:57+05:30` – `2026-12-07T03:09:06+05:30`
- **Impact Classification:** **Interaction fix**
- **Files Changed:**
  - `frontend/src/App.jsx`
  - `frontend/src/App.css`
- **What Changed:**
  - Mapped RAG-SLCM to the left panel and Sources to the right. Renamed Level to Explanation depth. Limited the initial PDF context menu to Read PDF and Move to, with other subjects revealed on demand.
  - Added closable PDF tabs, an All PDFs view and retained reader frames while switching tabs. Cleared tabs on subject changes and closed affected tabs when moving, deleting or replacing documents.
- **Why & Necessity:**
  - Students can switch readings and return to the source list without closing other PDFs or losing the panel toggle.
- **Verification:** Frontend lint and production build passed. Browser tab interactions were not verified.

---

### 13. Subject Click Behavior and Confirmed Deletion
- **Timestamp:** `2026-12-07T03:15:44+05:30` – `2026-12-07T03:15:53+05:30`
- **Impact Classification:** **Interaction fix and destructive action safeguards**
- **Files Changed:**
  - `frontend/src/App.jsx`
  - `frontend/src/App.css`
  - `backend/app/main.py`
  - `frontend/src/api.js`
- **What Changed:**
  - Removed subject switching and new-chat creation from subject-name clicks. Names now toggle history only. Removed persistent mouse-focus visibility for rename and new-chat actions while retaining keyboard focus access.
  - Added right-click Delete subject, a refreshed source check and confirmation with the PDF count. Deletion removes linked PDFs and their indexed chunks, the course-plan PDF, saved chats, topic progress, review cards and subject metadata. Added a course-plan deletion endpoint and a fresh General workspace when the last subject is removed.
- **Why & Necessity:**
  - Prevents accidental chat creation and warns before permanent removal. Source deletions run sequentially, so an interrupted request can leave a partial deletion and displays a retry warning.
- **Verification:** Frontend lint and production build passed. Backend syntax compilation passed. No existing subject was deleted during verification.
### 14. Study Modes in Chat, Course Plan Checklist and Upload Progress
- **Timestamp:** `2026-12-08T19:00:00+05:30`
- **Impact Classification:** **Feature addition**
- **Files Changed:**
  - `backend/app/models.py`
  - `backend/app/routers/subjects.py`
  - `backend/app/routers/sessions.py`
  - `backend/app/generation/answer_generator.py`
  - `backend/tests/test_plan_and_modes.py`
  - `frontend/src/api.js`
  - `frontend/src/components/UploadBox.jsx`
  - `frontend/src/components/CoursePlan.jsx`
  - `frontend/src/pages/Chat.jsx`
  - `frontend/src/pages/SubjectDetail.jsx`
  - `frontend/src/App.css`
- **What Changed:**
  - Added a mode and level picker to the chat composer. Selecting a study mode (Tutor, Quiz, Flashcards, Mock exam, Revision sheet, Concept map, Socratic) sends the question through the grounded study generator and saves the result as a normal chat message with its sources.
  - Added a `plan_items` table and plan endpoints under `/subjects/{id}/plan`. The course plan PDF is stored by the existing `/course-plans/{id}` endpoints, keyed by the subject id, and the checklist and its ticks are now stored in the database instead of the browser. Deleting a subject removes its plan items and PDF.
  - Added a Course plan section to the subject page with upload, replace, view PDF, remove and a done count.
  - The upload box now shows the live processing stage.
  - Removed the unused `askStudy` and `deletePlan` helpers from `api.js`.
- **Why & Necessity:**
  - Brings the study modes, course plan and upload progress from the Indubrata branch into the routed UI, with saved chats and subject-based storage, without changing the existing look.
- **Verification:** Backend tests for plans, study formatting and mode requests passed with the existing study and upload tests (15 total). Frontend production build passed. Browser interaction and live model output were not verified.
### 15. Deployment Preparation
- **Timestamp:** `2026-12-09T03:00:00+05:30`
- **Impact Classification:** **Configuration and feature addition**
- **Files Changed:**
  - `backend/app/config.py`, `backend/app/security.py`, `backend/app/web.py`
  - `backend/app/main.py`, `backend/app/db.py`, `backend/app/storage/chroma_store.py`
  - `backend/app/routers/practice.py`, `backend/app/routers/subjects.py`, `backend/requirements.txt`
  - `frontend/src/api.js`, `frontend/src/AppProvider.jsx`, `frontend/src/App.jsx`, `frontend/src/App.css`
  - `frontend/src/components/Login.jsx`
  - `Dockerfile`, `.dockerignore`, `railway.json`
- **What Changed:**
  - Added a `DATA_DIR` setting so the SQLite database, ChromaDB data and uploads live in one folder. It defaults to `backend/`, so local development is unchanged.
  - Added a production entry point that serves the built frontend and mounts the API under `/api`, so one container runs the whole app.
  - Added an optional access key (`APP_PASSWORD`). When set, API requests need an `X-Access-Key` header or a `?key=` query, and the frontend shows an access screen after a 401. `/health` stays open.
  - The frontend now calls `/api` in production builds and localhost in development.
  - Added a Dockerfile, `.dockerignore` and Railway config, and pinned the backend dependencies.
- **Why & Necessity:**
  - Allows the app to be deployed as a single service with a persistent volume, and keeps a public deployment from being open to anyone with the URL.
- **Verification:** Backend tests passed (15). Frontend production build passed. The combined server was run locally with a password and a separate data folder: the app, deep links and health check loaded, the API returned 401 without the key and 200 with it, and all data was written to the data folder. The Docker image and the Railway deploy itself were not run.
### 17. Accounts, guest mode, daily quota and retro redesign
- **Timestamp:** 2026-12-10
- **Impact Classification:** Feature, Security, Backend + Frontend
- **Files Changed:** backend/app/{access,config,models,security,main,quota,guests}.py, backend/app/routers/{auth,sessions,practice}.py, backend/tests/{conftest,test_isolation,test_accounts}.py, backend/.env.example, frontend/package.json, package-lock.json, src/{api.js,App.jsx,AppProvider.jsx,main.jsx,App.css,index.css}, src/components/{Landing,Plate,UsageGauge,UsageNote,Sidebar,Logo,BookStack,QuizView}.jsx, src/pages/{Chat,Practice}.jsx, public/favicon.svg; Login.jsx removed
- **What Changed:** Registration and login with scrypt-hashed passwords and hashed expiring tokens. Guest sessions that are wiped after 12 hours or on exit. Per-user daily AI quota of 50 with a warning at 45 and a hard block at 50, refunded on failure. Document caps. Landing, sign-in and register screens, usage gauge, and a full visual restyle with self-hosted fonts.
- **Why & Necessity:** The app is public, so users need their own private accounts. Gemini spend needed a per-user cap.
- **Verification:** 41 backend tests, including account, guest, quota and isolation cases. Frontend builds. Screens checked in a browser.
### 18. Flashcards, revision sheets and Gemini error handling
- **Timestamp:** 2026-12-10
- **Impact Classification:** Feature, Reliability, Backend + Frontend
- **Files Changed:** backend/app/generation/{core,errors,answer_generator,practice,grading}.py, backend/app/{main}.py, backend/app/routers/{practice,sessions}.py, backend/tests/{test_generation_errors,test_flashcards_revision,test_study}.py, backend/.env.example, frontend/src/components/{FlashcardsView,SheetView}.jsx, frontend/src/pages/{Practice,Assessment,SubjectDetail}.jsx, frontend/src/{api.js,utils.js,App.css}
- **What Changed:** New flashcard and revision sheet generators with endpoints, a flip-card study view with progress saved as rounds, and a structured printable revision sheet. All Gemini calls now retry transient failures, fall back to a second model, and return a plain busy message instead of the raw error. Daily quota is refunded on failure.
- **Why & Necessity:** Flashcards and revision sheets were removed from chat and needed their own home. A 503 from Gemini exposed raw API text to users.
- **Verification:** 56 backend tests, including retry, fallback and refund cases. Frontend builds. Both viewers checked in a browser.
### 19. Maths rendering and course plan cleanup
- **Timestamp:** 2026-12-11
- **Impact Classification:** Fix, Backend + Frontend
- **Files Changed:** backend/app/ingestion/plan.py, backend/app/main.py, backend/app/generation/{core,answer_generator,practice}.py, backend/tests/test_course_plan_filter.py, frontend/package.json, package-lock.json, src/components/{Rich,QuizView,PaperView,FlashcardsView,SheetView}.jsx, src/pages/Chat.jsx, src/App.css
- **What Changed:** Maths and scientific expressions now render with KaTeX in chat, quizzes, papers, flashcards and revision sheets, and the prompts ask for LaTeX. Course plan extraction now drops page numbers, repeated headers and footers, generic headings and course metadata, and joins wrapped lines.
- **Why & Necessity:** Expressions showed as raw text such as $\eta$, and uploaded course plans filled the checklist with page numbers and headings.
- **Verification:** 60 backend tests including new filter and prompt tests. Frontend builds. KaTeX output checked for inline, display and invalid LaTeX.
### 20. Course plan topic extraction and per-topic removal
- **Timestamp:** 2026-12-11
- **Impact Classification:** Fix, Backend + Frontend
- **Files Changed:** backend/app/generation/plan_topics.py, backend/app/ingestion/plan.py, backend/app/main.py, backend/app/routers/subjects.py, backend/tests/test_course_plan_filter.py, frontend/src/{api.js,App.css}, frontend/src/components/CoursePlan.jsx
- **What Changed:** Uploaded course plans are now read by the model, which returns only study topics, checked against the PDF text. The rule-based filter is the fallback and now reads only the lesson plan and self-directed learning sections. Each topic can be removed individually.
- **Why & Necessity:** Real syllabus PDFs mix headings, assessment tables, faculty initials and book lists with the topics, so rules alone left junk in the checklist.
- **Verification:** 64 backend tests including new extraction, fallback and delete cases. Frontend builds.
### 21. Tutor and Socratic modes reworked
- **Timestamp:** 2026-12-11
- **Impact Classification:** Improvement, Backend + Frontend
- **Files Changed:** backend/app/generation/modes.py, backend/app/routers/sessions.py, backend/tests/{test_modes,test_plan_and_modes}.py, frontend/src/{utils.js,App.css}, frontend/src/pages/Chat.jsx
- **What Changed:** Socratic mode now asks one question per turn, reacts to whether the previous answer was correct, partial or wrong, and keeps the hint in a collapsed dropdown with a check that stops it giving the answer away. Tutor mode now explains in plain words with key terms, a worked example, common mistakes and a practice question whose answer is hidden until opened.
- **Why & Necessity:** Socratic mode gave the answer in its hint, and Tutor produced generic sectioned output.
- **Verification:** 76 backend tests including new mode, leak guard and history cases. Frontend builds.
### 22. Socratic mode: grounding fix and teaching when stuck
- **Timestamp:** 2026-12-11
- **Impact Classification:** Fix, Backend + Frontend
- **Files Changed:** backend/app/generation/modes.py, backend/tests/test_modes.py, frontend/src/utils.js
- **What Changed:** Socratic turns are no longer rejected when the model's supporting quote differs slightly from the passage; quotes are compared loosely and fall back to the passage itself. The mode now explains the answer when the student says they are unsure or misses twice in a row, using a hidden counter stored with the message.
- **Why & Necessity:** Correct answers were sometimes met with "not enough evidence", and a stuck student got more questions instead of an explanation.
- **Verification:** 79 backend tests including miss counting, forced explanation and quote matching cases. Frontend builds.
### 23. Concept maps
- **Timestamp:** 2026-12-11
- **Impact Classification:** Feature, Backend + Frontend
- **Files Changed:** backend/app/generation/practice.py, backend/app/routers/practice.py, backend/tests/test_concept_map.py, frontend/src/{mapLayout.js,api.js,utils.js,App.css}, frontend/src/components/ConceptMapView.jsx, frontend/src/pages/{Practice,Assessment}.jsx
- **What Changed:** New concept map option in Practice. The model returns a validated graph of concepts and labelled links, and the browser draws it as an SVG with a layered left-to-right layout, curved links, dashed arcs for cross-links, zoom, print and a detail panel with page links. Maps are saved with other practice sets and count as one daily message.
- **Why & Necessity:** Concept maps help revision, and drawing the graph in the browser keeps them free to run, with no image generation.
- **Verification:** 87 backend tests including graph clean-up, quota and refund cases. Frontend builds. Layout checked in a browser with 12 and 24 concept maps and at phone width.
### 24. Upload reliability under embedding limits
- **Timestamp:** 2026-12-12
- **Impact Classification:** Fix, Reliability, Backend
- **Files Changed:** backend/app/embeddings/{embedder,limits}.py, backend/app/ingestion/chunker.py, backend/app/generation/errors.py, backend/app/main.py, backend/tests/{test_embedding_limits,test_upload_endpoint,conftest}.py, backend/.env.example, .gitignore
- **What Changed:** Embedding requests are now paced under the free-tier per-minute limits and wait out rate limits instead of failing after a few seconds. Short slides are packed into shared passages, repeated footers and duplicates are dropped, and uploads are refused before any spending when they are too big or the daily allowance is short. Progress shows passage counts and error messages are clearer.
- **Why & Necessity:** Even moderate PDFs failed with a busy error because uploads hit the per-minute and daily embedding limits, which are shared by all users of the key.
- **Verification:** 110 backend tests including pacing, budget, chunk packing and upload failure cases.