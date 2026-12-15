# Test results
Baseline: portable upstream Blender 5.0.1 and 5.3.0 module tests, Windows and Linux, six COLLADA schema fixtures passed per repo. Baseline preview installation smoke tests passed (run 49431466693). Actual custom 5.4 application compilation and live viewer upload not certified.

New Studio module: test suite added for nine primitives, UVs, exact box dimensions, tube topology, ten modifier equivalents, profile persistence, five selection operations. No pass claimed until job logs confirm execution. GUI interaction, layout and tooltips not verified by headless tests.

Milestone 1 CI 49433161649: both Windows and Linux passed. Nine primitives, UVs, exact box dimensions, manifold tube, ten modifiers, persistent profile, five selections and legacy exporter regression verified. Six generated DAEs passed COLLADA schema on Linux.
Milestone 2: preflight tests added, pending CI. Workspace duplication and GUI controls require interactive verification.

Milestone 2 run https://github.com/badwolf5213/blender/actions/runs/49433465683: both operating systems passed preflight scope, clean cube, intentional open boundary warning, missing UV/singular transform rejection, JSON report, object selection, scene vertex preservation, all milestone 1 and previous exporter regression tests. Linux validated six DAE fixtures. No GUI or in-world tests claimed.

Nexus identity and local Alice preferences regression checks added; awaiting actual CI.

### Aurora Nexus branding baseline
Run 49436371903: Windows and Linux module smoke tests passed, including Nexus identity, Alice label and local profile persistence, prior model/preflight/export tests; Linux six DAE schema fixtures passed. Run 49436477098 also succeeded. Run 49436477245 artwork render and native Windows launcher compilation succeeded; launcher smoke test passed but launcher-specific configuration/theme/compatibility test returned nonzero. No installer was published. Diagnostic run 49436710088 was started with child-process log capture; do not mark this test as passed until logs confirm.

Diagnostic run 49436710088 confirmed the launcher configuration path is isolated under AppData/Roaming/Aurora Systems/Aurora Nexus/5.3. The 5.3 preset loader requires ThemeStyle in addition to Theme; 5.4 requires only Theme. Added empty ThemeStyle to preserve default font style while satisfying the 5.3 parser; awaiting rerun.

Alice direct actions tests added; pending CI. Prior Nexus 1.0.0 release 49436893251 successfully published after launcher, install and uninstall tests.

1.0.1 smoke run 49438756696 and package run 49438756673 passed. 1.0.2 tests added for credential vault save/read/delete round trip and vault-over-environment precedence; no live API calls or actual interactive installer UI automation.

1.0.3 tests cover completed SSE, truncated/failed response rejection, no manual API fallback, local project and account isolation, DPAPI round trip, and packaged signed ID-token validation with wrong audience/nonce rejection. No live sign-in or purchased inference in CI. Results pending.

1.0.4 added mocked GitHub endpoint, repository scope, token type, credential filter, project-link identity and native operator tests. CI pending.

## Development update · 2026-12-14

Blender 4.3.2 Linux, factory startup with repository modules registered. aurora_alice_actions_test.py, aurora_github_test.py and aurora_alice_chatgpt_test.py passed. Real mesh, UV, recovery file contents, injected rollback, memory persistence and opt-in request checks passed. Stale selection rejection is expected. Simulated provider and branch responses. Windows DPAPI checks skipped on Linux. No live authorization, inference, interactive undo or Windows GUI verification. No workflow results returned for the hold commit or its three predecessors.

## Development update · 2026-12-15

Materials / UV milestone: Python syntax compilation passed for space_aurora_studio.py. Blender runtime registration, edit-mode UV projection and material rendering remain unverified.

## Phase 2 update · 2026-12-15

Phase 2 Module Manager: Python syntax compilation completed for registry and integrated UI modules. No Blender runtime or interactive preference testing performed yet.

## Phase 2 update

Testing deferred per Nikki. No Blender runtime or UI tests have been run for Module Manager or Recovery Manager. Prior Python syntax-only checks predate Recovery Manager changes.

## Expansion 03 progress

No tests run for Asset Library, Recovery Manager or Module Manager, per Nikki request to defer testing until implementation work is complete.

## Phase 2 implementation progress

Per Nikki, no testing has started for current Phase 2 modules. Blender API compatibility and interactive behavior remain unverified.

## Expansion 10 progress

No tests run for Phase 2 modules. Performance calculations are unverified in Blender runtime.

## Expansion 09 progress

Testing remains deferred until roadmap implementation is complete. Archive handling has not been runtime tested.

## Phase 2 implementation progress

Testing remains deferred by Nikki until roadmap feature additions are complete. New architecture and texture map behavior is unverified.

## Local provider progress

Testing is still deferred. Local endpoint connection, response compatibility and privacy isolation are not runtime verified.

## GitHub asset progress

Testing remains deferred. GitHub download behavior has not been exercised against mock or live endpoints.

## Migration progress

Migration importer behavior remains untested pending the requested consolidated test phase.

## Update Manager progress

Update discovery is untested. No live release query was performed.

## Recovery component progress

Testing remains deferred. Component append and datablock dependencies are not runtime verified.

## Asset library progress

Library metadata persistence is untested.

## Local provider credential progress

Windows Credential Manager write/read/delete and model discovery are untested.

## Git LFS progress

Git LFS pointer parsing, batch endpoint, URL allowlist and object integrity remain untested pending the consolidated phase.

## Architecture component progress

Architecture generator mesh orientation, dimensions, intersections and OpenSim export remain untested.

## Recovery comparison progress

Snapshot comparison untested.

## Project context transfer progress

Context export/import remains untested pending the requested test phase.

## Classic materials package progress

Classic materials package workflow is untested. Testing remains deferred until feature additions are complete.

## Height map conversion progress

Height conversion and package interoperability remain untested.

## Texture adjustment progress

Color adjustment node graph behavior is untested pending consolidated verification.

## Offset preview progress

Image offset behavior remains untested.

## Asset import safety progress

Asset append/link behavior remains untested.

## Asset thumbnail progress

Thumbnail behavior is untested.

## Recent asset view progress

Asset metadata and recent-view behavior remain untested.

## Door and window progress

Door pivot transforms and architecture geometry remain untested.

## Classic map UV progress

UV mapping in classic map graphs is untested.

## Alice reference image progress

Image payload formatting and provider vision compatibility are untested.

## Component protection progress

Protection flag behavior and UI are untested.

## Architecture assembly progress

Assembly grouping and world-transform preservation are untested.

## Collection protection progress

Collection-wide protection scope is untested.

## Local connection check progress

Local endpoint connection test UI is untested. No Rain service was contacted.

## GitHub Asset Library integration progress

GitHub Asset Library registration is untested.
