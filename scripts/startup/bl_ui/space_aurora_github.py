# SPDX-License-Identifier: GPL-2.0-or-later
"""Native GitHub workspace controls."""
import json
import queue
import threading
from pathlib import Path
import webbrowser
import bpy
from bpy.props import StringProperty,EnumProperty
from bpy.types import Operator,Panel
from . import aurora_github as gh

def root():return Path(bpy.utils.user_resource('CONFIG',create=True))
def online():return getattr(bpy.app,"online_access",True)

class VIEW3D_OT_aurora_github_login(Operator):
    bl_idname="view3d.aurora_github_login"
    bl_label="Sign in with GitHub"
    client: StringProperty(name="GitHub App Client ID",maxlen=100,options={'SKIP_SAVE'})
    _busy=False

    @classmethod
    def poll(cls,context):return not cls._busy

    def invoke(self,context,event):
        if not online():
            self.report({'ERROR'},"Enable online access first.");return {'CANCELLED'}
        try:self.client=gh._load(root()).get("client","")
        except gh.GitHubError:self.client=""
        return context.window_manager.invoke_props_dialog(self,width=530)

    def draw(self,context):
        self.layout.prop(self,"client")
        self.layout.label(text="Use the public Client ID of your registered GitHub App.")
        self.layout.label(text="Enable Device Flow and install it on selected repositories.")
        self.layout.operator("wm.url_open",text="Register GitHub App").url="https://github.com/settings/apps/new"
        self.layout.operator("wm.url_open",text="Manage GitHub Apps").url="https://github.com/settings/apps"

    def execute(self,context):
        if not online():return {'CANCELLED'}
        try:device=gh.start(self.client.strip())
        except (RuntimeError,ValueError,KeyError) as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
        context.window_manager.clipboard=device["user_code"]
        webbrowser.open("https://github.com/login/device")
        self.report({'INFO'},"Enter GitHub code "+device["user_code"]+" (copied to clipboard). Esc cancels.")
        self._result=queue.Queue();self._cancel=threading.Event()
        results=self._result;cancel=self._cancel;folder=root()
        def worker():
            try:results.put((True,"Connected to GitHub as "+gh.finish(folder,device,cancel)))
            except Exception:results.put((False,"GitHub authorization failed, was declined or expired."))
        type(self)._busy=True
        threading.Thread(target=worker,daemon=True).start()
        self._timer=context.window_manager.event_timer_add(0.5,window=context.window)
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def modal(self,context,event):
        if event.type=="ESC":self._cancel.set()
        if event.type not in ("TIMER","ESC"):return {'PASS_THROUGH'}
        try:ok,msg=self._result.get_nowait()
        except queue.Empty:return {'PASS_THROUGH'}
        context.window_manager.event_timer_remove(self._timer);type(self)._busy=False
        self.report({'INFO'} if ok else {'WARNING'},msg)
        if context.area:context.area.tag_redraw()
        return {'FINISHED'} if ok else {'CANCELLED'}

class VIEW3D_OT_aurora_github_logout(Operator):
    bl_idname="view3d.aurora_github_logout"
    bl_label="Disconnect GitHub locally"
    def invoke(self,context,event):return context.window_manager.invoke_confirm(self,event)
    def execute(self,context):
        if VIEW3D_OT_aurora_github_login._busy:return {'CANCELLED'}
        try:gh.disconnect(root())
        except (RuntimeError,OSError) as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
        self.report({'INFO'},"Local credentials removed. Revoke remote access in GitHub settings.")
        return {'FINISHED'}

_repos=[]
def repo_items(self,context):return _repos

class VIEW3D_OT_aurora_github_link(Operator):
    bl_idname="view3d.aurora_github_link"
    bl_label="Link GitHub Project"
    repo: EnumProperty(name="Authorized repository",items=repo_items)
    ref: StringProperty(name="Branch or commit",maxlen=255)
    docs: StringProperty(name="Documentation paths (separate with ;)",maxlen=2000)
    def invoke(self,context,event):
        global _repos
        if not online() or not bpy.data.filepath:
            self.report({'ERROR'},"Save your .blend and enable online access first.");return {'CANCELLED'}
        try:
            records=gh.repositories(root())
            _repos=[(r["name"],r["name"],"Default branch: "+r["branch"]) for r in records]
            if not _repos:raise gh.GitHubError("Install your GitHub App on selected repositories first.")
            saved=gh.linked(root(),bpy.data.filepath)
            self.repo=saved.get("repo") if saved.get("repo") in {r["name"] for r in records} else records[0]["name"]
            self.ref=saved.get("ref","") or next(r["branch"] for r in records if r["name"]==self.repo)
            self.docs=";".join(saved.get("docs",[]))
        except (RuntimeError,ValueError,OSError) as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(self,width=640)
    def draw(self,context):
        self.layout.prop(self,"repo");self.layout.prop(self,"ref");self.layout.prop(self,"docs")
        self.layout.label(text="Select up to five ordinary documentation files.")
        self.layout.label(text="No contents go to OpenAI unless you opt in on Ask Alice.")
    def execute(self,context):
        if not online():return {'CANCELLED'}
        try:gh.link(root(),bpy.data.filepath,self.repo,self.ref.strip(),[p.strip() for p in self.docs.split(";") if p.strip()])
        except (RuntimeError,ValueError,OSError) as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
        self.report({'INFO'},"GitHub project linked.");return {'FINISHED'}

class VIEW3D_OT_aurora_github_unlink(Operator):
    bl_idname="view3d.aurora_github_unlink"
    bl_label="Unlink GitHub Project"
    def execute(self,context):
        try:gh.unlink(root(),bpy.data.filepath)
        except (RuntimeError,OSError) as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
        return {'FINISHED'}

_listing=[]
class VIEW3D_OT_aurora_github_browse(Operator):
    bl_idname="view3d.aurora_github_browse"
    bl_label="Browse Linked Repository"
    directory: StringProperty(name="Directory (blank = root)",maxlen=1000)
    def invoke(self,context,event):
        self.directory=""
        return context.window_manager.invoke_props_dialog(self,width=550)
    def draw(self,context):self.layout.prop(self,"directory")
    def execute(self,context):
        global _listing
        if not online():return {'CANCELLED'}
        try:
            info=gh.linked(root(),bpy.data.filepath)
            if not info:raise gh.GitHubError("Link a GitHub project first.")
            _listing=gh.browse(root(),info["repo"],info["ref"],self.directory.strip())
        except (RuntimeError,OSError) as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
        return {'FINISHED'}

class VIEW3D_OT_aurora_github_copy_listing(Operator):
    bl_idname="view3d.aurora_github_copy_listing"
    bl_label="Copy Repository Listing"
    def execute(self,context):
        context.window_manager.clipboard="\n".join(x["type"]+" "+x["path"] for x in _listing)
        return {'FINISHED'}

class VIEW3D_PT_aurora_github(Panel):
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category="Alice"
    bl_label="GitHub Workspace"
    def draw(self,context):
        l=self.layout
        l.label(text="GitHub: "+gh.status(root()))
        l.operator("view3d.aurora_github_login")
        l.operator("view3d.aurora_github_logout")
        l.operator("wm.url_open",text="Manage Authorized GitHub Apps").url="https://github.com/settings/applications"
        l.operator("view3d.aurora_github_link")
        try:info=gh.linked(root(),bpy.data.filepath)
        except gh.GitHubError:info={}
        if info:
            l.label(text=info["repo"]+" @ "+info["ref"])
            for doc in info["docs"]:l.label(text=doc)
            l.operator("view3d.aurora_github_unlink")
            l.operator("view3d.aurora_github_browse")
            if _listing:
                l.operator("view3d.aurora_github_copy_listing")
                for item in _listing[:30]:l.label(text=item["type"]+" "+item["path"])
                if len(_listing)>30:l.label(text="Copy listing for all entries.")
        l.label(text="Read-only preview. No automatic uploads.")

classes=(VIEW3D_OT_aurora_github_login,VIEW3D_OT_aurora_github_logout,VIEW3D_OT_aurora_github_link,VIEW3D_OT_aurora_github_unlink,VIEW3D_OT_aurora_github_browse,VIEW3D_OT_aurora_github_copy_listing,VIEW3D_PT_aurora_github)
