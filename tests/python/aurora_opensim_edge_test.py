# SPDX-License-Identifier: GPL-2.0-or-later
"""Regression tests for OpenSim export, using actual bpy geometry."""
import math
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import bpy
from mathutils import Vector
from bl_ui.io_aurora_opensim import _export

ns = {"c": "http://www.collada.org/2005/11/COLLADASchema"}

def reset():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

def reject(path, message, **kwargs):
    before = path.read_bytes()
    try:
        _export(bpy.context, str(path), True, True, **kwargs)
    except ValueError as exc:
        assert message.lower() in str(exc).lower(), str(exc)
    else:
        raise AssertionError("Expected rejection: " + message)
    assert path.read_bytes() == before

reset()
bpy.context.scene.unit_settings.system = 'METRIC'
bpy.context.scene.unit_settings.scale_length = 0.5
bpy.ops.mesh.primitive_cube_add(size=2)
a = bpy.context.object
a.name = "01 carved wood & trim"
a.location = (4, 6, 8)
a.scale = (-2, 3, 1)
a.rotation_euler[2] = math.pi / 2
for name in ("Natural Wood", "Copper & Bronze"):
    a.data.materials.append(bpy.data.materials.new(name))
for poly in a.data.polygons:
    poly.material_index = poly.index % 2
bpy.ops.mesh.primitive_cube_add(size=2)
b = bpy.context.object
b.name = "Roof decoration"
b.location = (-2, 4, 6)
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.update()
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "multi.dae"
    assert _export(bpy.context, str(path), True, True) == 2
    root = ET.parse(path).getroot()
    nodes = root.findall(".//c:visual_scene/c:node", ns)
    assert len(nodes) == 2
    translations = {tuple(map(float, node.find("c:translate", ns).text.split())) for node in nodes}
    assert translations == {(2, 3, 4), (-1, 2, 3)}
    geo = root.findall(".//c:geometry", ns)
    assert len(geo) == 2
    # Check all references and counts across the entire document.
    ids = [item.attrib["id"] for item in root.iter() if "id" in item.attrib]
    assert len(ids) == len(set(ids))
    for item in root.iter():
        for key in ("url", "source", "target"):
            value = item.get(key, "")
            if value.startswith("#"):
                assert value[1:] in ids, value
    for array in root.findall(".//c:float_array", ns):
        assert len(array.text.split()) == int(array.get("count"))
    # Mirrored, rotated, nonuniformly scaled cube normals agree with winding.
    mesh = next(g.find("c:mesh", ns) for g in geo if len(g.findall(".//c:triangles", ns)) == 2)
    sources = {s.get("id").split("-")[-1]: list(map(float, s.find("c:float_array", ns).text.split())) for s in mesh.findall("c:source", ns)}
    pos, normals = sources["positions"], sources["normals"]
    for group in mesh.findall("c:triangles", ns):
        indices = list(map(int, group.find("c:p", ns).text.split()))
        for offset in range(0, len(indices), 9):
            tri = indices[offset:offset + 9]
            p = [Vector(pos[i * 3:i * 3 + 3]) for i in tri[::3]]
            normal = Vector(normals[tri[1] * 3:tri[1] * 3 + 3])
            assert (p[1] - p[0]).cross(p[2] - p[0]).normalized().dot(normal) > 0.99
    assert tuple(a.scale) == (-2, 3, 1)
    print("PASS: multi-object placement, meter conversion, negative scale winding, XML references and array counts")

    # Material face limit on a mesh with sufficient faces.
    reset()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8)
    obj = bpy.context.object
    for i in range(9):
        obj.data.materials.append(bpy.data.materials.new("Surface %d" % i))
    for poly in obj.data.polygons:
        poly.material_index = poly.index % 8
    bpy.context.view_layer.update()
    assert _export(bpy.context, str(path), True, True) == 1
    assert len(ET.parse(path).findall(".//c:triangles", ns)) == 8
    obj.data.polygons[0].material_index = 8
    obj.data.update()
    reject(path, "eight")
    print("PASS: eight material faces accepted; ninth rejected without overwriting")

    reset()
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=101, y_subdivisions=101)
    obj = bpy.context.object
    obj.name = "High detail floor"
    bpy.context.view_layer.update()
    assert _export(bpy.context, str(path), True, True) == 1
    triangle_count = sum(int(t.get("count")) for t in ET.parse(path).findall(".//c:triangles", ns))
    assert triangle_count >= 19000, triangle_count
    print("PASS: high-detail static mesh, %d triangles" % triangle_count)
    obj.scale.x = 0
    bpy.context.view_layer.update()
    reject(path, "Singular")
    print("PASS: singular transform rejected without overwriting")
print("Aurora expanded export smoke tests passed")
