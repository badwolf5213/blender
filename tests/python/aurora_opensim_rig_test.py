# SPDX-License-Identifier: GPL-2.0-or-later
"""Blender background smoke test for rigged and fitted COLLADA skin exports."""

import math
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from bl_ui.io_aurora_opensim import _export

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.object.armature_add()
armature = bpy.context.object
armature.name = "Avatar"
bpy.ops.object.mode_set(mode='EDIT')
pelvis = armature.data.edit_bones[0]
pelvis.name = "mPelvis"
for index, name in enumerate(("mTorso", "mChest", "mNeck", "mHead", "BELLY"), 1):
    bone = armature.data.edit_bones.new(name)
    bone.head = (0, 0, index)
    bone.tail = (0, 0, index + 0.5)
    bone.parent = pelvis
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.mesh.primitive_cube_add(size=2)
obj = bpy.context.object
obj.name = "Garment"
obj.location = (0.25, 0.5, 1.0)
modifier = obj.modifiers.new("Avatar Skin", 'ARMATURE')
modifier.object = armature
indices = list(range(len(obj.data.vertices)))
groups = {}
for name in ("mPelvis", "mTorso", "mChest", "mNeck", "mHead"):
    group = obj.vertex_groups.new(name=name)
    group.add(indices, 0.2, 'REPLACE')
    groups[name] = group

ns = {"c": "http://www.collada.org/2005/11/COLLADASchema"}
def check_skin(path):
    root = ET.parse(path).getroot()
    skin = root.find(".//c:skin", ns)
    assert skin is not None
    sources = {s.attrib["id"]: s for s in skin.findall("c:source", ns)}
    names = sources["mesh-0-joints"].find("c:Name_array", ns).text.split()
    values = list(map(float, sources["mesh-0-weights"].find("c:float_array", ns).text.split()))
    matrices = list(map(float, sources["mesh-0-inverse-bind"].find("c:float_array", ns).text.split()))
    counts = list(map(int, skin.find("c:vertex_weights/c:vcount", ns).text.split()))
    pairs = list(map(int, skin.find("c:vertex_weights/c:v", ns).text.split()))
    assert len(counts) == len(obj.data.vertices)
    assert len(pairs) == 2 * sum(counts)
    assert all(1 <= count <= 4 for count in counts)
    cursor = 0
    for count in counts:
        current = pairs[cursor:cursor + 2 * count]
        assert all(0 <= index < len(names) for index in current[::2])
        assert math.isclose(sum(values[i] for i in current[1::2]), 1, abs_tol=1e-7)
        cursor += 2 * count
    assert len(matrices) == 16 * len(names)
    bind_values = list(map(float, skin.find("c:bind_shape_matrix", ns).text.split()))
    bind = Matrix([bind_values[i:i+4] for i in range(0, 16, 4)])
    assert (bind.translation - obj.location).length < 1e-6
    for i, name in enumerate(names):
        raw = matrices[16*i:16*(i+1)]
        inverse = Matrix([raw[j:j+4] for j in range(0, 16, 4)])
        joint = armature.matrix_world @ armature.data.bones[name].matrix_local
        actual = joint @ inverse @ bind @ Vector((0, 0, 0, 1))
        expected = bind @ Vector((0, 0, 0, 1))
        assert (actual - expected).length < 1e-5
    instance = root.find(".//c:instance_controller", ns)
    assert instance.attrib["url"] == "#mesh-0-skin"
    assert instance.find("c:skeleton", ns).text == "#avatar-mPelvis"
    return names

with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "rigged.dae"
    try:
        _export(bpy.context, str(path), True, True, "RIGGED")
    except ValueError as exc:
        assert "four" in str(exc)
    else:
        raise AssertionError("Excess weights were not rejected")
    assert not path.exists()
    assert _export(bpy.context, str(path), True, True, "RIGGED", True) == 1
    assert len(check_skin(path)) == 4
    assert len(obj.data.vertices[0].groups) == 5  # Source weights untouched.
    groups["mHead"].remove(indices)
    groups["mNeck"].remove(indices)
    fitted = obj.vertex_groups.new(name="BELLY")
    fitted.add(indices, 0.5, 'REPLACE')
    assert _export(bpy.context, str(path), True, True, "FITTED") == 1
    assert "BELLY" in check_skin(path)
    before = path.read_bytes()
    try:
        _export(bpy.context, str(path), True, True, "RIGGED")
    except ValueError as exc:
        assert "Collision-volume" in str(exc)
    else:
        raise AssertionError("Collision weights accepted in standard mode")
    assert path.read_bytes() == before
print("Aurora OpenSim rig smoke test passed")
