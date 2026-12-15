# SPDX-License-Identifier: GPL-2.0-or-later
"""User-controlled protection and approval flags used by Alice scene-edit validation."""
import bpy
from bpy.props import BoolProperty, EnumProperty
from bpy.types import Operator, Panel
from . import aurora_modules as modules


class OBJECT_OT_aurora_protection(Operator):
    bl_idname="object.aurora_protection"
    bl_label="Set Component Protection"
    bl_options={'REGISTER','UNDO'}
    state:EnumProperty(items=[("PROTECTED","Protected","Block Alice edits"),("APPROVED","Approved","Preserve approved source-of-truth components"),("UNPROTECTED","Unprotected","Allow eligible Alice edits")])
    confirm_unprotect:BoolProperty(name="I understand this permits Alice to edit this component",default=False)
    include_collection_members:BoolProperty(name="Apply to all objects in selected collections",default=False)
    @classmethod
    def poll(cls,context):return bool(context.selected_objects)
    def invoke(self,context,event):
        if self.state=="UNPROTECTED":return context.window_manager.invoke_props_dialog(self,width=520)
        return self.execute(context)
    def draw(self,context):
        self.layout.label(text="Selected protected components may be changed by a later Alice request.",icon='ERROR')
        self.layout.prop(self,"confirm_unprotect")
        self.layout.prop(self,"include_collection_members")
    def execute(self,context):
        if self.state=="UNPROTECTED" and not self.confirm_unprotect:
            self.report({'ERROR'},"Confirm before removing protection.");return {'CANCELLED'}
        objects={obj.as_pointer():obj for obj in context.selected_objects}
        if self.include_collection_members:
            pending=list(context.selected_objects)
            seen=set()
            while pending:
                current=pending.pop()
                if current.as_pointer() in seen:continue
                seen.add(current.as_pointer());objects[current.as_pointer()]=current
                for collection in current.users_collection:
                    pending.extend(collection.objects)
        for obj in objects.values():
            obj["aurora_approval"]=self.state
            obj["aurora_protected"]=self.state in {"PROTECTED","APPROVED"}
        return {'FINISHED'}


class VIEW3D_PT_aurora_protection(Panel):
    bl_space_type='VIEW_3D';bl_region_type='UI';bl_category="OpenSim Studio"
    bl_label="Approved Components / Protection";bl_options={'DEFAULT_CLOSED'}
    @classmethod
    def poll(cls,context):return modules.enabled("protection") and modules.enabled("alice")
    def draw(self,context):
        layout=self.layout
        if not context.selected_objects:
            layout.label(text="Select objects to set protection.")
            return
        protected=sum(bool(o.get("aurora_protected",False)) or o.get("aurora_approval","") in {"APPROVED","PROTECTED"} for o in context.selected_objects)
        layout.label(text=f"Selected: {len(context.selected_objects)} · protected/approved: {protected}")
        layout.operator("object.aurora_protection",text="Protect Selected").state="PROTECTED"
        layout.operator("object.aurora_protection",text="Mark Approved Source of Truth").state="APPROVED"
        layout.operator("object.aurora_protection",text="Remove Protection").state="UNPROTECTED"
        layout.label(text="Alice scene edits reject protected or approved targets.")


classes=(OBJECT_OT_aurora_protection,VIEW3D_PT_aurora_protection)
