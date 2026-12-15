# Known issues
- Studio profiles only control visibility of the native sidebar panels, not full workspace/editor layout or keyboard maps.
- Border selects open boundary edges rather than providing a persistent Max border-selection mode. Element expands selected mesh islands rather than adding a new click-selection mode.
- Modifier equivalents are not identical to Max; settings and destructive operations use native Blender Properties.
- Tube dimensions and UVs tested by planned runtime suite; no in-world verification yet.
- Native exporter lacks full texture, LOD/physics packaging and round-trip verification.
- Existing AI assistant is read-only conversational and synchronous, requires separate API key. No automated scene changes yet.
- No native package generation or Rain access implemented. Actual serializer/helper interface must be reviewed first.

- Preflight examines source geometry and flags unverified evaluated modifiers, LOD, physics and visual quality. Open boundaries and coincident vertices are warnings, not automatic corrections. Report is a snapshot; reinspect after edits. No destructive fixes.

- Nexus preview executable is a branded launcher for modified upstream engine, not a compiled replacement engine. Native title/resource edits are not compiled yet. Original engine taskbar icon, upstream internal branding, startup interactivity, project memory and full theme verification pending.

- First Nexus launcher-specific configuration/theme/BLEND compatibility test failed with no captured Python error; diagnostic capture added for subsequent run. Installer publication is blocked until this test and install/uninstall tests pass.

Alice edit mode handles one bounded operation per prompt; requires explicit apply. No live account/project sync, reference image support, freeform mesh generation, asynchronous network or comprehensive indirect dependency tracking. API key remains required. Recovery copies consume local disk; no automatic deletion.

1.0.2: credential entry is an installer-launched original-user dialog (not a password command-line option); silent installs skip it. Manual GUI setup and live account/API authentication still need verification. Vault entry persists across uninstall unless explicitly removed. An existing environment key remains a fallback; remove it separately if no longer wanted.

1.0.3 preview: Windows only OAuth protected storage; account-specific Business eligibility unknown until user-authorized successful request. ChatGPT account history/projects/memory unavailable. Local project history opt-in, unencrypted JSON; saved path identity, no automatic migration. Sign-in status may require reconnect after provider revocation. Native scene operation scope unchanged. No automatic fallback to separately billed API.

GitHub App registration requires account-owner UI; no bundled client ID. Read-only preview, no binary transfers/write operations, local sign-out only; remote revoke via GitHub. No live authorization certified.
