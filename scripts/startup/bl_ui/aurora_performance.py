# SPDX-License-Identifier: GPL-2.0-or-later
"""Measured source-scene geometry and image-memory reporting."""
import bpy
from bpy.types import Operator, Panel
from . import aurora_modules as modules


def analyze(scene):
    objects = [o for o in scene.objects if o.type == 'MESH']
    vertices = sum(len(o.data.vertices) for o in objects)
    polygons = sum(len(o.data.polygons) for o in objects)
    triangles = sum(sum(max(0, len(p.vertices)-2) for p in o.data.polygons) for o in objects)
    mesh_ids = {o.data.as_pointer() for o in objects}
    materials = {m.as_pointer() for o in objects for m in o.data.materials if m}
    images = [image for image in bpy.data.images if image.source == 'FILE']
    decoded = sum(max(0, image.size[0]) * max(0, image.size[1]) * 4 for image in images)
    missing = [image.name for image in images if image.size[0] == 0 or image.size[1] == 0]
    duplicate_paths = {}
    for image in images:
        if image.filepath:
            key = bpy.path.abspath(image.filepath)
            duplicate_paths.setdefault(key.casefold(), []).append(image.name)
    duplicates = [group for group in duplicate_paths.values() if len(group) > 1]
    return {"mesh_objects": len(objects), "vertices": vertices, "polygons": polygons,
            "triangles": triangles, "unique_meshes": len(mesh_ids), "materials": len(materials),
            "file_images": len(images), "decoded_rgba_bytes_estimate": decoded,
            "missing_images": missing, "duplicate_image_paths": duplicates}


class WM_OT_aurora_performance_refresh(Operator):
    bl_idname = "wm.aurora_performance_refresh"
    bl_label = "Refresh Scene Measurements"
    def execute(self, context):
        try:
            result = analyze(context.scene)
            context.scene["aurora_perf_report"] = str(result)
            context.scene["aurora_perf_timestamp"] = bpy.app.version_string
        except (RuntimeError, TypeError, ValueError) as exc:
            self.report({'ERROR'}, str(exc)[:200])
            return {'CANCELLED'}
        return {'FINISHED'}


class VIEW3D_PT_aurora_performance(Panel):
    bl_space_type='VIEW_3D'; bl_region_type='UI'; bl_category="OpenSim Studio"
    bl_label="OpenSim Performance Analyzer"; bl_options={'DEFAULT_CLOSED'}
    @classmethod
    def poll(cls, context): return modules.enabled("performance")
    def draw(self, context):
        layout=self.layout
        layout.operator("wm.aurora_performance_refresh")
        result=analyze(context.scene)
        layout.label(text=f'Mesh objects: {result["mesh_objects"]} · unique meshes: {result["unique_meshes"]}')
        layout.label(text=f'Vertices: {result["vertices"]:,} · polygons: {result["polygons"]:,}')
        layout.label(text=f'Source triangles: {result["triangles"]:,}')
        layout.label(text=f'Materials: {result["materials"]} · file images: {result["file_images"]}')
        layout.label(text=f'RGBA memory estimate: {result["decoded_rgba_bytes_estimate"] / (1024**2):.1f} MiB')
        layout.label(text="Memory estimate assumes 4 bytes per pixel; actual GPU use varies.")
        layout.label(text="Land impact, draw calls and viewer performance are not measured.")
        if result["missing_images"]:
            layout.label(text=f'Missing or unloaded images: {len(result["missing_images"])}', icon='ERROR')
        if result["duplicate_image_paths"]:
            layout.label(text=f'Duplicate image paths: {len(result["duplicate_image_paths"])}', icon='DUPLICATE')


classes=(WM_OT_aurora_performance_refresh, VIEW3D_PT_aurora_performance)
