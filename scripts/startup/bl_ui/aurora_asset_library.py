# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline-first local asset index. Indexed files are metadata only and never executed."""
import hashlib
import json
import os
from pathlib import Path
import queue
import threading
import time

import bpy
from bpy.props import StringProperty
from bpy.types import Operator, Panel
from . import aurora_modules as modules

TYPES = {".blend": "Blender Project", ".dae": "COLLADA", ".fbx": "FBX", ".obj": "OBJ",
         ".gltf": "glTF", ".glb": "glTF", ".stl": "STL", ".abc": "Alembic",
         ".usd": "USD", ".usda": "USD", ".usdc": "USD", ".3ds": "3DS", ".png": "Image",
         ".jpg": "Image", ".jpeg": "Image", ".tif": "Image", ".tiff": "Image", ".webp": "Image",
         ".bmp": "Image", ".tga": "Image", ".exr": "Image", ".hdr": "Image", ".wav": "Sound",
         ".ogg": "Sound", ".mp3": "Sound", ".lsl": "LSL Script", ".ossl": "OSSL Script",
         ".txt": "Text / Notecard", ".md": "Documentation", ".oar": "OpenSim OAR", ".iar": "OpenSim IAR",
         ".zip": "Package Archive"}


def _config_path():
    return Path(bpy.utils.user_resource('CONFIG', create=True)) / "aurora-assets.json"


def _load():
    try:
        data = json.loads(_config_path().read_text(encoding="utf-8"))
        return {"roots": data.get("roots", []), "assets": data.get("assets", [])}
    except (OSError, ValueError, TypeError):
        return {"roots": [], "assets": []}


def _save(data):
    path = _config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def register_external_asset(path,source):
    path=Path(path).resolve()
    if not path.is_file():raise ValueError("Downloaded asset is unavailable.")
    data=_load();root=str(path.parents[1] if path.parent.parent.name=="aurora-github-assets" else path.parent)
    data["roots"]=sorted(set(data.get("roots",[])+[root]))
    stat=path.stat();suffix=path.suffix.lower()
    record={"path":str(path),"name":path.name,"type":TYPES.get(suffix,"Repository Asset"),"size":stat.st_size,
            "modified":stat.st_mtime,"root":root,"source":str(source)[:500]}
    data["assets"]=[x for x in data.get("assets",[]) if x.get("path")!=str(path)]+[record]
    data.setdefault("metadata",{})[str(path)]={"status":"DRAFT","favorite":False,"tags":["GitHub"],"description":"Fetched from "+str(source)[:450]}
    _save(data)
    return record


def _sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _scan(roots, result_queue):
    indexed, errors = [], []
    for raw_root in roots:
        root = Path(raw_root).expanduser()
        if not root.is_dir():
            errors.append({"root": str(root), "error": "Unavailable or not a directory"})
            continue
        for current, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = sorted(d for d in dirs if d not in {".git", ".svn", "__pycache__", "node_modules"})
            for filename in files:
                path = Path(current) / filename
                if path.suffix.lower() not in TYPES:
                    continue
                try:
                    stat = path.stat()
                    if not path.is_file():
                        continue
                    row = {"path": str(path), "name": filename, "type": TYPES[path.suffix.lower()],
                           "size": stat.st_size, "modified": stat.st_mtime, "root": str(root)}
                    if stat.st_size <= 128 * 1024 * 1024:
                        row["sha256"] = _sha256(path)
                    indexed.append(row)
                except OSError as exc:
                    errors.append({"path": str(path), "error": str(exc)[:240]})
    result_queue.put((indexed, errors))


_active_scan = None
_previews = None
_preview_paths = {}


class WM_OT_aurora_asset_root(Operator):
    bl_idname = "wm.aurora_asset_root"
    bl_label = "Add Asset Library Folder"
    path: StringProperty(name="Local, network or mounted folder", subtype='DIR_PATH')

    def invoke(self, context, event):
        self.path = ""
        return context.window_manager.invoke_props_dialog(self, width=560)

    def draw(self, context):
        self.layout.prop(self, "path")
        self.layout.label(text="Unavailable network folders are skipped without blocking Blender.")

    def execute(self, context):
        path = os.path.normpath(os.path.expanduser(bpy.path.abspath(self.path.strip())))
        data = _load()
        if not path:
            self.report({'ERROR'}, "Choose a folder.")
            return {'CANCELLED'}
        data["roots"] = sorted(set(data["roots"] + [path]))
        _save(data)
        return {'FINISHED'}


class WM_OT_aurora_asset_scan(Operator):
    bl_idname = "wm.aurora_asset_scan"
    bl_label = "Scan Asset Folders"

    def execute(self, context):
        global _active_scan
        if _active_scan and _active_scan[0].is_alive():
            self.report({'INFO'}, "Asset scan is already running.")
            return {'CANCELLED'}
        data = _load()
        if not data["roots"]:
            self.report({'ERROR'}, "Add an asset folder first.")
            return {'CANCELLED'}
        result_queue = queue.Queue()
        worker = threading.Thread(target=_scan, args=(list(data["roots"]), result_queue), daemon=True,
                                  name="AuroraAssetIndex")
        worker.start()
        _active_scan = (worker, result_queue)
        self.report({'INFO'}, "Asset scan started in background.")
        return {'FINISHED'}


class WM_OT_aurora_asset_metadata(Operator):
    bl_idname="wm.aurora_asset_metadata"
    bl_label="Edit Asset Details"
    path:StringProperty(name="Asset Path",maxlen=2000)
    status:bpy.props.EnumProperty(name="Approval",items=[("DRAFT","Draft",""),("APPROVED","Approved",""),("REJECTED","Rejected",""),("ARCHIVED","Archived",""),("PROTECTED","Protected",""),("PREFERRED","Preferred","")],default="DRAFT")
    tags:StringProperty(name="Tags separated by commas",maxlen=500)
    favorite:bpy.props.BoolProperty(name="Favorite")
    description:StringProperty(name="Description",maxlen=800)
    def invoke(self,context,event):
        data=_load();meta=data.get("metadata",{}).get(self.path,{})
        self.status=meta.get("status","DRAFT");self.tags=", ".join(meta.get("tags",[]));self.favorite=meta.get("favorite",False);self.description=meta.get("description","")
        return context.window_manager.invoke_props_dialog(self,width=520)
    def draw(self,context):
        for prop in ("status","tags","favorite","description"):self.layout.prop(self,prop)
    def execute(self,context):
        data=_load();metadata=data.setdefault("metadata",{})
        metadata[self.path]={"status":self.status,"tags":[x.strip()[:48] for x in self.tags.split(",") if x.strip()][:24],"favorite":self.favorite,"description":self.description.strip()}
        _save(data);return {'FINISHED'}


def _blend_objects(self, context):
    try:
        path=Path(bpy.path.abspath(self.filepath))
        if path.suffix.lower()!=".blend" or not path.is_file():return []
        with bpy.data.libraries.load(str(path),link=False) as (source,target):
            names=source.objects[:]
        return [(name,name,"Append this object and its datablock dependencies") for name in names if name]
    except (OSError,RuntimeError):
        return []


class WM_OT_aurora_asset_import(Operator):
    bl_idname = "wm.aurora_asset_import"
    bl_label = "Import Asset"
    filepath: StringProperty(subtype='FILE_PATH')
    object_name:bpy.props.EnumProperty(name="Object from Blender file",items=_blend_objects)
    link_data:bpy.props.BoolProperty(name="Link data from source file",default=False)

    def invoke(self, context, event):
        if Path(bpy.path.abspath(self.filepath)).suffix.lower()==".blend":
            names=_blend_objects(self,context)
            if not names:
                self.report({'ERROR'},"Blender file has no objects to append.")
                return {'CANCELLED'}
            self.object_name=names[0][0]
            return context.window_manager.invoke_props_dialog(self,width=500)
        return self.execute(context)

    def draw(self,context):
        self.layout.prop(self,"object_name")
        self.layout.prop(self,"link_data")
        self.layout.label(text="The current project stays open. Choose one object to append or link.")

    def execute(self, context):
        path = Path(bpy.path.abspath(self.filepath))
        if not path.is_file():
            self.report({'ERROR'}, "Asset file is unavailable.")
            return {'CANCELLED'}
        suffix = path.suffix.lower()
        try:
            if suffix == ".blend":
                if not self.object_name:raise ValueError("Choose an object to append.")
                with bpy.data.libraries.load(str(path),link=self.link_data) as (source,target):
                    if self.object_name not in source.objects:raise ValueError("Selected object is no longer available in the source file.")
                    target.objects=[self.object_name]
                imported=next((obj for obj in target.objects if obj),None)
                if imported is None:raise RuntimeError("Blender did not load the selected object.")
                context.collection.objects.link(imported)
            elif suffix == ".dae":
                bpy.ops.wm.collada_import(filepath=str(path))
            elif suffix == ".fbx":
                bpy.ops.import_scene.fbx(filepath=str(path))
            elif suffix == ".obj":
                bpy.ops.wm.obj_import(filepath=str(path))
            elif suffix in {".gltf", ".glb"}:
                bpy.ops.import_scene.gltf(filepath=str(path))
            elif suffix == ".stl":
                bpy.ops.wm.stl_import(filepath=str(path))
            elif suffix in {".usd", ".usda", ".usdc"}:
                bpy.ops.wm.usd_import(filepath=str(path))
            elif suffix == ".3ds":
                bpy.ops.import_scene.max3ds(filepath=str(path))
            elif suffix == ".abc":
                bpy.ops.wm.alembic_import(filepath=str(path))
            elif suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".bmp", ".tga", ".exr", ".hdr"}:
                bpy.data.images.load(str(path), check_existing=True)
            else:
                self.report({'WARNING'}, "This asset type is indexed but has no safe import operation yet.")
                return {'CANCELLED'}
        except (RuntimeError, OSError, ValueError) as exc:
            self.report({'ERROR'}, str(exc)[:240])
            return {'CANCELLED'}
        data=_load();data.setdefault("metadata",{}).setdefault(str(path),{})["last_used"]=time.time();_save(data)
        return {'FINISHED'}


def _preview_icon(path):
    global _previews
    try:
        import bpy.utils.previews
        if _previews is None:_previews=bpy.utils.previews.new()
        stat=Path(path).stat();key=str(path)+"|"+str(stat.st_mtime_ns)
        if key not in _previews:
            _previews[key]=_previews.load(key,str(path),'IMAGE')
        return _previews[key].icon_id
    except (OSError,RuntimeError,ValueError):
        return 0


class VIEW3D_PT_aurora_asset_library(Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "OpenSim Studio"
    bl_label = "Aurora Asset Library"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return modules.enabled("assets")

    def draw(self, context):
        global _active_scan
        layout = self.layout
        data = _load()
        row = layout.row(align=True)
        row.operator("wm.aurora_asset_root", text="Add Folder")
        row.operator("wm.aurora_asset_scan", text="Refresh Index")
        for root in data["roots"]:
            layout.label(text=root + (" · offline" if not Path(root).is_dir() else ""), icon='FILE_FOLDER')
        if _active_scan and _active_scan[0].is_alive():
            layout.label(text="Scanning in background…")
        elif _active_scan and not _active_scan[1].empty():
            indexed, errors = _active_scan[1].get()
            old={x["path"]:x for x in data.get("assets",[])}
            metadata=data.get("metadata",{})
            for item in indexed:
                previous=old.get(item["path"],{})
                item.update({k:previous[k] for k in ("favorite","status","tags","description") if k in previous})
                item.update(metadata.get(item["path"],{}))
            data["assets"] = indexed
            data["errors"] = errors
            _save(data)
            _active_scan = None
            layout.label(text=f"Indexed {len(indexed)} files")
        assets = data.get("assets", [])
        if "aurora_asset_query" not in context.scene:
            context.scene["aurora_asset_query"] = ""
        layout.prop(context.scene, '["aurora_asset_query"]', text="Search")
        query = str(context.scene.get("aurora_asset_query", "")).casefold()
        if "aurora_asset_favorites_only" not in context.scene:context.scene["aurora_asset_favorites_only"]=False
        if "aurora_asset_recent_only" not in context.scene:context.scene["aurora_asset_recent_only"]=False
        layout.prop(context.scene,'["aurora_asset_favorites_only"]',text="Favorites only")
        layout.prop(context.scene,'["aurora_asset_recent_only"]',text="Recently used only")
        row = layout.row(align=True)
        row.label(text=f"Cached assets: {len(assets)}")
        hashes = {}
        for item in assets:
            if item.get("sha256"):
                hashes.setdefault(item["sha256"], []).append(item["name"])
        duplicates = sum(len(group)-1 for group in hashes.values() if len(group)>1)
        if duplicates:
            layout.label(text=f"Possible duplicate files: {duplicates}", icon='DUPLICATE')
        favorites_only=bool(context.scene.get("aurora_asset_favorites_only",False))
        recent_only=bool(context.scene.get("aurora_asset_recent_only",False))
        metadata=data.get("metadata",{})
        matches = [item for item in assets if (query in item["name"].casefold() or query in item["type"].casefold() or any(query in tag.casefold() for tag in item.get("tags",[]))) and (not favorites_only or item.get("favorite")) and (not recent_only or metadata.get(item["path"],{}).get("last_used"))]
        matches.sort(key=lambda item:(metadata.get(item["path"],{}).get("last_used",0),item.get("modified",0)),reverse=True)
        for item in matches[:80]:
            box = layout.box()
            if item["type"]=="Image":
                icon_id=_preview_icon(item["path"])
                if icon_id:box.template_icon(icon_value=icon_id,scale=4)
            box.label(text=item["name"][:60], icon='FILE')
            box.label(text=f'{item["type"]} · {item["size"] / 1048576:.2f} MB · {item.get("status","DRAFT")}')
            if item.get("tags"):box.label(text="Tags: "+", ".join(item["tags"][:6]))
            if item.get("description"):box.label(text=item["description"][:80])
            op=box.operator("wm.aurora_asset_metadata",text="Edit Status / Tags / Favorite")
            op.path=item["path"]
            if Path(item["path"]).suffix.lower()==".blend":
                box.operator_context='INVOKE_DEFAULT'
                op = box.operator("wm.aurora_asset_import", text="Choose Object from .blend")
                op.filepath = item["path"]
                box.operator_context='EXEC_REGION_WIN'
            else:
                op = box.operator("wm.aurora_asset_import", text="Import Asset")
                op.filepath = item["path"]
        if query and not matches:
            layout.label(text="No matching indexed assets.")
        if data.get("errors"):
            layout.label(text=f"Unavailable files or read errors: {len(data['errors'])}", icon='INFO')


classes = (WM_OT_aurora_asset_root, WM_OT_aurora_asset_scan, WM_OT_aurora_asset_metadata, WM_OT_aurora_asset_import,
           VIEW3D_PT_aurora_asset_library)
