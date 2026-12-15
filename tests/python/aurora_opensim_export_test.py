# SPDX-License-Identifier: GPL-2.0-or-later
"""Run with the built application: blender --background --factory-startup --python tests/python/aurora_opensim_export_test.py."""
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import bpy
from bl_ui.io_aurora_opensim import _export

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_cube_add(size=2)
obj = bpy.context.object
obj.name = "Fixture"
obj.location = (3, 4, 5)
obj.scale = (-2, 1, 1)
for name in ("Wood", "Metal"):
    obj.data.materials.append(bpy.data.materials.new(name))
for polygon in obj.data.polygons:
    polygon.material_index = polygon.index % 2

ns = {"c": "http://www.collada.org/2005/11/COLLADASchema"}
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "fixture.dae"
    assert _export(bpy.context, str(path), True, True) == 1
    root = ET.parse(path).getroot()
    assert root.attrib["version"] == "1.4.1"
    groups = root.findall(".//c:triangles", ns)
    assert len(groups) == 2
    assert sum(int(group.attrib["count"]) for group in groups) == 12
    for group in groups:
        assert len(group.find("c:p", ns).text.split()) == int(group.attrib["count"]) * 9
    assert len(root.findall(".//c:instance_material", ns)) == 2
    assert root.find(".//c:translate", ns).text == "3 4 5"
    assert tuple(obj.scale) == (-2, 1, 1)
    assert tuple(obj.location) == (3, 4, 5)
    original = path.read_bytes()
    obj.data.uv_layers.remove(obj.data.uv_layers.active)
    try:
        _export(bpy.context, str(path), True, False)
    except ValueError as exc:
        assert "UV" in str(exc)
    else:
        raise AssertionError("Missing UV map was accepted")
    assert path.read_bytes() == original
print("Aurora OpenSim exporter smoke test passed")
