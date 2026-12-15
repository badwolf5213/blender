# SPDX-License-Identifier: GPL-2.0-or-later
"""Explicitly selected OpenAI-compatible local AI endpoint configuration."""
import json
import os
import ipaddress
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

import bpy
from bpy.props import StringProperty
from bpy.types import Operator
from . import aurora_alice_credentials as credentials
from . import aurora_alice_credentials as credentials

TOKEN_TARGET = "Aurora Systems/Aurora Nexus/Alice/Local AI"


def _path():
    return Path(bpy.utils.user_resource('CONFIG', create=True)) / "aurora-local-ai.json"


def config():
    try:
        data=json.loads(_path().read_text(encoding="utf-8"))
        return {"endpoint":data.get("endpoint","http://127.0.0.1:3000/v1/chat/completions"),"model":data.get("model","")}
    except (OSError,ValueError,TypeError):
        return {"endpoint":"http://127.0.0.1:3000/v1/chat/completions","model":""}


def save(endpoint,model):
    parsed=urllib.parse.urlparse(endpoint.strip())
    if parsed.scheme not in {"http","https"} or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Enter an HTTP(S) endpoint without embedded credentials.")
    if parsed.scheme == "http" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
        try:
            private = ipaddress.ip_address(parsed.hostname).is_private
        except ValueError:
            private = False
        if not private:
            raise ValueError("Use HTTPS for public endpoints. HTTP is limited to local/private network hosts.")
    if not model.strip() or len(model)>128:
        raise ValueError("Enter the model name advertised by the local service.")
    data={"endpoint":endpoint.strip(),"model":model.strip()}
    path=_path();path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix(".tmp")
    try:tmp.write_text(json.dumps(data,indent=2),encoding="utf-8");os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)
    return data


def _api_key():
    return credentials._read(TOKEN_TARGET)


def model_ids():
    endpoint=config()["endpoint"]
    base=endpoint.rsplit("/",2)[0]
    url=base+"/models"
    if not url.startswith(("http://127.0.0.1", "http://localhost", "https://", "http://10.", "http://192.168.", "http://172.")):
        raise RuntimeError("Local model endpoint is not allowed.")
    headers={"Authorization":"Bearer "+_api_key()} if _api_key() else {}
    try:
        with urllib.request.build_opener(_NoRedirect()).open(urllib.request.Request(url,headers=headers),timeout=15) as response:raw=response.read(500_001)
        data=json.loads(raw)
        return sorted({item["id"] for item in data.get("data",[]) if isinstance(item.get("id"),str)})
    except (OSError,ValueError,KeyError,TypeError,urllib.error.URLError):
        raise RuntimeError("Model discovery failed. Check the endpoint and local service.") from None


def request(messages, model="", instructions=""):

    data=config();endpoint=data["endpoint"]
    selected=(model or data["model"]).strip()
    if not selected:raise RuntimeError("Configure a local model first.")
    payload={"model":selected,"messages":([{"role":"system","content":instructions}] if instructions else [])+messages,"stream":False}
    headers={"Content-Type":"application/json"}
    key=_api_key()
    if key:headers["Authorization"]="Bearer "+key
    req=urllib.request.Request(endpoint,data=json.dumps(payload).encode(),headers=headers,method="POST")
    opener=urllib.request.build_opener(urllib.request.HTTPHandler(),urllib.request.HTTPSHandler(),_NoRedirect())
    try:
        with opener.open(req,timeout=120) as response:raw=response.read(2_000_001)
    except urllib.error.HTTPError as exc:raise RuntimeError(f"Local AI request failed (HTTP {exc.code}).") from None
    except (urllib.error.URLError,TimeoutError,OSError):raise RuntimeError("Local AI endpoint unavailable. No provider fallback was attempted.") from None
    if len(raw)>2_000_000:raise RuntimeError("Local AI response exceeded size limit.")
    try:result=json.loads(raw);answer=result["choices"][0]["message"]["content"]
    except (ValueError,KeyError,IndexError,TypeError):raise RuntimeError("Local AI returned an unsupported response format.") from None
    if not isinstance(answer,str) or not answer.strip():raise RuntimeError("Local AI returned an empty response.")
    return answer


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None


class WM_OT_aurora_local_ai_config(Operator):
    bl_idname="wm.aurora_local_ai_config";bl_label="Configure Local Alice Provider"
    endpoint:StringProperty(name="OpenAI-compatible chat endpoint",maxlen=500)
    model:StringProperty(name="Model name",maxlen=128)
    token:StringProperty(name="Optional endpoint token",subtype='PASSWORD',maxlen=2048,options={'SKIP_SAVE'})
    clear_token:bpy.props.BoolProperty(name="Remove saved endpoint token",default=False)
    discover:bpy.props.BoolProperty(name="List available model IDs",default=False)
    test_connection:bpy.props.BoolProperty(name="Test selected local endpoint",default=False)
    def invoke(self,context,event):
        data=config();self.endpoint=data["endpoint"];self.model=data["model"];self.token="";self.clear_token=False;self.discover=False;self.test_connection=False
        return context.window_manager.invoke_props_dialog(self,width=600)
    def draw(self,context):
        self.layout.prop(self,"endpoint");self.layout.prop(self,"model");self.layout.prop(self,"token");self.layout.prop(self,"clear_token");self.layout.prop(self,"discover");self.layout.prop(self,"test_connection")
        self.layout.label(text="Connection is used only when Local AI is selected.")
        self.layout.label(text="No automatic switch to ChatGPT or paid API.")
    def execute(self,context):
        try:
            save(self.endpoint,self.model)
            if self.clear_token:credentials._delete_secret(TOKEN_TARGET)
            elif self.token:credentials._write_secret(TOKEN_TARGET,self.token)
            if self.discover:
                ids=model_ids()
                self.report({'INFO'},"Models: "+(", ".join(ids[:8]) if ids else "none reported"))
            if self.test_connection:
                answer=request([{"role":"user","content":"Reply with the single word connected."}],self.model)
                if not answer.strip():raise RuntimeError("Local endpoint returned no answer.")
                self.report({'INFO'},"Local provider connection and model response succeeded.")
        except (OSError,ValueError,RuntimeError) as exc:self.report({'ERROR'},str(exc));return {'CANCELLED'}
        return {'FINISHED'}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None


classes=(WM_OT_aurora_local_ai_config,)
