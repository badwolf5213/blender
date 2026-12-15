# SPDX-License-Identifier: GPL-2.0-or-later
"""Dimensioned architectural wall segments with optional door/window openings."""
import bmesh
import bpy
from bpy.props import EnumProperty, FloatProperty, StringProperty
from bpy.types import Operator, Panel
from mathutils import Vector
from . import aurora_modules as modules


class MESH_OT_aurora_arch_wall(Operator):
    bl_idname = "mesh.aurora_arch_wall"
    bl_label = "Create Wall Segment"
    bl_options = {'REGISTER', 'UNDO'}
    name: StringProperty(name="Name", default="Wall Segment", maxlen=63)
    width: FloatProperty(name="Width", default=4, min=.1, max=1000, unit='LENGTH')
    height: FloatProperty(name="Height", default=3, min=.1, max=500, unit='LENGTH')
    thickness: FloatProperty(name="Thickness", default=.2, min=.02, max=20, unit='LENGTH')
    opening: EnumProperty(items=[("NONE", "Solid Wall", ""), ("DOOR", "Door Opening", ""), ("WINDOW", "Window Opening", "")], default="NONE")
    opening_width: FloatProperty(name="Opening Width", default=1, min=.1, max=100, unit='LENGTH')
    opening_height: FloatProperty(name="Opening Height", default=2.1, min=.1, max=100, unit='LENGTH')
    sill: FloatProperty(name="Sill Height", default=.9, min=0, max=100, unit='LENGTH')

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=440)

    def draw(self, context):
        layout=self.layout
        for prop in ("name", "width", "height", "thickness", "opening"):
            layout.prop(self, prop)
        if self.opening != 'NONE':
            layout.prop(self, "opening_width")
            if self.opening == 'WINDOW':
                layout.prop(self, "opening_height")
                layout.prop(self, "sill")

    def execute(self, context):
        opening_bottom = 0.0 if self.opening == 'DOOR' else self.sill
        opening_top = self.opening_height if self.opening != 'NONE' else 0.0
        if self.opening != 'NONE' and (self.opening_width >= self.width or opening_top > self.height or opening_bottom >= opening_top):
            self.report({'ERROR'}, "Opening must fit inside the wall with positive height and side posts.")
            return {'CANCELLED'}
        halfw=self.width/2
        regions=[]
        if self.opening == 'NONE':
            regions=[(-halfw,0,halfw,self.height)]
        else:
            half_open=self.opening_width/2
            regions=[(-halfw,0,-half_open,self.height),(half_open,0,halfw,self.height),
                     (-half_open,opening_top,half_open,self.height)]
            if opening_bottom > 0:
                regions.append((-half_open,0,half_open,opening_bottom))
        verts=[]; faces=[]; uv_faces=[]; lookup={}
        for x0,z0,x1,z1 in regions:
            corners=((x0,0,z0),(x1,0,z0),(x1,0,z1),(x0,0,z1))
            face=[]
            for co in corners:
                key=tuple(co)
                if key not in lookup:
                    lookup[key]=len(verts);verts.append(co)
                face.append(lookup[key])
            faces.append(tuple(face));uv_faces.append(((x0+self.width/2)/self.width,z0/self.height,
                                                       (x1+self.width/2)/self.width,z1/self.height))
        mesh=bpy.data.meshes.new(self.name)
        mesh.from_pydata(verts,[],faces);mesh.update()
        uv=mesh.uv_layers.new(name="UVMap")
        for poly,coords in zip(mesh.polygons,uv_faces):
            u0,v0,u1,v1=coords
            for loop_index,coord in zip(poly.loop_indices,((u0,v0),(u1,v0),(u1,v1),(u0,v1))):
                uv.data[loop_index].uv=coord
        bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
        obj=bpy.data.objects.new(self.name,mesh);context.collection.objects.link(obj)
        obj.location=context.scene.cursor.location
        solid=obj.modifiers.new("Wall Thickness",'SOLIDIFY');solid.thickness=self.thickness;solid.offset=0
        obj["aurora_arch_type"]="wall_segment"
        obj["aurora_opening_type"]=self.opening
        obj["aurora_dimensions"]=[self.width,self.thickness,self.height]
        return {'FINISHED'}


class VIEW3D_PT_aurora_architecture(Panel):
    bl_space_type='VIEW_3D';bl_region_type='UI';bl_category="OpenSim Studio"
    bl_label="Architectural Building Tools";bl_options={'DEFAULT_CLOSED'}
    @classmethod
    def poll(cls,context):return modules.enabled("architecture")
    def draw(self,context):
        self.layout.operator("mesh.aurora_arch_wall",text="Create Dimensioned Wall / Opening")
        self.layout.label(text="Creates a UV-mapped wall surface with a Solidify thickness modifier.")
        for kind,label in (("STAIRS","Create Stairs"),("GABLE_ROOF","Create Gable Roof"),("RAILING","Create Railing")):
            self.layout.operator("mesh.aurora_arch_component",text=label).kind=kind
        self.layout.label(text="Door/window framing and full building assemblies are still to come.")


classes=(MESH_OT_aurora_arch_wall,MESH_OT_aurora_arch_component,VIEW3D_PT_aurora_architecture)

class MESH_OT_aurora_arch_component(Operator):
    bl_idname="mesh.aurora_arch_component"
    bl_label="Create Architectural Component"
    bl_options={'REGISTER','UNDO'}
    kind:EnumProperty(items=[("STAIRS","Stairs",""),("GABLE_ROOF","Pitched Gable Roof",""),("RAILING","Railing","")])
    name:StringProperty(name="Name",maxlen=63)
    width:FloatProperty(name="Width",default=3,min=.2,max=500,unit='LENGTH')
    depth:FloatProperty(name="Depth / Run",default=2,min=.2,max=500,unit='LENGTH')
    height:FloatProperty(name="Height / Rise",default=1,min=.1,max=200,unit='LENGTH')
    thickness:FloatProperty(name="Thickness",default=.15,min=.02,max=10,unit='LENGTH')
    count:bpy.props.IntProperty(name="Step / Post Count",default=6,min=2,max=64)
    def invoke(self,context,event):
        self.name={"STAIRS":"Architectural Stairs","GABLE_ROOF":"Gable Roof","RAILING":"Railing"}[self.kind]
        return context.window_manager.invoke_props_dialog(self,width=420)
    def draw(self,context):
        l=self.layout;l.prop(self,"name");l.prop(self,"width");l.prop(self,"depth");l.prop(self,"height");l.prop(self,"thickness")
        if self.kind in {"STAIRS","RAILING"}:l.prop(self,"count")
    def execute(self,context):
        origin=context.scene.cursor.location.copy();created=[]
        def cube(label,loc,scale,rotation=(0,0,0)):
            bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
            obj=context.object;obj.name=label;obj.dimensions=scale
            bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
            obj.rotation_euler=rotation;created.append(obj);return obj
        try:
            if self.kind=="STAIRS":
                rise=self.height/self.count;run=self.depth/self.count
                for i in range(self.count):
                    h=rise*(i+1);d=self.depth-run*i
                    cube(f"{self.name} Step {i+1:02}",origin+Vector((0,-self.depth/2+d/2,h/2)),(self.width,d,h))
            elif self.kind=="GABLE_ROOF":
                half=self.width/2;halfdepth=self.depth/2;ridge=self.height
                for side in (-1,1):
                    a=Vector((side*half,0,0));b=Vector((0,0,ridge))
                    delta=b-a;length=delta.length
                    angle=side*__import__('math').atan2(ridge,half)
                    cube(f"{self.name} Slope {side}",origin+Vector((side*half/2,0,ridge/2)),(length,self.depth,self.thickness),(0,angle,0))
            else:
                cube(self.name+" Top Rail",origin+Vector((0,0,self.height)),(self.width,self.thickness,self.thickness))
                cube(self.name+" Bottom Rail",origin+Vector((0,0,self.height*.35)),(self.width,self.thickness,self.thickness))
                for i in range(self.count):
                    x=-self.width/2+self.width*i/(self.count-1)
                    cube(f"{self.name} Baluster {i+1:02}",origin+Vector((x,0,self.height/2)),(self.thickness,self.thickness,self.height))
            for obj in created:
                obj["aurora_arch_type"]=self.kind.lower()
        except Exception as exc:
            for obj in created:bpy.data.objects.remove(obj,do_unlink=True)
            self.report({'ERROR'},str(exc)[:200]);return {'CANCELLED'}
        return {'FINISHED'}
