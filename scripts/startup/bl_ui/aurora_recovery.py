# SPDX-License-Identifier: GPL-2.0-or-later
"""Verified local project snapshots and protected milestones for Aurora Nexus."""
import hashlib
import json
import os
from pathlib import Path
import re
import time
import uuid

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty
from bpy.types import Operator, Panel
from . import aurora_modules as modules


def _identity(filepath=None):
    filepath = filepath or bpy.data.filepath
    if not filepath:
        raise ValueError("Save this project before creating recovery versions.")
    real = os.path.normcase(os.path.realpath(filepath))
    return hashlib.sha256(real.encode("utf-8")).hexdigest()


def _directory(filepath=None):
    return Path(bpy.utils.user_resource('CONFIG', create=True)) / "aurora-recovery" / _identity(filepath)


def _manifest(filepath=None):
    return _directory(filepath) / "versions.json"


def _read(filepath=None):
    path = _manifest(filepath)
    if not path.exists():
        return []
    try:
        records = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(records, list):
            raise ValueError()
        return [r for r in records if isinstance(r, dict) and r.get("id") and r.get("file")]
    except (OSError, ValueError, TypeError):
        raise RuntimeError("Recovery history is unreadable. Existing snapshot files were preserved.") from None


def _write(records, filepath=None):
    path = _manifest(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    try:
        temporary.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def versions(filepath=None):
    result = []
    for item in _read(filepath):
        path = _directory(filepath) / item["file"]
        if path.is_file() and path.stat().st_size and _digest(path) == item.get("sha256"):
            result.append(item)
    return sorted(result, key=lambda x: x.get("created", 0), reverse=True)


def snapshot(label="Checkpoint", description="", protect=False, automatic=False, retention=30):
    source = bpy.data.filepath
    _identity(source)
    original = source
    folder = _directory(source)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime())
    token = uuid.uuid4().hex
    filename = f"{stamp}-{token}.blend"
    path = folder / filename
    result = bpy.ops.wm.save_as_mainfile(filepath=str(path), copy=True, compress=True)
    if result != {'FINISHED'} or not path.is_file() or path.stat().st_size == 0 or bpy.data.filepath != original:
        path.unlink(missing_ok=True)
        raise RuntimeError("Recovery snapshot could not be verified. The project was not changed.")
    item = {"id": token, "file": filename, "created": time.time(), "label": str(label)[:120],
            "description": str(description)[:2000], "protected": bool(protect), "automatic": bool(automatic),
            "source": os.path.basename(source), "size": path.stat().st_size, "sha256": _digest(path)}
    records = _read(source)
    records.append(item)
    if retention > 0:
        removable = sorted((r for r in records if r.get("automatic") and not r.get("protected")),
                           key=lambda r:r.get("created",0), reverse=True)[retention:]
        for old in removable:
            old_path = folder / old["file"]
            if old_path.is_file() and _digest(old_path) == old.get("sha256"):
                old_path.unlink()
                records.remove(old)
    _write(records, source)
    return item


def update(identifier, **changes):
    records = _read()
    found = False
    for item in records:
        if item.get("id") == identifier:
            item.update(changes)
            found = True
            break
    if not found:
        raise ValueError("Recovery version no longer exists.")
    _write(records)


def remove(identifier):
    records = _read()
    selected = next((r for r in records if r.get("id") == identifier), None)
    if not selected:
        raise ValueError("Recovery version no longer exists.")
    if selected.get("protected"):
        raise ValueError("Protected milestones cannot be deleted.")
    path = _directory() / selected["file"]
    if path.exists() and _digest(path) != selected.get("sha256"):
        raise RuntimeError("Snapshot checksum changed. File was preserved.")
    path.unlink(missing_ok=True)
    _write([r for r in records if r.get("id") != identifier])


def _settings_path():
    return Path(bpy.utils.user_resource('CONFIG', create=True)) / "aurora-recovery-settings.json"


def preferences():
    try:
        data = json.loads(_settings_path().read_text(encoding="utf-8"))
        return {"interval": max(0, min(1440, int(data.get("interval", 0))),
                "retention": max(1, min(500, int(data.get("retention", 30))))}
    except (OSError, ValueError, TypeError):
        return {"interval": 0, "retention": 30}


def save_preferences(interval, retention):
    data = {"interval": max(0, min(1440, int(interval))),
            "retention": max(1, min(500, int(retention)))}
    path = _settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    try:
        temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return data


def _automatic_checkpoint():
    config = preferences()
    if not config["interval"]:
        return None
    if bpy.data.filepath and bpy.data.is_dirty:
        try:
            snapshot("Automatic", "Timed automatic recovery snapshot.", automatic=True,
                     retention=config["retention"])
        except (RuntimeError, ValueError, OSError):
            pass
    return config["interval"] * 60


def _schedule_timer():
    if not bpy.app.timers.is_registered(_automatic_checkpoint):
        interval = preferences()["interval"]
        if interval:
            bpy.app.timers.register(_automatic_checkpoint, first_interval=interval * 60, persistent=True)


class WM_OT_aurora_recovery_settings(Operator):
    bl_idname = "wm.aurora_recovery_settings"
    bl_label = "Automatic Recovery Settings"
    interval: IntProperty(name="Snapshot interval in minutes", min=0, max=1440, default=0)
    retention: IntProperty(name="Automatic versions to keep", min=1, max=500, default=30)

    def invoke(self, context, event):
        data = preferences()
        self.interval, self.retention = data["interval"], data["retention"]
        return context.window_manager.invoke_props_dialog(self, width=420)

    def draw(self, context):
        self.layout.prop(self, "interval")
        self.layout.label(text="0 disables timed snapshots.")
        self.layout.prop(self, "retention")
        self.layout.label(text="Protected milestones are always retained.")

    def execute(self, context):
        try:
            data = save_preferences(self.interval, self.retention)
            if bpy.app.timers.is_registered(_automatic_checkpoint):
                bpy.app.timers.unregister(_automatic_checkpoint)
            if data["interval"]:
                bpy.app.timers.register(_automatic_checkpoint, first_interval=data["interval"] * 60, persistent=True)
        except (OSError, ValueError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


def _items(self, context):
    try:
        return [(r["id"], f'{r.get("label", "Version")} · {time.strftime("%Y-%m-%d %H:%M", time.localtime(r["created"]))}',
                 r.get("description", "")[:240]) for r in versions()]
    except (RuntimeError, OSError, ValueError):
        return []


class WM_OT_aurora_recovery_snapshot(Operator):
    bl_idname = "wm.aurora_recovery_snapshot"
    bl_label = "Create Project Checkpoint"
    bl_options = {'REGISTER'}
    label: StringProperty(name="Checkpoint Name", default="Checkpoint", maxlen=120)
    description: StringProperty(name="Description", maxlen=2000)
    protect: BoolProperty(name="Protect this milestone permanently", default=False)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=480)

    def draw(self, context):
        self.layout.prop(self, "label")
        self.layout.prop(self, "description")
        self.layout.prop(self, "protect")

    def execute(self, context):
        try:
            item = snapshot(self.label, self.description, self.protect)
        except (RuntimeError, ValueError, OSError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, "Verified project checkpoint created: " + item["label"])
        return {'FINISHED'}


class WM_OT_aurora_recovery_protect(Operator):
    bl_idname = "wm.aurora_recovery_protect"
    bl_label = "Toggle Milestone Protection"
    version: EnumProperty(items=_items)

    def execute(self, context):
        try:
            item = next(r for r in versions() if r["id"] == self.version)
            update(self.version, protected=not item.get("protected", False))
        except (RuntimeError, ValueError, OSError, StopIteration) as exc:
            self.report({'ERROR'}, str(exc) or "Select a valid recovery version.")
            return {'CANCELLED'}
        return {'FINISHED'}


class WM_OT_aurora_recovery_delete(Operator):
    bl_idname = "wm.aurora_recovery_delete"
    bl_label = "Delete Unprotected Version"
    version: EnumProperty(items=_items)

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        try:
            remove(self.version)
        except (RuntimeError, ValueError, OSError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class WM_OT_aurora_recovery_restore(Operator):
    bl_idname = "wm.aurora_recovery_restore"
    bl_label = "Restore Project Version"
    bl_description = "Open a verified project snapshot after creating a recovery copy of the current project"
    version: EnumProperty(items=_items)

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        try:
            record = next(r for r in versions() if r["id"] == self.version)
            source = bpy.data.filepath
            snapshot("Before Restore", "Automatic recovery point before opening a previous project version.", True)
            target = _directory(source) / record["file"]
            if _digest(target) != record["sha256"]:
                raise RuntimeError("Snapshot verification failed. Restore cancelled.")
            result = bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=True)
            if result != {'FINISHED'}:
                raise RuntimeError("Blender did not complete the project restore.")
        except (RuntimeError, ValueError, OSError, StopIteration) as exc:
            self.report({'ERROR'}, str(exc) or "Select a valid recovery version.")
            return {'CANCELLED'}
        return {'FINISHED'}


def _object_items(self, context):
    try:
        record=next(r for r in versions() if r["id"]==self.version)
        path=_directory()/record["file"]
        with bpy.data.libraries.load(str(path),link=False) as (source,target):
            names=source.objects[:]
        return [(name,name,"Append as a separate object. Existing scene objects are preserved.") for name in names if name]
    except (RuntimeError,OSError,ValueError,StopIteration):
        return []


def _compare_objects(identifier):
    record=next(r for r in versions() if r["id"]==identifier)
    path=_directory()/record["file"]
    with bpy.data.libraries.load(str(path),link=False) as (source,target):
        old=set(source.objects[:])
    current={obj.name for obj in bpy.data.objects}
    return sorted(current-old),sorted(old-current)


class WM_OT_aurora_recovery_compare(Operator):
    bl_idname="wm.aurora_recovery_compare"
    bl_label="Compare Snapshot to Current Project"
    version:EnumProperty(name="Snapshot",items=_items)
    def invoke(self,context,event):return context.window_manager.invoke_props_dialog(self,width=520)
    def draw(self,context):
        layout=self.layout;layout.prop(self,"version")
        try:
            added,removed=_compare_objects(self.version)
            layout.label(text=f"Current-only objects: {len(added)}")
            for name in added[:8]:layout.label(text="+ "+name[:72])
            layout.label(text=f"Snapshot-only objects: {len(removed)}")
            for name in removed[:8]:layout.label(text="− "+name[:72])
            layout.label(text="Names only. Geometry/material changes are not compared.")
        except (RuntimeError,ValueError,OSError,StopIteration) as exc:
            layout.label(text=str(exc)[:120],icon='ERROR')
    def execute(self,context):
        try:
            added,removed=_compare_objects(self.version)
            return {'FINISHED'}
        except (RuntimeError,ValueError,OSError,StopIteration) as exc:
            self.report({'ERROR'},str(exc));return {'CANCELLED'}


class WM_OT_aurora_recovery_component(Operator):
    bl_idname="wm.aurora_recovery_component"
    bl_label="Append Object from Snapshot"
    version:EnumProperty(name="Recovery version",items=_items)
    object_name:EnumProperty(name="Object",items=_object_items)
    def invoke(self,context,event):return context.window_manager.invoke_props_dialog(self,width=540)
    def draw(self,context):
        self.layout.prop(self,"version")
        self.layout.prop(self,"object_name")
        self.layout.label(text="The object is appended under a new name; current scene objects are not replaced.")
    def execute(self,context):
        try:
            record=next(r for r in versions() if r["id"]==self.version)
            source_path=_directory()/record["file"]
            if _digest(source_path)!=record["sha256"]:raise RuntimeError("Snapshot checksum verification failed.")
            snapshot("Before Component Restore", "Before appending object "+self.object_name, True)
            with bpy.data.libraries.load(str(source_path),link=False) as (source,target):
                if self.object_name not in source.objects:raise ValueError("Object is not in this snapshot.")
                target.objects=[self.object_name]
            restored=next((obj for obj in target.objects if obj),None)
            if restored is None:raise RuntimeError("Blender did not append the selected object.")
            context.collection.objects.link(restored)
            restored.name=self.object_name+"_Recovered"
        except (RuntimeError,ValueError,OSError,StopIteration) as exc:
            self.report({'ERROR'},str(exc));return {'CANCELLED'}
        self.report({'INFO'},"Object appended. Current objects were preserved; inspect linked dependencies and relationships.")
        return {'FINISHED'}


class VIEW3D_PT_aurora_recovery(Panel):
    @classmethod
    def poll(cls, context):
        return modules.enabled('recovery')

    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "OpenSim Studio"
    bl_label = "Project Version and Recovery"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        layout.operator("wm.aurora_recovery_snapshot", icon='FILE_BACKUP')
        layout.operator("wm.aurora_recovery_settings", text="Automatic Snapshot Settings")
        layout.label(text="Snapshots are stored locally and verified by SHA-256.")
        try:
            rows = versions()
        except (RuntimeError, OSError, ValueError) as exc:
            layout.label(text=str(exc), icon='ERROR')
            return
        if not rows:
            layout.label(text="No verified versions for this saved project.")
            return
        for row in rows[:20]:
            box = layout.box()
            box.label(text=row["label"] + (" · Protected" if row.get("protected") else ""))
            box.label(text=time.strftime("%Y-%m-%d %H:%M", time.localtime(row["created"])) +
                      f' · {row["size"] / (1024*1024):.1f} MB')
            if row.get("description"):
                box.label(text=row["description"][:96])
            op = box.operator("wm.aurora_recovery_restore", text="Restore Project Version")
            op.version = row["id"]
            op = box.operator("wm.aurora_recovery_compare", text="Compare Object List")
            op.version = row["id"]
            op = box.operator("wm.aurora_recovery_component", text="Append Object from This Version")
            op.version = row["id"]
            op = box.operator("wm.aurora_recovery_protect", text="Unprotect" if row.get("protected") else "Protect Milestone")
            op.version = row["id"]
            if not row.get("protected"):
                op = box.operator("wm.aurora_recovery_delete", text="Delete Version")
                op.version = row["id"]


classes = (WM_OT_aurora_recovery_compare, WM_OT_aurora_recovery_component, WM_OT_aurora_recovery_settings, WM_OT_aurora_recovery_snapshot, WM_OT_aurora_recovery_protect,
           WM_OT_aurora_recovery_delete, WM_OT_aurora_recovery_restore,
           VIEW3D_PT_aurora_recovery)

_schedule_timer()
