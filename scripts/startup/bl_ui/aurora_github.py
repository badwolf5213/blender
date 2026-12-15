# SPDX-License-Identifier: GPL-2.0-or-later
"""Official GitHub App device flow and explicitly linked, read-only project context."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import time
import urllib.parse
import urllib.request
import urllib.error
import uuid

from . import aurora_alice_chatgpt as secure

API="https://api.github.com"
DEVICE="https://github.com/login/device/code"
TOKEN="https://github.com/login/oauth/access_token"
MAX_TEXT=24000
# Only selected ordinary documentation files are eligible for AI context.
DOC_SUFFIXES={".md",".txt",".rst"}
DENIED={"secret","password","credential","token","private_key","api_key",".env"}

class GitHubError(RuntimeError):
    pass

def _http(url,token=None,form=None):
    if not (url.startswith(API+"/") or url in (DEVICE,TOKEN)):
        raise GitHubError("Unexpected GitHub endpoint.")
    headers={"Accept":"application/vnd.github+json" if url.startswith(API+"/") else "application/json","User-Agent":"Aurora-Nexus"}
    if token:headers["Authorization"]="Bearer "+token
    data=None
    if form is not None:
        data=urllib.parse.urlencode(form).encode()
        headers["Content-Type"]="application/x-www-form-urlencoded"
    try:
        with urllib.request.build_opener(secure._NoRedirect()).open(urllib.request.Request(url,data=data,headers=headers),timeout=20) as response:
            raw=response.read(4_000_001)
        if len(raw)>4_000_000:raise GitHubError("GitHub response exceeds size limit.")
        return json.loads(raw)
    except urllib.error.HTTPError as exc:
        raise GitHubError("GitHub returned HTTP %d. Check app installation, repository permissions and rate limits."%exc.code) from None
    except (OSError,ValueError):
        raise GitHubError("GitHub connection or response failed.") from None

def _file(root):
    return Path(root)/"github-session.dpapi"

def _load(root):
    p=_file(root)
    if not p.exists():return {}
    try:return json.loads(secure._dpapi(p.read_bytes(),True))
    except Exception:raise GitHubError("Could not read protected GitHub connection.") from None

def _save(root,record):
    p=_file(root);p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+"."+uuid.uuid4().hex+".tmp")
    try:
        tmp.write_bytes(secure._dpapi(json.dumps(record).encode()))
        os.replace(tmp,p)
    finally:tmp.unlink(missing_ok=True)

def _client(value):
    if not re.fullmatch(r"[A-Za-z0-9_]{8,100}",value):
        raise GitHubError("Enter the public Client ID from your registered GitHub App, not an App ID or secret.")
    return value

def start(client):
    client=_client(client)
    data=_http(DEVICE,form={"client_id":client,"scope":"offline_access"})
    if data.get("verification_uri")!="https://github.com/login/device" or not data.get("device_code") or not re.fullmatch(r"[A-Z0-9-]{4,20}",str(data.get("user_code",""))):
        raise GitHubError("Device authorization was not available. Enable Device Flow in the GitHub App settings.")
    return {"client":client,"code":data["device_code"],"user_code":data["user_code"],"interval":max(5,int(data.get("interval",5))),"deadline":time.monotonic()+min(1800,int(data["expires_in"]))}

def _record(client,d):
    if not str(d.get("access_token","")).startswith("ghu_") or not str(d.get("refresh_token","")).startswith("ghr_") or str(d.get("token_type","")).lower()!="bearer":
        raise GitHubError("Expected an expiring GitHub App user token. Reauthorize with offline access.")
    seconds=int(d.get("expires_in",0))
    if not 0<seconds<=28800:raise GitHubError("Invalid token lifetime.")
    return {"client":client,"access_token":d["access_token"],"refresh_token":d["refresh_token"],"expires":time.time()+seconds}

def finish(root,device,cancel):
    interval=device["interval"]
    while time.monotonic()<device["deadline"]:
        if cancel.wait(interval):raise GitHubError("GitHub authorization cancelled.")
        d=_http(TOKEN,form={"client_id":device["client"],"device_code":device["code"],"grant_type":"urn:ietf:params:oauth:grant-type:device_code"})
        if d.get("error")=="authorization_pending":continue
        if d.get("error")=="slow_down":interval+=5;continue
        if d.get("error"):raise GitHubError("GitHub authorization declined or expired.")
        record=_record(device["client"],d)
        user=_http(API+"/user",record["access_token"])
        record["login"]=user["login"];record["id"]=str(user["id"])
        if cancel.is_set():raise GitHubError("GitHub authorization cancelled.")
        with secure._locked(root):_save(root,record)
        return record["login"]
    raise GitHubError("GitHub authorization expired.")

def _session(root):
    r=_load(root)
    if not r.get("access_token"):raise GitHubError("Connect GitHub first.")
    if r["expires"]<=time.time()+90:
        d=_http(TOKEN,form={"client_id":r["client"],"grant_type":"refresh_token","refresh_token":r["refresh_token"]})
        fresh=_record(r["client"],d)
        fresh.update(login=r["login"],id=r["id"])
        _save(root,fresh);r=fresh
    return r

def status(root):
    try:
        r=_load(root)
        return r.get("login","Not connected") if r.get("access_token") else "Not connected"
    except GitHubError:return "Credentials unavailable"

def disconnect(root):
    with secure._locked(root):_file(root).unlink(missing_ok=True)

def _pages(url,token,key):
    result=[]
    for page in range(1,21):
        d=_http(url+("&" if "?" in url else "?")+"per_page=100&page="+str(page),token)
        batch=d[key] if key else d
        if not isinstance(batch,list):raise GitHubError("Unexpected GitHub list.")
        result.extend(batch)
        if len(batch)<100:return result
    raise GitHubError("Repository list exceeds local browsing limit.")

def _repos(token):
    result={}
    for inst in _pages(API+"/user/installations",token,"installations"):
        if inst.get("suspended_at"):continue
        for r in _pages(API+"/user/installations/"+str(int(inst["id"]))+"/repositories",token,"repositories"):
            result[r["full_name"]]={"name":r["full_name"],"branch":r["default_branch"],"private":bool(r["private"])}
    return sorted(result.values(),key=lambda r:r["name"].lower())

def repositories(root):
    with secure._locked(root):return _repos(_session(root)["access_token"])

def _repo(value):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",value) or any(x in (".","..") for x in value.split("/")):
        raise GitHubError("Invalid repository name.")
    return value

def _path(value):
    if not value or value.startswith("/") or "\\" in value or any(x in ("",".","..") for x in value.split("/")):
        raise GitHubError("Invalid repository file path.")
    return value

def _authorized(token,repo):
    repo=_repo(repo)
    if not any(x["name"]==repo for x in _repos(token)):
        raise GitHubError("Repository is not in your authorized GitHub App installations.")
    return repo

def _url(repo,path="",ref=""):
    url=API+"/repos/"+_repo(repo)+"/contents"
    if path:url+="/"+urllib.parse.quote(_path(path),safe="/")
    if ref:url+="?"+urllib.parse.urlencode({"ref":ref})
    return url

def browse(root,repo,ref,path=""):
    with secure._locked(root):
        token=_session(root)["access_token"];_authorized(token,repo)
        data=_http(_url(repo,path,ref),token)
        if not isinstance(data,list):raise GitHubError("Enter a directory path to browse.")
        return [{"path":x["path"],"type":x["type"],"size":x.get("size",0)} for x in data[:1000]]

def branches(root,repo):
    with secure._locked(root):
        token=_session(root)["access_token"];_authorized(token,repo)
        return [r["name"] for r in _pages(API+"/repos/"+repo+"/branches",token,None)]

def _doc(path):
    p=Path(_path(path))
    if p.suffix.lower() not in DOC_SUFFIXES or any(w in path.lower() for w in DENIED):
        raise GitHubError("Only explicitly selected ordinary Markdown/text/reStructuredText documents are supported for AI context.")
    return path

def _read_doc(token,repo,ref,path):
    d=_http(_url(repo,_doc(path),ref),token)
    if not isinstance(d,dict) or d.get("type")!="file" or d.get("encoding")!="base64" or int(d.get("size",0))>MAX_TEXT:
        raise GitHubError("Document must be an ordinary UTF-8 file under 24 KB.")
    try:
        raw=base64.b64decode("".join(d["content"].split()),validate=True)
        if len(raw)>MAX_TEXT:raise ValueError()
        text=raw.decode("utf-8")
    except (ValueError,UnicodeError,KeyError):raise GitHubError("Could not decode selected text file.") from None
    # Conservative credential-pattern filter; not a complete DLP scanner.
    if re.search(r"(?i)(-----BEGIN [^-]+PRIVATE KEY-----|(?:sk-(?:proj-)?|gh[pousr]_|github_pat_)[A-Za-z0-9_-]{16,}|(?:password|api[_ -]?key|access[_ -]?token)\s*[:=]\s*[\"']?[A-Za-z0-9_+/=-]{12,})",text):
        raise GitHubError("Potential credential found; file not sent to AI.")
    return {"path":path,"sha":d["sha"],"text":text}

def _linkpath(root,blend):
    if not blend:raise GitHubError("Save the .blend project before linking GitHub.")
    key=hashlib.sha256(os.path.normcase(os.path.realpath(blend)).encode()).hexdigest()
    return Path(root)/"github-projects"/(key+".json")

def link(root,blend,repo,ref,docs):
    if len(docs)>5 or len(set(docs))!=len(docs):raise GitHubError("Select at most five distinct documentation files.")
    for p in docs:_doc(p)
    if not ref or len(ref)>255:raise GitHubError("Specify a branch or commit.")
    p=_linkpath(root,blend)
    with secure._locked(root):
        r=_session(root);token=r["access_token"];_authorized(token,repo)
        commit=_http(API+"/repos/"+repo+"/commits/"+urllib.parse.quote(ref,safe=""),token)
        sha=commit.get("sha","")
        if not re.fullmatch(r"[a-f0-9]{40}",sha):raise GitHubError("Could not resolve Git reference.")
        for doc in docs:_read_doc(token,repo,sha,doc)
        p.parent.mkdir(parents=True,exist_ok=True)
        tmp=p.with_name(p.name+"."+uuid.uuid4().hex+".tmp")
        try:
            tmp.write_text(json.dumps({"repo":repo,"ref":ref,"docs":docs,"account":r["id"],"client":r["client"]}),encoding="utf-8")
            os.replace(tmp,p)
        finally:tmp.unlink(missing_ok=True)

def linked(root,blend):
    if not blend:return {}
    p=_linkpath(root,blend)
    if not p.exists():return {}
    try:return json.loads(p.read_text(encoding="utf-8"))
    except (ValueError,OSError):raise GitHubError("Could not read GitHub project link.") from None

def unlink(root,blend):
    _linkpath(root,blend).unlink(missing_ok=True)

def context(root,blend):
    info=linked(root,blend)
    if not info:raise GitHubError("Link this project and select documentation first.")
    with secure._locked(root):
        r=_session(root)
        if info["account"]!=r["id"] or info["client"]!=r["client"]:raise GitHubError("Project belongs to a different GitHub connection. Relink explicitly.")
        token=r["access_token"];repo=_authorized(token,info["repo"])
        sha=_http(API+"/repos/"+repo+"/commits/"+urllib.parse.quote(info["ref"],safe=""),token).get("sha","")
        if not re.fullmatch(r"[a-f0-9]{40}",sha):raise GitHubError("Could not resolve linked reference.")
        docs=[_read_doc(token,repo,sha,p) for p in info["docs"]]
        if sum(len(x["text"]) for x in docs)>60000:raise GitHubError("Combined selected documents exceed context limit.")
        return {"repository":repo,"commit":sha,"documents":docs}

MAX_ASSET_BYTES = 100 * 1024 * 1024
LFS_POINTER = re.compile(rb"\Aversion https://git-lfs\.github\.com/spec/v1\n oid sha256:([a-f0-9]{64})\n size ([0-9]{1,20})\n?\Z")


def _download_bytes(url, token, limit=MAX_ASSET_BYTES):
    if not url.startswith(API + "/repos/"):
        raise GitHubError("Unexpected GitHub download endpoint.")
    request = urllib.request.Request(url, headers={"Accept":"application/vnd.github.raw", "Authorization":"Bearer "+token,
                                                   "User-Agent":"Aurora-Nexus"})
    try:
        with urllib.request.build_opener(secure._NoRedirect()).open(request, timeout=45) as response:
            if response.status != 200:raise GitHubError("GitHub asset download failed.")
            declared = response.headers.get("Content-Length")
            if declared and int(declared) > limit:raise GitHubError("Asset exceeds the 100 MiB download limit.")
            data = response.read(limit+1)
        if len(data)>limit:raise GitHubError("Asset exceeds the 100 MiB download limit.")
        return data
    except urllib.error.HTTPError as exc:
        raise GitHubError("GitHub returned HTTP %d while downloading."%exc.code) from None
    except (OSError,ValueError):
        raise GitHubError("GitHub download failed.") from None


def _lfs_object(token, repo, oid, size):
    if size > MAX_ASSET_BYTES:
        raise GitHubError("Git LFS object exceeds the 100 MiB local transfer limit.")
    endpoint="https://github.com/"+_repo(repo)+".git/info/lfs/objects/batch"
    payload=json.dumps({"operation":"download","transfers":["basic"],"objects":[{"oid":oid,"size":size}]}).encode()
    auth=base64.b64encode(("x-access-token:"+token).encode()).decode()
    request=urllib.request.Request(endpoint,data=payload,headers={"Authorization":"Basic "+auth,
        "Accept":"application/vnd.git-lfs+json","Content-Type":"application/vnd.git-lfs+json","User-Agent":"Aurora-Nexus"})
    try:
        with urllib.request.build_opener(secure._NoRedirect()).open(request,timeout=30) as response:raw=response.read(200_001)
        if len(raw)>200_000:raise GitHubError("Git LFS response exceeded the limit.")
        data=json.loads(raw);obj=data["objects"][0];action=obj["actions"]["download"]
    except urllib.error.HTTPError as exc:raise GitHubError("Git LFS batch request failed (HTTP %d)."%exc.code) from None
    except (OSError,ValueError,KeyError,IndexError,TypeError):raise GitHubError("Git LFS batch response was invalid.") from None
    if obj.get("oid")!=oid or int(obj.get("size",-1))!=size:raise GitHubError("Git LFS object metadata mismatch.")
    href=action.get("href","");parsed=urllib.parse.urlparse(href)
    allowed=parsed.scheme=="https" and not parsed.username and parsed.hostname and (parsed.hostname=="github.com" or parsed.hostname.endswith(".githubusercontent.com") or parsed.hostname.endswith(".amazonaws.com") or parsed.hostname.endswith(".blob.core.windows.net"))
    if not allowed:raise GitHubError("Git LFS supplied an untrusted download host.")
    headers=action.get("header",{})
    if not isinstance(headers,dict) or any("\r" in str(k)+str(v) or "\n" in str(k)+str(v) for k,v in headers.items()):
        raise GitHubError("Git LFS download headers were invalid.")
    try:
        req=urllib.request.Request(href,headers={str(k):str(v) for k,v in headers.items()},method="GET")
        with urllib.request.build_opener(secure._NoRedirect()).open(req,timeout=60) as response:content=response.read(size+1)
    except (OSError,urllib.error.HTTPError):raise GitHubError("Git LFS object download failed.") from None
    if len(content)!=size or hashlib.sha256(content).hexdigest()!=oid:raise GitHubError("Git LFS object failed size or SHA-256 verification.")
    return content


def download_asset(root, repo, ref, path):
    repo=_repo(repo);path=_path(path)
    if not ref or len(ref)>255:raise GitHubError("Choose a branch or commit.")
    with secure._locked(root):
        record=_session(root);token=record["access_token"];_authorized(token,repo)
        url=_url(repo,path,ref)
        data=_download_bytes(url,token)
    pointer=LFS_POINTER.fullmatch(data)
    if pointer:
        oid=pointer.group(1).decode("ascii");size=int(pointer.group(2))
        with secure._locked(root):
            token=_session(root)["access_token"]
            data=_lfs_object(token,repo,oid,size)
    if not data:raise GitHubError("GitHub returned an empty file.")
    suffix=Path(path).suffix.lower()
    if suffix in {".exe",".dll",".msi",".bat",".cmd",".ps1",".sh",".com"}:
        raise GitHubError("Executable downloads are blocked in the Asset Library.")
    cache=Path(root)/"aurora-github-assets"/hashlib.sha256((repo+"\0"+ref+"\0"+path).encode()).hexdigest()
    cache.mkdir(parents=True,exist_ok=True)
    target=cache/(Path(path).name)
    temporary=target.with_name(target.name+"."+uuid.uuid4().hex+".part")
    try:
        temporary.write_bytes(data);os.replace(temporary,target)
    finally:temporary.unlink(missing_ok=True)
    return str(target),hashlib.sha256(data).hexdigest(),len(data)
