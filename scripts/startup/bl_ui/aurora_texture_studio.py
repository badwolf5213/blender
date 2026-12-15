# SPDX-License-Identifier: GPL-2.0-or-later
"""Native Blender texture bake target setup and baking controls."""
import bpy
from bpy.props import EnumProperty, IntProperty, StringProperty
from bpy.types import Operator, Panel
from . import aurora_modules as modules


class IMAGE_OT_aurora_bake_target(Operator):
    bl_idname = "image.aurora_bake_target"
    bl_label = "Create and Assign Bake Target"
    bl_options = {'REGISTER', 'UNDO'}
    name: StringProperty(name="Image Name", default="Aurora_Bake")
    resolution: EnumProperty(items=[(str(n), f"{n} × {n}", "") for n in (256,512,1024,2048,4096,8192)], default="2048")

    def execute(self, context):
        obj = context.object
        if obj is None or obj.type != 'MESH' or not obj.data.uv_layers:
            self.report({'ERROR'}, "Select a mesh with a UV map.")
            return {'CANCELLED'}
        size = int(self.resolution)
        image = bpy.data.images.new(self.name.strip() or "Aurora_Bake", width=size, height=size, alpha=True)
        image.generated_type = 'BLANK'
        image.generated_color = (0.0,0.0,0.0,0.0)
        image.colorspace_settings.name = 'Non-Color'
        for mat in obj.data.materials:
            if mat is None:
                continue
            mat.use_nodes = True
            nodes = mat.node_tree.nodes
            node = nodes.new("ShaderNodeTexImage")
            node.image = image
            nodes.active = node
        return {'FINISHED'}


class OBJECT_OT_aurora_texture_bake(Operator):
    bl_idname = "object.aurora_texture_bake"
    bl_label = "Bake Selected Map"
    bl_options = {'REGISTER', 'UNDO'}
    bake_type: EnumProperty(items=[(x,x.title(),"") for x in ("AO","DIFFUSE","NORMAL","EMIT")], default="AO")

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.type == 'MESH' and context.mode == 'OBJECT'

    def execute(self, context):
        scene = context.scene
        if not any(mat and mat.use_nodes and mat.node_tree.nodes.active and mat.node_tree.nodes.active.type == 'TEX_IMAGE' and mat.node_tree.nodes.active.image for mat in context.object.data.materials):
            self.report({'ERROR'}, "Create and assign an active image bake target in the object's material nodes.")
            return {'CANCELLED'}
        if not context.object.data.uv_layers:
            self.report({'ERROR'}, "The active mesh has no UV map.")
            return {'CANCELLED'}
        previous = scene.render.engine
        try:
            scene.render.engine = 'CYCLES'
            scene.cycles.bake_type = self.bake_type
            if self.bake_type == 'DIFFUSE':
                scene.render.bake.use_pass_color = True
                scene.render.bake.use_pass_direct = False
                scene.render.bake.use_pass_indirect = False
            result = bpy.ops.object.bake(type=self.bake_type)
            if result != {'FINISHED'}:
                raise RuntimeError("Blender bake operation did not finish.")
        except (RuntimeError, AttributeError) as exc:
            self.report({'ERROR'}, str(exc)[:240])
            return {'CANCELLED'}
        finally:
            scene.render.engine = previous
        return {'FINISHED'}


class IMAGE_OT_aurora_bake_save(Operator):
    bl_idname = "image.aurora_bake_save"
    bl_label = "Save Active Bake Image"
    filepath: StringProperty(subtype='FILE_PATH')

    def invoke(self, context, event):
        image = _active_image(context)
        if image:
            self.filepath = bpy.path.abspath("//" + image.name + ".png")
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        image = _active_image(context)
        if image is None:
            self.report({'ERROR'}, "No active bake image found.")
            return {'CANCELLED'}
        try:
            image.filepath_raw = bpy.path.abspath(self.filepath)
            image.file_format = 'PNG'
            image.save()
        except (RuntimeError, OSError) as exc:
            self.report({'ERROR'}, str(exc)[:240])
            return {'CANCELLED'}
        return {'FINISHED'}


def _active_image(context):
    obj = context.object
    if not obj or obj.type != 'MESH':
        return None
    for mat in obj.data.materials:
        if mat and mat.use_nodes and mat.node_tree.nodes.active and mat.node_tree.nodes.active.type == 'TEX_IMAGE':
            return mat.node_tree.nodes.active.image
    return None


class NODE_OT_aurora_classic_map(Operator):
    bl_idname = "node.aurora_classic_map"
    bl_label = "Assign Classic Texture Map"
    bl_options = {'REGISTER', 'UNDO'}
    kind: EnumProperty(items=[("DIFFUSE", "Diffuse / Color", ""), ("BUMP", "Bump Height", ""),
                              ("NORMAL", "Tangent Normal", ""), ("SPECULAR", "Specular", "")])
    filepath: StringProperty(subtype='FILE_PATH')
    strength: bpy.props.FloatProperty(name="Strength", min=0, max=10, default=1)

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        obj = context.object
        if not obj or obj.type != 'MESH' or not obj.active_material:
            self.report({'ERROR'}, "Select a mesh with an active material.")
            return {'CANCELLED'}
        path = bpy.path.abspath(self.filepath)
        try:
            image = bpy.data.images.load(path, check_existing=True)
        except (RuntimeError, OSError) as exc:
            self.report({'ERROR'}, str(exc)[:220])
            return {'CANCELLED'}
        mat = obj.active_material
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = next((node for node in nodes if node.type == 'BSDF_PRINCIPLED'), None)
        if shader is None:
            self.report({'ERROR'}, "Active material has no Principled shader.")
            return {'CANCELLED'}
        image.colorspace_settings.name = 'sRGB' if self.kind == 'DIFFUSE' else 'Non-Color'
        old = [node for node in nodes if node.get("aurora_classic_map") == self.kind]
        for node in old:
            nodes.remove(node)
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = image
        texture.label = {"DIFFUSE":"Diffuse Color", "BUMP":"Bump Height", "NORMAL":"Tangent Normal", "SPECULAR":"Specular"}[self.kind]
        texture["aurora_classic_map"] = self.kind
        texture.location = (shader.location.x - 420, shader.location.y - 160 * len(nodes))
        if self.kind == "DIFFUSE":
            links.new(texture.outputs["Color"], shader.inputs["Base Color"])
        elif self.kind == "SPECULAR":
            socket = shader.inputs.get("Specular IOR Level") or shader.inputs.get("Specular")
            if socket is None:
                nodes.remove(texture)
                self.report({'ERROR'}, "This Blender shader has no compatible classic specular control.")
                return {'CANCELLED'}
            links.new(texture.outputs["Color"], socket)
        elif self.kind == "NORMAL":
            normal = nodes.new("ShaderNodeNormalMap")
            normal.label = "Classic Tangent Normal"
            normal["aurora_classic_map"] = self.kind
            normal.inputs["Strength"].default_value = min(self.strength, 1.0)
            normal.location = (shader.location.x - 180, shader.location.y - 260)
            links.new(texture.outputs["Color"], normal.inputs["Color"])
            bump_node = next((node for node in nodes if node.get("aurora_classic_map") == "BUMP" and node.type == 'BUMP'), None)
            if bump_node:
                links.new(normal.outputs["Normal"], bump_node.inputs["Normal"])
            else:
                links.new(normal.outputs["Normal"], shader.inputs["Normal"])
        else:
            bump = nodes.new("ShaderNodeBump")
            bump.label = "Classic Bump Height"
            bump["aurora_classic_map"] = self.kind
            bump.inputs["Strength"].default_value = self.strength
            bump.location = (shader.location.x - 180, shader.location.y - 420)
            links.new(texture.outputs["Color"], bump.inputs["Height"])
            normal_node = next((node for node in nodes if node.get("aurora_classic_map") == "NORMAL" and node.type == 'NORMAL_MAP'), None)
            if normal_node:
                links.new(normal_node.outputs["Normal"], bump.inputs["Normal"])
            links.new(bump.outputs["Normal"], shader.inputs["Normal"])
        return {'FINISHED'}


class VIEW3D_PT_aurora_texture_studio(Panel):
    bl_space_type='VIEW_3D'; bl_region_type='UI'; bl_category="OpenSim Studio"
    bl_label="Texture Studio · Baking"; bl_options={'DEFAULT_CLOSED'}
    @classmethod
    def poll(cls, context): return modules.enabled("texture")
    def draw(self, context):
        layout=self.layout
        layout.label(text="Requires a UV mapped mesh and Cycles bake support.")
        layout.operator("image.aurora_bake_target", text="Create Bake Image Target")
        layout.operator("object.aurora_texture_bake", text="Bake Ambient Occlusion").bake_type="AO"
        layout.operator("object.aurora_texture_bake", text="Bake Diffuse Color").bake_type="DIFFUSE"
        layout.operator("object.aurora_texture_bake", text="Bake Tangent Normal").bake_type="NORMAL"
        layout.operator("object.aurora_texture_bake", text="Bake Emission").bake_type="EMIT"
        layout.operator("image.aurora_bake_save", text="Save Active Bake Image")
        layout.separator()
        layout.label(text="Classic OpenSim maps · diffuse, bump, normal, specular")
        for kind, label in (("DIFFUSE", "Assign Diffuse Map"), ("BUMP", "Assign Bump Map"),
                            ("NORMAL", "Assign Normal Map"), ("SPECULAR", "Assign Specular Map")):
            layout.operator("node.aurora_classic_map", text=label).kind = kind
        layout.label(text="COLLADA exports diffuse. Viewer-specific normal/specular transfer needs a separate material package.")
        layout.label(text="High-poly to low-poly selected-to-active baking remains upcoming.")


classes=(IMAGE_OT_aurora_bake_target, OBJECT_OT_aurora_texture_bake, NODE_OT_aurora_classic_map,
         IMAGE_OT_aurora_bake_save, VIEW3D_PT_aurora_texture_studio)
