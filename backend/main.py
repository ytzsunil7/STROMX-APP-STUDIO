from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import json, zipfile, tempfile

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
PROJECTS = DATA / "projects"
ARTIFACTS = DATA / "artifacts"
for p in (PROJECTS, ARTIFACTS):
    p.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="STROMX APP STUDIO API", version="0.1.0")

class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    template: str = "html-starter"
    language: str = "html"

class FileUpdate(BaseModel):
    path: str
    content: str

class BuildRequest(BaseModel):
    target: str = "html"

TEMPLATES = [
    {"id":"html-starter","name":"HTML App Starter","description":"Responsive HTML, CSS and JavaScript app","language":"html"},
    {"id":"dashboard","name":"Admin Dashboard","description":"Sidebar, cards and analytics layout","language":"html"},
    {"id":"login","name":"Login & Signup","description":"Authentication UI starter","language":"html"},
    {"id":"python-cli","name":"Python Project","description":"Minimal Python application","language":"python"},
    {"id":"node-app","name":"Node.js Project","description":"Node.js application starter","language":"node"},
]

def safe_project(pid: str) -> Path:
    if not pid.isalnum():
        raise HTTPException(400, "Invalid project id")
    path = PROJECTS / pid
    if not path.exists():
        raise HTTPException(404, "Project not found")
    return path

@app.get("/api/health")
def health():
    return {"status":"ok","name":"STROMX APP STUDIO","version":"0.1.0"}

@app.get("/api/templates")
def templates():
    return TEMPLATES

@app.post("/api/projects")
def create_project(body: ProjectCreate):
    pid = uuid4().hex[:12]
    folder = PROJECTS / pid
    folder.mkdir()
    (folder / "project.json").write_text(json.dumps({
        "id":pid,"name":body.name,"template":body.template,
        "language":body.language,"created_at":datetime.now(timezone.utc).isoformat()
    }, indent=2))
    if body.template in ("html-starter","dashboard","login"):
        (folder / "index.html").write_text(HTML_STARTER)
        (folder / "style.css").write_text(CSS_STARTER)
        (folder / "app.js").write_text(JS_STARTER)
    elif body.template == "python-cli":
        (folder / "main.py").write_text('print("Hello from STROMX APP STUDIO!")\n')
    elif body.template == "node-app":
        (folder / "package.json").write_text(json.dumps({"name":"stromx-project","version":"1.0.0","scripts":{"build":"echo Build step ready"}} , indent=2))
        (folder / "index.js").write_text('console.log("Hello from STROMX APP STUDIO!");\n')
    else:
        (folder / "README.md").write_text("# New project\\n")
    return {"id":pid,"name":body.name,"template":body.template,"language":body.language}

@app.get("/api/projects/{pid}")
def get_project(pid: str):
    folder = safe_project(pid)
    meta = json.loads((folder/"project.json").read_text())
    items = []
    for f in folder.rglob("*"):
        if f.is_file() and f.name != "project.json":
            items.append({"path":str(f.relative_to(folder)),"content":f.read_text(errors="replace")})
    return {"project":meta,"files":items}

@app.put("/api/projects/{pid}/file")
def update_file(pid: str, body: FileUpdate):
    folder = safe_project(pid)
    rel = Path(body.path)
    if rel.is_absolute() or ".." in rel.parts or len(body.content) > 1_000_000:
        raise HTTPException(400, "Invalid file path or file too large (1 MB max)")
    target = (folder / rel).resolve()
    if folder.resolve() not in target.parents:
        raise HTTPException(400, "Invalid path")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body.content)
    return {"saved":True,"path":body.path}

@app.post("/api/projects/{pid}/build")
def build_project(pid: str, body: BuildRequest):
    folder = safe_project(pid)
    supported = {"html","python","node","java"}
    if body.target not in supported:
        raise HTTPException(400, f"Target not enabled yet. Initial targets: {', '.join(sorted(supported))}")
    # This starter creates a queued job record only. Production deployment must
    # dispatch to a dedicated sandbox worker; the API never executes user code.
    job_id = uuid4().hex[:12]
    job = {"id":job_id,"project_id":pid,"target":body.target,
           "status":"queued","message":"Queued for isolated build worker. Worker adapter is not connected in this starter."}
    (ARTIFACTS/f"{job_id}.json").write_text(json.dumps(job, indent=2))
    return job

@app.get("/api/builds/{job_id}")
def get_build(job_id: str):
    f = ARTIFACTS/f"{job_id}.json"
    if not f.exists():
        raise HTTPException(404,"Build job not found")
    return json.loads(f.read_text())

@app.get("/api/projects/{pid}/export")
def export_project(pid: str):
    folder = safe_project(pid)
    out = ARTIFACTS/f"{pid}.zip"
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        for f in folder.rglob("*"):
            if f.is_file():
                z.write(f, f.relative_to(folder))
    return FileResponse(out, filename=f"stromx-{pid}.zip", media_type="application/zip")

@app.get("/")
def home():
    return FileResponse(BASE/"frontend"/"index.html")

app.mount("/static", StaticFiles(directory=BASE/"frontend"), name="static")

HTML_STARTER = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>My App</title><link rel="stylesheet" href="style.css"></head>
<body><main class="hero"><span class="eyebrow">MY FIRST APP</span><h1>Build something great.</h1><p>Edit this code in STROMX APP STUDIO and preview your changes.</p><button onclick="sayHello()">Get Started</button><p id="message"></p></main><script src="app.js"></script></body></html>"""
CSS_STARTER = """*{box-sizing:border-box}body{margin:0;font-family:system-ui;background:#0b1220;color:#f8fafc;min-height:100vh;display:grid;place-items:center}.hero{width:min(680px,90%);padding:42px;border:1px solid #263449;border-radius:24px;background:#111c2d}.eyebrow{color:#59c8ff;font-size:12px;letter-spacing:2px}h1{font-size:clamp(34px,7vw,58px);margin:14px 0}p{color:#a9b8ca;line-height:1.6}button{background:#168bd0;color:white;border:0;padding:13px 22px;border-radius:12px;font-weight:700}"""
JS_STARTER = """function sayHello(){document.getElementById('message').textContent='Your app is working!';}\n"""
