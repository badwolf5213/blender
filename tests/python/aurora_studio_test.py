# SPDX-License-Identifier: GPL-2.0-or-later
"""Actual runtime tests for Studio native operators, no GUI interaction."""
import importlib
import tempfile
from pathlib import Path
from unittest.mock import patch
import bpy
import bmesh
from bl_ui import space_aurora_studio as studio

def reset():
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

with tempfile.TemporaryDirectory() as folder:
    with patch.object(studio, "_prefs_path", return_value=Path(folder)/"profile.json"):
        studio._profile = None
        assert studio._get_profile() == "MAX_OPENSIM"
        assert bpy.ops.view3d.aurora_studio_profile(profile='STANDARD') == {'FINISHED'}
        studio._profile = None
        assert studio._get_profile() == 'STANDARD'
        assert bpy.ops.view3d.aurora_studio_profile(profile='MAX_OPENSIM') == {'FINISHED'}
        assert studio._get_profile() == 'MAX_OPENSIM'
print("PASS: persistent profile switching")

for kind in ('BOX','SPHERE','CYLINDER','CONE','PLANE','TORUS','GEOSPHERE','PYRAMID','TUBE'):
    reset()
    assert bpy.ops.mesh.aurora_studio_primitive(kind=kind, dimensions=(2,3,4)) == {'FINISHED'}, kind
    obj = bpy.context.object
    bpy.context.view_layer.update()
    assert obj.type == 'MESH' and len(obj.data.polygons) > 0 and obj.data.uv_layers.active is not None, kind
    if kind == 'BOX':
        assert (obj.dimensions - __import__('mathutils').Vector((2,3,4))).length < 1e-6
    if kind == 'TUBE':
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        assert all(edge.is_manifold for edge in bm.edges)
        assert bm.calc_volume(signed=True) > 0
        bm.free()
print("PASS: nine mesh primitives, UV maps, exact box dimensions and closed tube")
reset()
bpy.ops.mesh.aurora_studio_primitive(kind='BOX')
for kind in ('SUBSURF','SOLIDIFY','MIRROR','BEVEL','ARRAY','BOOLEAN','SIMPLE_DEFORM','LATTICE','SMOOTH','DECIMATE'):
    assert bpy.ops.object.aurora_studio_modifier(kind=kind) == {'FINISHED'}
assert len(bpy.context.object.modifiers) == 10
print("PASS: ten non-destructive modifier equivalents")
reset()
bpy.ops.mesh.aurora_studio_primitive(kind='PLANE')
assert bpy.ops.mesh.aurora_studio_selection(kind='BORDER') == {'FINISHED'}
bm = bmesh.from_edit_mesh(bpy.context.object.data)
assert sum(e.select for e in bm.edges) == 4
for kind in ('VERT','EDGE','FACE','ELEMENT'):
    assert bpy.ops.mesh.aurora_studio_selection(kind=kind) == {'FINISHED'}
bpy.ops.object.mode_set(mode='OBJECT')
print("PASS: five Editable Poly selection controls, four open border edges")
