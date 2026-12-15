# SPDX-License-Identifier: GPL-2.0-or-later
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
import bpy
from bl_ui import space_aurora_ai as ai
from bl_ui import aurora_alice_actions as actions

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
create={"op":"create_box","name":"Alice fixture","dimensions":[2,3,4],"location":[1,2,3]}
def propose(action, selection=False):
    answer=json.dumps({"message":"Proposed fixture edit","action":action})
    with patch.object(ai,"_request",return_value=answer), patch.object(ai,"_online_access",return_value=True):
        return bpy.ops.view3d.aurora_ai_ask(prompt="fixture",model="fixture",edit_mode=True,include_selection=selection)

with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/"recovery.blend"
    def copy():
        original=bpy.data.filepath
        assert bpy.ops.wm.save_as_mainfile(filepath=str(path),copy=True,compress=True)=={'FINISHED'}
        assert bpy.data.filepath==original and path.stat().st_size>0
        return path
    with patch.object(actions,"checkpoint",side_effect=copy):
        assert propose(create)=={'FINISHED'}
        assert not bpy.data.objects
        assert bpy.ops.view3d.aurora_ai_apply()=={'FINISHED'}
        obj=bpy.context.object
        assert obj.name=="Alice fixture"
        assert tuple(obj.location)==(1,2,3)
        assert all(abs(a-b)<1e-6 for a,b in zip(obj.dimensions,(2,3,4)))
        assert path.is_file()
        move={"op":"move_by","target":obj.name,"delta":[1,0,0]}
        assert propose(move,True)=={'FINISHED'}
        assert bpy.ops.view3d.aurora_ai_apply()=={'FINISHED'}
        assert obj.location.x==2
        bevel={"op":"bevel","target":obj.name,"width":0.1,"segments":3}
        assert propose(bevel,True)=={'FINISHED'}
        assert bpy.ops.view3d.aurora_ai_apply()=={'FINISHED'}
        assert obj.modifiers[-1].type=='BEVEL' and obj.modifiers[-1].segments==3
        assert propose(move,True)=={'FINISHED'}
        obj.location.x=8
        try:
            bpy.ops.view3d.aurora_ai_apply()
        except RuntimeError:
            pass
        assert obj.location.x==8
        obj["aurora_protected"]=True
        for bad, names in ((move,{obj.name}),({"op":"shell","command":"bad"},set()),(dict(create,dimensions=[1,float('inf'),2]),set()),(move,set())):
            try:
                actions.validate(bad,bpy.context,names)
            except ValueError:
                pass
            else:
                raise AssertionError("Unsafe action accepted")
        assert propose(create)=={'FINISHED'}
        assert bpy.ops.view3d.aurora_ai_discard()=={'FINISHED'}
        assert ai._pending is None
print("PASS: Alice native scene edits, recovery copies, validation, stale and protected target rejection, discard")

from bl_ui import aurora_alice_memory as memory

with tempfile.TemporaryDirectory() as folder:
    data = {"notes": "project", "standards": "meters", "decisions": "retain roof", "history": []}
    memory.write(folder, "one.blend", "account", data)
    memory.append(folder, "one.blend", "account", "question", "answer")
    loaded = memory.read(folder, "one.blend", "account")
    assert loaded["standards"] == "meters" and loaded["decisions"] == "retain roof"
    assert not memory.read(folder, "two.blend", "account").get("standards")
    assert not memory.read(folder, "one.blend", "other").get("decisions")
    memory.clear(folder, "one.blend", "account")
    assert not memory.read(folder, "one.blend", "account").get("decisions")

    path = Path(folder) / "assembly.blend"
    parts = [dict(create, name="Base"),
             dict(op="create_cylinder", name="Stem", radius=.25, height=2, segments=31, location=[1,2,6]),
             dict(op="create_sphere", name="Finial", radius=.5, segments=32, location=[1,2,7.5])]
    plan = dict(op="assembly", parts=parts)
    for invalid in ([], parts * 11, parts[:1] * 2, [move], [dict(parts[-1], segments=300)]):
        try:
            actions.validate(dict(plan, parts=invalid), bpy.context, set())
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid assembly accepted")
    counts = len(bpy.data.objects), len(bpy.data.meshes)
    build = actions._build_part
    def fail_second(mesh, part):
        if part["name"] == "Stem":
            raise ValueError("injected failure")
        build(mesh, part)
    with patch.object(actions, "checkpoint", side_effect=copy) as backup:
        with patch.object(actions, "_build_part", side_effect=fail_second):
            try:
                actions.apply(plan, bpy.context, set(), actions.fingerprint(bpy.context))
            except RuntimeError as exc:
                assert "injected failure" in str(exc)
            else:
                raise AssertionError("Rollback was not exercised")
        assert counts == (len(bpy.data.objects), len(bpy.data.meshes))
        assert propose(plan) == {'FINISHED'}
        assert bpy.ops.view3d.aurora_ai_apply() == {'FINISHED'}
        assert backup.call_count == 2
        with bpy.data.libraries.load(str(path)) as (source, target):
            assert "Base" not in source.objects and "Alice fixture" in source.objects
        for part in parts:
            obj = bpy.data.objects[part["name"]]
            assert tuple(obj.location) == tuple(part["location"])
            assert len({tuple(loop.uv) for loop in obj.data.uv_layers.active.data}) > 2
        assert tuple(bpy.data.objects["Base"].dimensions) == (2,3,4)
print("PASS: assembly geometry, UVs, rollback, recovery contents and isolated project decisions")

with tempfile.TemporaryDirectory() as folder, patch.object(ai, "_root", return_value=Path(folder)), \
        patch.object(ai, "_account", return_value="fixture"), patch.object(ai, "_online_access", return_value=True), \
        patch.object(ai, "_request", return_value="answer") as request:
    assert bpy.ops.wm.save_as_mainfile(filepath=str(Path(folder)/"scope.blend")) == {'FINISHED'}
    memory.write(folder, bpy.data.filepath, "fixture", data)
    for enabled in (False, True):
        assert bpy.ops.view3d.aurora_ai_ask(prompt="question", use_memory=enabled) == {'FINISHED'}
        payload = json.dumps(request.call_args.args[0])
        assert ("retain roof" in payload) == enabled and ("meters" in payload) == enabled
with patch.object(ai.credentials, "api_key", side_effect=["fixture-a", "fixture-b"]):
    assert ai._account("API") != ai._account("API")
print("PASS: opt-in project context and separate manual key scopes")
