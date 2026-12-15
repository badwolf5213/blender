# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only OpenSim mesh preflight. Not a substitute for viewer import tests."""
import json
import math
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import bpy
from bpy.props import EnumProperty, IntProperty, StringProperty
from bpy.types import Operator, Panel
from bpy_extras.io_utils import ExportHelper
from . import aurora_opensim_skin as rig
from . import space_aurora_studio as studio

_last_report = None
_last_scene = None


def inspect(context, scope='SELECTED', material_limit=8):
    """Inspect the original meshes and transforms without modifying the scene."""
    if context.mode != 'OBJECT':
        raise ValueError("Switch to Object Mode before running preflight.")
    if scope == 'SELECTED':
        objects = context.selected_objects
    elif scope == 'SCENE':
        objects = context.scene.objects
    elif scope == 'COLLECTION':
        objects = context.collection.all_objects
    else:
        raise ValueError("Unknown inspection scope.")
    context.view_layer.update()
    report = {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": scope, "scene": context.scene.name,
        "material_face_limit": material_limit,
        "geometry_source": "Original mesh data; evaluated modifiers not inspected",
        "objects": [], "issues": [],
        "not_verified": [
            "Evaluated modifier output and intentional intersections",
            "Visual texture quality, UV distortion, seam alignment and alpha sorting",
            "LOD associations, physics, collision, live viewer compatibility",
            "Actual COLLADA serialization and deformation after viewer upload",
        ],
    }
    def issue(obj, level, code, message, count=None):
        item = {"object": obj.name if obj else None, "severity": level, "code": code, "message": message}
        if count is not None:
            item["count"] = count
        report["issues"].append(item)

    for obj in sorted((o for o in objects if o.type == 'MESH'), key=lambda o:o.name):
        mesh = obj.data
        mesh.calc_loop_triangles()
        report["objects"].append({"name": obj.name, "vertices": len(mesh.vertices),
                                  "polygons": len(mesh.polygons), "triangles": len(mesh.loop_triangles),
                                  "dimensions": [float(x) for x in obj.dimensions]})
        values = [float(x) for row in obj.matrix_world for x in row]
        if not all(math.isfinite(x) for x in values):
            issue(obj, "ERROR", "NONFINITE_TRANSFORM", "Object transform is not finite.")
        else:
            determinant = obj.matrix_world.to_3x3().determinant()
            if abs(determinant) < 1e-12:
                issue(obj, "ERROR", "SINGULAR_TRANSFORM", "Zero or singular scale cannot export.")
            elif determinant < 0:
                issue(obj, "WARNING", "MIRRORED_TRANSFORM", "Negative determinant: static export corrects winding; apply mirrored rigged transforms.")
        if any(abs(x-1) > 1e-6 for x in obj.scale):
            issue(obj, "WARNING", "UNAPPLIED_SCALE", "Non-unit local scale; verify intended dimensions and pivots.")
        if not mesh.loop_triangles:
            issue(obj, "ERROR", "EMPTY_MESH", "No triangles to export.")
        nonfinite = sum(not all(math.isfinite(float(c)) for c in v.co) for v in mesh.vertices)
        if nonfinite:
            issue(obj, "ERROR", "NONFINITE_VERTEX", "Non-finite vertex coordinates.", nonfinite)
        coords = set()
        duplicates = 0
        for v in mesh.vertices:
            key = tuple(v.co)
            if key in coords:
                duplicates += 1
            coords.add(key)
        if duplicates:
            issue(obj, "WARNING", "COINCIDENT_VERTICES", "Exact coincident vertex positions; may be intentional seams.", duplicates)
        seen_faces = set()
        duplicate_faces = 0
        edge_counts = {}
        face_vertices = set()
        zero_faces = 0
        for poly in mesh.polygons:
            key = tuple(sorted(poly.vertices))
            if key in seen_faces:
                duplicate_faces += 1
            seen_faces.add(key)
            face_vertices.update(poly.vertices)
            if poly.area <= 0:
                zero_faces += 1
            for edge in poly.edge_keys:
                key = tuple(sorted(edge))
                edge_counts[key] = edge_counts.get(key, 0) + 1
        if duplicate_faces:
            issue(obj, "WARNING", "DUPLICATE_FACES", "Faces share identical vertex indices.", duplicate_faces)
        if zero_faces:
            issue(obj, "ERROR", "ZERO_AREA_FACE", "Zero-area polygon.", zero_faces)
        degenerate = sum((mesh.vertices[t.vertices[1]].co - mesh.vertices[t.vertices[0]].co).cross(
                         mesh.vertices[t.vertices[2]].co - mesh.vertices[t.vertices[0]].co).length_squared == 0
                         for t in mesh.loop_triangles)
        if degenerate:
            issue(obj, "ERROR", "DEGENERATE_TRIANGLE", "Degenerate triangles cannot export.", degenerate)
        boundaries = sum(count == 1 for count in edge_counts.values())
        if boundaries:
            issue(obj, "WARNING", "OPEN_BOUNDARY", "Open edges; intentional openings or sheets may be valid.", boundaries)
        nonmanifold = sum(count > 2 for count in edge_counts.values())
        if nonmanifold:
            issue(obj, "WARNING", "NON_MANIFOLD_EDGE", "Edges used by more than two polygons.", nonmanifold)
        loose_edges = sum(tuple(sorted(edge.vertices)) not in edge_counts for edge in mesh.edges)
        if loose_edges:
            issue(obj, "WARNING", "LOOSE_EDGE", "Edges not used by any face.", loose_edges)
        loose_verts = len(mesh.vertices) - len(face_vertices)
        if loose_verts:
            issue(obj, "WARNING", "LOOSE_VERTEX", "Vertices not used by any face.", loose_verts)
        uv = mesh.uv_layers.active
        if uv is None:
            issue(obj, "ERROR", "MISSING_UV", "Active UV map required by current exporter.")
        else:
            invalid_uvs = sum(not all(math.isfinite(float(c)) for c in entry.vector) for entry in uv.uv)
            if invalid_uvs:
                issue(obj, "ERROR", "NONFINITE_UV", "Invalid UV coordinates.", invalid_uvs)
        used = {poly.material_index for poly in mesh.polygons}
        if len(used) > material_limit:
            issue(obj, "ERROR", "MATERIAL_LIMIT", "Used material faces exceed configured preflight limit.", len(used))
        elif len(used) > 8:
            issue(obj, "WARNING", "CURRENT_EXPORTER_LIMIT", "Current DAE exporter still enforces eight used faces; profile limits do not change it.")
        unused = len(set(range(len(obj.material_slots))) - used)
        if unused:
            issue(obj, "WARNING", "UNUSED_MATERIAL_SLOT", "Unused material slots will not be exported.", unused)
        for index in sorted(used):
            mat = obj.material_slots[index].material if index < len(obj.material_slots) else None
            if mat is None:
                issue(obj, "WARNING", "DEFAULT_MATERIAL", "Material face %d has no assigned material; default color used." % index)
                continue
            if mat.use_nodes and mat.node_tree:
                for node in mat.node_tree.nodes:
                    if node.type != 'TEX_IMAGE':
                        continue
                    image = node.image
                    if image is None:
                        issue(obj, "WARNING", "EMPTY_IMAGE_NODE", "Material %s has an empty image node." % mat.name)
                    elif image.source == 'FILE' and not image.packed_file:
                        path = bpy.path.abspath(image.filepath, library=image.library)
                        if not path or not os.path.isfile(path):
                            issue(obj, "ERROR", "MISSING_TEXTURE", "Material %s references an unavailable image %s." % (mat.name, image.name))
                    elif image.source in {'TILED', 'SEQUENCE', 'MOVIE'}:
                        issue(obj, "UNKNOWN", "IMAGE_SOURCE", "Complex image source requires manual validation: " + image.name)
        modifiers = [mod for mod in obj.modifiers if mod.show_viewport]
        if modifiers:
            issue(obj, "UNKNOWN", "EVALUATED_MODIFIERS", "Original mesh checked; evaluated modifier output requires separate inspection.")
        if any(mod.type == 'ARMATURE' for mod in modifiers):
            try:
                arm = rig._armature(obj, False)
                group_names = {group.index: group.name for group in obj.vertex_groups}
                fitted = any(group_names.get(g.group) in rig.COLLISION_BONES and g.weight > 0
                             for v in mesh.vertices for g in v.groups)
                if arm.data.bones.get("mPelvis") is None:
                    raise ValueError("Missing mPelvis.")
                rig._weights(obj, mesh, arm, "FITTED" if fitted else "RIGGED", False)
            except (RuntimeError, ValueError) as exc:
                issue(obj, "ERROR", "SKIN_WEIGHTS", str(exc))
    if not report["objects"]:
        issue(None, "ERROR", "NO_MESHES", "No mesh objects in inspection scope.")
    report["summary"] = {
        "objects": len(report["objects"]),
        "triangles": sum(o["triangles"] for o in report["objects"]),
        **{level.lower(): sum(i["severity"] == level for i in report["issues"])
           for level in ("ERROR", "WARNING", "UNKNOWN")},
    }
    return report


class WM_OT_aurora_preflight_inspect(Operator):
    bl_idname = "wm.aurora_preflight_inspect"
    bl_label = "Inspect OpenSim Mesh"
    bl_description = "Read-only inspection of source geometry, material slots, UVs and supported rig weights"
    scope: EnumProperty(items=(
        ('SELECTED',"Selected Objects","Inspect selection"),
        ('COLLECTION',"Active Collection","Inspect active collection and children"),
        ('SCENE',"Entire Scene","Inspect all scene mesh objects"),
    ), default='SELECTED')
    material_limit: IntProperty(name="Material Face Limit", default=8, min=1, max=64)

    def execute(self, context):
        global _last_report, _last_scene
        try:
            _last_report = inspect(context, self.scope, self.material_limit)
        except (ValueError, RuntimeError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        _last_scene = context.scene.as_pointer()
        s = _last_report["summary"]
        self.report({'INFO'}, "%d objects, %d errors, %d warnings. Read-only." %
                    (s["objects"], s["error"], s["warning"]))
        return {'FINISHED'}


class VIEW3D_OT_aurora_preflight_focus(Operator):
    bl_idname = "view3d.aurora_preflight_focus"
    bl_label = "Select and Frame Issue Object"
    object_name: StringProperty()

    def execute(self, context):
        obj = context.view_layer.objects.get(self.object_name)
        if context.mode != 'OBJECT' or obj is None or not obj.visible_get() or obj.hide_select:
            self.report({'WARNING'}, "Object unavailable or not selectable in the current view layer.")
            return {'CANCELLED'}
        for other in context.selected_objects:
            other.select_set(False)
        obj.select_set(True)
        context.view_layer.objects.active = obj
        if context.area and context.area.type == 'VIEW_3D':
            region = next((r for r in context.area.regions if r.type == 'WINDOW'), None)
            if region:
                with context.temp_override(region=region):
                    if bpy.ops.view3d.view_selected.poll():
                        bpy.ops.view3d.view_selected()
        return {'FINISHED'}


class WM_OT_aurora_preflight_report(Operator, ExportHelper):
    bl_idname = "wm.aurora_preflight_report"
    bl_label = "Export Preflight JSON"
    filename_ext = ".json"
    filter_glob: StringProperty(default="*.json", options={'HIDDEN'})

    @classmethod
    def poll(cls, context):
        return _last_report is not None and context.scene.as_pointer() == _last_scene

    def execute(self, context):
        path = Path(self.filepath)
        if path.suffix.lower() != ".json":
            self.report({'ERROR'}, "Report filename must end in .json.")
            return {'CANCELLED'}
        try:
            fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".aurora-report-", suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as stream:
                    json.dump(_last_report, stream, indent=2, allow_nan=False)
                os.replace(temporary, path)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
        except (OSError, ValueError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class VIEW3D_PT_aurora_preflight(studio._StudioPanel, Panel):
    bl_label = "OpenSim Preflight Inspector"

    def draw(self, context):
        l = self.layout
        for scope,label in (('SELECTED','Inspect Selected'),('COLLECTION','Inspect Collection'),('SCENE','Inspect Scene')):
            l.operator("wm.aurora_preflight_inspect", text=label).scope = scope
        if _last_report is None or _last_scene != context.scene.as_pointer():
            l.label(text="No inspection yet.")
            return
        s = _last_report["summary"]
        l.label(text="Last scan; reinspect after edits.")
        l.label(text="%d objects / %d triangles" % (s["objects"], s["triangles"]))
        l.label(text="%d errors / %d warnings / %d unknown" % (s["error"], s["warning"], s["unknown"]))
        for item in _last_report["issues"][:25]:
            box = l.box()
            icon = {'ERROR':'ERROR','WARNING':'INFO','UNKNOWN':'QUESTION'}[item["severity"]]
            box.label(text=item["severity"] + ": " + item["code"], icon=icon)
            if item["object"]:
                box.operator("view3d.aurora_preflight_focus", text=item["object"]).object_name = item["object"]
            if "count" in item:
                box.label(text="Count: %d" % item["count"])
        if len(_last_report["issues"]) > 25:
            l.label(text="Export report to see remaining issues.")
        l.operator("wm.aurora_preflight_report")
        l.label(text="Unverified: visual quality, LOD, physics, viewer.")
        l.operator("wm.aurora_opensim_export", text="Export OpenSim DAE")


classes = (WM_OT_aurora_preflight_inspect, VIEW3D_OT_aurora_preflight_focus,
           WM_OT_aurora_preflight_report, VIEW3D_PT_aurora_preflight)
