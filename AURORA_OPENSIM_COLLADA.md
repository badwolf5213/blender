# Native OpenSim COLLADA export

Built-in File > Export > OpenSim COLLADA (.dae), independent of Aurora AI, API keys and external add-ons.

## Modes
- Static: triangulated geometry, active UV map, per-corner normals, separate material groups (eight maximum), meters and Z-up.
- Rigged: undeformed base mesh, standard/Bento joint identifiers, one enabled linear vertex-group armature per file, rest-pose hierarchy, bind shape and inverse bind matrices, skin controller and normalized vertex weights.
- Fitted: same skin pipeline plus avatar collision-volume weights; requires at least one weighted collision bone per mesh.
- Rigged/fitted only: at most 110 weighted joints per mesh, max four influences per vertex. By default reject excess influences; optional explicit reduction keeps the four strongest and normalizes export weights without modifying the scene. All vertices must be weighted.
- Actual rest joint positions are written; the viewer determines whether to enable joint-position overrides. Preserve scene orientation by default, or choose a Y-forward to X-forward conversion if required.

The recognized names come from the Second Life viewer avatar_skeleton.xml (blob 6cfc0b0be284682bd42dc83bcee42acc60c74cf5); OpenSim viewers may differ. This is not an avatar skeleton creation/retargeting tool. Non-avatar weighted deform joints are rejected; non-bone vertex groups are ignored. All rigged objects must share a single armature and include mPelvis in the armature. Armature envelopes, modifier masks, dual-quaternion Preserve Volume, mirrored rigged mesh transforms, active shape-key values and unsupported modifier evaluation are rejected. Non-armature modifiers must be applied beforehand or explicitly excluded by disabling Apply Modifiers. No scene changes are applied.

## Limitations
No animation or morph-controller export, automatic LOD/physics generation, texture embedding or baking, material image references, mesh splitting, or viewer-specific vertex count enforcement. Textures are uploaded separately. Fitted/Bento/custom-joint output needs actual viewer and grid testing, including canonical rest pose/bone-axis conventions and viewer-specific joint restrictions.

## Acceptance tests
Run both tests in each built fork:
```
blender --background --factory-startup --python-exit-code 1 --python tests/python/aurora_opensim_export_test.py
blender --background --factory-startup --python-exit-code 1 --python tests/python/aurora_opensim_rig_test.py
```
Use the corresponding Bforartists executable for that fork. Validate DAE against COLLADA 1.4.1 XSD. Test static material mapping, dimensions, multiple objects, negative scale and non-meter units against Blender 4.5 exports. Upload a known-good standard avatar garment, Bento rig, fitted garment and custom joint-offset fixture in a disposable OpenSim test region; compare bind pose, skin weights, deformation, material faces, and joint overrides with a known-good legacy DAE. Test all LOD/physics variants separately. Do not merge or distribute until these checks pass.

Status: source prototype, not compiled, runtime-tested, schema-validated or verified in OpenSim.

## CI and XML names
The isolated smoke workflow loads the committed modules into portable upstream Blender, not a compiled fork. It checks generated DAE fixtures against the Khronos COLLADA 1.4.1 schema on Linux. Object/material names are converted to XML-safe names in export only; collisions among normalized object names are rejected. Source names remain unchanged.
