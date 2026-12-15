# SPDX-License-Identifier: GPL-2.0-or-later
"""Batch interchange importer that preserves source files and writes a new .blend."""
import json
import os
from pathlib import Path
import time

import bpy
from bpy.props import StringProperty, BoolProperty
from bpy.types import Operator, Panel
from . import aurora_modules as modules
from . import aurora_recovery as recovery

SUPPORTED={".fbx",".obj",".dae",".gltf",".glb",".stl",".3ds",".abc",".usd",".usda",".usdc"}


def _import(path):
    ext=path.suffix.lower()
    calls={".fbx":lambda:bpy.ops.import_scene.fbx(filepath=str(path)),
           ".obj":lambda:bpy.ops.wm.obj_import(filepath=str(path)),
           ".dae":lambda:bpy.ops.wm.collada_import(filepath=str(path)),
           ".gltf":lambda:bpy.ops.import_scene.gltf(filepath=str(path)),
           ".glb":lambda:bpy.ops.import_scene.gltf(filepath=str(path)),
           ".stl":lambda:bpy.ops.wm.stl_import(filepath=str(path)),
           ".3ds":lambda:bpy.ops.import_scene.max3ds(filepath=str(path)),
           ".abc":lambda:bpy.ops.wm.alembic_import(filepath=str(path)),
           ".usd":lambda:bpy.ops.wm.usd_import(filepath=str(path)),
           ".usda":lambda:bpy.ops.wm.usd_import(filepath=str(path)),
           ".usdc":lambda:bpy.ops.wm.usd_import(filepath=str(path))}
    if ext not in calls:raise RuntimeError("Unsupported interchange extension")
    return calls[ext]()


class WM_OT_aurora_migrate_folder(Operator):
    bl_idname="wm.aurora_migrate_folder";bl_label="Batch Import and Save as New Project"
    directory:StringProperty(name="Source Folder",subtype='DIR_PATH')
    output:StringProperty(name="New Project File",subtype='FILE_PATH')
    recursive:BoolProperty(name="Include Subfolders",default=False)
    def invoke(self,context,event):
        context.window_manager.fileselect_add(self);return {'RUNNING_MODAL'}
    def draw(self,context):
        self.layout.prop(self,"recursive")
        self.layout.label(text="Select a destination .blend. Source interchange files remain untouched.")
    def execute(self,context):
        root=Path(bpy.path.abspath(self.directory)).resolve();dest=Path(bpy.path.abspath(self.output)).resolve()
        if not root.is_dir() or dest.suffix.lower()!=".blend":
            self.report({'ERROR'},"Choose a source folder and a new .blend destination.");return {'CANCELLED'}
        if dest.exists():self.report({'ERROR'},"Destination already exists. Choose a new filename.");return {'CANCELLED'}
        paths=sorted((p for p in (root.rglob("*") if self.recursive else root.iterdir()) if p.is_file() and p.suffix.lower() in SUPPORTED),key=lambda p:str(p).casefold())
        if not paths:self.report({'ERROR'},"No supported interchange files found.");return {'CANCELLED'}
        if not bpy.data.filepath:
            self.report({'ERROR'},"Save the current project first so migration can create a recovery snapshot.");return {'CANCELLED'}
        try:recovery.snapshot("Before 3ds Max Migration",f"Before importing {len(paths)} source files.",True)
        except (RuntimeError,ValueError,OSError) as exc:self.report({'ERROR'},str(exc));return {'CANCELLED'}
        before={obj.as_pointer() for obj in bpy.data.objects};report=[]
        for path in paths:
            file_baseline={obj.as_pointer() for obj in bpy.data.objects}
            try:
                result=_import(path)
                if result!={'FINISHED'}:raise RuntimeError("Importer did not finish")
                new=[obj for obj in bpy.data.objects if obj.as_pointer() not in before]
                report.append({"source":str(path),"status":"imported","objects":len(new),"meshes":sum(o.type=='MESH' for o in new)})
                before.update(obj.as_pointer() for obj in new)
            except Exception as exc:
                partial=[obj for obj in bpy.data.objects if obj.as_pointer() not in file_baseline]
                for obj in partial:
                    bpy.data.objects.remove(obj, do_unlink=True)
                report.append({"source":str(path),"status":"failed","error":str(exc)[:300]})
        text=bpy.data.texts.new("Aurora Migration Report")
        text.write(json.dumps({"created":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"source":str(root),"files":report},indent=2))
        try:
            result=bpy.ops.wm.save_as_mainfile(filepath=str(dest),check_existing=True)
            if result!={'FINISHED'}:raise RuntimeError("Blender could not save migrated project")
        except (RuntimeError,OSError) as exc:
            self.report({'ERROR'},f"Imported data remains in the open scene, but destination save failed: {exc}");return {'CANCELLED'}
        self.report({'INFO'},f"Saved new project with {sum(r['status']=='imported' for r in report)} imported files and a migration report.")
        return {'FINISHED'}


class VIEW3D_PT_aurora_migration(Panel):
    bl_space_type='VIEW_3D';bl_region_type='UI';bl_category="OpenSim Studio"
    bl_label="3ds Max Migration Assistant";bl_options={'DEFAULT_CLOSED'}
    @classmethod
    def poll(cls,context):return modules.enabled("migration")
    def draw(self,context):
        self.layout.operator("wm.aurora_migrate_folder",text="Batch Import Interchange Folder")
        self.layout.label(text="Supports installed Blender importers for FBX, OBJ, DAE, glTF, STL, 3DS, Alembic and USD.")
        self.layout.label(text="Native .max parsing and material-loss analysis are not implemented.")


classes=(WM_OT_aurora_migrate_folder,VIEW3D_PT_aurora_migration)
