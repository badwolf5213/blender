# SPDX-License-Identifier: GPL-2.0-or-later
"""Safe OAR/IAR TAR archive inspection and extraction, without running embedded scripts."""
import os
from pathlib import Path, PurePosixPath
import tarfile

import bpy
from bpy.props import StringProperty
from bpy.types import Operator, Panel
from . import aurora_modules as modules

MAX_MEMBERS = 500_000
MAX_EXPANDED = 20 * 1024**3


def inspect(path):
    path = Path(path)
    if path.suffix.lower() not in {".oar", ".iar"}:
        raise ValueError("Choose an OAR or IAR archive.")
    total = 0
    with tarfile.open(path, mode="r:*") as archive:
        members = archive.getmembers()
        if len(members) > MAX_MEMBERS:
            raise ValueError("Archive contains too many entries.")
        rows = []
        for item in members:
            name = item.name.replace("\\", "/")
            pure = PurePosixPath(name)
            if pure.is_absolute() or ".." in pure.parts or item.isdev() or item.issym() or item.islnk():
                raise ValueError("Archive contains an unsafe path, link or device entry.")
            if not (item.isfile() or item.isdir()):
                raise ValueError("Unsupported archive entry type.")
            total += item.size
            if total > MAX_EXPANDED:
                raise ValueError("Expanded archive exceeds the 20 GiB safety limit.")
            rows.append({"name": name, "size": item.size, "directory": item.isdir()})
        return rows, total


def extract(path, destination):
    rows, total = inspect(path)
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    with tarfile.open(path, mode="r:*") as archive:
        for member in archive.getmembers():
            if not (member.isfile() or member.isdir()):
                raise ValueError("Unsupported entry type. No extraction performed.")
            target = (destination / PurePosixPath(member.name.replace("\\", "/"))).resolve()
            if target != destination and destination not in target.parents:
                raise ValueError("Archive path escapes the chosen destination.")
        archive.extractall(destination, filter="data")
    return len(rows), total


class WM_OT_aurora_archive_inspect(Operator):
    bl_idname = "wm.aurora_archive_inspect"
    bl_label = "Inspect OAR / IAR Archive"
    filepath: StringProperty(subtype='FILE_PATH')
    filter_glob: StringProperty(default="*.oar;*.iar", options={'HIDDEN'})
    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}
    def execute(self, context):
        try:
            rows, total = inspect(bpy.path.abspath(self.filepath))
            context.scene["aurora_archive_path"] = bpy.path.abspath(self.filepath)
            context.scene["aurora_archive_entries"] = len(rows)
            context.scene["aurora_archive_bytes"] = total
        except (OSError, ValueError, tarfile.TarError) as exc:
            self.report({'ERROR'}, str(exc)[:240])
            return {'CANCELLED'}
        self.report({'INFO'}, f"Validated {len(rows)} entries, {total / 1048576:.1f} MiB expanded. No scripts executed.")
        return {'FINISHED'}


class WM_OT_aurora_archive_extract(Operator):
    bl_idname = "wm.aurora_archive_extract"
    bl_label = "Safely Extract OAR / IAR"
    filepath: StringProperty(subtype='FILE_PATH')
    directory: StringProperty(subtype='DIR_PATH')
    def invoke(self, context, event):
        self.filepath = context.scene.get("aurora_archive_path", "")
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}
    def execute(self, context):
        try:
            count, total = extract(bpy.path.abspath(self.filepath), bpy.path.abspath(self.directory))
        except (OSError, ValueError, tarfile.TarError) as exc:
            self.report({'ERROR'}, str(exc)[:240])
            return {'CANCELLED'}
        self.report({'INFO'}, f"Extracted {count} validated entries ({total / 1048576:.1f} MiB). Embedded scripts were not run.")
        return {'FINISHED'}


class VIEW3D_PT_aurora_archive(Panel):
    bl_space_type='VIEW_3D'; bl_region_type='UI'; bl_category="OpenSim Studio"
    bl_label="OAR / IAR Archive Manager"; bl_options={'DEFAULT_CLOSED'}
    @classmethod
    def poll(cls, context): return modules.enabled("archive")
    def draw(self, context):
        layout=self.layout
        layout.operator("wm.aurora_archive_inspect")
        layout.operator("wm.aurora_archive_extract")
        if context.scene.get("aurora_archive_path"):
            layout.label(text=Path(context.scene["aurora_archive_path"]).name)
            layout.label(text=f"Entries: {context.scene.get('aurora_archive_entries',0)}")
            layout.label(text=f"Expanded: {context.scene.get('aurora_archive_bytes',0) / 1048576:.1f} MiB")
        layout.label(text="Extraction validates paths and rejects links/devices.")
        layout.label(text="Object reconstruction, permissions and simulator import are not implemented.")


classes=(WM_OT_aurora_archive_inspect, WM_OT_aurora_archive_extract, VIEW3D_PT_aurora_archive)
