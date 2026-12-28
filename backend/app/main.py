import html, os, re, sqlite3, uuid, zipfile
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.getenv("DATABASE_PATH", ROOT / "data.db"))
DIST = ROOT / "frontend" / "dist"
SEED_USERS = [
    ("sonam@demo", "Sonam Giri — AI Data Engineer Intern"),
    ("reviewer@demo", "Ajaia Reviewer"),
    ("teammate@demo", "Demo Teammate"),
]
ALLOWED_TAGS = {"p","br","b","strong","i","em","u","h1","h2","h3","ul","ol","li","blockquote","div","span"}
app = FastAPI(title="Ajaia Docs", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

def db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH); c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON"); return c

def now(): return datetime.now(timezone.utc).isoformat()

def init():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(email TEXT PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY, title TEXT NOT NULL, content_html TEXT NOT NULL,
          owner_email TEXT NOT NULL REFERENCES users(email), created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS shares(document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
          email TEXT NOT NULL REFERENCES users(email), role TEXT NOT NULL CHECK(role IN ('view','edit')),
          PRIMARY KEY(document_id,email));
        """)
        c.executemany("INSERT OR IGNORE INTO users VALUES(?,?)", SEED_USERS)
        if not c.execute("SELECT 1 FROM documents LIMIT 1").fetchone():
            t=now(); did=str(uuid.uuid4())
            c.execute("INSERT INTO documents VALUES(?,?,?,?,?,?)",(did,"Welcome to Ajaia Docs",
              "<h1>Welcome</h1><p>Try <b>bold</b>, <i>italic</i>, <u>underline</u>, headings and lists. Share this document with <b>reviewer@demo</b>, then switch user to see it under <b>Shared with me</b>.</p><ul><li>Create</li><li>Upload .txt / .md / .docx</li><li>Share view or edit</li></ul>",
              "sonam@demo",t,t))
            c.execute("INSERT OR IGNORE INTO shares VALUES(?,?,?)",(did,"reviewer@demo","edit"))
init()

def sanitize(raw: str) -> str:
    if len(raw) > 200_000: raise HTTPException(413, "Document content is too large (max 200 KB).")
    raw = re.sub(r"<(script|style|iframe|object)[^>]*>.*?</\1>", "", raw, flags=re.I|re.S)
    def repl(m):
        closing, tag = m.group(1), m.group(2).lower()
        return f"<{closing}{tag}>" if tag in ALLOWED_TAGS else ""
    return re.sub(r"<(/?)([a-zA-Z0-9]+)(?:\s[^>]*)?>", repl, raw)

def user_or_404(email: str):
    with db() as c:
        u=c.execute("SELECT * FROM users WHERE email=?",(email.strip().lower(),)).fetchone()
    if not u: raise HTTPException(404, f"Unknown demo user: {email}. Use sonam@demo, reviewer@demo or teammate@demo.")
    return dict(u)

def access(doc_id: str, email: str):
    email=email.strip().lower(); user_or_404(email)
    with db() as c:
        d=c.execute("SELECT * FROM documents WHERE id=?",(doc_id,)).fetchone()
        if not d: raise HTTPException(404,"Document not found.")
        d=dict(d)
        if d["owner_email"]==email: d["access"]="owner"; return d
        s=c.execute("SELECT role FROM shares WHERE document_id=? AND email=?",(doc_id,email)).fetchone()
        if not s: raise HTTPException(403,"You do not have access to this document.")
        d["access"]=s["role"]; return d

class CreateDoc(BaseModel):
    owner_email: str; title: str = Field(min_length=1,max_length=120); content_html: str = "<p></p>"
class UpdateDoc(BaseModel):
    user_email: str; title: str = Field(min_length=1,max_length=120); content_html: str
class ShareDoc(BaseModel):
    owner_email: str; email: str; role: str

@app.get("/api/health")
def health(): return {"status":"ok","service":"Ajaia Docs"}

@app.get("/api/users")
def users():
    with db() as c: return [dict(r) for r in c.execute("SELECT * FROM users ORDER BY email")]

@app.get("/api/documents")
def list_docs(user: str):
    email=user.strip().lower(); user_or_404(email)
    with db() as c:
        rows=c.execute("""SELECT d.*, CASE WHEN d.owner_email=? THEN 'owner' ELSE s.role END access
          FROM documents d LEFT JOIN shares s ON s.document_id=d.id AND s.email=?
          WHERE d.owner_email=? OR s.email IS NOT NULL ORDER BY d.updated_at DESC""",(email,email,email)).fetchall()
    return [dict(r) for r in rows]

@app.post("/api/documents", status_code=201)
def create_doc(body: CreateDoc):
    owner=user_or_404(body.owner_email)["email"]; title=body.title.strip()
    if not title: raise HTTPException(422,"Title cannot be blank.")
    did=str(uuid.uuid4()); t=now()
    with db() as c: c.execute("INSERT INTO documents VALUES(?,?,?,?,?,?)",(did,title,sanitize(body.content_html),owner,t,t))
    return access(did,owner)

@app.get("/api/documents/{doc_id}")
def get_doc(doc_id: str, user: str): return access(doc_id,user)

@app.put("/api/documents/{doc_id}")
def update_doc(doc_id: str, body: UpdateDoc):
    d=access(doc_id,body.user_email)
    if d["access"]=="view": raise HTTPException(403,"View-only access: you cannot edit this document.")
    title=body.title.strip()
    if not title: raise HTTPException(422,"Title cannot be blank.")
    with db() as c: c.execute("UPDATE documents SET title=?,content_html=?,updated_at=? WHERE id=?",
                               (title,sanitize(body.content_html),now(),doc_id))
    return access(doc_id,body.user_email)

@app.delete("/api/documents/{doc_id}")
def delete_doc(doc_id: str, user: str):
    d=access(doc_id,user)
    if d["access"]!="owner": raise HTTPException(403,"Only the owner can delete this document.")
    with db() as c: c.execute("DELETE FROM documents WHERE id=?",(doc_id,))
    return {"deleted":doc_id}

@app.post("/api/documents/{doc_id}/share")
def share_doc(doc_id: str, body: ShareDoc):
    d=access(doc_id,body.owner_email)
    if d["access"]!="owner": raise HTTPException(403,"Only the owner can share this document.")
    if body.role not in ("view","edit"): raise HTTPException(422,"Role must be 'view' or 'edit'.")
    target=user_or_404(body.email)["email"]
    if target==d["owner_email"]: raise HTTPException(422,"Owner already has full access.")
    with db() as c: c.execute("INSERT INTO shares VALUES(?,?,?) ON CONFLICT(document_id,email) DO UPDATE SET role=excluded.role",
                               (doc_id,target,body.role))
    return {"document_id":doc_id,"email":target,"role":body.role}

def docx_text(data: bytes) -> str:
    try:
        with zipfile.ZipFile(BytesIO(data)) as z: xml=z.read("word/document.xml")
    except Exception: raise HTTPException(422,"Could not read .docx file. It may be corrupt.")
    root=ET.fromstring(xml); ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paras=[]
    for p in root.findall(".//w:p",ns):
        text="".join(t.text or "" for t in p.findall(".//w:t",ns))
        if text.strip(): paras.append(f"<p>{html.escape(text)}</p>")
    return "".join(paras) or "<p></p>"

@app.post("/api/documents/upload", status_code=201)
async def upload(owner_email: str = Form(...), file: UploadFile = File(...)):
    owner=user_or_404(owner_email)["email"]
    name=file.filename or "Untitled"; ext=Path(name).suffix.lower()
    if ext not in (".txt",".md",".docx"):
        raise HTTPException(415,"Only .txt, .md and .docx files are supported.")
    data=await file.read(2*1024*1024+1)
    if len(data)>2*1024*1024: raise HTTPException(413,"File too large (max 2 MB).")
    if ext==".docx": content=docx_text(data)
    else:
        try: text=data.decode("utf-8")
        except UnicodeDecodeError: raise HTTPException(422,"File must be UTF-8 text.")
        content="".join(f"<p>{html.escape(line)}</p>" if line.strip() else "<p><br></p>" for line in text.splitlines()) or "<p></p>"
    return create_doc(CreateDoc(owner_email=owner,title=Path(name).stem[:120] or "Untitled",content_html=content))

if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST/"assets"), name="assets")
    @app.get("/{path:path}")
    def spa(path: str):
        f=DIST/path
        return FileResponse(f if f.is_file() else DIST/"index.html")
