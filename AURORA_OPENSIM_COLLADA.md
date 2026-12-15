# Native OpenSim COLLADA export (static mesh prototype)

The fork bundles a native startup operator: File > Export > OpenSim COLLADA (.dae).
This is independent of Aurora AI and requires neither an API key nor an add-on.
Script entry: bpy.ops.wm.aurora_opensim_export(filepath="/absolute/path/model.dae", selected_only=True, apply_modifiers=True).

The writer targets COLLADA 1.4.1, Z-up, meters, triangles, per-corner normals, one active UV map, up to eight used material slots per object, distinct mesh objects and scene-node translations. It bakes world rotation and scale, including mirrored winding, without changing the source scene. Material slots remain distinct and ordered by original slot index; unused slots are omitted. Modifier evaluation is optional. Output uses an atomic replacement after successful serialization.

Limitations: static meshes only (no skin, animations, morph controllers, automatic LOD or physics generation). No automatic texture embedding, image references, material baking or PBR channels; upload textures separately in the viewer or native pipeline. No automatic mesh splitting or viewer-specific vertex/triangle limit enforcement. Export fails on missing active UVs, degenerate triangles, singular transforms or more than eight used material groups; it does not silently reduce geometry.

## Acceptance tests before merge

- Build both forks and verify the File > Export entry.
- Export a UV-mapped cube and a multi-material detailed mesh; validate against the COLLADA 1.4.1 XSD, compare geometry, UV seams, corner normals and material slot order against Blender 4.5 Second Life Static export.
- Export multiple objects with unequal transforms, parents, negative scale, and non-meter scene units; compare dimensions and relative placement in the target viewer.
- Upload high/medium/low/lowest and physics variants with matching names/material layouts separately using the OpenSim viewer; validate actual material face assignments, mesh scale, orientation, and collision in a test region.
- Verify missing UVs, invalid triangles, excessive material faces and rigged models produce errors rather than partial output.
- Check with NLG native import tools and actual high-detail assets, including materials and texture mapping.

Status: source prototype, not compiled, schema-validated, or tested in OpenSim. Do not merge until the above tests pass.
