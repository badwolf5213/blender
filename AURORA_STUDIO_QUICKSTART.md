# Aurora Blender OpenSim Studio — first preview
Open the 3D viewport sidebar (click the small sidebar arrow or press N). Select the OpenSim Studio tab. The default profile is Max-Inspired OpenSim Studio; Standard Blender hides the additional tool panels, without changing Blender's original keymap. Choose Open OpenSim Studio Workspace to duplicate your current workspace rather than overwrite it. The workspace creation and visual layout are not yet GUI-certified.

Create: choose a named primitive, enter dimensions/radius and segments, confirm. Modify: add familiar non-destructive modifier equivalents and adjust their native settings. Editable Poly: click Vertex, Edge, Border, Polygon or Element; Border selects open edges and Element expands selected connected geometry. The panel exposes native editing buttons and transform/snap controls. Viewport includes axis views, zoom extents, quad-view toggle and shading.

Preflight: inspect selection, active collection or scene. The report identifies source-mesh geometry, UV, material, transform and supported rig weight issues. Click object names to focus, export JSON for all findings, and reinspect after changes. No automatic repair or viewer certification. Open boundary and duplicate-position warnings may be intentional. Export DAE via the native File > Export menu or Studio panel.

Aurora AI currently provides chat with optional selected object metadata; it cannot yet execute modeling operations. Use OPENAI_API_KEY before launch. No API key is needed for modeling or export.

This is an experimental 5.3 runtime preview, not the compiled 5.4 Alpha fork. Install alongside your current Blender; use disposable project copies. Existing full source build remains separate. No native package builder, Rain transfer or live region installation in this milestone.
