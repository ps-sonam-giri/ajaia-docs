# AI-Native Workflow Note
**Tools used:** Muse (primary coding agent), Gemini, Claude, ChatGPT, Meta AI (design/code review cross-checks).

**Where AI sped me up:** scaffolding the FastAPI+React single-service layout, the SQLite schema and permission checks, the docx-without-dependency parser, the royal-purple/cyan UI, and drafting README/architecture/submission docs. This let a 4–6h scope cover editing, upload, sharing, persistence, tests and deployment config.

**What I changed / rejected:**
- Rejected a separate frontend host + backend host plan — one FastAPI service serving the built frontend is simpler for reviewers and free-tier deploys.
- Rejected storing raw editor HTML — added a server-side allowlist sanitizer after considering stored XSS via shared docs.
- Rejected fake "real-time collaboration" claims — no OT/CRDT in scope; sharing is permission-based and documented as such.
- Changed AI-suggested heavy editor libraries to native `contentEditable` to control scope, and verified formatting round-trips through save/reopen.
- Rejected `python-docx` dependency; stdlib zip/XML parsing is enough for text extraction.

**Verification:** automated pytest suite (health/seed users, create+sanitize, share view vs edit permission enforcement, txt/docx upload, bad-type rejection, validation), frontend production build, and a local smoke test of the full flow (create → format → save → share → switch to reviewer@demo → edit). I read the generated permission logic line-by-line because access control is where silent bugs matter most.
