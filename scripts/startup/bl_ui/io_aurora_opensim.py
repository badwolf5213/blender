# SPDX-License-Identifier: GPL-2.0-or-later
"""Built-in COLLADA 1.4.1 static and avatar mesh exporter for OpenSim."""

import math
import os
import re
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import bpy
from bpy.props import BoolProperty, EnumProperty
from bpy.types import Operator
from bpy_extras.io_utils import ExportHelper
from mathutils import Matrix

from . import aurora_opensim_skin as rig


def _element(parent, tag, text=None, **attributes):
    child = ET.SubElement(parent, tag, {key: str(value) for key, value in attributes.items()})
    if text is not None:
        child.text = str(text)
    return child


def _numbers(values):
    result = []
    for value in values:
        if not math.isfinite(value):
            raise ValueError("Mesh contains non-finite coordinates, normals or UVs.")
        result.append(format(value, ".9g"))
    return " ".join(result)


def _source(mesh, identifier, values, names):
    stride = len(names)
    node = _element(mesh, "source", id=identifier)
    array = identifier + "-array"
    _element(node, "float_array", _numbers(values), id=array, count=len(values))
    common = _element(node, "technique_common")
    accessor = _element(common, "accessor", source="#" + array,
                        count=len(values) // stride, stride=stride)
    for name in names:
        _element(accessor, "param", name=name, type="float")


def _dae_name(name):
    """Convert Blender labels to COLLADA NCNames without modifying source data."""
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", name)
    if not safe or not re.match(r"[A-Za-z_]", safe[0]):
        safe = "_" + safe
    return safe


def _material(library_effects, library_materials, identifier, material):
    name = _dae_name(material.name) if material else "Default"
    effect = _element(library_effects, "effect", id=identifier + "-effect")
    profile = _element(effect, "profile_COMMON")
    technique = _element(profile, "technique", sid="common")
    phong = _element(technique, "phong")
    diffuse = _element(phong, "diffuse")
    color = material.diffuse_color if material else (0.8, 0.8, 0.8, 1.0)
    _element(diffuse, "color", _numbers(color))
    specular = _element(phong, "specular")
    _element(specular, "color", "0 0 0 1")
    material_node = _element(library_materials, "material", id=identifier, name=name)
    _element(material_node, "instance_effect", url="#" + identifier + "-effect")


def _export(context, filepath, selected_only, apply_modifiers, mode="STATIC",
            trim_weights=False, forward="KEEP", report=None):
    objects = context.selected_objects if selected_only else context.view_layer.objects
    objects = sorted((obj for obj in objects if obj.type == 'MESH' and obj.visible_get()), key=lambda obj: obj.name)
    export_names = [_dae_name(obj.name) for obj in objects]
    if len(export_names) != len(set(export_names)):
        raise ValueError("Object names collide after COLLADA name normalization; rename the objects before export.")
    if not objects:
        raise ValueError("No visible mesh objects to export.")
    if context.mode != 'OBJECT':
        raise ValueError("Switch to Object Mode before exporting.")
    context.view_layer.update()
    depsgraph = context.evaluated_depsgraph_get()
    unit = context.scene.unit_settings
    scale = unit.scale_length if unit.system != 'NONE' else 1.0
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("Invalid scene unit scale.")

    if mode not in {'STATIC', 'RIGGED', 'FITTED'}:
        raise ValueError("Invalid export mode.")
    rigged = mode != 'STATIC'
    armature = None
    orientation = Matrix.Identity(4)
    if rigged:
        if forward == 'Y_POS':
            orientation = Matrix.Rotation(-math.pi / 2, 4, 'Z')
        elif forward == 'Y_NEG':
            orientation = Matrix.Rotation(math.pi / 2, 4, 'Z')
        elif forward != 'KEEP':
            raise ValueError("Invalid avatar forward orientation.")
        for obj in objects:
            candidate = rig._armature(obj, apply_modifiers)
            if armature is not None and candidate != armature:
                raise ValueError("All selected rigged meshes must use one avatar armature.")
            armature = candidate
    root = ET.Element("COLLADA", xmlns="http://www.collada.org/2005/11/COLLADASchema",
                      version="1.4.1")
    asset = _element(root, "asset")
    contributor = _element(asset, "contributor")
    _element(contributor, "authoring_tool", "Aurora OpenSim COLLADA")
    from datetime import datetime, timezone
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    _element(asset, "created", stamp)
    _element(asset, "modified", stamp)
    _element(asset, "unit", name="meter", meter="1")
    _element(asset, "up_axis", "Z_UP")
    effects = _element(root, "library_effects")
    materials = _element(root, "library_materials")
    geometries = _element(root, "library_geometries")
    controllers = _element(root, "library_controllers") if rigged else None
    scenes = _element(root, "library_visual_scenes")
    visual_scene = _element(scenes, "visual_scene", id="Scene", name="Scene")
    if rigged:
        joint_world, skeleton_roots = rig._skeleton(_element, _numbers, visual_scene, armature, scale, orientation)
    count = 0
    trimmed = 0
    for number, original in enumerate(objects):
        if not rigged and any(mod.type == 'ARMATURE' for mod in original.modifiers):
            raise ValueError("Use Rigged or Fitted Mesh mode: " + original.name)
        obj = original.evaluated_get(depsgraph) if apply_modifiers and not rigged else original
        # Rigged exports must use the undeformed base mesh and original vertex indices.
        if rigged:
            mesh = original.data
        elif apply_modifiers:
            mesh = obj.to_mesh(preserve_all_data_layers=True, depsgraph=depsgraph)
        else:
            mesh = obj.to_mesh()
        if mesh is None:
            raise ValueError("Could not evaluate mesh: " + original.name)
        try:
            mesh.calc_loop_triangles()
            if not mesh.loop_triangles:
                raise ValueError("Mesh has no triangles: " + original.name)
            matrix = obj.matrix_world.copy()
            linear = Matrix.Identity(3) if rigged else matrix.to_3x3()
            if rigged:
                bind_shape = rig._meter_matrix(orientation @ original.matrix_world, scale)
                if bind_shape.to_3x3().determinant() <= 0:
                    raise ValueError("Apply mirrored rigged mesh transforms before export: " + original.name)
                joint_names, vertex_weights, reduced = rig._weights(original, mesh, armature, mode, trim_weights)
                trimmed += reduced
            determinant = linear.determinant()
            if not math.isfinite(determinant) or abs(determinant) < 1e-12:
                raise ValueError("Singular object transform: " + original.name)
            normal_matrix = linear.inverted().transposed()
            mirrored = determinant < 0
            prefix = "mesh-%d" % number
            # Bake rotation and scale into local geometry, but keep each object origin
            # and its translation as a distinct scene node.
            positions = [component * scale for vertex in mesh.vertices
                         for component in (linear @ vertex.co)]
            normals = []
            for corner in mesh.corner_normals:
                normal = (normal_matrix @ corner.vector).normalized()
                if normal.length_squared < 1e-12:
                    raise ValueError("Invalid corner normal: " + original.name)
                normals.extend(normal)
            uv_layer = mesh.uv_layers.active
            if uv_layer is None:
                raise ValueError("Mesh is missing an active UV map: " + original.name)
            uvs = [component for item in uv_layer.uv for component in item.vector]
            groups = {}
            for triangle in mesh.loop_triangles:
                loops = tuple(triangle.loops)
                if mirrored:
                    loops = (loops[0], loops[2], loops[1])
                points = [linear @ mesh.vertices[mesh.loops[index].vertex_index].co for index in loops]
                if (points[1] - points[0]).cross(points[2] - points[0]).length_squared == 0:
                    raise ValueError("Degenerate triangle: " + original.name)
                entries = groups.setdefault(triangle.material_index, [])
                for index in loops:
                    entries.extend((mesh.loops[index].vertex_index, index, index))
            if len(groups) > 8:
                raise ValueError("More than eight used material faces: " + original.name)
            geom = _element(geometries, "geometry", id=prefix, name=_dae_name(original.name))
            data = _element(geom, "mesh")
            _source(data, prefix + "-positions", positions, ("X", "Y", "Z"))
            _source(data, prefix + "-normals", normals, ("X", "Y", "Z"))
            _source(data, prefix + "-uv", uvs, ("S", "T"))
            vertices = _element(data, "vertices", id=prefix + "-vertices")
            _element(vertices, "input", semantic="POSITION", source="#" + prefix + "-positions")
            for slot, indices in sorted(groups.items()):
                identifier = prefix + "-material-%d" % slot
                material = mesh.materials[slot] if slot < len(mesh.materials) else None
                _material(effects, materials, identifier, material)
                triangles = _element(data, "triangles", count=len(indices) // 9, material=identifier)
                _element(triangles, "input", semantic="VERTEX", source="#" + prefix + "-vertices", offset=0)
                _element(triangles, "input", semantic="NORMAL", source="#" + prefix + "-normals", offset=1)
                _element(triangles, "input", semantic="TEXCOORD", source="#" + prefix + "-uv", offset=2, set=0)
                _element(triangles, "p", " ".join(map(str, indices)))
            node = _element(visual_scene, "node", id=prefix + "-node", name=_dae_name(original.name), type="NODE")
            if rigged:
                url = rig._skin(_element, _numbers, _source, controllers, prefix, bind_shape,
                                joint_names, vertex_weights, joint_world)
                instance = _element(node, "instance_controller", url=url)
                for skeleton in skeleton_roots:
                    _element(instance, "skeleton", "#" + skeleton)
            else:
                _element(node, "translate", _numbers(component * scale for component in matrix.translation))
                instance = _element(node, "instance_geometry", url="#" + prefix)
            bind = _element(instance, "bind_material")
            common = _element(bind, "technique_common")
            for slot in sorted(groups):
                identifier = prefix + "-material-%d" % slot
                _element(common, "instance_material", symbol=identifier, target="#" + identifier)
            count += 1
        finally:
            if not rigged:
                obj.to_mesh_clear()
    scene = _element(root, "scene")
    _element(scene, "instance_visual_scene", url="#Scene")
    # Replace only after the complete scene has been serialized successfully.
    destination = Path(filepath)
    if destination.suffix.lower() != ".dae":
        raise ValueError("The export filename must end in .dae.")
    fd, temp = tempfile.mkstemp(prefix=".aurora-collada-", suffix=".tmp", dir=destination.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            ET.ElementTree(root).write(stream, encoding="utf-8", xml_declaration=True)
        os.replace(temp, destination)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    if trimmed and report:
        report({'WARNING'}, "Reduced weights to four influences on %d vertices in the exported copy." % trimmed)
    return count


class WM_OT_aurora_opensim_export(Operator, ExportHelper):
    bl_idname = "wm.aurora_opensim_export"
    bl_label = "OpenSim COLLADA (.dae)"
    bl_description = "Export static, rigged or fitted meshes in COLLADA 1.4.1 for OpenSim"

    filename_ext = ".dae"
    filter_glob: bpy.props.StringProperty(default="*.dae", options={'HIDDEN'})
    selected_only: BoolProperty(name="Selected Objects", default=True)
    apply_modifiers: BoolProperty(name="Apply Modifiers", default=True)
    mode: EnumProperty(
        name="OpenSim Mesh Type",
        items=(
            ('STATIC', "OpenSim Static Mesh", "Unrigged buildings, objects and scenery"),
            ('RIGGED', "OpenSim Rigged Mesh", "Avatar skeleton and Bento deform joints"),
            ('FITTED', "OpenSim Fitted Mesh", "Avatar joints and fitted collision-volume weights"),
        ),
        default='STATIC',
    )
    trim_weights: BoolProperty(
        name="Reduce to Four Weights",
        description="Keep the strongest four influences and normalize in the export only; otherwise reject excess weights",
        default=False,
    )
    forward: EnumProperty(
        name="Avatar Forward",
        items=(
            ('KEEP', "Keep Scene Orientation", "Use existing avatar orientation"),
            ('Y_POS', "+Y to +X", "Rotate positive Y forward to positive X"),
            ('Y_NEG', "-Y to +X", "Rotate negative Y forward to positive X"),
        ),
        default='KEEP',
    )

    def draw(self, _context):
        self.layout.prop(self, "selected_only")
        self.layout.prop(self, "apply_modifiers")
        self.layout.prop(self, "mode")
        if self.mode != 'STATIC':
            self.layout.prop(self, "forward")
            self.layout.prop(self, "trim_weights")
            self.layout.label(text="Exports rest geometry and normalized skin weights.")
        self.layout.label(text="Active UV map, up to 8 material faces.")
        self.layout.label(text="Textures are uploaded separately.")

    def execute(self, context):
        try:
            count = _export(context, self.filepath, self.selected_only, self.apply_modifiers,
                            self.mode, self.trim_weights, self.forward, self.report)
        except (ValueError, RuntimeError, OSError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, "Exported %d mesh object(s)." % count)
        return {'FINISHED'}


classes = (WM_OT_aurora_opensim_export,)
