# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only inspector regression tests in real bpy."""
import json
import tempfile
from pathlib import Path
import bpy
from bl_ui import space_aurora_preflight as preflight

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_cube_add()
cube = bpy.context.object
cube.name = "Approved cube"
cube.data.materials.append(bpy.data.materials.new("Surface"))
before = [tuple(v.co) for v in cube.data.vertices]
report = preflight.inspect(bpy.context)
assert report["summary"]["error"] == 0, report
assert report["summary"]["triangles"] == 12
assert [tuple(v.co) for v in cube.data.vertices] == before
bpy.ops.mesh.primitive_plane_add()
plane = bpy.context.object
report = preflight.inspect(bpy.context)
assert any(i["code"] == "OPEN_BOUNDARY" and i["severity"] == "WARNING" for i in report["issues"])
assert not any(i["severity"] == "ERROR" for i in report["issues"])
plane.data.uv_layers.remove(plane.data.uv_layers.active)
plane.scale.x = 0
report = preflight.inspect(bpy.context)
codes = {i["code"] for i in report["issues"]}
assert {"MISSING_UV", "SINGULAR_TRANSFORM"} <= codes, report
assert preflight.inspect(bpy.context, "SCENE")["summary"]["objects"] == 2
assert bpy.ops.wm.aurora_preflight_inspect(scope='SCENE') == {'FINISHED'}
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "inspection.json"
    assert bpy.ops.wm.aurora_preflight_report(filepath=str(path)) == {'FINISHED'}
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["summary"]["error"] >= 2
    assert data["not_verified"]
assert bpy.ops.view3d.aurora_preflight_focus(object_name=cube.name) == {'FINISHED'}
assert bpy.context.object == cube and cube.select_get()
assert [tuple(v.co) for v in cube.data.vertices] == before
print("PASS: read-only preflight, scope, open-boundary warning, UV/transform errors, JSON report, issue object focus")
