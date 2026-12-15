# SPDX-License-Identifier: GPL-2.0-or-later
"""COLLADA skin and skeleton helpers for OpenSim avatar meshes."""
import math
from mathutils import Matrix

# Standard/Bento joint identifiers and fitted collision-volume identifiers.
# Names from secondlife/viewer avatar_skeleton.xml, blob 6cfc0b0be284682bd42dc83bcee42acc60c74cf5.
AVATAR_BONES = frozenset("""mAnkleLeft mAnkleRight mChest mCollarLeft mCollarRight mElbowLeft mElbowRight mEyeLeft mEyeRight mFaceCheekLowerLeft mFaceCheekLowerRight mFaceCheekUpperLeft mFaceCheekUpperRight mFaceChin mFaceEar1Left mFaceEar1Right mFaceEar2Left mFaceEar2Right mFaceEyeAltLeft mFaceEyeAltRight mFaceEyeLidLowerLeft mFaceEyeLidLowerRight mFaceEyeLidUpperLeft mFaceEyeLidUpperRight mFaceEyebrowCenterLeft mFaceEyebrowCenterRight mFaceEyebrowInnerLeft mFaceEyebrowInnerRight mFaceEyebrowOuterLeft mFaceEyebrowOuterRight mFaceEyecornerInnerLeft mFaceEyecornerInnerRight mFaceForeheadCenter mFaceForeheadLeft mFaceForeheadRight mFaceJaw mFaceJawShaper mFaceLipCornerLeft mFaceLipCornerRight mFaceLipLowerCenter mFaceLipLowerLeft mFaceLipLowerRight mFaceLipUpperCenter mFaceLipUpperLeft mFaceLipUpperRight mFaceNoseBase mFaceNoseBridge mFaceNoseCenter mFaceNoseLeft mFaceNoseRight mFaceRoot mFaceTeethLower mFaceTeethUpper mFaceTongueBase mFaceTongueTip mFootLeft mFootRight mGroin mHandIndex1Left mHandIndex1Right mHandIndex2Left mHandIndex2Right mHandIndex3Left mHandIndex3Right mHandMiddle1Left mHandMiddle1Right mHandMiddle2Left mHandMiddle2Right mHandMiddle3Left mHandMiddle3Right mHandPinky1Left mHandPinky1Right mHandPinky2Left mHandPinky2Right mHandPinky3Left mHandPinky3Right mHandRing1Left mHandRing1Right mHandRing2Left mHandRing2Right mHandRing3Left mHandRing3Right mHandThumb1Left mHandThumb1Right mHandThumb2Left mHandThumb2Right mHandThumb3Left mHandThumb3Right mHead mHindLimb1Left mHindLimb1Right mHindLimb2Left mHindLimb2Right mHindLimb3Left mHindLimb3Right mHindLimb4Left mHindLimb4Right mHindLimbsRoot mHipLeft mHipRight mKneeLeft mKneeRight mNeck mPelvis mShoulderLeft mShoulderRight mSkull mSpine1 mSpine2 mSpine3 mSpine4 mTail1 mTail2 mTail3 mTail4 mTail5 mTail6 mToeLeft mToeRight mTorso mWing1Left mWing1Right mWing2Left mWing2Right mWing3Left mWing3Right mWing4FanLeft mWing4FanRight mWing4Left mWing4Right mWingsRoot mWristLeft mWristRight""".split())
COLLISION_BONES = frozenset("""BELLY BUTT CHEST HEAD LEFT_HANDLE LEFT_PEC LOWER_BACK L_CLAVICLE L_FOOT L_HAND L_LOWER_ARM L_LOWER_LEG L_UPPER_ARM L_UPPER_LEG NECK PELVIS RIGHT_HANDLE RIGHT_PEC R_CLAVICLE R_FOOT R_HAND R_LOWER_ARM R_LOWER_LEG R_UPPER_ARM R_UPPER_LEG UPPER_BACK""".split())
SUPPORTED_BONES = AVATAR_BONES | COLLISION_BONES


def _matrix_values(matrix):
    # COLLADA uses column vectors; textual matrices are serialized by row.
    return [float(matrix[row][column]) for row in range(4) for column in range(4)]


def _finite_matrix(matrix):
    if not all(math.isfinite(v) for v in _matrix_values(matrix)):
        raise ValueError("Non-finite bind or joint transform.")
    if abs(matrix.to_3x3().determinant()) < 1e-12:
        raise ValueError("Singular bind or joint transform.")
    return matrix


def _meter_matrix(matrix, scale):
    result = matrix.copy()
    result.translation *= scale
    return _finite_matrix(result)


def _armature(obj, apply_modifiers):
    mods = [mod for mod in obj.modifiers if mod.type == 'ARMATURE' and mod.show_viewport]
    if len(mods) != 1 or mods[0].object is None or mods[0].object.type != 'ARMATURE':
        raise ValueError("Exactly one enabled Armature modifier is required: " + obj.name)
    mod = mods[0]
    if not mod.use_vertex_groups or mod.use_bone_envelopes or mod.vertex_group or mod.use_deform_preserve_volume:
        raise ValueError("Use vertex-group linear skinning without envelopes, modifier masks or Preserve Volume: " + obj.name)
    if apply_modifiers and any(m != mod and m.show_viewport for m in obj.modifiers):
        raise ValueError("Apply non-armature modifiers in a working copy first, or turn off Apply Modifiers: " + obj.name)
    if obj.data.shape_keys and any(abs(key.value) > 1e-7 for key in list(obj.data.shape_keys.key_blocks)[1:]):
        raise ValueError("Reset non-basis shape keys before rigged export: " + obj.name)
    return mod.object


def _weights(obj, mesh, armature, mode, trim):
    """Read original vertex groups; never use posed or topology-modified mesh data."""
    group_names = {group.index: group.name for group in obj.vertex_groups}
    per_vertex = []
    weighted = set()
    trimmed = 0
    fitted = False
    for vertex in mesh.vertices:
        influences = []
        for assignment in vertex.groups:
            weight = float(assignment.weight)
            if not math.isfinite(weight) or weight < 0:
                raise ValueError("Invalid weight at vertex %d on %s" % (vertex.index, obj.name))
            if weight == 0:
                continue
            name = group_names.get(assignment.group)
            if name is None:
                raise ValueError("Invalid vertex group index: " + obj.name)
            bone = armature.data.bones.get(name)
            if bone is None:
                if name in SUPPORTED_BONES:
                    raise ValueError("Weighted avatar joint is missing from armature: " + name)
                continue  # Non-bone groups are not skinning data.
            if not bone.use_deform:
                if name in SUPPORTED_BONES:
                    raise ValueError("Weighted avatar joint is not a deform bone: " + name)
                continue
            if name not in SUPPORTED_BONES:
                raise ValueError("Unsupported weighted deform bone: " + name)
            if name in COLLISION_BONES and mode != 'FITTED':
                raise ValueError("Collision-volume weights require OpenSim Fitted Mesh mode: " + name)
            influences.append((name, weight))
        if not influences:
            raise ValueError("Unweighted vertex %d on %s" % (vertex.index, obj.name))
        influences.sort(key=lambda item: (-item[1], item[0]))
        if len(influences) > 4:
            if not trim:
                raise ValueError("Vertex %d on %s has more than four influences; enable explicit weight reduction or correct weights." % (vertex.index, obj.name))
            influences = influences[:4]
            trimmed += 1
        total = math.fsum(weight for _, weight in influences)
        normalized = [(name, weight / total) for name, weight in influences]
        weighted.update(name for name, _ in normalized)
        fitted |= any(name in COLLISION_BONES for name, _ in normalized)
        per_vertex.append(normalized)
    if len(weighted) > 110:
        raise ValueError("More than 110 weighted joints on %s; split the mesh." % obj.name)
    if mode == 'FITTED' and not fitted:
        raise ValueError("Fitted Mesh mode requires collision-volume weights on " + obj.name)
    # Keep joint indices deterministic and independent of vertex/group iteration order.
    names = [bone.name for bone in armature.data.bones if bone.name in weighted]
    return names, per_vertex, trimmed


def _skeleton(element, numbers, visual_scene, armature, scale, orientation):
    """Emit actual rest-pose skeleton, collapsing non-avatar helper ancestors."""
    if armature.data.bones.get("mPelvis") is None:
        raise ValueError("Avatar armature must contain mPelvis.")
    included = {bone.name for bone in armature.data.bones if bone.name in SUPPORTED_BONES}
    world = {bone.name: _meter_matrix(orientation @ armature.matrix_world @ bone.matrix_local, scale)
             for bone in armature.data.bones if bone.name in included}
    nodes = {}
    roots = []

    def add(bone):
        if bone.name in nodes:
            return nodes[bone.name]
        parent = bone.parent
        while parent is not None and parent.name not in included:
            parent = parent.parent
        if parent is None:
            owner = visual_scene
            relative = world[bone.name]
            roots.append("avatar-" + bone.name)
        else:
            owner = add(parent)
            relative = world[parent.name].inverted() @ world[bone.name]
        node = element(owner, "node", id="avatar-" + bone.name, sid=bone.name,
                       name=bone.name, type="JOINT")
        element(node, "matrix", numbers(_matrix_values(relative)), sid="transform")
        nodes[bone.name] = node
        return node

    for bone in armature.data.bones:
        if bone.name in included:
            add(bone)
    return world, roots


def _skin(element, numbers, source, controllers, prefix, bind, names, per_vertex, joint_world):
    controller = element(controllers, "controller", id=prefix + "-skin")
    skin = element(controller, "skin", source="#" + prefix)
    element(skin, "bind_shape_matrix", numbers(_matrix_values(bind)))
    identifier = prefix + "-joints"
    node = element(skin, "source", id=identifier)
    array = identifier + "-array"
    element(node, "Name_array", " ".join(names), id=array, count=len(names))
    common = element(node, "technique_common")
    accessor = element(common, "accessor", source="#" + array, count=len(names), stride=1)
    element(accessor, "param", name="JOINT", type="Name")
    identifier = prefix + "-inverse-bind"
    node = element(skin, "source", id=identifier)
    array = identifier + "-array"
    matrices = [value for name in names for value in _matrix_values(joint_world[name].inverted())]
    element(node, "float_array", numbers(matrices), id=array, count=len(matrices))
    common = element(node, "technique_common")
    accessor = element(common, "accessor", source="#" + array, count=len(names), stride=16)
    element(accessor, "param", name="TRANSFORM", type="float4x4")
    indices = {name: index for index, name in enumerate(names)}
    weight_values, pairs, counts = [], [], []
    for influences in per_vertex:
        counts.append(len(influences))
        for name, weight in influences:
            pairs.extend((indices[name], len(weight_values)))
            weight_values.append(weight)
    source(skin, prefix + "-weights", weight_values, ("WEIGHT",))
    joints = element(skin, "joints")
    element(joints, "input", semantic="JOINT", source="#" + prefix + "-joints")
    element(joints, "input", semantic="INV_BIND_MATRIX", source="#" + prefix + "-inverse-bind")
    weights = element(skin, "vertex_weights", count=len(per_vertex))
    element(weights, "input", semantic="JOINT", source="#" + prefix + "-joints", offset=0)
    element(weights, "input", semantic="WEIGHT", source="#" + prefix + "-weights", offset=1)
    element(weights, "vcount", " ".join(map(str, counts)))
    element(weights, "v", " ".join(map(str, pairs)))
    return "#" + prefix + "-skin"
