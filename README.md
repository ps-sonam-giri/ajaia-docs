# Ajaia Docs — Collaborative Document Editor
By Sonam Giri, AI Data Engineer Intern. Lightweight Google-Docs-inspired editor built for the Ajaia AI-Native Full Stack assignment.

**Live URL:** _to be added after deploy_ · **Demo users (no password):** `sonam@demo`, `reviewer@demo`, `teammate@demo` — switch user in the sidebar to demonstrate sharing.

## Features
- Create, rename, edit, save, reopen documents; rich text: bold, italic, underline, H1/H2, bulleted/numbered lists
- Upload `.txt`, `.md`, `.docx` (max 2 MB) → converted to a new editable document (stated in UI)
- Sharing: owner grants `view` or `edit`; sidebar separates **My documents** vs **Shared with me**; view-only cannot edit (enforced server-side)
- Persistence: SQLite; formatting preserved as sanitized HTML; survives refresh/restart
- Validation & errors: blank title, unknown user, bad file type/size, no-access and view-only all return clear messages

## Run locally
```bash
pip install -r requirements.txt
cd frontend && npm ci && npm run build && cd ..
uvicorn backend.app.main:app --port 8000
# open http://localhost:8000
```
Dev mode: `uvicorn backend.app.main:app --reload --port 8000` + `cd frontend && npm run dev` (Vite proxies /api).

## Tests
```bash
pip install pytest httpx
python -m pytest tests/ -q
```

## Deploy (free, one service)
Render free Web Service using `render.yaml`: build installs frontend + Python deps, FastAPI serves API and built React app from one URL. Note: free-tier disk is ephemeral, so SQLite resets on redeploy/restart — seeded demo data recreates automatically. For durable storage, point `DATABASE_PATH` at a persistent disk or swap SQLite for Postgres/Supabase (schema is 3 tables).

## Scope cuts (deliberate)
No real-time co-editing, comments, version history, or real auth (seeded demo users instead) — depth on editing/upload/sharing/permissions over breadth. Next 2–4h: Postgres + real auth, autosave, export Markdown/PDF, presence indicators.
