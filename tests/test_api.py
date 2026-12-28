import io, os, zipfile
os.environ["DATABASE_PATH"] = "/tmp/ajaia-test.db"
if os.path.exists("/tmp/ajaia-test.db"): os.remove("/tmp/ajaia-test.db")
from fastapi.testclient import TestClient
from backend.app.main import app
c = TestClient(app)

def test_health_and_seeded_users():
    assert c.get("/api/health").json()["status"] == "ok"
    assert {u["email"] for u in c.get("/api/users").json()} >= {"sonam@demo","reviewer@demo"}

def test_create_share_view_edit_permissions():
    d = c.post("/api/documents", json={"owner_email":"sonam@demo","title":"Plan",
        "content_html":"<h1>Hi</h1><script>alert(1)</script><p><b>Bold</b></p>"}).json()
    assert "<script" not in d["content_html"] and "<b>Bold</b>" in d["content_html"]
    # no access before share
    assert c.get(f"/api/documents/{d['id']}", params={"user":"reviewer@demo"}).status_code == 403
    assert c.post(f"/api/documents/{d['id']}/share", json={"owner_email":"sonam@demo","email":"reviewer@demo","role":"view"}).status_code == 200
    shared = c.get("/api/documents", params={"user":"reviewer@demo"}).json()
    assert any(x["id"]==d["id"] and x["access"]=="view" for x in shared)
    # view cannot edit, owner can rename/save
    assert c.put(f"/api/documents/{d['id']}", json={"user_email":"reviewer@demo","title":"Hack","content_html":"<p>x</p>"}).status_code == 403
    r = c.put(f"/api/documents/{d['id']}", json={"user_email":"sonam@demo","title":"Plan v2","content_html":"<p>Saved</p>"})
    assert r.status_code == 200 and r.json()["title"] == "Plan v2"
    # upgrade to edit works
    c.post(f"/api/documents/{d['id']}/share", json={"owner_email":"sonam@demo","email":"reviewer@demo","role":"edit"})
    assert c.put(f"/api/documents/{d['id']}", json={"user_email":"reviewer@demo","title":"Plan v3","content_html":"<p>Edited</p>"}).status_code == 200

def test_upload_txt_and_reject_bad_type():
    r = c.post("/api/documents/upload", data={"owner_email":"sonam@demo"},
               files={"file":("notes.txt", b"Hello\nWorld", "text/plain")})
    assert r.status_code == 201 and "Hello" in r.json()["content_html"]
    bad = c.post("/api/documents/upload", data={"owner_email":"sonam@demo"},
                 files={"file":("x.exe", b"MZ", "application/octet-stream")})
    assert bad.status_code == 415

def test_upload_docx():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf,"w") as z:
        z.writestr("word/document.xml", '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Docx hello</w:t></w:r></w:p></w:body></w:document>')
    r = c.post("/api/documents/upload", data={"owner_email":"sonam@demo"},
               files={"file":("a.docx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
    assert r.status_code == 201 and "Docx hello" in r.json()["content_html"]

def test_validation():
    assert c.post("/api/documents", json={"owner_email":"nobody@demo","title":"x"}).status_code == 404
    assert c.post("/api/documents", json={"owner_email":"sonam@demo","title":""}).status_code == 422
