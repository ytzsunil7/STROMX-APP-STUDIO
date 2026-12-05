from io import BytesIO
from pathlib import Path, PurePosixPath
from uuid import uuid4
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import json, os, zipfile, urllib.request, urllib.error
from backend import supabase_store as db
from backend.supabase_store import NotConfigured, StoreError

BASE=Path(__file__).resolve().parent.parent
app=FastAPI(title="STROMX APP STUDIO API",version="0.3.0")
class ProjectCreate(BaseModel):
    name:str=Field(min_length=1,max_length=60)
    template:str="html-starter"
    language:str="html"
class FileUpdate(BaseModel):
    path:str=Field(min_length=1,max_length=240)
    content:str=Field(max_length=1_000_000)
class BuildRequest(BaseModel): target:str="android"

TEMPLATES=[
 {"id":"html-starter","name":"HTML App Starter","description":"Responsive HTML, CSS and JavaScript app","language":"html"},
 {"id":"dashboard","name":"Admin Dashboard","description":"Sidebar, cards and analytics layout","language":"html"},
 {"id":"login","name":"Login & Signup UI","description":"Authentication UI starter","language":"html"},
 {"id":"python-cli","name":"Python Project","description":"Minimal Python application","language":"python"},
 {"id":"node-app","name":"Node.js Project","description":"Node.js application starter","language":"node"}]
HTML="""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>My App</title><link rel="stylesheet" href="style.css"></head><body><main class="hero"><span class="eyebrow">MY FIRST APP</span><h1>Build something great.</h1><p>Edit this code in STROMX APP STUDIO and preview your changes.</p><button onclick="sayHello()">Get Started</button><p id="message"></p></main><script src="app.js"></script></body></html>"""
CSS="""*{box-sizing:border-box}body{margin:0;font-family:system-ui;background:#0b1220;color:#f8fafc;min-height:100vh;display:grid;place-items:center}.hero{width:min(680px,90%);padding:42px;border:1px solid #263449;border-radius:24px;background:#111c2d}.eyebrow{color:#59c8ff;font-size:12px;letter-spacing:2px}h1{font-size:clamp(34px,7vw,58px);margin:14px 0}p{color:#a9b8ca;line-height:1.6}button{background:#168bd0;color:white;border:0;padding:13px 22px;border-radius:12px;font-weight:700}"""
def user_from_header(authorization:str|None=Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "): raise HTTPException(401,"Sign in to continue.")
    try: return db.authenticate(authorization[7:].strip())
    except NotConfigured as e: raise HTTPException(503,str(e))
    except StoreError as e: raise HTTPException(e.status,str(e))
def call(fn,*args):
    try: return fn(*args)
    except NotConfigured as e: raise HTTPException(503,str(e))
    except StoreError as e: raise HTTPException(e.status,str(e))
def owned(u,pid):
    p=call(db.get_project,u,pid)
    if not p: raise HTTPException(404,"Project not found")
    return p

@app.get("/api/config")
def config():
    try:
        url,key=db.settings()
        return {"configured":True,"supabaseUrl":url,"supabasePublishableKey":key}
    except NotConfigured: return {"configured":False}
@app.get("/api/health")
def health(): return {"status":"ok","name":"STROMX APP STUDIO","version":"0.3.0"}
@app.get("/api/templates")
def templates(): return TEMPLATES
@app.get("/api/me")
def me(u=Depends(user_from_header)): return {"id":u["id"],"email":u["email"]}
@app.get("/api/projects")
def projects(u=Depends(user_from_header)): return call(db.list_projects,u)

@app.post("/api/projects")
def create_project(body:ProjectCreate,u=Depends(user_from_header)):
    if body.template not in {x["id"] for x in TEMPLATES}: raise HTTPException(400,"Unknown template")
    language_files = {"javascript":["index.js","console.log('Hello from STROMX APP STUDIO!');\n"],"typescript":["index.ts","const message: string = 'Hello from STROMX APP STUDIO!';\nconsole.log(message);\n"],"python":["main.py","print('Hello from STROMX APP STUDIO!')\n"],"java":["Main.java","public class Main { public static void main(String[] args) { System.out.println(\"Hello from STROMX APP STUDIO!\"); } }\n"],"c":["main.c","#include <stdio.h>\nint main(void) { puts(\"Hello from STROMX APP STUDIO!\"); return 0; }\n"],"cpp":["main.cpp","#include <iostream>\nint main() { std::cout << \"Hello from STROMX APP STUDIO!\" << std::endl; return 0; }\n"],"csharp":["Program.cs","using System;\nclass Program { static void Main() { Console.WriteLine(\"Hello from STROMX APP STUDIO!\"); } }\n"],"go":["main.go","package main\nimport \"fmt\"\nfunc main() { fmt.Println(\"Hello from STROMX APP STUDIO!\") }\n"],"rust":["main.rs","fn main() { println!(\"Hello from STROMX APP STUDIO!\"); }\n"],"php":["index.php","<?php echo \"Hello from STROMX APP STUDIO!\";\n"],"ruby":["main.rb","puts 'Hello from STROMX APP STUDIO!'\n"],"kotlin":["Main.kt","fun main() { println(\"Hello from STROMX APP STUDIO!\") }\n"],"swift":["main.swift","print(\"Hello from STROMX APP STUDIO!\")\n"],"dart":["main.dart","void main() { print(\"Hello from STROMX APP STUDIO!\"); }\n"],"r":["main.r","print(\"Hello from STROMX APP STUDIO!\")\n"],"sql":["query.sql","SELECT 'Hello from STROMX APP STUDIO!' AS message;\n"],"json":["data.json","{\n  \"message\": \"Hello from STROMX APP STUDIO!\"\n}\n"],"yaml":["config.yml","app:\n  name: STROMX APP STUDIO\n"],"xml":["document.xml","<?xml version=\"1.0\"?>\n<app>STROMX APP STUDIO</app>\n"],"markdown":["README.md","# STROMX APP STUDIO\n\nYour project starts here.\n"],"shell":["main.sh","#!/usr/bin/env bash\necho 'Hello from STROMX APP STUDIO!'\n"],"powershell":["main.ps1","Write-Output 'Hello from STROMX APP STUDIO!'\n"],"lua":["main.lua","print('Hello from STROMX APP STUDIO!')\n"],"perl":["main.pl","print \"Hello from STROMX APP STUDIO!\\n\";\n"],"scala":["Main.scala","object Main extends App { println(\"Hello from STROMX APP STUDIO!\") }\n"],"groovy":["Main.groovy","println 'Hello from STROMX APP STUDIO!'\n"],"objective-c":["main.m","// Objective-C starter\n"],"fsharp":["Program.fs","printfn \"Hello from STROMX APP STUDIO!\"\n"],"vb":["Program.vb","Module Program\n Sub Main()\n  Console.WriteLine(\"Hello from STROMX APP STUDIO!\")\n End Sub\nEnd Module\n"],"clojure":["main.clj","(println \"Hello from STROMX APP STUDIO!\")\n"],"elixir":["main.ex","IO.puts(\"Hello from STROMX APP STUDIO!\")\n"],"erlang":["main.erl","-module(main).\n-export([start/0]).\nstart() -> io:format(\"Hello from STROMX APP STUDIO!~n\").\n"],"haskell":["Main.hs","main = putStrLn \"Hello from STROMX APP STUDIO!\"\n"],"ocaml":["main.ml","print_endline \"Hello from STROMX APP STUDIO!\"\n"],"julia":["main.jl","println(\"Hello from STROMX APP STUDIO!\")\n"],"matlab":["main.m","disp('Hello from STROMX APP STUDIO!')\n"],"dockerfile":["Dockerfile","FROM alpine:latest\nCMD [\"echo\", \"Hello from STROMX APP STUDIO!\"]\n"],"graphql":["schema.graphql","type Query {\n  hello: String!\n}\n"],"vue":["App.vue","<template><main><h1>Hello from STROMX APP STUDIO!</h1></main></template>\n"],"svelte":["App.svelte","<main><h1>Hello from STROMX APP STUDIO!</h1></main>\n"],"less":["style.less","@brand: #ff6d00;\nbody { color: @brand; }\n"],"scss":["style.scss","$brand: #ff6d00;\nbody { color: $brand; }\n"],"plaintext":["notes.txt","Start writing here.\n"]}
    if body.language not in (set(language_files) | {"html"}): raise HTTPException(400,"Unsupported language")
    if body.language == "html":
        files={"index.html":HTML,"style.css":CSS,"app.js":"function sayHello(){document.getElementById('message').textContent='Your app is working!';}\n"}
    else:
        starter_path, starter_content = language_files[body.language]
        files={starter_path:starter_content}
    p=call(db.insert_project,u,{"user_id":u["id"],"name":body.name,"template":body.template,"language":body.language,"files":files})
    if not p: raise HTTPException(502,"Project was not returned by Supabase")
    return p

@app.get("/api/projects/{pid}")
def get_project(pid:str,u=Depends(user_from_header)):
    p=owned(u,pid)
    return {"project":{k:v for k,v in p.items() if k!="user_id"},"files":[{"path":k,"content":v} for k,v in (p.get("files") or {}).items()]}

@app.put("/api/projects/{pid}/file")
def update_file(pid:str,body:FileUpdate,u=Depends(user_from_header)):
    p=owned(u,pid); path=PurePosixPath(body.path)
    if path.is_absolute() or not path.parts or any(x in ("..",".") for x in path.parts): raise HTTPException(400,"Invalid file path")
    files=dict(p.get("files") or {}); files[str(path)]=body.content
    result=call(db.update_project,u,pid,{"files":files})
    if not result: raise HTTPException(404,"Project not found")
    return {"saved":True,"path":body.path}

def dispatch_build(pid,p,job):
    token=os.getenv("GITHUB_TOKEN"); repo=os.getenv("GITHUB_REPOSITORY","ytzsunil7/STROMX-APP-STUDIO")
    if not token: raise HTTPException(503,"APK build is not connected. Add GITHUB_TOKEN to Render secrets.")
    source=[{"path":k,"content":v} for k,v in (p.get("files") or {}).items()]
    if sum(len(x["content"].encode()) for x in source)>2_000_000: raise HTTPException(413,"Project exceeds the 2 MB build limit")
    if not any(x["path"]=="index.html" for x in source): raise HTTPException(400,"APK builds currently require an HTML project with index.html")
    payload={"event_type":"stromx_build_apk","client_payload":{"job_id":job,"project_id":pid,"project_name":p["name"],"files":source}}
    req=urllib.request.Request("https://api.github.com/repos/"+repo+"/dispatches",data=json.dumps(payload).encode(),headers={"Accept":"application/vnd.github+json","Authorization":"Bearer "+token,"X-GitHub-Api-Version":"2022-11-28","Content-Type":"application/json","User-Agent":"STROMX-App-Studio"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=20) as r:
            if r.status not in (200,204): raise HTTPException(502,"GitHub did not accept build request")
    except urllib.error.HTTPError as e: raise HTTPException(502,"GitHub dispatch failed ("+str(e.code)+"). Check token permissions.") from None
    except urllib.error.URLError: raise HTTPException(502,"Could not connect to GitHub") from None
    return {"id":job,"project_id":pid,"target":"android","status":"queued","message":"Build sent to GitHub Actions.","actions_url":"https://github.com/"+repo+"/actions"}


def github_api(path, accept="application/vnd.github+json"):
    token=os.getenv("GITHUB_TOKEN"); repo=os.getenv("GITHUB_REPOSITORY","ytzsunil7/STROMX-APP-STUDIO")
    if not token: raise HTTPException(503,"APK build service is not connected.")
    url="https://api.github.com/repos/"+repo+"/"+path.lstrip("/")
    req=urllib.request.Request(url,headers={"Accept":accept,"Authorization":"Bearer "+token,"X-GitHub-Api-Version":"2022-11-28","User-Agent":"STROMX-App-Studio"})
    try:
        with urllib.request.urlopen(req,timeout=35) as response: return response.read()
    except urllib.error.HTTPError as e: raise HTTPException(502,"Could not read APK build status from GitHub ("+str(e.code)+").") from None
    except urllib.error.URLError: raise HTTPException(502,"Could not connect to the APK build service.") from None

def find_build_run(job):
    raw=github_api("actions/runs?event=repository_dispatch&per_page=50")
    data=json.loads(raw.decode("utf-8"))
    expected="STROMX APK Build - "+job
    for run in data.get("workflow_runs",[]):
        if (run.get("run_name") or run.get("display_title") or "")==expected: return run
    return None

@app.get("/api/projects/{pid}/build/{job}/status")
def build_status(pid:str,job:str,u=Depends(user_from_header)):
    owned(u,pid)
    run=find_build_run(job)
    if not run: return {"id":job,"status":"queued","message":"Waiting for the cloud builder to start..."}
    status=run.get("status","queued")
    result={"id":job,"status":status,"conclusion":run.get("conclusion"),"message":"Building your Android APK..." if status!="completed" else "Build finished."}
    if status=="completed" and run.get("conclusion")=="success":
        artifacts=json.loads(github_api("actions/runs/"+str(run["id"])+"/artifacts").decode("utf-8")).get("artifacts",[])
        artifact=next((a for a in artifacts if a.get("name")=="stromx-android-apk" and not a.get("expired")),None)
        if artifact:
            result["download_url"]="/api/projects/"+pid+"/build/"+job+"/download"
            result["message"]="Your APK is ready to download."
        else:
            result["conclusion"]="failure";result["message"]="Build completed, but the APK artifact was not found."
    elif status=="completed": result["message"]="APK build "+str(run.get("conclusion") or "failed")+". Please try again."
    return result

@app.get("/api/projects/{pid}/build/{job}/download")
def download_built_apk(pid:str,job:str,u=Depends(user_from_header)):
    owned(u,pid)
    run=find_build_run(job)
    if not run or run.get("status")!="completed" or run.get("conclusion")!="success": raise HTTPException(409,"Your APK is not ready yet.")
    artifacts=json.loads(github_api("actions/runs/"+str(run["id"])+"/artifacts").decode("utf-8")).get("artifacts",[])
    artifact=next((a for a in artifacts if a.get("name")=="stromx-android-apk" and not a.get("expired")),None)
    if not artifact: raise HTTPException(404,"APK artifact is no longer available.")
    archive=github_api("actions/artifacts/"+str(artifact["id"])+"/zip")
    try:
        with zipfile.ZipFile(BytesIO(archive)) as z:
            apk_name=next((n for n in z.namelist() if n.lower().endswith(".apk")),None)
            if not apk_name: raise HTTPException(404,"APK file was not found in the build artifact.")
            apk=z.read(apk_name)
    except zipfile.BadZipFile: raise HTTPException(502,"The APK artifact could not be opened.") from None
    return StreamingResponse(BytesIO(apk),media_type="application/vnd.android.package-archive",headers={"Content-Disposition":'attachment; filename="stromx-'+pid+'.apk"'})

@app.post("/api/projects/{pid}/build")
def build(pid:str,body:BuildRequest,u=Depends(user_from_header)):
    p=owned(u,pid)
    if body.target=="android": return dispatch_build(pid,p,uuid4().hex[:12])
    if body.target=="html": return {"id":uuid4().hex[:12],"project_id":pid,"target":"html","status":"ready","message":"Use Export ZIP to download the HTML project."}
    raise HTTPException(400,"Supported targets: android, html")

@app.get("/api/projects/{pid}/export")
def export(pid:str,u=Depends(user_from_header)):
    p=owned(u,pid); out=BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        for name,content in (p.get("files") or {}).items(): z.writestr(name,content)
        z.writestr("project.json",json.dumps({k:p[k] for k in ("id","name","template","language")},indent=2))
    out.seek(0)
    return StreamingResponse(out,media_type="application/zip",headers={"Content-Disposition":'attachment; filename="stromx-'+p["id"]+'.zip"'})

@app.get("/")
def home(): return FileResponse(BASE/"frontend"/"index.html")
app.mount("/static",StaticFiles(directory=BASE/"frontend"),name="static")
