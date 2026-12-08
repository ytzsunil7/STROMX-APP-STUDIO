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
class ProjectSettings(BaseModel):
    is_private:bool|None=None
    is_pinned:bool|None=None
class FileUpdate(BaseModel):
    path:str=Field(min_length=1,max_length=240)
    content:str=Field(max_length=1_000_000)
class BuildRequest(BaseModel): target:str="android"
class AIGenerateRequest(BaseModel):
    idea:str=Field(min_length=10,max_length=4000)
class ExecuteRequest(BaseModel):
    language:str=Field(min_length=1,max_length=32)
    code:str=Field(min_length=1,max_length=60000)
    stdin:str=Field(default="",max_length=10000)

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
        return {"configured":True,"supabaseUrl":url,"supabasePublishableKey":key,"geminiConfigured":bool(os.getenv("GEMINI_API_KEY"))}
    except NotConfigured: return {"configured":False}
@app.get("/api/health")
def health(): return {"status":"ok","name":"STROMX APP STUDIO","version":"0.3.0"}

@app.get("/api/diagnostics/egress")
def egress_diagnostics():
    """Return this Render instance's public egress IP for provider geolocation troubleshooting."""
    req=urllib.request.Request("https://api.ipify.org?format=json",headers={"User-Agent":"STROMX-App-Studio/0.3"})
    try:
        with urllib.request.urlopen(req,timeout=8) as response:
            payload=json.loads(response.read().decode("utf-8"))
        ip=str(payload.get("ip",""))
        import ipaddress
        parsed=ipaddress.ip_address(ip)
        return {
            "egress_ip":str(parsed),
            "ip_version":parsed.version,
            "hosting_region":os.getenv("RENDER_REGION","unknown"),
            "hosting_provider":"Render",
            "known_outbound_ranges":["74.220.52.0/24","74.220.60.0/24"],
            "note":"Geolocation is not inferred here. Submit this exact IP and the hosting details to Google for review."
        }
    except Exception:
        raise HTTPException(503,"Could not determine the current outbound IP. Please retry later.") from None

# Sandboxed cloud execution through Wandbox. Never execute submitted code on this web server.
WANDBOX_LANGUAGES={
 "python":"Python","java":"Java","c":"C","cpp":"C++","go":"Go","rust":"Rust",
 "php":"PHP","ruby":"Ruby","kotlin":"Kotlin","swift":"Swift","dart":"Dart",
 "r":"R","shell":"Bash","powershell":"PowerShell","lua":"Lua","perl":"Perl",
 "scala":"Scala","groovy":"Groovy","objective-c":"Objective-C","fsharp":"F#",
 "vb":"Visual Basic .NET","clojure":"Clojure","haskell":"Haskell","ocaml":"OCaml",
 "julia":"Julia","typescript":"TypeScript"
}
_wandbox_compilers=None
_wandbox_compilers_at=0
_wandbox_runs={}
def _wandbox_compiler_list():
    global _wandbox_compilers,_wandbox_compilers_at
    import time
    if _wandbox_compilers is not None and time.time()-_wandbox_compilers_at<900:
        return _wandbox_compilers
    req=urllib.request.Request("https://wandbox.org/api/list.json",headers={"User-Agent":"STROMX-App-Studio"})
    try:
        with urllib.request.urlopen(req,timeout=12) as response: data=json.loads(response.read().decode("utf-8"))
        if not isinstance(data,list): raise ValueError("Invalid compiler list")
        _wandbox_compilers=data
        _wandbox_compilers_at=time.time()
        return data
    except Exception:
        if _wandbox_compilers is not None: return _wandbox_compilers
        raise HTTPException(503,"Cloud compiler is temporarily unavailable. Please try again later.")
@app.get("/api/compiler/languages")
def compiler_languages(u=Depends(user_from_header)):
    available={str(x.get("language","")).strip().lower() for x in _wandbox_compiler_list()}
    return {"languages":[key for key,label in WANDBOX_LANGUAGES.items() if label.lower() in available]}
@app.post("/api/execute")
def execute_code(body:ExecuteRequest,u=Depends(user_from_header)):
    import time
    key=str(u["id"]); now=time.time()
    recent=[t for t in _wandbox_runs.get(key,[]) if now-t<60]
    if len(recent)>=6: raise HTTPException(429,"Run limit reached. Please wait a minute before running more code.")
    recent.append(now); _wandbox_runs[key]=recent
    wanted=WANDBOX_LANGUAGES.get(body.language.lower())
    if not wanted: raise HTTPException(400,"This language is not connected to the cloud compiler yet.")
    compilers=_wandbox_compiler_list()
    matches=[x for x in compilers if str(x.get("language","")).strip().lower()==wanted.lower()]
    if not matches: raise HTTPException(400,"Wandbox currently has no compiler for "+wanted+". You can still edit and export this project.")
    compiler=next((x for x in matches if "head" not in str(x.get("name","")).lower()),matches[0])
    payload={"compiler":compiler["name"],"code":body.code,"stdin":body.stdin,"save":False}
    req=urllib.request.Request("https://wandbox.org/api/compile.json",data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type":"application/json","User-Agent":"STROMX-App-Studio"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=25) as response: result=json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise HTTPException(502,"Cloud compiler returned HTTP "+str(e.code)+". Please try again.") from None
    except (urllib.error.URLError,TimeoutError):
        raise HTTPException(504,"Cloud compiler timed out. Please try again.") from None
    output="".join([str(result.get("compiler_message") or ""),str(result.get("compiler_output") or ""),
                    str(result.get("program_message") or ""),str(result.get("program_output") or "")])
    if not output: output="Program finished with no output."
    return {"language":wanted,"compiler":compiler.get("name"),"status":result.get("status"),
            "success":str(result.get("status","0")) in ("0",""),"output":output[:20000]}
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
        files={
          "index.html":HTML,
          "assets/css/style.css":CSS,
          "assets/js/app.js":"// Application entry point\nfunction initApp(){ console.log('STROMX app ready'); }\ndocument.addEventListener('DOMContentLoaded',initApp);\n",
          "README.md":"# "+body.name+"\n\nResponsive web application created with STROMX APP STUDIO.\n",
          ".gitignore":"node_modules/\ndist/\n.env\n.DS_Store\n"
        }
    else:
        starter_path, starter_content = language_files[body.language]
        slug=body.name.lower().replace(" ","-")
        files={
          starter_path:starter_content,
          "README.md":"# "+body.name+"\n\nProfessional project scaffold created with STROMX APP STUDIO.\n\nAdd your application modules, tests and configuration in the folders provided.\n",
          ".gitignore":"build/\ndist/\nbin/\nobj/\n__pycache__/\n*.pyc\n.env\n.venv/\nnode_modules/\n"
        }
        if body.language in ("javascript","typescript"):
            ext="js" if body.language=="javascript" else "ts"
            package_scripts={"start":"node index.js","test":"node --test"} if ext=="js" else {"start":"tsx index.ts","build":"tsc --noEmit","test":"node --import tsx --test"}
            package_deps={} if ext=="js" else {"tsx":"^4.19.0","typescript":"^5.7.0"}
            files.update({"src/app."+ext:"// Main application module\\nexport function startApp(){ console.log('Application initialized'); }\\n","src/config."+ext:"export const APP_NAME = "+json.dumps(body.name)+";\\n","tests/smoke.test."+ext:"// Add application tests here\\n","package.json":json.dumps({"name":slug,"version":"1.0.0","private":True,"scripts":package_scripts,"devDependencies":package_deps},indent=2)+"\\n"})
            if ext=="ts": files["tsconfig.json"]=json.dumps({"compilerOptions":{"target":"ES2022","module":"NodeNext","moduleResolution":"NodeNext","strict":True,"noEmit":True},"include":["**/*.ts"]},indent=2)+"\\n"
        elif body.language=="python":
            files.update({"app/__init__.py":"","app/config.py":"APP_NAME = "+repr(body.name)+"\nDEBUG = False\n","app/services/__init__.py":"","tests/test_smoke.py":"def test_app_name():\n    assert "+repr(body.name)+".strip()\n","requirements.txt":"# Add runtime dependencies here\n","pyproject.toml":"[project]\nname = "+json.dumps(slug)+"\nversion = \"1.0.0\"\nrequires-python = \">=3.10\"\n"})
        elif body.language=="java":
            files.update({"src/main/java/AppConfig.java":"final class AppConfig { static final String APP_NAME = "+json.dumps(body.name)+"; private AppConfig() {} }\n","src/test/README.md":"Add unit tests here.\n","pom.xml":"<project xmlns=\"http://maven.apache.org/POM/4.0.0\"><modelVersion>4.0.0</modelVersion><groupId>app.stromx</groupId><artifactId>application</artifactId><version>1.0.0</version></project>\n"})
        elif body.language=="go":
            files.update({"internal/config/config.go":"package config\n\nconst AppName = "+json.dumps(body.name)+"\n","go.mod":"module example.com/"+slug+"\n\ngo 1.22\n"})
        elif body.language=="rust":
            files.update({"src/lib.rs":"pub const APP_NAME: &str = "+json.dumps(body.name)+";\n#[cfg(test)] mod tests { #[test] fn app_name_is_set(){ assert!(!super::APP_NAME.is_empty()); } }\n","Cargo.toml":"[package]\nname = "+json.dumps(slug)+"\nversion = \"0.1.0\"\nedition = \"2021\"\n"})
        elif body.language=="php":
            files.update({"src/Config.php":"<?php\nnamespace App;\nfinal class Config { public const APP_NAME = "+json.dumps(body.name)+"; }\n","composer.json":json.dumps({"name":"app/"+slug,"description":"Application scaffold","type":"project","autoload":{"psr-4":{"App\\":"src/"}}},indent=2)+"\n"})
        elif body.language=="kotlin":
            files.update({"src/main/kotlin/AppConfig.kt":"object AppConfig { const val APP_NAME = "+json.dumps(body.name)+" }\n","settings.gradle.kts":"rootProject.name = "+json.dumps(slug)+"\n","build.gradle.kts":"plugins { kotlin(\"jvm\") version \"2.0.0\" }\nrepositories { mavenCentral() }\n"})
        elif body.language=="csharp":
            files.update({"AppConfig.cs":"internal static class AppConfig { internal const string AppName = "+json.dumps(body.name)+"; }\n","app.csproj":"<Project Sdk=\"Microsoft.NET.Sdk\"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup></Project>\n"})
        elif body.language=="dart":
            files.update({"lib/config.dart":"const appName = "+json.dumps(body.name)+";\n","test/smoke_test.dart":"void main() { assert("+json.dumps(body.name)+".isNotEmpty); }\n","pubspec.yaml":"name: "+slug.replace("-","_")+"\nversion: 1.0.0\nenvironment:\n  sdk: '>=3.0.0 <4.0.0'\n"})
        elif body.language=="ruby":
            files.update({"lib/config.rb":"module AppConfig\n  APP_NAME = "+json.dumps(body.name)+"\nend\n","Gemfile":"source 'https://rubygems.org'\n"})
        elif body.language in ("c","cpp"):
            files.update({"include/app_config.h":"#pragma once\n#define APP_NAME "+json.dumps(body.name)+"\n","tests/README.md":"Place unit tests here.\n","CMakeLists.txt":"cmake_minimum_required(VERSION 3.16)\nproject(stromx_app)\nadd_executable(stromx_app "+starter_path+")\n"})
        elif body.language=="swift":
            files.update({"Sources/AppConfig.swift":"enum AppConfig { static let appName = "+json.dumps(body.name)+" }\n","Package.swift":"// swift-tools-version: 5.9\nimport PackageDescription\nlet package = Package(name: "+json.dumps(slug.replace("-",""))+", targets: [.executableTarget(name: "+json.dumps(slug.replace("-",""))+")])\n"})
        elif body.language in ("vue","svelte"):
            files.update({"src/components/README.md":"Place reusable UI components here.\n","src/services/README.md":"Place API and business logic modules here.\n","tests/README.md":"Add component and integration tests here.\n","package.json":json.dumps({"name":slug,"version":"1.0.0","private":True,"scripts":{"dev":"vite","build":"vite build","test":"vitest"}},indent=2)+"\n"})
        else:
            files.update({"src/README.md":"Place application modules in this folder.\n","tests/README.md":"Add automated tests here.\n","config/README.md":"Keep non-secret app configuration here. Never commit secrets.\n"})
    p=call(db.insert_project,u,{"user_id":u["id"],"name":body.name,"template":body.template,"language":body.language,"files":files})
    if not p: raise HTTPException(502,"Project was not returned by Supabase")
    return p

@app.patch("/api/projects/{pid}/settings")
def update_project_settings(pid:str,body:ProjectSettings,u=Depends(user_from_header)):
    owned(u,pid)
    changes=body.model_dump(exclude_none=True)
    if not changes: raise HTTPException(400,"No project settings supplied")
    result=call(db.update_project,u,pid,changes)
    if not result: raise HTTPException(404,"Project not found")
    return {"saved":True,"project":result}

@app.delete("/api/projects/{pid}")
def delete_project(pid:str,u=Depends(user_from_header)):
    owned(u,pid)
    call(db.delete_project,u,pid)
    return {"deleted":True,"id":pid}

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


def _safe_generated_path(raw):
    path=PurePosixPath(str(raw or "").strip())
    if path.is_absolute() or not path.parts or len(path.parts)>6 or any(x in ("..",".") for x in path.parts):
        raise HTTPException(422,"Gemini returned an invalid file path.")
    name=str(path)
    if name.startswith(".stromx-") or name in (".env","secrets.json"):
        raise HTTPException(422,"Gemini returned a protected file path.")
    return name

def _gemini_generate(idea, language, project_name, existing_files):
    key=os.getenv("GEMINI_API_KEY")
    if not key: raise HTTPException(503,"Gemini is not configured yet. Add GEMINI_API_KEY in Render Environment.")
    model=os.getenv("GEMINI_MODEL","gemini-3.8-flash")
    context=json.dumps(existing_files,ensure_ascii=False)[:16000]
    prompt=(
      "You are the senior full-stack app builder inside STROMX APP STUDIO. "
      "Build a complete, coherent, working project from the user's idea. "
      'Return ONLY JSON matching {"summary": string, "files": [{"path": string, "content": string}]}. '
      "Create separate maintainable files, connect imports/references correctly, include all essential functions, "
      "responsive UI where applicable, useful empty/error states, and a README.md. "
      "For html language, include index.html, style.css, and app.js; use vanilla HTML/CSS/JS and ensure local references work. "
      "For other languages, use appropriate source/config files and explain run steps in README.md. "
      "Do not include secrets, API keys, fake backend credentials, or claim unavailable integrations work. "
      "Keep file paths relative and safe. Limit to 25 files and keep each file concise. "
      "Project name: "+project_name+"\\nTarget language: "+language+"\\nUser idea: "+idea+
      "\\nExisting project files (may be starter files): "+context
    )
    payload={"contents":[{"role":"user","parts":[{"text":prompt}]}],
             "generationConfig":{"responseMimeType":"application/json","temperature":0.2,"maxOutputTokens":8192}}
    url="https://generativelanguage.googleapis.com/v1beta/models/"+model+":generateContent"
    req=urllib.request.Request(url,data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type":"application/json","x-goog-api-key":key,"User-Agent":"STROMX-App-Studio"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=150) as response: data=json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw=e.read().decode("utf-8","ignore")
        try:
            provider_error=json.loads(raw).get("error",{})
        except Exception:
            provider_error={}
        provider_status=str(provider_error.get("status","UNKNOWN"))[:80]
        provider_message=str(provider_error.get("message",""))[:240]
        if key:
            provider_message=provider_message.replace(key,"[REDACTED]")
        import logging
        logging.getLogger("stromx.ai").warning(
            "Gemini request failed model=%s http=%s status=%s message=%s",
            model,e.code,provider_status,provider_message
        )
        if e.code in (400,401,403,404):
            raise HTTPException(502,"Gemini rejected the request (HTTP "+str(e.code)+", "+provider_status+"). Check the Gemini API key, selected model and project access. Diagnostic details are saved in server logs.") from None
        if e.code==429:
            raise HTTPException(429,"Gemini API quota or rate limit reached. Wait for the quota window to reset, then try again.") from None
        raise HTTPException(502,"Gemini generation failed (HTTP "+str(e.code)+"). Diagnostic details are saved in server logs.") from None
    except (urllib.error.URLError,TimeoutError) as e:
        import logging
        logging.getLogger("stromx.ai").warning("Gemini network failure model=%s error_type=%s",model,type(e).__name__)
        raise HTTPException(504,"Gemini did not respond in time. Please try again.") from None
    try:
        candidate=data["candidates"][0]
        text=candidate["content"]["parts"][0]["text"]
        result=json.loads(text)
        generated=result["files"]
        summary=str(result.get("summary","Project generated by Gemini."))[:500]
        if not isinstance(generated,list) or not generated or len(generated)>25: raise ValueError()
        files={}
        for item in generated:
            path=_safe_generated_path(item.get("path"))
            content=item.get("content")
            if not isinstance(content,str) or len(content)>500000: raise ValueError()
            files[path]=content
        if not files: raise ValueError()
        return summary,files
    except (KeyError,IndexError,TypeError,ValueError,json.JSONDecodeError) as e:
        import logging
        finish_reason=""
        block_reason=""
        try:
            finish_reason=str(data.get("candidates",[{}])[0].get("finishReason",""))[:80]
            block_reason=str(data.get("promptFeedback",{}).get("blockReason",""))[:80]
        except Exception:
            pass
        logging.getLogger("stromx.ai").warning(
            "Gemini response parse failed model=%s error_type=%s finish_reason=%s block_reason=%s",
            model,type(e).__name__,finish_reason,block_reason
        )
        raise HTTPException(502,"Gemini returned an incomplete or blocked response. Check server diagnostics and try a shorter, clearer idea.") from None

@app.post("/api/projects/{pid}/generate")
def generate_project(pid:str,body:AIGenerateRequest,u=Depends(user_from_header)):
    p=owned(u,pid)
    existing=dict(p.get("files") or {})
    language=str(p.get("language") or "html")
    summary,generated=_gemini_generate(body.idea,language,str(p.get("name") or "My App"),existing)
    old_meta={}
    try: old_meta=json.loads(existing.get(".stromx-project.json","{}"))
    except Exception: old_meta={}
    old_version=str(old_meta.get("version","1.0.0"))
    try:
        major,minor,patch=[int(x) for x in old_version.split(".")[:3]]
        version=f"{major}.{minor+1}.0" if old_meta else "1.0.0"
    except Exception: version="1.0.0"
    version_code=max(1,int(old_meta.get("versionCode",0) or 0)+1)
    history=old_meta.get("history",[]) if isinstance(old_meta.get("history",[]),list) else []
    history=(history+[{"version":version,"versionCode":version_code,"createdAt":__import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),"summary":summary,"files":list(generated.keys())}])[-20:]
    merged={k:v for k,v in existing.items() if k.startswith(".stromx-") or k==".stromx-config.json"}
    merged.update(generated)
    merged[".stromx-project.json"]=json.dumps({"version":version,"versionCode":version_code,"history":history},ensure_ascii=False,indent=2)
    try: config=json.loads(merged.get(".stromx-config.json","{}"))
    except Exception: config={}
    config["versionName"]=version;config["versionCode"]=version_code
    merged[".stromx-config.json"]=json.dumps(config,ensure_ascii=False,indent=2)
    if sum(len(v.encode("utf-8")) for v in merged.values())>2_000_000:
        raise HTTPException(413,"Generated project is too large to save (2 MB limit).")
    result=call(db.update_project,u,pid,{"files":merged})
    if not result: raise HTTPException(404,"Project not found")
    return {"generated":True,"version":version,"versionCode":version_code,"summary":summary,
            "files":[{"path":k,"content":v} for k,v in generated.items()],"fileCount":len(generated)}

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
