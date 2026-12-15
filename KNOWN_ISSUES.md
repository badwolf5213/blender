# Known issues
- Studio profiles only control visibility of the native sidebar panels, not full workspace/editor layout or keyboard maps.
- Border selects open boundary edges rather than providing a persistent Max border-selection mode. Element expands selected mesh islands rather than adding a new click-selection mode.
- Modifier equivalents are not identical to Max; settings and destructive operations use native Blender Properties.
- Tube dimensions and UVs tested by planned runtime suite; no in-world verification yet.
- Native exporter lacks full texture, LOD/physics packaging and round-trip verification.
- Alice requests remain synchronous. ChatGPT is preferred and manual API billing requires consent.
- No native package generation or Rain access implemented. Actual serializer/helper interface must be reviewed first.

- Preflight examines source geometry and flags unverified evaluated modifiers, LOD, physics and visual quality. Open boundaries and coincident vertices are warnings, not automatic corrections. Report is a snapshot; reinspect after edits. No destructive fixes.

- Nexus preview executable is a branded launcher for modified upstream engine, not a compiled replacement engine. Native title/resource edits are not compiled yet. Original engine taskbar icon, upstream internal branding, startup interactivity, project memory and full theme verification pending.

- First Nexus launcher-specific configuration/theme/BLEND compatibility test failed with no captured Python error; diagnostic capture added for subsequent run. Installer publication is blocked until this test and install/uninstall tests pass.

Alice edit mode handles one bounded operation per prompt; requires explicit apply. No live account/project sync, reference image support, freeform mesh generation, asynchronous network or comprehensive indirect dependency tracking. Recovery copies consume local disk; no automatic deletion.

1.0.2: credential entry is an installer-launched original-user dialog (not a password command-line option); silent installs skip it. Manual GUI setup and live account/API authentication still need verification. Vault entry persists across uninstall unless explicitly removed. An existing environment key remains a fallback; remove it separately if no longer wanted.

1.0.3 preview: Windows only OAuth protected storage; account-specific Business eligibility unknown until user-authorized successful request. ChatGPT account history/projects/memory unavailable. Local project history opt-in, unencrypted JSON; saved path identity, no automatic migration. Sign-in status may require reconnect after provider revocation. Native scene operation scope unchanged. No automatic fallback to separately billed API.

GitHub App registration requires account-owner UI; no bundled client ID. Read-only preview, no binary transfers/write operations, local sign-out only; remote revoke via GitHub. No live authorization certified.

## Development update · 2026-12-14

Assemblies create independent axis-aligned solids. No join, overlap, gap or aesthetic checks. Generated primitive UVs need material review. Provider output limits may truncate larger proposals. Manual API key changes start a separate history. Legacy shared-key records remain on disk, excluded from automatic loading.

## Development update · 2026-12-15

Material workflow currently creates one Principled material at a time and sets viewport color plus base color, metallic and roughness. It does not generate image textures or normal maps. Smart UV Project replaces UV coordinates on selected faces; retain a saved project copy when preserving authored UV layouts matters. Interactive Blender validation is pending.

## Phase 2 update · 2026-12-15

Module Manager currently governs visibility of Studio/Alice/GitHub panels. Existing Python modules and registered operators remain loaded. It is not a general plugin discovery system and does not yet provide diagnostics or lazy import.

## Phase 2 update

Recovery snapshots are full compressed .blend copies and may consume substantial disk space. Retention currently applies only to timed automatic snapshots. Manual versions are retained until deleted. Restore opens the whole project, not individual components. Snapshots are stored in local user configuration and are not encrypted or copied to NAS.

## Expansion 03 progress

Asset Library importer operators depend on Blender version and installed format support. Metadata is cached locally and not encrypted. Hashing is limited to files up to 128 MiB, so duplicate detection excludes larger files. Indexed scripts and archives are never executed or extracted. No thumbnail generation, favorite/tag metadata or network credential handling yet.

## Phase 2 implementation progress

LSL diagnostics are lexical hints and do not compile LSL/OSSL or certify grid compatibility. Texture Studio currently exposes a limited Cycles baking workflow; it does not implement image layers, painting, recoloring or automatic texture-map estimation.

## Expansion 10 progress

Performance Analyzer currently counts source mesh data and uses polygon fan triangulation as a triangle estimate. It does not include evaluated modifiers, GPU compression, render batches, LOD, physics or simulator load. Duplicate image detection compares normalized path strings, not image content.

## Expansion 09 progress

Archive support only inspects and extracts TAR-form OAR/IAR files. It does not reconstruct region objects, preserve permissions, resolve assets or deploy to a simulator. Extraction uses 20 GiB and 500,000 entry limits.

## Phase 2 implementation progress

Architecture tool currently generates single wall segments with rectangular openings and a Solidify modifier. Map assignment configures Blender nodes only. The existing COLLADA exporter does not yet bundle viewer-specific normal and specular material data for in-world use. No PBR workflow is included.

## Local provider progress

Local provider currently supports synchronous OpenAI-compatible chat-completion JSON only. Endpoint auth tokens are not configured through the UI. No model discovery, streaming, vision or provider capability detection. Rain has not been contacted or modified.

## GitHub asset progress

GitHub downloads require a registered GitHub App and authorized installation. Current transfer limit is 100 MiB. LFS pointer detection is implemented, but object fetch is explicitly unsupported. Executable files are blocked by extension, not content scanning.

## Migration progress

Migration uses format importers available in the running Blender build. Native .max files are unsupported. Imported unit scale/material/hierarchy fidelity is not automatically assessed. Failed imports remove newly created objects, but may leave non-object datablocks allocated.

## Update Manager progress

Release discovery relies on repository tag naming and currently labels channels using GitHub prerelease metadata. It does not verify package signatures or download/install builds.

## Recovery component progress

Component restore appends an object and Blender-resolved datablock dependencies. It does not restore parent hierarchies, constraints, collection structure, animations or related object sets. The appended recovered object must be reviewed before use.

## Asset library progress

Asset annotations are local path keyed metadata. Moving or renaming a file disconnects its saved tags and approval state until manually reapplied.

## Local provider credential progress

Endpoint token storage uses Windows Credential Manager and is unavailable on other platforms. Model discovery currently expects OpenAI-compatible {data:[{id}]} responses. The UI can save token/model config and optionally query model IDs.

## Git LFS progress

Git LFS object downloads are capped at 100 MiB and depend on installed GitHub App permissions. The asset download path uses in-memory transfer and needs Windows/live repository verification.

## Architecture component progress

Architecture generators create editable blockout components. Roofs, stairs and railings do not include detailed trim, joinery or navigation checks; inspect generated placement before production use.

## Recovery comparison progress

Snapshot comparison checks object names only and cannot detect changed geometry, transforms, materials, modifiers or texture content.

## Project context transfer progress

Context import replaces notes, standards and decisions for the selected current project/provider scope. Export excludes conversation history, credentials and reference assets.

## Classic materials package progress

Classic package uses object/material names to match imported materials. It packages an existing DAE rather than exporting geometry itself. Viewer-specific normal/specular face assignments must be applied in a compatible viewer after texture upload. Height/bump maps are included for Blender but the classic viewer map slot expects tangent normal data. No PBR workflow is used.

## Height map conversion progress

Height-to-normal uses wrapped central differences and a 4 MP limit. Converted map appearance requires preview and strength tuning. The viewer workflow still requires uploading and assigning the normal map in-world.

## Texture adjustment progress

Texture adjustment operates on tagged diffuse maps in Blender shader nodes and is visible in compatible Blender rendering. It does not modify image pixels or guarantee the same appearance in OpenSim after map upload.

## Offset preview progress

Offset preview creates a new full-size image copy and is limited to 4 megapixels to constrain memory. It visualizes edge seams but does not repair them.

## Asset import safety progress

Asset Library .blend import appends or links one selected object. It does not merge the source collection hierarchy or open the source as a project.

## Asset thumbnail progress

Image preview icons are generated by Blender on demand and cached in the running session. Network image access may fail while a mount is unavailable. No model preview rendering yet.

## Recent asset view progress

Recently used reflects successful local import operations in the current profile. It is not synchronized between computers or repositories.

## Door and window progress

Door swing is controlled by rotating the hinge Empty around its local Z axis. Door/window components are geometric blockouts without finish materials or collision/navigation validation.

## Classic map UV progress

Classic map assignments currently share the active mesh UV output with default transforms. Per-map offset, repeat and rotation controls are not implemented.

## Alice reference image progress

Image support depends on the selected model and endpoint accepting image input. It supports one local PNG/JPEG/WebP file up to 5 MiB. No image is automatically selected, and a selected image is sent to the provider with the request.

## Component protection progress

Protection flags are per-object and are not inherited by child objects, linked collections or shared mesh users. Alice validation remains conservative but does not yet implement whole-component dependency protection.

## Architecture assembly progress

Grouping moves selected objects from their current collections into one new collection. Linked/read-only object restrictions and nested assembly merge behavior are not specially handled.

## Collection protection progress

Collection scope flags all objects in collections containing the selected objects, including nested collection contents traversed from those collection members. Review collection membership before applying.

## Local connection check progress

Local endpoint test sends a brief request only when the user checks the test option. Compatibility depends on OpenAI-style chat completion support.

## GitHub Asset Library integration progress

GitHub-fetched assets are marked Draft and stored in the local cache. Refreshing the index scans the cache root as well as configured roots.
