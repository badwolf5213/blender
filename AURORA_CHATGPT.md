# Aurora Nexus 1.0.3: ChatGPT plan authentication (development preview)

Official sources checked 2026-12-14:
- https://developers.openai.com/cookbook/articles/sign-in-with-chatgpt
- https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server
- https://developers.openai.com/siwc/token-sharing-open-source/sign-in
- https://developers.openai.com/siwc/token-sharing-open-source/profiles-and-sessions
- https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference
- https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations
- https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps

Direct Responses integration selected, not Codex app-server: no additional shell tool process is necessary for the bounded native modeling operations. Windows browser OAuth dynamic registration uses loopback, PKCE S256, state, nonce, issued client ID, stable host ID, signed ID-token validation using PyJWT/cryptography, separate account registrations, DPAPI storage, serialized renewal and revocation. The model catalog is queried with the same plan token; only completed inference verifies eligibility. Streaming uses store=false, stream=true and does not send max_output_tokens. The public API endpoint is used, never ChatGPT backend endpoints. No cookies or browser data collected. Manual API provider requires explicit consent for every request. No automatic fallback.

Business/Team: current Help Center supports Business plans in participating apps, subject to app/workspace permissions, seat type, sharing limits and credit permissions. The OSS cookbook originally describes Plus/Pro; actual Business entitlement is not established by either sign-in or this repo. Test with the intended workspace, consent and Verify ChatGPT Plan before considering any purchases. Workspace credits may apply under administrator settings; check limits in ChatGPT. Do not purchase to resolve authorization restrictions.

Scope: this authorization does not expose ChatGPT chats, projects, files, memory or connectors. User can manually copy or export permitted project context into local notes; do not scrape ChatGPT or import cookies. Preview supports eligible text/image/file inputs according to the selected model, but Nexus currently sends text and opted-in selected metadata only. Hosted file search, Files upload API and hosted MCP are unsupported by the plan flow. Local project history is opt-in per request, keyed by saved blend path and registration, stored locally as JSON (not encrypted, may contain sensitive prompts), editable/deletable notes and 40-message rolling history. No automatic sync or cross-account sharing; Save As changes project identity. Manual API history is scoped by key fingerprint. Older shared manual history stays on disk and is never automatically imported. Use Local Project Memory sends notes, modeling standards, approved decisions and up to 12 recent messages. Delete all project memory clears the current scope. Unsaved scenes cannot persist history. No browser cookies, passwords or unsupported tokens.

Verification: automated tests are mocked except local DPAPI round trip, no real account or charges. Live login, Business consent, model inference, renewal, revocation and GUI need user testing. JWT dependency is packaged for Windows preview; other platforms do not have a protected implementation. No separate purchase is recommended. Interactive installer retains optional manual key setup only when explicitly selected; use Alice sidebar to sign in. No forced browser launch.
