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
