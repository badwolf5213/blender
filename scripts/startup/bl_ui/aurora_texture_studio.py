# SPDX-License-Identifier: GPL-2.0-or-later
"""Native Blender texture bake target setup and baking controls."""
import bpy
import hashlib
import json
import os
import math
from array import array
from pathlib import Path
import re
import shutil
import tempfile
import zipfile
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


def _connect_uv(nodes,links,texture):
    coordinate=next((n for n in nodes if n.get("aurora_classic_uv")),None)
    if coordinate is None:
        coordinate=nodes.new("ShaderNodeTexCoord");coordinate.label="OpenSim UV Coordinates";coordinate["aurora_classic_uv"]=True
    links.new(coordinate.outputs["UV"],texture.inputs["Vector"])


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
        _connect_uv(nodes,links,texture)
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



class IMAGE_OT_aurora_height_to_normal(Operator):
    bl_idname="image.aurora_height_to_normal"
    bl_label="Convert Height Map to Tangent Normal"
    bl_description="Generate an OpenGL-style tangent normal texture from a grayscale height map without changing the source"
    bl_options={'REGISTER','UNDO'}
    filepath:StringProperty(name="Height Map",subtype='FILE_PATH')
    strength:bpy.props.FloatProperty(name="Relief Strength",min=0.01,max=8,default=2)
    def invoke(self,context,event):context.window_manager.fileselect_add(self);return {'RUNNING_MODAL'}
    def execute(self,context):
        obj=context.object
        if not obj or obj.type!='MESH' or not obj.active_material:
            self.report({'ERROR'},"Select an object with an active material first.");return {'CANCELLED'}
        try:
            source=bpy.data.images.load(bpy.path.abspath(self.filepath),check_existing=True)
            width,height=map(int,source.size)
            if width<2 or height<2 or width*height>4_194_304:raise ValueError("Height map must be at least 2×2 and no larger than 4 megapixels.")
            source.colorspace_settings.name='Non-Color'
            pixels=array('f',[0.0])*(width*height*4);source.pixels.foreach_get(pixels)
            output=array('f',[0.0])*(width*height*4)
            strength=self.strength
            def gray(x,y):
                i=((y%height)*width+(x%width))*4
                return 0.2126*pixels[i]+0.7152*pixels[i+1]+0.0722*pixels[i+2]
            for y in range(height):
                for x in range(width):
                    dx=(gray(x+1,y)-gray(x-1,y))*strength
                    dy=(gray(x,y+1)-gray(x,y-1))*strength
                    nx,ny,nz=-dx,-dy,2.0
                    inv=1.0/math.sqrt(nx*nx+ny*ny+nz*nz)
                    i=(y*width+x)*4
                    output[i]=nx*inv*.5+.5;output[i+1]=ny*inv*.5+.5;output[i+2]=nz*inv*.5+.5;output[i+3]=1.0
            normal=bpy.data.images.new(source.name+"_TangentNormal",width=width,height=height,alpha=True)
            normal.colorspace_settings.name='Non-Color';normal.pixels.foreach_set(output);normal.update()
            target=Path(bpy.path.abspath(self.filepath)).with_name(Path(self.filepath).stem+"_Normal.png")
            if target.exists():
                bpy.data.images.remove(normal)
                raise ValueError("Normal-map output already exists. Rename or move it before converting.")
            normal.filepath_raw=str(target);normal.file_format='PNG';normal.save()
            mat=obj.active_material;mat.use_nodes=True
            nodes=mat.node_tree.nodes;links=mat.node_tree.links
            shader=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
            if shader is None:raise ValueError("Active material has no Principled shader.")
            for old in [n for n in nodes if n.get("aurora_classic_map")=="NORMAL"]:nodes.remove(old)
            tex=nodes.new("ShaderNodeTexImage");tex.image=normal;tex.label="Converted Tangent Normal";tex["aurora_classic_map"]="NORMAL"
            _connect_uv(nodes,links,tex)
            normal_node=nodes.new("ShaderNodeNormalMap");normal_node.label="Classic Tangent Normal"
            links.new(tex.outputs["Color"],normal_node.inputs["Color"])
            bump_node=next((n for n in nodes if n.get("aurora_classic_map")=="BUMP" and n.type=='BUMP'),None)
            if bump_node:links.new(normal_node.outputs["Normal"],bump_node.inputs["Normal"])
            else:links.new(normal_node.outputs["Normal"],shader.inputs["Normal"])
        except (OSError,RuntimeError,ValueError,OverflowError) as exc:
            self.report({'ERROR'},str(exc)[:240]);return {'CANCELLED'}
        self.report({'INFO'},"Normal map saved alongside source as "+target.name)
        return {'FINISHED'}


class WM_OT_aurora_classic_package_export(Operator):
    bl_idname="wm.aurora_classic_package_export"
    bl_label="Package Classic Maps with COLLADA"
    bl_description="Bundle an existing DAE and selected materials' tagged diffuse, normal, bump and specular maps"
    dae_path:StringProperty(name="Exported COLLADA file",subtype='FILE_PATH')
    def invoke(self,context,event):context.window_manager.fileselect_add(self);return {'RUNNING_MODAL'}
    def execute(self,context):
        dae=Path(bpy.path.abspath(self.dae_path))
        if not dae.is_file() or dae.suffix.lower()!=".dae":
            self.report({'ERROR'},"Select the COLLADA file you exported from this project.");return {'CANCELLED'}
        objects=[o for o in context.selected_objects if o.type=='MESH']
        if not objects:self.report({'ERROR'},"Select the mesh objects represented by this COLLADA export.");return {'CANCELLED'}
        target=dae.with_name(dae.stem+"_Classic_Materials.zip")
        manifest={"format":"aurora-classic-materials-v1","mesh":dae.name,"viewer_workflow":"Upload the mesh and texture images separately, then assign normal/specular maps to faces in a compatible viewer.","objects":[]}
        try:
            with tempfile.TemporaryDirectory(prefix="aurora-classic-") as temp:
                temp=Path(temp);texture_root=temp/"textures";texture_root.mkdir()
                asset_names={}
                def package_image(image):
                    if image is None:raise ValueError("A tagged map node has no image.")
                    key=image.as_pointer()
                    if key in asset_names:return asset_names[key]
                    ext=Path(image.filepath or image.name).suffix.lower()
                    if ext not in {".png",".jpg",".jpeg",".tga",".tif",".tiff",".bmp",".webp"}:ext=".png"
                    filename=hashlib.sha256((image.name+str(key)).encode()).hexdigest()[:16]+ext
                    path=texture_root/filename
                    source=Path(bpy.path.abspath(image.filepath)) if image.filepath else None
                    if image.packed_file or not source or not source.is_file():
                        copy=image.copy()
                        try:
                            copy.filepath_raw=str(path);copy.file_format='PNG';copy.save()
                        finally:bpy.data.images.remove(copy)
                    else:shutil.copyfile(source,path)
                    if not path.is_file() or path.stat().st_size==0:raise RuntimeError("Could not package image "+image.name)
                    asset_names[key]="textures/"+filename
                    return asset_names[key]
                for obj in objects:
                    for slot_index,mat in enumerate(obj.data.materials):
                        if not mat or not mat.use_nodes:continue
                        maps={}
                        for node in mat.node_tree.nodes:
                            role=node.get("aurora_classic_map")
                            if role in {"DIFFUSE","BUMP","NORMAL","SPECULAR"} and node.type=='TEX_IMAGE' and node.image:
                                maps[role]=package_image(node.image)
                        if maps:
                            manifest["objects"].append({"object":obj.name,"material":mat.name,"slot":slot_index,
                                "uv_map":obj.data.uv_layers.active.name if obj.data.uv_layers.active else "","maps":maps})
                if not manifest["objects"]:raise ValueError("Selected materials have no tagged map images. Assign maps in Texture Studio first.")
                manifest["notes"]=["BUMP entries are source height maps for Blender. Convert them to tangent normal maps for classic viewer material assignment.","COLLADA does not carry viewer face-level normal/specular assignments."]
                temp_manifest=temp/"aurora_classic_materials.json"
                temp_manifest.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
                staging=Path(temp/dae.name);shutil.copyfile(dae,staging)
                temporary=target.with_suffix(".zip.part")
                try:
                    with zipfile.ZipFile(temporary,"w",zipfile.ZIP_DEFLATED) as archive:
                        archive.write(staging,"mesh/"+dae.name)
                        archive.write(temp_manifest,"aurora_classic_materials.json")
                        for f in texture_root.iterdir():archive.write(f,"textures/"+f.name)
                    os.replace(temporary,target)
                finally:temporary.unlink(missing_ok=True)
        except (OSError,RuntimeError,ValueError,zipfile.BadZipFile) as exc:
            self.report({'ERROR'},str(exc)[:240]);return {'CANCELLED'}
        self.report({'INFO'},"Classic materials package created: "+target.name)
        return {'FINISHED'}


class WM_OT_aurora_classic_package_import(Operator):
    bl_idname="wm.aurora_classic_package_import"
    bl_label="Apply Maps from Classic Materials Package"
    bl_description="Extract verified map images and assign them to matching materials on selected imported mesh objects"
    filepath:StringProperty(subtype='FILE_PATH')
    def invoke(self,context,event):context.window_manager.fileselect_add(self);return {'RUNNING_MODAL'}
    def execute(self,context):
        selected=[o for o in context.selected_objects if o.type=='MESH']
        if not selected:self.report({'ERROR'},"Select imported mesh objects first.");return {'CANCELLED'}
        cache=Path(bpy.utils.user_resource('CONFIG',create=True))/"aurora-classic-materials"
        manifest_name="aurora_classic_materials.json"
        try:
            with zipfile.ZipFile(bpy.path.abspath(self.filepath)) as archive:
                infos=archive.infolist()
                if len(infos)>1000 or sum(i.file_size for i in infos)>500*1024*1024:raise ValueError("Package exceeds safe extraction limits.")
                names=[]
                for info in infos:
                    name=info.filename.replace("\\","/")
                    parts=Path(name).parts
                    if name.startswith("/") or ".." in parts or info.is_dir():
                        if info.is_dir():continue
                        raise ValueError("Unsafe package path.")
                    if name not in {manifest_name} and not name.startswith("textures/") and not name.startswith("mesh/"):
                        raise ValueError("Unexpected file in materials package.")
                    if not info.is_dir() and info.file_size>100*1024*1024:
                        raise ValueError("A package member exceeds the 100 MiB limit.")
                    if name.startswith("textures/") and Path(name).suffix.lower() not in {".png",".jpg",".jpeg",".tga",".tif",".tiff",".bmp",".webp"}:
                        raise ValueError("Unsupported texture file extension in package.")
                    names.append(name)
                if manifest_name not in names:raise ValueError("Classic materials manifest is missing.")
                manifest=json.loads(archive.read(manifest_name))
                if manifest.get("format")!="aurora-classic-materials-v1" or not isinstance(manifest.get("objects"),list):raise ValueError("Unsupported materials manifest.")
                for row in manifest["objects"]:
                    if not isinstance(row,dict) or not isinstance(row.get("maps"),dict):raise ValueError("Malformed material record.")
                    for role,name in row["maps"].items():
                        if role not in {"DIFFUSE","BUMP","NORMAL","SPECULAR"} or name not in names or not name.startswith("textures/"):
                            raise ValueError("Manifest references an invalid map.")
                dest=cache/hashlib.sha256(os.path.abspath(bpy.path.abspath(self.filepath)).encode()).hexdigest()
                dest.mkdir(parents=True,exist_ok=True)
                for name in names:
                    if name==manifest_name or name.startswith("mesh/"):continue
                    output=dest/Path(name).name
                    output.write_bytes(archive.read(name))
            imported={mat.name:mat for obj in selected for mat in obj.data.materials if mat}
            assigned=0;missing=[]
            for row in manifest["objects"]:
                mat=imported.get(row["material"])
                if not mat:
                    missing.append(row["material"]);continue
                mat.use_nodes=True;nodes=mat.node_tree.nodes;links=mat.node_tree.links
                shader=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
                if not shader:continue
                for role,relative in row["maps"].items():
                    image_path=dest/Path(relative).name
                    image=bpy.data.images.load(str(image_path),check_existing=True)
                    image.colorspace_settings.name='sRGB' if role=='DIFFUSE' else 'Non-Color'
                    for old in [n for n in nodes if n.type=='TEX_IMAGE' and n.get("aurora_classic_map")==role]:nodes.remove(old)
                    tex=nodes.new("ShaderNodeTexImage");tex.image=image;tex.label="Classic "+role.title();tex["aurora_classic_map"]=role
                    _connect_uv(nodes,links,tex)
                    if role=="DIFFUSE":links.new(tex.outputs["Color"],shader.inputs["Base Color"])
                    elif role=="SPECULAR":
                        socket=shader.inputs.get("Specular IOR Level") or shader.inputs.get("Specular")
                        if socket:links.new(tex.outputs["Color"],socket)
                    elif role=="NORMAL":
                        normal=nodes.new("ShaderNodeNormalMap");normal.label="Classic Tangent Normal"
                        links.new(tex.outputs["Color"],normal.inputs["Color"]);links.new(normal.outputs["Normal"],shader.inputs["Normal"])
                    elif role=="BUMP":
                        bump=nodes.new("ShaderNodeBump");bump.label="Classic Bump Height"
                        links.new(tex.outputs["Color"],bump.inputs["Height"]);links.new(bump.outputs["Normal"],shader.inputs["Normal"])
                    assigned+=1
        except (OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile,RuntimeError) as exc:
            self.report({'ERROR'},str(exc)[:240]);return {'CANCELLED'}
        message=f"Assigned {assigned} map(s)."
        if missing:message+=f" Materials not found: {len(set(missing))}."
        message+=" For in-world use, upload the images and assign normal/specular maps to faces in the viewer."
        self.report({'INFO'},message)
        return {'FINISHED'}


class IMAGE_OT_aurora_offset_preview(Operator):
    bl_idname="image.aurora_offset_preview"
    bl_label="Create Seam Offset Preview"
    bl_description="Create a separate half-tile offset preview to inspect edge seams"
    bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,context):return bool(context.space_data and context.space_data.type=='IMAGE_EDITOR' and context.space_data.image)
    def execute(self,context):
        source=context.space_data.image;width,height=map(int,source.size)
        if width<2 or height<2 or width*height>4_194_304:
            self.report({'ERROR'},"Preview requires an image between 2 pixels and 4 megapixels.");return {'CANCELLED'}
        source_pixels=array('f',[0.0])*(width*height*4);source.pixels.foreach_get(source_pixels)
        out=bpy.data.images.new(source.name+"_OffsetPreview",width=width,height=height,alpha=True)
        output=array('f',[0.0])*(width*height*4)
        shift_x=width//2;shift_y=height//2
        for y in range(height):
            sy=(y+shift_y)%height
            for x in range(width):
                sx=(x+shift_x)%width
                src=(sy*width+sx)*4;dst=(y*width+x)*4
                output[dst:dst+4]=source_pixels[src:src+4]
        out.pixels.foreach_set(output);out.update()
        context.space_data.image=out
        self.report({'INFO'},"Offset preview created as a separate image. Source image was not changed.")
        return {'FINISHED'}


class IMAGE_PT_aurora_texture_studio(Panel):
    bl_space_type='IMAGE_EDITOR';bl_region_type='UI';bl_category="Texture Studio"
    bl_label="Texture Preview"
    @classmethod
    def poll(cls,context):return modules.enabled("texture") and context.space_data.image is not None
    def draw(self,context):
        self.layout.operator("image.aurora_offset_preview",text="Inspect Tile Seams")
        self.layout.label(text="Creates a separate half-offset image. Original pixels remain unchanged.")


class NODE_OT_aurora_texture_adjust(Operator):
    bl_idname="node.aurora_texture_adjust"
    bl_label="Add Non-destructive Texture Color Controls"
    bl_options={'REGISTER','UNDO'}
    remove:bpy.props.BoolProperty(name="Remove color adjustment nodes",default=False)
    @classmethod
    def poll(cls,context):return bool(context.object and context.object.active_material)
    def execute(self,context):
        mat=context.object.active_material;mat.use_nodes=True;nodes=mat.node_tree.nodes;links=mat.node_tree.links
        shader=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not shader:return {'CANCELLED'}
        texture=next((n for n in nodes if n.type=='TEX_IMAGE' and n.get("aurora_classic_map")=="DIFFUSE"),None)
        if not texture:return {'CANCELLED'}
        hue=next((n for n in nodes if n.get("aurora_adjustment")=="HUE"),None)
        contrast=next((n for n in nodes if n.get("aurora_adjustment")=="CONTRAST"),None)
        if self.remove:
            links.new(texture.outputs['Color'],shader.inputs['Base Color'])
            for n in (hue,contrast):
                if n:nodes.remove(n)
            return {'FINISHED'}
        if hue is None:
            hue=nodes.new("ShaderNodeHueSaturation");hue.label="Texture Studio · Hue / Saturation";hue["aurora_adjustment"]="HUE"
            hue.location=(texture.location.x+220,texture.location.y)
        if contrast is None:
            contrast=nodes.new("ShaderNodeBrightContrast");contrast.label="Texture Studio · Brightness / Contrast";contrast["aurora_adjustment"]="CONTRAST"
            contrast.location=(texture.location.x+440,texture.location.y)
        links.new(texture.outputs['Color'],hue.inputs['Color'])
        links.new(hue.outputs['Color'],contrast.inputs['Color'])
        links.new(contrast.outputs['Color'],shader.inputs['Base Color'])
        return {'FINISHED'}


class NODE_PT_aurora_texture_adjust(Panel):
    bl_space_type='NODE_EDITOR';bl_region_type='UI';bl_category="Texture Studio"
    bl_label="Non-destructive Color Adjustment"
    @classmethod
    def poll(cls,context):return modules.enabled("texture") and context.space_data.tree_type=='ShaderNodeTree'
    def draw(self,context):
        layout=self.layout;mat=context.material
        hue=next((n for n in mat.node_tree.nodes if n.get("aurora_adjustment")=="HUE"),None) if mat and mat.use_nodes else None
        contrast=next((n for n in mat.node_tree.nodes if n.get("aurora_adjustment")=="CONTRAST"),None) if mat and mat.use_nodes else None
        if not hue or not contrast:
            layout.operator("node.aurora_texture_adjust",text="Add Color Controls")
            return
        for socket,label in (("Hue","Hue"),("Saturation","Saturation"),("Value","Color Value")):
            if hue.inputs.get(socket):layout.prop(hue.inputs[socket],"default_value",text=label)
        layout.prop(contrast.inputs["Bright"],"default_value",text="Brightness")
        layout.prop(contrast.inputs["Contrast"],"default_value",text="Contrast")
        layout.operator("node.aurora_texture_adjust",text="Remove Color Controls").remove=True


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
        layout.operator("image.aurora_height_to_normal",text="Convert Bump Height to Normal Map")
        layout.operator("wm.aurora_classic_package_export",text="Package DAE and Classic Maps")
        layout.operator("wm.aurora_classic_package_import",text="Apply Maps from Package")
        layout.label(text="Viewer face assignment remains explicit after upload; no PBR material conversion.")
        layout.label(text="High-poly to low-poly selected-to-active baking remains upcoming.")


classes=(IMAGE_OT_aurora_offset_preview, IMAGE_PT_aurora_texture_studio, NODE_OT_aurora_texture_adjust, NODE_PT_aurora_texture_adjust, IMAGE_OT_aurora_height_to_normal, WM_OT_aurora_classic_package_export, WM_OT_aurora_classic_package_import,
         IMAGE_OT_aurora_bake_target, OBJECT_OT_aurora_texture_bake, NODE_OT_aurora_classic_map,
         IMAGE_OT_aurora_bake_save, VIEW3D_PT_aurora_texture_studio)
