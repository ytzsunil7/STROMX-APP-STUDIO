"""User-scoped Supabase REST access; no service-role key is used."""
import json, os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

class NotConfigured(Exception): pass
class StoreError(Exception):
    def __init__(self,status,message): self.status=status; super().__init__(message)

def settings():
    url=os.getenv("SUPABASE_URL","").rstrip("/")
    key=os.getenv("SUPABASE_PUBLISHABLE_KEY","")
    if not url or not key: raise NotConfigured("Set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY in Render.")
    return url,key

def request(path,token,method="GET",payload=None,query=None,prefer=None):
    base,key=settings()
    url=base+path
    if query: url+="?"+urlencode(query,doseq=True)
    headers={"apikey":key,"Authorization":"Bearer "+token,"Accept":"application/json","User-Agent":"STROMX-App-Studio/0.3"}
    data=None
    if payload is not None: data=json.dumps(payload).encode(); headers["Content-Type"]="application/json"
    if prefer: headers["Prefer"]=prefer
    try:
        with urlopen(Request(url,data=data,headers=headers,method=method),timeout=20) as r:
            raw=r.read()
            return json.loads(raw.decode()) if raw else None
    except HTTPError as e: raise StoreError(e.code,e.read(1024).decode(errors="replace")[:500]) from None
    except URLError: raise StoreError(502,"Could not connect to Supabase.") from None

def authenticate(token):
    if not token or len(token)>8192: raise StoreError(401,"Sign in to continue.")
    u=request("/auth/v1/user",token)
    if not isinstance(u,dict) or not u.get("id"): raise StoreError(401,"Session invalid. Sign in again.")
    return {"id":u["id"],"email":u.get("email",""),"_token":token}

def list_projects(u):
    return request("/rest/v1/studio_projects",u["_token"],query={"select":"id,name,template,language,files,is_private,is_pinned,created_at,updated_at","user_id":"eq."+u["id"],"order":"is_pinned.desc,updated_at.desc"}) or []
def get_project(u,pid):
    rows=request("/rest/v1/studio_projects",u["_token"],query={"select":"id,user_id,name,template,language,files,is_private,is_pinned,created_at,updated_at","id":"eq."+pid,"user_id":"eq."+u["id"],"limit":"1"}) or []
    return rows[0] if rows else None
def insert_project(u,p):
    rows=request("/rest/v1/studio_projects",u["_token"],"POST",p,query={"select":"id,name,template,language,files,is_private,is_pinned,created_at,updated_at"},prefer="return=representation")
    return rows[0] if rows else None
def delete_project(u,pid):
    request("/rest/v1/studio_projects",u["_token"],"DELETE",query={"id":"eq."+pid,"user_id":"eq."+u["id"]},prefer="return=minimal")
    return True

def update_project(u,pid,p):
    rows=request("/rest/v1/studio_projects",u["_token"],"PATCH",p,query={"id":"eq."+pid,"user_id":"eq."+u["id"],"select":"id,name,template,language,files,created_at,updated_at"},prefer="return=representation")
    return rows[0] if rows else None
