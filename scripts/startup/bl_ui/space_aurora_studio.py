# SPDX-License-Identifier: GPL-2.0-or-later
"""Native mouse-first modeling tools for Aurora OpenSim Studio."""
import json
import os
from pathlib import Path

import bpy
import bmesh
from bpy.props import EnumProperty, FloatVectorProperty, FloatProperty, IntProperty, StringProperty
from bpy.types import Operator, Panel
from mathutils import Matrix
from . import aurora_modules as modules
from . import aurora_recovery as recovery
from . import aurora_asset_library as asset_library
from . import aurora_lsl_studio as lsl_studio
from . import aurora_texture_studio as texture_studio
from . import aurora_performance as performance
from . import aurora_archive_manager as archive_manager
from . import aurora_architecture as architecture
from . import aurora_migration as migration
from . import aurora_updates as updates
from . import aurora_protection as protection

PROFILES = (
    ('STANDARD', "Standard Blender", "Original Blender interface; hide Studio tool panels"),
    ('MAX', "Max-Inspired Modeling", "Mouse-first modeling and familiar terminology"),
    ('OPENSIM', "OpenSim Studio", "Modeling and OpenSim tools"),
    ('MAX_OPENSIM', "Max-Inspired OpenSim Studio", "Mouse-first modeling and OpenSim tools"),
    ('CUSTOM', "Custom", "Studio tools with your own saved Blender workspace layout"),
)
_DEFAULT = "MAX_OPENSIM"
_profile = None
_MODIFIERS = (
    ('SUBSURF', "TurboSmooth / Subdivision Surface", "Smooth using subdivision; not identical to Max TurboSmooth"),
    ('SOLIDIFY', "Shell / Solidify", "Generate thickness"),
    ('MIRROR', "Symmetry / Mirror", "Mirror across the object origin"),
    ('BEVEL', "Chamfer / Bevel", "Round or flatten edges"),
    ('ARRAY', "Array", "Repeat geometry"),
    ('BOOLEAN', "Boolean", "Combine or subtract with a separate operand"),
    ('SIMPLE_DEFORM', "Bend / Simple Deform", "Configure deform method and axis in native modifier properties"),
    ('LATTICE', "FFD / Lattice", "Requires a separate lattice object"),
    ('SMOOTH', "Relax / Smooth", "Smooth vertex positions, not UVs"),
    ('DECIMATE', "Optimize / Decimate", "Optional controlled reduction; never automatic"),
)


def _prefs_path():
    folder = bpy.utils.user_resource('CONFIG', create=True)
    return Path(folder) / "aurora-studio.json"


def _get_profile():
    global _profile
    if _profile is None:
        try:
            value = json.loads(_prefs_path().read_text(encoding="utf-8")).get("profile", _DEFAULT)
        except (OSError, ValueError, AttributeError):
            value = _DEFAULT
        _profile = value if value in {p[0] for p in PROFILES} else _DEFAULT
    return _profile


def _save_profile(value):
    global _profile
    if value not in {p[0] for p in PROFILES}:
        raise ValueError("Unknown Studio profile")
    path = _prefs_path()
    temporary = path.with_suffix(".tmp")
    try:
        temporary.write_text(json.dumps({"profile": value}, indent=2), encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    _profile = value


class VIEW3D_OT_aurora_studio_profile(Operator):
    bl_idname = "view3d.aurora_studio_profile"
    bl_label = "Change Studio Profile"
    bl_description = "Save the selected interface profile without changing native keymaps or workspace layouts"
    profile: EnumProperty(items=PROFILES, default=_DEFAULT)

    def execute(self, context):
        try:
            _save_profile(self.profile)
        except (OSError, ValueError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        for window in context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()
        return {'FINISHED'}


class VIEW3D_OT_aurora_studio_workspace(Operator):
    bl_idname = "view3d.aurora_studio_workspace"
    bl_label = "Open OpenSim Studio Workspace"
    bl_description = "Duplicate the current workspace once and open the Studio copy; original workspace remains intact"

    @classmethod
    def poll(cls, context):
        return context.window is not None and context.workspace is not None

    def execute(self, context):
        target = bpy.data.workspaces.get("OpenSim Studio")
        if target is None:
            before = {workspace.as_pointer() for workspace in bpy.data.workspaces}
            if not bpy.ops.workspace.duplicate.poll():
                self.report({'WARNING'}, "Workspace duplication is unavailable in this context.")
                return {'CANCELLED'}
            result = bpy.ops.workspace.duplicate()
            created = [workspace for workspace in bpy.data.workspaces if workspace.as_pointer() not in before]
            if result != {'FINISHED'} or len(created) != 1:
                self.report({'ERROR'}, "Could not identify the duplicated workspace.")
                return {'CANCELLED'}
            target = created[0]
            target.name = "OpenSim Studio"
            for screen in target.screens:
                for area in screen.areas:
                    if area.type == 'VIEW_3D':
                        area.spaces.active.show_region_ui = True
        context.window.workspace = target
        return {'FINISHED'}


class MESH_OT_aurora_studio_primitive(Operator):
    bl_idname = "mesh.aurora_studio_primitive"
    bl_label = "Create Primitive"
    bl_description = "Create a mesh at the 3D cursor with numerical dimensions; undo supported"
    bl_options = {'REGISTER', 'UNDO'}
    kind: EnumProperty(items=(
        ('BOX', "Box", "Rectangular solid"),
        ('SPHERE', "Sphere", "UV sphere"),
        ('CYLINDER', "Cylinder", "Circular cylinder"),
        ('CONE', "Cone", "Circular cone"),
        ('PLANE', "Plane", "Rectangular surface"),
        ('TORUS', "Torus", "Ring with circular section"),
        ('GEOSPHERE', "Geosphere", "Icosphere"),
        ('PYRAMID', "Pyramid", "Four-sided cone with flat base"),
        ('TUBE', "Tube", "Hollow cylinder with closed annular ends"),
    ))
    dimensions: FloatVectorProperty(name="Width / Depth / Height", size=3, default=(2, 2, 2),
                                    min=0.0001, max=10000, subtype='XYZ', unit='LENGTH')
    radius: FloatProperty(name="Radius", default=1, min=0.0001, max=10000, unit='LENGTH')
    height: FloatProperty(name="Height", default=2, min=0.0001, max=10000, unit='LENGTH')
    wall: FloatProperty(name="Wall Thickness", default=0.1, min=0.0001, max=10000, unit='LENGTH')
    segments: IntProperty(name="Segments", default=32, min=3, max=256)
    rings: IntProperty(name="Rings", default=16, min=3, max=128)
    subdivisions: IntProperty(name="Subdivisions", default=3, min=1, max=6)

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT'

    def invoke(self, context, _event):
        return context.window_manager.invoke_props_dialog(self)

    def draw(self, _context):
        l = self.layout
        if self.kind in {'BOX', 'PLANE'}:
            l.prop(self, "dimensions")
        else:
            l.prop(self, "radius")
            if self.kind in {'CYLINDER', 'CONE', 'PYRAMID', 'TUBE'}:
                l.prop(self, "height")
            if self.kind == 'TUBE':
                l.prop(self, "wall")
            if self.kind in {'SPHERE', 'CYLINDER', 'CONE', 'TUBE', 'TORUS'}:
                l.prop(self, "segments")
            if self.kind in {'SPHERE', 'TORUS'}:
                l.prop(self, "rings")
            if self.kind == 'GEOSPHERE':
                l.prop(self, "subdivisions")

    def execute(self, context):
        k = self.kind
        loc = context.scene.cursor.location.copy()
        if k == 'BOX':
            bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
            context.object.data.transform(Matrix.Diagonal((*self.dimensions, 1)))
        elif k == 'PLANE':
            bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
            context.object.data.transform(Matrix.Diagonal((self.dimensions[0], self.dimensions[1], 1, 1)))
        elif k == 'SPHERE':
            bpy.ops.mesh.primitive_uv_sphere_add(radius=self.radius, segments=self.segments,
                                                ring_count=self.rings, location=loc)
        elif k == 'GEOSPHERE':
            bpy.ops.mesh.primitive_ico_sphere_add(radius=self.radius, subdivisions=self.subdivisions, location=loc)
        elif k == 'CYLINDER':
            bpy.ops.mesh.primitive_cylinder_add(radius=self.radius, depth=self.height,
                                                vertices=self.segments, location=loc)
        elif k in {'CONE', 'PYRAMID'}:
            bpy.ops.mesh.primitive_cone_add(radius1=self.radius, radius2=0, depth=self.height,
                                            vertices=4 if k == 'PYRAMID' else self.segments, location=loc)
        elif k == 'TORUS':
            bpy.ops.mesh.primitive_torus_add(major_radius=self.radius, minor_radius=self.radius * 0.25,
                                            major_segments=self.segments, minor_segments=self.rings, location=loc)
        elif k == 'TUBE':
            if self.wall >= self.radius:
                self.report({'ERROR'}, "Wall thickness must be smaller than the radius")
                return {'CANCELLED'}
            import math
            n = self.segments
            points = []
            for radius, z in ((self.radius, -self.height/2), (self.radius, self.height/2),
                              (self.radius-self.wall, -self.height/2), (self.radius-self.wall, self.height/2)):
                points.extend((radius*math.cos(2*math.pi*i/n), radius*math.sin(2*math.pi*i/n), z) for i in range(n))
            faces = []
            for i in range(n):
                j = (i+1) % n
                faces.extend(((i,j,n+j,n+i), (2*n+j,2*n+i,3*n+i,3*n+j),
                              (j,i,2*n+i,2*n+j), (n+i,n+j,3*n+j,3*n+i)))
            mesh = bpy.data.meshes.new("Tube")
            mesh.from_pydata(points, [], faces)
            mesh.update()
            obj = bpy.data.objects.new("Tube", mesh)
            context.collection.objects.link(obj)
            for previous in context.selected_objects:
                previous.select_set(False)
            obj.select_set(True)
            context.view_layer.objects.active = obj
            obj.location = loc
            # Explicit cylindrical UVs on side walls and planar UVs on annular caps.
            uv = mesh.uv_layers.new(name="UVMap")
            for poly in mesh.polygons:
                for li in poly.loop_indices:
                    vi = mesh.loops[li].vertex_index
                    x,y,z = points[vi]
                    if poly.index % 4 < 2:
                        angle = (vi % n) / n
                        if poly.index // 4 == n-1 and vi % n == 0:
                            angle = 1.0
                        uv.uv[li].vector = (angle, z/self.height + 0.5)
                    else:
                        uv.uv[li].vector = (x/(2*self.radius)+0.5, y/(2*self.radius)+0.5)
        else:
            return {'CANCELLED'}
        return {'FINISHED'}


class OBJECT_OT_aurora_studio_modifier(Operator):
    bl_idname = "object.aurora_studio_modifier"
    bl_label = "Add Familiar Modifier"
    bl_description = "Add a non-destructive native Blender modifier; adjust settings in Properties"
    bl_options = {'REGISTER', 'UNDO'}
    kind: EnumProperty(items=_MODIFIERS)

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and context.object is not None and context.object.type == 'MESH'

    def execute(self, context):
        name = next(item[1] for item in _MODIFIERS if item[0] == self.kind)
        mod = context.object.modifiers.new(name, self.kind)
        if self.kind == 'SIMPLE_DEFORM':
            mod.deform_method = 'BEND'
        return {'FINISHED'}


class MESH_OT_aurora_studio_selection(Operator):
    bl_idname = "mesh.aurora_studio_selection"
    bl_label = "Editable Poly Selection"
    bl_description = "Switch native mesh selection mode; Border selects open edges, Element expands the current selection to connected geometry"
    bl_options = {'REGISTER', 'UNDO'}
    kind: EnumProperty(items=(
        ('VERT', "Vertex", "Select individual vertices"),
        ('EDGE', "Edge", "Select edges"),
        ('BORDER', "Border", "Select all open boundary edges on the active mesh"),
        ('FACE', "Polygon", "Select faces"),
        ('ELEMENT', "Element", "Expand selected geometry to connected components"),
    ))

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.type == 'MESH' and context.mode in {'OBJECT', 'EDIT_MESH'}

    def execute(self, context):
        if context.mode == 'OBJECT':
            bpy.ops.object.mode_set(mode='EDIT')
        if self.kind in {'VERT', 'EDGE', 'FACE'}:
            bpy.ops.mesh.select_mode(type=self.kind)
        elif self.kind == 'ELEMENT':
            bpy.ops.mesh.select_linked(delimit=set())
        elif self.kind == 'BORDER':
            bpy.ops.mesh.select_mode(type='EDGE')
            bpy.ops.mesh.select_all(action='DESELECT')
            for obj in context.objects_in_mode_unique_data:
                bm = bmesh.from_edit_mesh(obj.data)
                for edge in bm.edges:
                    if edge.is_boundary and not edge.hide:
                        edge.select_set(True)
                bm.select_flush_mode()
                bmesh.update_edit_mesh(obj.data, loop_triangles=False, destructive=False)
        return {'FINISHED'}


def _button(layout, operator, label, **props):
    op = layout.operator(operator, text=label)
    for name, value in props.items():
        setattr(op, name, value)
    return op


def _active(_context):
    return modules.enabled('modeling') and _get_profile() != 'STANDARD'


class VIEW3D_PT_aurora_studio(Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "OpenSim Studio"
    bl_label = "Interface Profile"

    def draw(self, context):
        l = self.layout
        current = _get_profile()
        l.label(text=next(p[1] for p in PROFILES if p[0] == current))
        for key, label, _ in PROFILES:
            l.operator("view3d.aurora_studio_profile", text=label, depress=key == current).profile = key
        l.label(text="Native Blender tools remain available.")
        if current != 'STANDARD':
            l.operator("view3d.aurora_studio_workspace", icon='WORKSPACE')
        if current != 'STANDARD':
            l.label(text="Use the panels below for mouse-first modeling.")


class _StudioPanel:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "OpenSim Studio"
    bl_parent_id = "VIEW3D_PT_aurora_studio"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return _active(context)


class VIEW3D_PT_aurora_studio_create(_StudioPanel, Panel):
    bl_label = "Create"

    def draw(self, context):
        l = self.layout
        l.enabled = context.mode == 'OBJECT'
        g = l.grid_flow(columns=2, even_columns=True, align=True)
        for key, label in (('BOX','Box'),('SPHERE','Sphere'),('CYLINDER','Cylinder'),('CONE','Cone'),
                           ('PLANE','Plane'),('TORUS','Torus'),('GEOSPHERE','Geosphere'),
                           ('PYRAMID','Pyramid'),('TUBE','Tube')):
            _button(g, "mesh.aurora_studio_primitive", label, kind=key)
        l.label(text="Shapes and scene objects")
        g = l.grid_flow(columns=2, even_columns=True, align=True)
        for op, label in (("curve.primitive_bezier_curve_add","Bezier"),("curve.primitive_bezier_circle_add","Circle"),
                          ("object.text_add","Text"),("object.camera_add","Camera"),
                          ("object.empty_add","Helper"),("object.armature_add","Armature")):
            _button(g, op, label)
        _button(g,"object.light_add","Point Light",type='POINT')
        _button(g,"object.light_add","Area Light",type='AREA')


class VIEW3D_PT_aurora_studio_modify(_StudioPanel, Panel):
    bl_label = "Modify / Modifier Stack"

    def draw(self, context):
        l = self.layout
        obj = context.object
        if obj is None or obj.type != 'MESH':
            l.label(text="Select a mesh object.")
            return
        l.enabled = context.mode == 'OBJECT'
        for kind, name, _ in _MODIFIERS:
            _button(l, "object.aurora_studio_modifier", name, kind=kind)
        l.separator()
        for mod in obj.modifiers:
            box = l.box()
            box.prop(mod, "name", text="")
            row = box.row(align=True)
            row.prop(mod, "show_viewport", text="Viewport")
            row.prop(mod, "show_render", text="Render")
            row = box.row(align=True)
            _button(row, "object.modifier_move_up", "Up", modifier=mod.name)
            _button(row, "object.modifier_move_down", "Down", modifier=mod.name)
        l.label(text="Apply/remove in native Modifier Properties.")


class VIEW3D_PT_aurora_studio_poly(_StudioPanel, Panel):
    bl_label = "Editable Poly / Mesh Editing"

    def draw(self, context):
        l = self.layout
        if not MESH_OT_aurora_studio_selection.poll(context):
            l.label(text="Select a mesh object.")
            return
        row = l.row(align=True)
        for key, label in (('VERT','Vertex'),('EDGE','Edge'),('BORDER','Border'),('FACE','Polygon'),('ELEMENT','Element')):
            _button(row, "mesh.aurora_studio_selection", label, kind=key)
        if context.mode != 'EDIT_MESH':
            l.label(text="Choose a sub-object mode to begin.")
            return
        _button(l, "object.mode_set", "Return to Object Mode", mode='OBJECT')
        g = l.grid_flow(columns=2, even_columns=True, align=True)
        for op, label in (
            ("mesh.extrude_region_move","Extrude"),("mesh.extrude_faces_move","Extrude Individual"),
            ("mesh.inset","Inset"),("mesh.bevel","Chamfer / Bevel"),
            ("mesh.bridge_edge_loops","Bridge"),("mesh.remove_doubles","Weld by Distance"),
            ("mesh.knife_tool","Cut / Knife"),("mesh.loopcut_slide","Loop Cut"),
            ("mesh.fill","Cap / Fill"),("mesh.split","Split"),
            ("mesh.quads_convert_to_tris","Triangulate"),("mesh.tris_convert_to_quads","Tris to Quads"),
            ("mesh.normals_make_consistent","Recalculate Normals"),("mesh.flip_normals","Flip Normals"),
            ("mesh.select_more","Grow Selection"),("mesh.select_less","Shrink Selection"),
            ("mesh.select_non_manifold","Non-Manifold"),("mesh.select_linked","Select Connected"),
            ("mesh.vertices_smooth","Relax / Smooth"),("mesh.mark_sharp","Mark Sharp"),
        ):
            _button(g, op, label)
        _button(g, "mesh.select_all", "Invert", action='INVERT')
        _button(g, "mesh.mark_sharp", "Clear Sharp", clear=True)
        _button(g, "mesh.separate", "Detach Selection", type='SELECTED')




class OBJECT_OT_aurora_studio_material(Operator):
    bl_idname = "object.aurora_studio_material"
    bl_label = "Create and Assign Material"
    bl_options = {'REGISTER', 'UNDO'}
    name: StringProperty(name="Material Name", default="Aurora Material", maxlen=63)
    color: FloatVectorProperty(name="Base Color", size=4, subtype='COLOR', min=0, max=1,
                               default=(0.35, 0.55, 0.8, 1.0))
    metallic: FloatProperty(name="Metallic", min=0, max=1, default=0)
    roughness: FloatProperty(name="Roughness", min=0, max=1, default=0.5)

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.type == 'MESH' and context.mode == 'OBJECT'

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=360)

    def draw(self, context):
        for prop in ("name", "color", "metallic", "roughness"):
            self.layout.prop(self, prop)

    def execute(self, context):
        obj = context.object
        mat = bpy.data.materials.new(self.name.strip() or "Aurora Material")
        mat.diffuse_color = self.color
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get("Principled BSDF")
        if shader:
            shader.inputs["Base Color"].default_value = self.color
            shader.inputs["Metallic"].default_value = self.metallic
            shader.inputs["Roughness"].default_value = self.roughness
        if obj.data.materials:
            slot = obj.active_material_index
            if slot < len(obj.data.materials):
                obj.data.materials[slot] = mat
            else:
                obj.data.materials.append(mat)
                obj.active_material_index = len(obj.data.materials) - 1
        else:
            obj.data.materials.append(mat)
        return {'FINISHED'}


class MESH_OT_aurora_studio_uv_project(Operator):
    bl_idname = "mesh.aurora_studio_uv_project"
    bl_label = "Smart UV Project"
    bl_description = "Create or replace UV coordinates for selected mesh faces"
    bl_options = {'REGISTER', 'UNDO'}
    margin: FloatProperty(name="Island Margin", min=0, max=0.5, default=0.02)

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.type == 'MESH' and context.mode in {'OBJECT', 'EDIT_MESH'}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=350)

    def draw(self, context):
        self.layout.prop(self, "margin")

    def execute(self, context):
        obj = context.object
        if context.mode == 'OBJECT':
            if obj.data.uv_layers.active is None:
                obj.data.uv_layers.new(name="UVMap")
            result = bpy.ops.object.mode_set(mode='EDIT')
            if result != {'FINISHED'}:
                return {'CANCELLED'}
            bpy.ops.mesh.select_all(action='SELECT')
            result = bpy.ops.uv.smart_project(island_margin=self.margin)
            bpy.ops.object.mode_set(mode='OBJECT')
        else:
            result = bpy.ops.uv.smart_project(island_margin=self.margin)
        if result != {'FINISHED'} or obj.data.uv_layers.active is None:
            self.report({'ERROR'}, "UV projection failed. Existing UV maps were preserved where possible.")
            return {'CANCELLED'}
        return {'FINISHED'}



class VIEW3D_PT_aurora_studio_material_uv(_StudioPanel, Panel):
    bl_label = "Materials / UVs"

    def draw(self, context):
        layout = self.layout
        obj = context.object
        if not obj or obj.type != 'MESH':
            layout.label(text="Select a mesh object.")
            return
        if context.mode == 'OBJECT':
            layout.operator("object.aurora_studio_material", text="Create and Assign Material")
        layout.operator("mesh.aurora_studio_uv_project", text="Smart UV Project")
        if obj.data.uv_layers:
            layout.label(text=f"UV maps: {len(obj.data.uv_layers)}")
        else:
            layout.label(text="No UV map")
        if obj.material_slots:
            for slot in obj.material_slots:
                layout.label(text=slot.name or "Empty material slot")

class VIEW3D_PT_aurora_studio_transform(_StudioPanel, Panel):
    bl_label = "Transform / Snap"

    def draw(self, context):
        l = self.layout
        row = l.row(align=True)
        for key,label in (("builtin.select_box","Select"),("builtin.move","Move"),("builtin.rotate","Rotate"),("builtin.scale","Scale")):
            _button(row,"wm.tool_set_by_id",label,name=key)
        obj = context.object
        if obj and context.mode == 'OBJECT':
            l.prop(obj,"location",text="Position")
            l.prop(obj,"rotation_euler" if obj.rotation_mode not in {'QUATERNION','AXIS_ANGLE'} else
                   ("rotation_quaternion" if obj.rotation_mode == 'QUATERNION' else "rotation_axis_angle"),text="Rotation")
            l.prop(obj,"dimensions",text="Dimensions")
            l.prop(obj,"scale",text="Scale")
            row = l.row(align=True)
            _button(row,"object.duplicate_move","Clone")
            _button(row,"object.duplicate_move_linked","Instance")
        l.prop(context.scene.transform_orientation_slots[0],"type",text="Coordinates")
        l.prop(context.scene.tool_settings,"transform_pivot_point",text="Pivot")
        l.prop(context.scene.tool_settings,"use_snap",text="Snapping")
        l.prop(context.scene.tool_settings,"snap_elements",text="Snap To")


class VIEW3D_PT_aurora_studio_view(_StudioPanel, Panel):
    bl_label = "Viewport / Navigation"

    def draw(self, context):
        l = self.layout
        l.operator_context = 'INVOKE_REGION_WIN'
        g = l.grid_flow(columns=3, even_columns=True, align=True)
        for view in ('TOP','BOTTOM','FRONT','BACK','LEFT','RIGHT'):
            _button(g, "view3d.view_axis", view.title(), type=view)
        _button(l, "view3d.view_persportho", "Perspective / Orthographic")
        _button(l, "view3d.view_camera", "Camera")
        row = l.row(align=True)
        _button(row, "view3d.view_selected", "Zoom Extents Selected")
        _button(row, "view3d.view_all", "Zoom Extents")
        _button(l, "screen.screen_full_area", "Maximize / Restore Viewport")
        _button(l, "screen.region_quadview", "Four-View / Single View")
        l.prop(context.space_data.shading, "type", expand=True)
        l.prop(context.space_data.overlay, "show_wireframes", text="Edged Faces")
        l.prop(context.space_data.overlay, "show_floor", text="Grid")
        if context.space_data.shading.type in {'SOLID','WIREFRAME'}:
            l.prop(context.space_data.shading, "show_xray", text="X-Ray")


class VIEW3D_PT_aurora_studio_opensim(_StudioPanel, Panel):
    bl_label = "OpenSim / AI"

    def draw(self, context):
        l = self.layout
        _button(l,"wm.aurora_opensim_export","Export OpenSim COLLADA (.dae)")
        _button(l,"view3d.aurora_ai_ask","Ask Alice")
        l.label(text="Standard, rigged and fitted export modes.")


classes = (
    *modules.classes, *recovery.classes, *asset_library.classes, *lsl_studio.classes, *texture_studio.classes, *performance.classes, *archive_manager.classes, *architecture.classes, *migration.classes, *updates.classes, *protection.classes, VIEW3D_OT_aurora_studio_profile, VIEW3D_OT_aurora_studio_workspace, MESH_OT_aurora_studio_primitive,
    OBJECT_OT_aurora_studio_modifier, MESH_OT_aurora_studio_selection,
    OBJECT_OT_aurora_studio_material, MESH_OT_aurora_studio_uv_project,
    VIEW3D_PT_aurora_studio, VIEW3D_PT_aurora_studio_create,
    VIEW3D_PT_aurora_studio_modify, VIEW3D_PT_aurora_studio_poly,
    VIEW3D_PT_aurora_studio_material_uv,
    VIEW3D_PT_aurora_studio_transform, VIEW3D_PT_aurora_studio_view,
    VIEW3D_PT_aurora_studio_opensim,
)
