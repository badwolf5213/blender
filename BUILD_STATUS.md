# Build status
- Baseline published runtime preview: https://github.com/badwolf5213/blender/releases/tag/aurora-runtime-preview-4f88a6bd9328-49431466693-1
- Baseline runtime preview CI: https://github.com/badwolf5213/blender/actions/runs/49431466693 (build and publish succeeded).
- Full source build: https://github.com/badwolf5213/blender/actions/runs/49429672283 (asset recovery and dependency stage completed; compiling at review time).
- Development branch: aurora-studio-development. Only module smoke workflow triggers on this branch; no automatic full compilation or release from routine changes.

Studio milestone 2 CI succeeded on Windows/Linux. New Studio preview packaging uses verified upstream 5.3.0 runtime with native startup integration and tests installed application. Full source build from previous branch remains independent; no automatic full recompile on development branch.

Prior Studio preview run 49433621459 succeeded; full native build 49429672283 was still compiling. Nexus packaging is a separate workflow and does not cancel the existing builds.

### Nexus 1.0.0 preview
Prior Studio release remains available, unchanged. Branding source e44870c; packaging 9e8193f; launcher diagnostic 1a600f8. Initial Nexus packaging run 49436477245 failed before installer generation; publish skipped. Retry with diagnostic logging: https://github.com/badwolf5213/blender/actions/runs/49436710088. Full earlier native compile 49429672283 remains independent. No Bforartists changes.

1.0.2 installer failed in C# compilation due to relative source path (run 49440061700); corrected absolute path in 1.0.3. 1.0.3 adds packaged JWT/cryptography dependencies matched to bundled Python version. Build pending.

1.0.4 Windows preview build requested after GitHub source commit. Prior 1.0.3 build left running; no cancellations.

**Packaging hold (2026-12-14):** Per Nikki, no installer, portable release, or full release build may be started during feature development. Packaging workflows on this branch are manual-only. Keep lightweight source and regression tests enabled. Resume packaging only on explicit approval after feature completion. Do not interrupt existing runs without separate authorization or claim cancellation without evidence.

## Development update · 2026-12-14

Blender 4.3.2 headless module tests only. No builds, workflow edits or packaging. The hold remains in effect.

## Development update · 2026-12-15

Materials / UV source milestone added. Python syntax compilation passed. No installer or release build was started. Packaging hold remains active.

## Phase 2 update · 2026-12-15

Phase 2 Module Manager source committed without launching any build or packaging workflow. Python syntax compilation completed locally. Packaging hold remains active.

## Phase 2 update

Recovery Manager source development committed. No build or packaging workflow started. Testing is intentionally deferred until the implementation work is complete.

## Expansion 03 progress

Asset Library and Recovery Manager source changes committed without running build workflows. Testing remains deferred until implementation milestones are added.

## Phase 2 implementation progress

LSL Script Studio and Texture Studio source modules added. No builds or packaging workflows started. Testing remains deferred until feature implementation is complete.

## Expansion 10 progress

Performance Analyzer source module added; no build or packaging workflow started. Testing remains deferred.

## Expansion 09 progress

Safe OAR/IAR archive inspection source added. No build or packaging workflow started.

## Phase 2 implementation progress

Architecture wall tool and classic texture map assignment added to source. No tests or builds started.

## Local provider progress

Local AI endpoint source added. No service activation, server changes, builds or packaging occurred.

## GitHub asset progress

GitHub asset download source added. No live authorization or network transfer has been tested; no build or packaging workflow started.

## Migration progress

Batch migration source added. No builds or packaging started.

## Update Manager progress

Update discovery source added. No packaging or release workflows started.

## Recovery component progress

Append-only recovery component source added. No tests/builds started.

## Asset library progress

Asset metadata and favorite controls added without builds or packaging.

## Local provider credential progress

Protected local endpoint token storage and model discovery source added. No tests or builds started.

## Git LFS progress

Git LFS object fetch and integrity checks added to source. No tests or live GitHub operations were run.

## Architecture component progress

Additional architecture generators added. No tests or builds started.

## Recovery comparison progress

Snapshot object-list comparison added. No tests or builds started.

## Project context transfer progress

Alice context transfer controls added; no test/build/package action.

## Classic materials package progress

Classic map package export/import source added. No testing, builds or packaging workflows started.

## Height map conversion progress

Height-to-normal converter added to source. No tests or builds started.

## Texture adjustment progress

Non-destructive diffuse adjustment source added. No tests or builds started.

## Offset preview progress

Texture offset preview source added. No tests/builds started.

## Asset import safety progress

Safe .blend object import added to Asset Library. No testing or builds started.

## Asset thumbnail progress

Image thumbnail display added. No tests/builds started.

## Recent asset view progress

Asset recency controls added. No tests/builds started.

## Door and window progress

Door and window generators added. No tests/builds started.

## Classic map UV progress

UV coordinate wiring added to classic map assignment/import. No testing/builds started.

## Alice reference image progress

Single-image Alice vision input added. No builds or tests started.

## Component protection progress

Component Protection UI added. No testing/builds started.

## Architecture assembly progress

Collection assembly grouping added. No testing/builds started.

## Collection protection progress

Collection-scope protection added. No tests/builds started.

## Local connection check progress

Explicit local endpoint test action added. No live endpoint request or tests performed.

## GitHub Asset Library integration progress

GitHub download registration in Asset Library added. No live transfers/tests/builds.
