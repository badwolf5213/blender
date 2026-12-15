# SPDX-License-Identifier: GPL-2.0-or-later
"""Official Sign in with ChatGPT public-client flow, Windows local preview.
No browser credentials, no API-key fallback. See AURORA_CHATGPT.md.
"""
import base64
import contextlib
import ctypes
import hashlib
import hmac
import http.server
import json
import os
from pathlib import Path
import secrets
import sys
import time
import urllib.parse
import urllib.request
import urllib.error
import uuid
import webbrowser
from ctypes import wintypes

ISSUER = "https://auth.openai.com"
RESOURCE = "https://api.openai.com/v1"
DISCOVERY = ISSUER + "/.well-known/openid-configuration"
TOKEN = ISSUER + "/api/accounts/oauth/token"
SCOPE = "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct"
PLAN = "chatgpt.tokens.use.direct"
APP = "Aurora Nexus"

class AuthError(RuntimeError):
    pass

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def _open(req, timeout=30):
    try:
        return urllib.request.build_opener(_NoRedirect()).open(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        raise AuthError("OpenAI request rejected (HTTP %d). Check account, consent and usage settings. No API fallback." % e.code) from None
    except (OSError, ValueError):
        raise AuthError("Could not connect to OpenAI. No API fallback.") from None

def _json(url, form=None, token=None):
    headers = {"Accept":"application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = None
    if form is not None:
        body = urllib.parse.urlencode(form).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    with _open(urllib.request.Request(url, data=body, headers=headers)) as r:
        data = r.read(2_000_001)
    if len(data)>2_000_000:
        raise AuthError("Unexpectedly large OpenAI response.")
    try:
        return json.loads(data)
    except ValueError:
        raise AuthError("Invalid OpenAI response.") from None

def _official_url(url):
    p=urllib.parse.urlsplit(url)
    if p.scheme!="https" or p.netloc!="auth.openai.com" or p.fragment:
        raise AuthError("Unexpected identity provider URL.")
    return url

def _discovery():
    doc=_json(DISCOVERY)
    if doc.get("issuer") != ISSUER:
        raise AuthError("Unexpected OpenAI identity issuer.")
    return doc

def _jwt_library():
    # Standard maintained JWT/cryptography libraries bundled with Windows preview.
    deps=Path(__file__).resolve().parents[4]/"nexus-auth-deps"
    if deps.is_dir() and str(deps) not in sys.path:
        sys.path.append(str(deps))
    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa
    return jwt, rsa

def _identity(token, client, nonce):
    try:
        jwt, _ = _jwt_library()
        doc=_discovery()
        keys=_json(_official_url(doc["jwks_uri"]))
        header=jwt.get_unverified_header(token)
        if header.get("alg")!="RS256":
            raise AuthError("Unexpected OpenAI ID-token algorithm.")
        match=[k for k in keys["keys"] if k.get("kid")==header.get("kid") and k.get("kty")=="RSA"]
        if len(match)!=1:
            raise AuthError("ID-token signing key could not be identified.")
        claims=jwt.decode(token,jwt.PyJWK.from_dict(match[0]).key,algorithms=["RS256"],
                          issuer=ISSUER,audience=client,options={"require":["exp","iss","aud","sub","nonce"]})
        if not hmac.compare_digest(str(claims["nonce"]),nonce):
            raise AuthError("ID-token nonce mismatch.")
        if isinstance(claims["aud"],list) and len(claims["aud"])>1 and claims.get("azp")!=client:
            raise AuthError("ID-token authorized party mismatch.")
        return {"subject":str(claims["sub"]),"email":str(claims.get("email",""))}
    except AuthError:
        raise
    except Exception:
        raise AuthError("OpenAI identity validation failed. No credentials were accepted.") from None

class _Blob(ctypes.Structure):
    _fields_=[("cbData",wintypes.DWORD),("pbData",ctypes.POINTER(ctypes.c_ubyte))]

def _dpapi(data, decrypt=False):
    if sys.platform!="win32":
        raise AuthError("Protected ChatGPT sign-in is currently implemented for Windows only.")
    source=(ctypes.c_ubyte*len(data)).from_buffer_copy(data)
    inp=_Blob(len(data),source)
    out=_Blob()
    crypt=ctypes.WinDLL("crypt32",use_last_error=True)
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    func=crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    func.argtypes=[ctypes.POINTER(_Blob),ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(_Blob)]
    func.restype=wintypes.BOOL
    kernel.LocalFree.argtypes=[ctypes.c_void_p]
    kernel.LocalFree.restype=ctypes.c_void_p
    try:
        if not func(ctypes.byref(inp),None,None,None,None,1,ctypes.byref(out)):
            raise AuthError("Windows could not protect or read Alice credentials.")
        return ctypes.string_at(out.pbData,out.cbData)
    finally:
        ctypes.memset(source,0,len(data))
        if out.pbData:
            ctypes.memset(out.pbData,0,out.cbData)
            kernel.LocalFree(out.pbData)

def _load(root):
    p=Path(root)/"chatgpt-session.dpapi"
    if not p.exists():
        return {"host":"urn:uuid:"+str(uuid.uuid4()),"active":"","profiles":{}}
    try:
        return json.loads(_dpapi(p.read_bytes(),True))
    except AuthError:
        raise
    except Exception:
        raise AuthError("Saved ChatGPT credentials could not be read.") from None

def _save(root,db):
    p=Path(root)/"chatgpt-session.dpapi"
    temp=p.with_name(p.name+"."+uuid.uuid4().hex+".tmp")
    try:
        temp.write_bytes(_dpapi(json.dumps(db).encode()))
        os.replace(temp,p)
    finally:
        temp.unlink(missing_ok=True)

@contextlib.contextmanager
def _locked(root):
    if sys.platform!="win32":
        raise AuthError("ChatGPT sign-in is currently supported on Windows.")
    import msvcrt
    Path(root).mkdir(parents=True,exist_ok=True)
    with open(Path(root)/"chatgpt-session.lock","a+b") as f:
        if f.tell()==0:
            f.write(b"0");f.flush()
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            raise AuthError("Another Nexus window is managing this connection. Try again when it finishes.") from None
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)

def _callback(server_state, verifier, nonce, host, client):
    result={}
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass
        def do_GET(self):
            parsed=urllib.parse.urlsplit(self.path)
            if parsed.path!="/auth/callback":
                self.send_error(404);return
            params=urllib.parse.parse_qs(parsed.query)
            if not hmac.compare_digest(params.get("state",[""])[0],server_state):
                self.send_error(400);return
            result.update({k:v[0] for k,v in params.items() if len(v)==1})
            self.send_response(200)
            self.send_header("Content-Type","text/plain; charset=utf-8")
            self.send_header("Cache-Control","no-store")
            self.end_headers()
            self.wfile.write(b"Return to Aurora Nexus to see the connection result. You may close this tab.")
    with http.server.HTTPServer(("127.0.0.1",0),Handler) as server:
        server.timeout=1
        redirect="http://127.0.0.1:%d/auth/callback"%server.server_port
        challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        params={"client_id":client,"ext_agent_host_id":host,"response_type":"code",
                "redirect_uri":redirect,"scope":SCOPE,"resource":RESOURCE,"state":server_state,
                "nonce":nonce,"code_challenge_method":"S256","code_challenge":challenge}
        if client=="dynamic_agent_client":
            params["agent_name_hint"]=APP
        if not webbrowser.open(ISSUER+"/api/accounts/authorize?"+urllib.parse.urlencode(params)):
            raise AuthError("Could not open the system browser.")
        deadline=time.monotonic()+180
        while not result and time.monotonic()<deadline:
            server.handle_request()
    if "error" in result or not result.get("code"):
        raise AuthError("ChatGPT authorization declined or timed out.")
    issued=result.get("client_id",client)
    if not issued or issued=="dynamic_agent_client" or (client!="dynamic_agent_client" and issued!=client):
        raise AuthError("Missing or inconsistent client registration.")
    return issued,result["code"],redirect

def _tokens(response, prior=None):
    if str(response.get("token_type","")).lower()!="bearer" or not response.get("access_token"):
        raise AuthError("OpenAI did not return a usable access token.")
    expires=float(response.get("expires_in",0))
    if not 0<expires<=86400*30:
        raise AuthError("Unexpected access-token lifetime.")
    scopes=response.get("scope")
    if scopes is None and prior is not None:
        scopes=" ".join(prior.get("scopes",[]))
    if not isinstance(scopes,str):
        raise AuthError("No verified ChatGPT plan permission returned.")
    return {"access_token":response["access_token"],
            "refresh_token":response.get("refresh_token") or (prior or {}).get("refresh_token",""),
            "id_token":response.get("id_token") or (prior or {}).get("id_token",""),
            "scopes":scopes.split(),"expires_at":time.time()+expires,"verified":False}

def sign_in(root,new=False):
    with _locked(root):
        db=_load(root)
        _save(root,db) # persist host ID before opening browser
        previous=db["profiles"].get(db["active"],{}) if not new else {}
        if not previous and not new:
            pending=[p for p in db["profiles"].values() if not p.get("subject")]
            if len(pending)==1: previous=pending[0]
        client=previous.get("client_id","dynamic_agent_client")
        state,nonce,verifier=(secrets.token_urlsafe(48) for _ in range(3))
        issued,code,redirect=_callback(state,verifier,nonce,db["host"],client)
        # retain incomplete registration, separate from existing active credentials
        if issued not in db["profiles"]:
            db["profiles"][issued]={"client_id":issued,"email":"","subject":"","scopes":[]}
            _save(root,db)
        response=_json(TOKEN,{"grant_type":"authorization_code","client_id":issued,
                  "code":code,"code_verifier":verifier,"redirect_uri":redirect,"resource":RESOURCE})
        identity=_identity(response.get("id_token",""),issued,nonce)
        if previous.get("subject") and identity["subject"]!=previous["subject"]:
            raise AuthError("Returned identity differs from selected account.")
        record={"client_id":issued,**identity,**_tokens(response)}
        db["profiles"][issued]=record
        db["active"]=issued
        _save(root,db)
        return "ChatGPT connected. Verify plan usage." if PLAN in record["scopes"] else "Signed in, but ChatGPT plan usage was not granted."

def profiles(root):
    db=_load(root)
    return db["active"],[(key,p.get("email") or "Pending registration",PLAN in p.get("scopes",[])) for key,p in db["profiles"].items()]

def select(root,client):
    with _locked(root):
        db=_load(root)
        if client not in db["profiles"]:
            raise AuthError("Unknown account registration.")
        db["active"]=client
        _save(root,db)

def status(root):
    try:
        db=_load(root)
        p=db["profiles"].get(db["active"],{})
        if not p.get("access_token"):
            return "ChatGPT not connected"
        label=p.get("email") or "Connected account"
        if PLAN not in p.get("scopes",[]):
            return label+" | plan permission not granted"
        if p.get("expires_at",0)<=time.time():
            return label+" | renewal needed"
        return label+(" | plan request verified" if p.get("verified") else " | plan authorized, not tested")
    except AuthError:
        return "ChatGPT credentials unavailable"

def _session(root):
    db=_load(root)
    p=db["profiles"].get(db["active"],{})
    if PLAN not in p.get("scopes",[]) or not p.get("access_token"):
        raise AuthError("Connect ChatGPT and grant plan usage first. No API fallback.")
    if p["expires_at"]<=time.time()+90:
        if not p.get("refresh_token"):
            raise AuthError("Reconnect ChatGPT to renew access.")
        response=_json(TOKEN,{"grant_type":"refresh_token","client_id":p["client_id"],
                       "refresh_token":p["refresh_token"],"resource":RESOURCE})
        refreshed=_tokens(response,p)
        # Preserve verified identity from the original authorization. A refresh
        # response is not used as a new identity assertion.
        refreshed["id_token"]=p.get("id_token","")
        p.update(refreshed)
        _save(root,db)
        if PLAN not in p["scopes"]:
            raise AuthError("ChatGPT plan permission was removed.")
    return db,p

def _stream(response):
    chunks=[];complete=False;size=0;event=[]
    while True:
        line=response.readline(262145)
        if not line: break
        size+=len(line)
        if len(line)>262144 or size>4_000_000:
            raise AuthError("ChatGPT response exceeded local size limit.")
        if line.startswith(b"data:"):
            event.append(line[5:].strip())
        elif not line.strip() and event:
            raw=b"\n".join(event);event=[]
            if raw==b"[DONE]":break
            try: item=json.loads(raw)
            except ValueError: raise AuthError("Invalid ChatGPT response stream.") from None
            kind=item.get("type")
            if kind=="response.output_text.delta": chunks.append(item.get("delta",""))
            elif kind in {"response.failed","response.incomplete","error"}:
                raise AuthError("ChatGPT request did not complete. Check usage, permissions and model. No API fallback.")
            elif kind=="response.completed":
                complete=True;break
    if not complete or not "".join(chunks).strip():
        raise AuthError("ChatGPT did not return a completed text response.")
    return "".join(chunks)

def models(root):
    with _locked(root):
        _,p=_session(root)
        catalog=_json(RESOURCE+"/models",token=p["access_token"])
        return [(m["slug"],m.get("display_name",m["slug"])) for m in catalog.get("models",[]) if m.get("visibility")=="list" and m.get("slug")]

def request(root,messages,model,instructions):
    with _locked(root):
        db,p=_session(root)
        catalog=_json(RESOURCE+"/models",token=p["access_token"])
        choices=[m["slug"] for m in catalog.get("models",[]) if m.get("visibility")=="list" and m.get("slug")]
        if not choices or (model and model not in choices):
            raise AuthError("No eligible selected ChatGPT model. Leave model blank to use the first available model.")
        payload={"model":model or choices[0],"input":messages,"instructions":instructions,"store":False,"stream":True}
        req=urllib.request.Request(RESOURCE+"/responses",data=json.dumps(payload).encode(),
              headers={"Authorization":"Bearer "+p["access_token"],"Content-Type":"application/json","Accept":"text/event-stream"})
        with _open(req,timeout=90) as response:
            text=_stream(response)
        p["verified"]=True
        _save(root,db)
        return text

def sign_out(root):
    with _locked(root):
        db=_load(root);p=db["profiles"].get(db["active"])
        confirmed=True
        if p:
            if p.get("refresh_token"):
                confirmed=False
                for delay in (0,1,2):
                    if delay:time.sleep(delay)
                    try:
                        url=_official_url(_discovery()["revocation_endpoint"])
                        body=urllib.parse.urlencode({"token":p["refresh_token"],"token_type_hint":"refresh_token","client_id":p["client_id"]}).encode()
                        with _open(urllib.request.Request(url,data=body,headers={"Content-Type":"application/x-www-form-urlencoded"})) as response:
                            confirmed=response.status==200
                        if confirmed:break
                    except Exception:pass
            for key in ("access_token","refresh_token","id_token","expires_at","scopes","verified"):
                p.pop(key,None)
            _save(root,db)
        return "Signed out." if confirmed else "Signed out locally. Remote revocation unconfirmed; disconnect Nexus in ChatGPT settings."
