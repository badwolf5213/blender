# SPDX-License-Identifier: GPL-2.0-or-later
"""Aurora Nexus release discovery. Download/install remains gated on signed packages."""
import json
import re
import urllib.error
import urllib.request

import bpy
from bpy.types import Operator, Panel
from . import aurora_modules as modules
from . import aurora_nexus_identity as identity

RELEASES="https://api.github.com/repos/badwolf5213/blender/releases?per_page=30"


def _request():
    request=urllib.request.Request(RELEASES,headers={"Accept":"application/vnd.github+json","User-Agent":"Aurora-Nexus"})
    try:
        with urllib.request.urlopen(request,timeout=15) as response:raw=response.read(1_000_001)
    except urllib.error.HTTPError as exc:raise RuntimeError(f"GitHub returned HTTP {exc.code}.") from None
    except (OSError,TimeoutError):raise RuntimeError("Release service is unavailable.") from None
    if len(raw)>1_000_000:raise RuntimeError("Release response exceeded size limit.")
    try:data=json.loads(raw)
    except ValueError:raise RuntimeError("Release service returned invalid data.") from None
    return data


def _version(tag):
    match=re.search(r"(?:aurora[-_ ]?nexus[-_ ]?)?v?(\d+)\.(\d+)\.(\d+)",tag,re.I)
    return tuple(map(int,match.groups())) if match else None


def releases(channel="stable"):
    data=_request();result=[]
    for item in data:
        if item.get("draft"):continue
        tag=item.get("tag_name","")
        if not tag.lower().startswith(("aurora-nexus", "nexus")) and not tag.startswith("v1."):continue
        pre=bool(item.get("prerelease"))
        if channel=="stable" and pre:continue
        if channel=="beta" and not pre:continue
        if channel=="development":continue
        version=_version(tag)
        if version:result.append({"version":version,"tag":tag,"name":item.get("name") or tag,
            "url":item.get("html_url",""),"notes":str(item.get("body", ""))[:8000],
            "assets":[{"name":a.get("name"),"size":a.get("size"),"url":a.get("browser_download_url")}
                      for a in item.get("assets",[]) if a.get("name") and a.get("browser_download_url")]})
    return sorted(result,key=lambda x:x["version"],reverse=True)


class WM_OT_aurora_update_check(Operator):
    bl_idname="wm.aurora_update_check";bl_label="Check for Aurora Nexus Updates"
    channel:bpy.props.EnumProperty(items=[("stable","Stable",""),("beta","Beta",""),("development","Development","")],default="stable")
    def execute(self,context):
        try:
            found=releases(self.channel)
            current=_version(identity.VERSION)
            candidate=next((r for r in found if current and r["version"]>current),None)
            context.scene["aurora_update_status"]="Update available" if candidate else "No newer release found"
            context.scene["aurora_update_notes"]=(candidate["name"]+"\n"+candidate["notes"] if candidate else "")
            context.scene["aurora_update_url"]=candidate["url"] if candidate else ""
        except (RuntimeError,ValueError,TypeError) as exc:
            context.scene["aurora_update_status"]="Check failed: "+str(exc)[:180]
        return {'FINISHED'}


class VIEW3D_PT_aurora_updates(Panel):
    bl_space_type='VIEW_3D';bl_region_type='UI';bl_category="OpenSim Studio"
    bl_label="Aurora Nexus Updates";bl_options={'DEFAULT_CLOSED'}
    @classmethod
    def poll(cls,context):return modules.enabled("updates")
    def draw(self,context):
        layout=self.layout
        layout.label(text="Installed version: "+identity.VERSION)
        layout.operator_menu_enum("wm.aurora_update_check", "channel", text="Check for Updates")
        layout.label(text=context.scene.get("aurora_update_status","Not checked"))
        url=context.scene.get("aurora_update_url","")
        if url:layout.operator("wm.url_open",text="View Release Notes").url=url
        if context.scene.get("aurora_update_notes"):
            for line in context.scene["aurora_update_notes"].splitlines()[:18]:
                layout.label(text=line[:90])
        layout.label(text="Package signatures and installer verification are not implemented.")
        layout.label(text="Downloads and installs are disabled during feature development.")


classes=(WM_OT_aurora_update_check,VIEW3D_PT_aurora_updates)
