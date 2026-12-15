# Aurora OpenSim Studio development status
Scope: Blender only, per latest owner instruction; Bforartists frozen. Baseline: 4f88a6bd9328c66a6df4cba8111c1bd6eba2ade1. Development branch aurora-studio-development. The existing 5.3 runtime preview is a verified published prerelease; full source build 49429672283 was compiling at baseline review. Neither is a production-certified OpenSim build.

Milestone 1: native OpenSim Studio sidebar with persistent profile selector, nine parameterized mesh primitives, native shape and scene creation buttons, ten non-destructive modifier equivalents, Editable Poly selection and editing buttons, numeric transforms, snapping, viewport controls and existing AI/DAE access. Source implementation, runtime verification pending until CI results are recorded. Original UI and keymaps retained. The profile selector controls the Studio panels, not full saved workspace layouts. No changes to Rain or NLG repositories.

Read IMPLEMENTATION_CHECKLIST.md for remaining scope. Private NLG references were consulted; no private asset or server credentials are copied into this public fork.

Milestone 1 tests: Windows and Linux passed, run 49433161649. Milestone 2: read-only preflight inspector, JSON reporting, issue-object focus, explicit workspace duplication. New module pending runtime CI. No live grid operations.

Milestone 2 module tests passed Windows and Linux (49433465683): source inspection, issue focus and report export. Workspace duplication control remains GUI-unverified. New Studio preview workflow publishes only after bundled startup and installer smoke tests. Full native compile remains independently in progress at this review.

Aurora Nexus rebranding milestone: centralized 1.0.0 product identity, Alice labels/settings, About dialog, original SVG assets, Aurora Midnight preset, separate launcher and installer source, native title and Windows resource metadata changes. Tests pending. Full engine branding, project memory, GUI validation and native build remain incomplete.

Nexus branding baseline: original artwork renders and Windows/Linux module identity regression checks passed. Windows launcher compiled; complete launcher test failed, diagnostic rerun initiated. No Nexus installer verified or published at this checkpoint. Native engine title/resource changes await compilation. Master feature development remains active, not replaced by rebranding.

Alice direct modeling milestone: native validated action proposals and apply/discard workflow, create box/cylinder, move/rotate selected mesh, add bevel/shell/subdivision, local recovery copy and undo-enabled operator. Pending runtime tests. ChatGPT account Project access remains unsupported by this API implementation.

Nexus 1.0.1 published after successful direct Alice action regression and install/uninstall tests (49438756673). 1.0.2 adds masked setup credential prompt, Windows vault retrieval and Alice settings management. Runtime and installer tests pending.

1.0.3: official local ChatGPT plan OAuth, preferred provider, explicit per-request API billing consent, stream completion checks, encrypted Windows session records, renewal/revocation, account switching, scoped local project notes/history. Automated tests and live authorization pending. No ChatGPT project/history import API.

1.0.4: Native GitHub Workspace read-only preview, device flow, DPAPI, renewal, app-installation repo enumeration, project links, directory browsing and opt-in Alice document context. Actual app registration and live authorization pending.

## Development update · 2026-12-14

Alice can propose an assembly of up to 32 independent boxes, cylinders and spheres. Apply checks the plan, saves a recovery copy, builds UV meshes and checks solids and sizes. Project standards and approved decisions are editable. GitHub Workspace supports branch listing and local name filtering.

## Development update · 2026-12-15

Native Studio Materials / UVs panel: create and assign Principled materials with editable base color, metallic and roughness. Smart UV Project supports selected faces in Edit Mode and complete meshes in Object Mode. Source syntax compilation passed; Blender interactive behavior remains unverified.

## Phase 2 update · 2026-12-15

Expansion 01 started. Persistent Module Manager now controls the existing Modeling/OpenSim, Alice and GitHub panels, reports module versions and dependencies, and can restore default enabled states. Module configuration is user-local JSON. Modules are still imported at Blender startup, so lazy loading is not yet implemented.


## Phase 2 expansion roadmap

1. Module Manager and shared services
2. Project Version and Recovery Manager
3. Integrated Asset Library
4. GitHub and Git LFS asset integration
5. Rain local AI providers
6. Texture Studio
7. LSL Script Studio
8. Architectural Building Tools
9. OAR and IAR Archive Manager
10. Performance Analyzer
11. 3ds Max Migration Assistant
12. Automatic Update Manager
13. Integrated regression and Windows builds
14. Future Avatar and Clothing Studio

The previous roadmap remains active. Packaging is held until Nikki explicitly authorizes it.

## Phase 2 update

Phase 2 Expansion 02 implementation started: local project-version manager adds named manual checkpoints, timed auto snapshots, retention of automatic versions, protected milestones, SHA-256 verification, safe unprotected deletion and full-project restore after saving a protected recovery checkpoint. Restore is project-wide; selective component restoration remains future work.

## Expansion 03 progress

Phase 2 Expansion 03 implementation started. Asset Library stores configurable local/mounted roots, indexes supported extensions in a background worker, caches file metadata and hashes modest-size files for duplicate hints, searches cached names/types, reports offline roots and provides native import actions for supported Blender formats. Archive/script records are metadata only.

## Phase 2 implementation progress

Expansion 06 initial tools: Texture Studio can create and assign UV bake images, run native AO/diffuse/normal/emission baking, and save the active baked image. Expansion 07 initial tools: LSL Script Studio can create/open/save source and run conservative delimiter/default-state checks. These are not grid compiler or advanced image editor replacements.

## Expansion 10 progress

Expansion 10 initial implementation: Performance Analyzer reports actual source mesh object, unique mesh, vertex, polygon, triangle and material counts; file image dimensions; unloaded images; duplicate paths; and a labeled 4-byte-per-pixel decoded image estimate. It does not estimate land impact or viewer draw calls.

## Expansion 09 progress

Expansion 09 initial implementation: inspect OAR/IAR TAR archives, reject unsafe paths, links and special files, enforce entry and expanded-size bounds, and safely extract validated regular files/directories. No scripts are executed.

## Phase 2 implementation progress

Expansion 08 initial tool creates measured UV-mapped architectural wall segments with optional door or window openings and a Solidify thickness modifier. Texture Studio now includes classic diffuse, bump-height, tangent-normal and specular map assignment. No PBR workflow is introduced. COLLADA carries diffuse texture; viewer-specific normal/specular import/export packaging remains unresolved.

## Local provider progress

Expansion 05 initial implementation: Alice can use an explicitly selected OpenAI-compatible local chat endpoint. Endpoint/model settings are user-local, HTTP is restricted to localhost/private IPs, redirects are disabled, and failure reports state that no provider fallback occurred. Rain host details are not hardcoded.

## GitHub asset progress

GitHub asset retrieval now downloads one exact-path file from a repository authorized through the installed App, caps transfer at 100 MiB, caches it by repo/ref/path, blocks executable extensions and detects Git LFS pointers instead of saving pointer text as the asset. LFS object transfer is still outstanding.

## Migration progress

Expansion 11 initial implementation: batch interchange migration imports supported files from a chosen folder, makes a protected Recovery checkpoint first, reports per-file counts/failures, removes partial scene objects for failed imports, preserves source files, refuses existing destinations and saves to a new .blend.

## Update Manager progress

Expansion 12 initial implementation: read-only release discovery from the authorized Aurora Nexus repository, channel selection, version comparison and release notes. Download and installation remain disabled during feature development; cryptographic publisher verification and rollback are not implemented.

## Recovery component progress

Recovery Manager now supports append-only restoration of one object from a checksum-verified snapshot. The object is appended under a recovered name after creating a new protected checkpoint. The current scene is preserved; parent/constraint relationships and selective material/texture restoration are not reconstructed automatically.

## Asset library progress

Asset Library now persists per-file approval state, favorite, tags and description across index refreshes and supports favorite filtering.

## Local provider credential progress

Local provider settings now include an optional endpoint token stored in Windows Credential Manager, explicit token removal, and a model-ID discovery control for OpenAI-compatible /models endpoints. No token is written to provider JSON settings.

## Git LFS progress

GitHub asset downloads now recognize standard Git LFS pointer files and request the actual object through the Git LFS batch API. Download URLs are HTTPS-host checked, transfer is capped at 100 MiB, and returned bytes must match pointer size and SHA-256 before cache write.

## Architecture component progress

Architecture tools now add stair runs, pitched gable roof slopes and railing assemblies from dimensions alongside the wall/opening generator. Each component is created as editable scene objects with type metadata.

## Recovery comparison progress

Recovery Manager can compare the current scene object-name set to a selected verified snapshot and reports objects found only in either version. This is a read-only name comparison, not geometry or material diffing.

## Project context transfer progress

Alice project context can be explicitly exported and imported as a versioned JSON file containing notes, modeling standards and approved decisions. Import writes only to the currently selected project/provider scope. Conversation history and credentials are excluded.

## Classic materials package progress

Texture Studio adds a classic-material package workflow. It bundles an existing COLLADA export, the selected objects’ tagged diffuse/normal/bump/specular image maps and a JSON manifest. Import validates package paths, formats and size limits, extracts maps locally, then applies them to selected objects with matching material names. It does not add viewer-specific face assignments to COLLADA; those remain explicit in the viewer after upload.

## Height map conversion progress

Texture Studio now converts a grayscale height/bump map into an OpenGL-style tangent normal map using wrapped central differences. It preserves the source and refuses to overwrite an existing generated image. It assigns the result to the active Blender material and it can be included in the classic materials package.

## Texture adjustment progress

Texture Studio now provides non-destructive Hue/Saturation/Value and Brightness/Contrast nodes for tagged diffuse maps, with controls in the Shader Editor side panel. The source image remains unchanged and adjustments can be removed.

## Offset preview progress

Texture Studio now creates a separate half-tile offset image for seam inspection in the Image Editor. The source image remains unchanged.

## Asset import safety progress

Asset Library .blend import now displays the available objects and appends or links a selected object with its dependencies, leaving the current project open. It no longer opens an asset project over the user’s current scene.

## Asset thumbnail progress

Asset Library displays generated thumbnails for indexed image files in its browser and keeps source images unchanged. Non-image 3D preview rendering is still pending.

## Recent asset view progress

Asset Library records the last successful import time and offers a Recently Used filter; indexed files can also be reviewed in newest-modified order.

## Door and window progress

Architecture tools now generate framed hinged door panels with a separate swing pivot and window assemblies with frame and glazing. The pivot can be rotated or animated separately.

## Classic map UV progress

Classic diffuse, normal, bump and specular image nodes now receive the mesh UV coordinate output explicitly, both when assigned directly and when restored from a classic materials package.

## Alice reference image progress

Alice Ask now supports one explicitly selected PNG/JPEG/WebP reference image per request. The image is sent only to the provider selected for that prompt, size-capped at 5 MiB, encoded in memory, and omitted from local conversation history.

## Component protection progress

Component Protection panel lets the user mark selected objects Protected or Approved. Both states set custom properties consumed by Alice’s existing target validator. Removing protection requires explicit confirmation.

## Architecture assembly progress

Architecture panel can group selected generated or existing parts into a named Collection assembly while preserving world transforms.

## Collection protection progress

Protection controls can optionally apply a selected protection state to all objects in the selected objects’ collections, covering multi-object assemblies when the user chooses that scope.

## Local connection check progress

Local AI provider settings now optionally perform an explicit test prompt against the configured endpoint/model and report whether a response was returned. The test never switches providers.

## GitHub Asset Library integration progress

Successfully downloaded authorized GitHub assets are registered in the local Asset Library cache with their repository/ref/path provenance and a draft status.
