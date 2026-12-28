# Architecture Note
**Stack:** React + Vite + TypeScript frontend; FastAPI (Python) backend; SQLite. One deployable service: FastAPI serves `/api/*` and the built frontend, so reviewers get one URL and no CORS/hosting split.

**Data model (3 tables):** `users(email, name)`, `documents(id, title, content_html, owner_email, timestamps)`, `shares(document_id, email, role view|edit)`. Access is resolved server-side on every request: owner > edit > view > 403. The UI distinction (owned vs shared, view-only disabled editor) mirrors server rules, never replaces them.

**Editing:** `contentEditable` + `document.execCommand` for bold/italic/underline/headings/lists. Chosen over a heavy editor library to keep scope/bundle small; content is stored as HTML and **sanitized server-side** with an allowlist (script/style/iframe and all attributes stripped) to prevent stored XSS from shared documents.

**Upload:** `.txt/.md` decoded as UTF-8 and escaped into paragraphs; `.docx` parsed with stdlib `zipfile` + XML (no extra dependency), extracting paragraph text. 2 MB cap, extension allowlist, clear 413/415/422 errors.

**Priorities:** working end-to-end slice (create→edit→save→share→switch user→edit as collaborator) over Google-Docs breadth. Cut: real-time OT/CRDT, comments, history, real auth — each is a large surface; seeded users demonstrate the sharing logic honestly. Known limits: ephemeral SQLite on free hosting, `execCommand` is deprecated but universally supported, no autosave (explicit Save with status).
