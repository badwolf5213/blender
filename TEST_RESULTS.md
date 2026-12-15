# Test results
Baseline: portable upstream Blender 5.0.1 and 5.3.0 module tests, Windows and Linux, six COLLADA schema fixtures passed per repo. Baseline preview installation smoke tests passed (run 49431466693). Actual custom 5.4 application compilation and live viewer upload not certified.

New Studio module: test suite added for nine primitives, UVs, exact box dimensions, tube topology, ten modifier equivalents, profile persistence, five selection operations. No pass claimed until job logs confirm execution. GUI interaction, layout and tooltips not verified by headless tests.

Milestone 1 CI 49433161649: both Windows and Linux passed. Nine primitives, UVs, exact box dimensions, manifold tube, ten modifiers, persistent profile, five selections and legacy exporter regression verified. Six generated DAEs passed COLLADA schema on Linux.
Milestone 2: preflight tests added, pending CI. Workspace duplication and GUI controls require interactive verification.

Milestone 2 run https://github.com/badwolf5213/blender/actions/runs/49433465683: both operating systems passed preflight scope, clean cube, intentional open boundary warning, missing UV/singular transform rejection, JSON report, object selection, scene vertex preservation, all milestone 1 and previous exporter regression tests. Linux validated six DAE fixtures. No GUI or in-world tests claimed.

Nexus identity and local Alice preferences regression checks added; awaiting actual CI.
