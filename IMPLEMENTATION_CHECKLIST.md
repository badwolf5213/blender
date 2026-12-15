# Implementation checklist
Status key: I = implemented in source; T = tested; P = partial; N = not started; B = blocked pending evidence.
1. Baseline/recovery: T checkpoint and baseline release checked; full compile pending.
2. Max workspace/layout: P native sidebar and explicit workspace duplication, persistent profile, quad-view and navigation controls; full layout/workspace, drag creation, independent view layout, toolbar display preferences pending.
3. Editable Poly/transform: P five selection controls, native operations and modifier equivalents; full modifier management, true border/element modes, alignment, pivot tools, advanced operations pending.
4. Keymap/quad menus/favorites/learning: N. Native shortcuts unchanged.
5. Materials/UV: N.
6. AI scene control and recovery: P existing chat and read-only metadata; controlled actions, responsive transport, reference images, history and checkpointing pending.
7. Source of Truth/protection: N.
8. Preflight: P read-only source geometry/material/UV/weight inspector, report export and object focus tested on Windows/Linux; evaluated mesh, full visual/physics/LOD checks and safe fix operations pending.
9. LOD/physics/rig inspector: P rigged/fitted exporter; LOD/physics and inspector pending.
10. OpenSim preview: N.
11. AI visual inspector: N.
12. DAE: P static/rigged/fitted export, CI schema tests; round-trip, images, LOD/physics packaging and viewer acceptance pending.
13. NLG profile/properties: N.
14. Native packaging/linksets: B inspect actual reference installers and serializer dependencies before implementation.
15. Secure Rain transfer: N; no live access authorized.
16. Placement/Recovery First: N; no live writes authorized.
17. Integrated workspace: P initial sidebar only.
18. Regression and Windows: P baseline module tests passed; new milestone tests pending; full source compile pending.
19. Distribution: P baseline runtime preview published, new milestone not yet packaged.

Branding directive: P centralized identity, artwork, Alice labels/local settings, about, theme preset, launcher/installer sources; native compiled icon/title, full theme, startup experience, migration, project memory and remaining UI require verification/implementation.

Controlled Alice action execution: P first bounded modeling operation set and recovery copy, no unrestricted execution; tests pending. Existing protection is conservative and not a complete component protection system.

1.0.3 authentication: P implemented public OAuth and direct plan inference, opt-in local memory, no API fallback, account selection, DPAPI. Pending live Business entitlement verification and Windows interactive acceptance. No private account APIs.

GitHub read integration: P implementation; registration and live test pending. Git/LFS, publishing and write controls not implemented.

## Development update · 2026-12-14

T (Linux headless) assembly creation and rollback, project memory opt-in and filtered GitHub listing isolation. P overall multi-step editing and repository management. Decisions are advisory. Object protection flags remain separate.

## Development update · 2026-12-15

Materials / UV workflow: P. Principled material assignment and Smart UV projection controls added. No automatic texture maps, UV density tools or image assignment.

## Phase 2 update · 2026-12-15

Phase 2 Expansion 01: P. Module enable/disable controls, version/dependency display and per-module defaults implemented for existing modules. Configuration persists locally. No dynamic discovery, diagnostics, shared provider service or lazy loading yet.

## Phase 2 update

Project Version / Recovery Manager: P. Named manual snapshots, configurable timed snapshots and retention, permanently protected milestones, checksum verification, deletion guards, and guarded full-project restoration implemented. Timeline thumbnails, comparison, component-level restore, crash recovery and NAS backup remain outstanding.

## Expansion 03 progress

Integrated Asset Library: P. Local/mounted root selection, background file index, metadata cache, search, offline reporting, duplicate hash hints and native import actions for common mesh/image formats. No thumbnails, favorites/tags, collections, previews, dependency graphs, Git LFS transfers or OAR/IAR extraction.

## Phase 2 implementation progress

Texture Studio: P. Native bake target creation and AO/diffuse/normal/emission bake/save actions. Nondestructive layer editing, recoloring, seamless tiling, derived maps and atlas baking remain outstanding. LSL Script Studio: P. Text file editing, save/open and structural diagnostics. Syntax highlighting, completion, external compiler integration and deployment are outstanding.

## Expansion 10 progress

Performance Analyzer: P. Source scene geometry/material counts, file image availability and dimensions, duplicate path hints and estimated uncompressed RGBA memory. No LOD/physics analysis, GPU measurement or simulator estimates.

## Expansion 09 progress

OAR/IAR Archive Manager: P. TAR archive inspection and bounded safe extraction implemented. OAR/IAR object reconstruction, dependency/permission preservation and round-trip import remain unimplemented.

## Phase 2 implementation progress

Architectural Building Tools: P. Dimensioned UV-mapped wall segment with door/window opening and thickness. Roofs, stairs, doors, windows, railings, modular assemblies and collision geometry are outstanding. Classic texture maps: P. Diffuse, bump, tangent normal and specular assignment in shader nodes. OpenSim viewer material packaging and import round-trip remain outstanding.

## Local provider progress

Rain/local AI provider: P. User-configurable OpenAI-compatible endpoint and model, explicit per-request selection, private-network transport restriction and no automatic fallback. Secure local endpoint credentials, model capability discovery, streaming and Rain live verification remain pending.

## GitHub asset progress

GitHub assets: P. Exact-path authenticated file download to local cache, 100 MiB cap, executable blocklist and LFS pointer detection. LFS batch/object transfer, review of remote changes, asset browser discovery and push/commit workflow remain outstanding.

## Migration progress

3ds Max Migration Assistant: P. Batch import wrappers for installed Blender interchange importers, recovery checkpoint, per-file JSON report and new-project save. Native .max parsing, unit/pivot/material conversion analysis, texture relinking and rigs validation remain outstanding.

## Update Manager progress

Update Manager: P. Public release discovery and version/notes display. Signed package verification, package download, install, rollback and preference migration remain outstanding.

## Recovery component progress

Component recovery: P. Append a single object and its datablock dependencies from a verified snapshot while preserving the current scene. Full hierarchy relationship restoration, materials-only restore and before/after preview remain outstanding.

## Asset library progress

Asset Library organization: P. Local status labels, editable descriptions, tags and favorites survive rescans. Thumbnail grid, visual preview, category taxonomy and dependency tracking remain pending.

## Local provider credential progress

Rain provider: P. Endpoint/model settings, Windows Credential Manager token storage and removal, model discovery control and explicit provider selection. Capability probing, background streaming, local-only context routing safeguards and live Rain/Open WebUI validation remain pending.

## Git LFS progress

GitHub/Git LFS retrieval: P. Download exact authorized file, detect LFS pointer, fetch LFS object with batch API, validate transfer host, size and SHA-256, cache locally. Progress/cancel UI, review workflows, large assets over 100 MiB and push are outstanding.

## Architecture component progress

Architecture: P. Wall/opening segment, stairs, pitched gable roof and railing generator. Doors/windows with pivots, roof connections, modular libraries, collision meshes, measurement validation and detailed finish tooling remain outstanding.

## Recovery comparison progress

Recovery comparisons: P. Read-only object name inventory difference from a snapshot. Geometry/material/texture/UV/transform comparisons and side-by-side preview remain outstanding.

## Project context transfer progress

Alice project memory transfer: P. Explicit export/import of versioned project context fields with size/type/length validation. History transfer and image/material libraries remain unsupported.

## Classic materials package progress

Classic map export/import: P. DAE + maps + manifest packaging and map restoration for matching selected material names. Viewer face assignment is explicitly documented; OpenSim viewer automation/material asset generation and bump-to-normal conversion remain outstanding.

## Height map conversion progress

Height-to-normal preparation: P. Height texture conversion to tangent normal and material assignment implemented with a 4 MP limit and no source overwrite. Strength calibration, seam preview and viewer validation remain outstanding.

## Texture adjustment progress

Texture image adjustment: P. Non-destructive shader-node hue, saturation, value, brightness and contrast controls. Layer-based painting, masks, recolor selections and pixel editing remain outstanding.

## Offset preview progress

Seamless texture assistance: P. Offset preview image generation implemented. Seam correction/edge blending and repetition analysis remain outstanding.

## Asset import safety progress

Asset Library Blender project import: P. Object selection, append/link choice and datablock dependency loading. Collection hierarchies and full project merge remain future work.

## Asset thumbnail progress

Asset Library thumbnails: P. Image-file previews available in the panel. Model turntable previews and persisted thumbnail cache remain outstanding.

## Recent asset view progress

Asset recency: P. Last-used timestamp and filter plus modified-time ordering implemented. Recently added record distinct from filesystem modification and cross-location sync remain outstanding.

## Door and window progress

Architecture openings: P. Hinged door, hinge-side selection, frame, handle and separate pivot object; window frame and glazing. Door clearance, hardware detail, window controls and building-level assembly validation remain outstanding.

## Classic map UV progress

Classic map UV mapping: P. Material map texture nodes use the UV coordinate output. Independent per-map transforms and viewer repeat/offset/rotation sidecar settings remain outstanding.

## Alice reference image progress

Alice reference image input: P. Optional single image to ChatGPT, selected local endpoint or manually authorized API request, with type/size checks. Automated vision inspection, multiple images, previews and protected-component visual comparison remain outstanding.

## Component protection progress

Source-of-truth protection: P. User-facing per-object protected/approved flags now feed Alice edit validation. Collection-level protections, relationship closure and protected-asset browser are outstanding.

## Architecture assembly progress

Architecture assembly organization: P. Selected parts can be grouped into a named collection. Parametric constraints, snap/alignment validation and reusable assembly templates remain outstanding.

## Collection protection progress

Collection-level protection: P. Explicit user-selected collection scope now propagates per-object protection flags to collection members. Nested linked collections, shared mesh-user propagation and inherited protection rules remain incomplete.

## Local connection check progress

Local AI connection check: P. User-triggered test request and model-ID discovery implemented. Runtime-specific capability checks and model vision/streaming detection remain pending.

## GitHub Asset Library integration progress

GitHub to Asset Library flow: P. Downloads are added to local cache/index with source provenance. Transfer progress/cancel, version comparisons and selection-based browse/download remain outstanding.
