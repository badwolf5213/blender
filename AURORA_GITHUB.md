# Aurora Nexus 1.0.4 GitHub Workspace (read-only preview)

GitHub App device flow is the supported desktop authentication route. A real GitHub App must be registered by its owner. The connected GitHub development connector cannot create app registrations or authorize a new end-user app. No client ID is fabricated or bundled. 

One-time setup: open https://github.com/settings/apps/new, choose an available name such as Aurora Nexus, homepage https://github.com/badwolf5213/blender, disable webhooks, enable Device Flow, choose Metadata read-only and Contents read-only, no organization permissions/events, choose installation scope as appropriate (only this account for private use). Create the app and install it on selected repositories. Copy the public Client ID (not numeric App ID, private key or client secret). In Nexus, Alice > GitHub Workspace > Sign in with GitHub, enter Client ID, paste displayed code into official https://github.com/login/device and approve. No password or browser cookies collected. GitHub credentials stored separately in per-user Windows DPAPI. Expiring user tokens renewed using the official device-flow refresh method, without app secret. Disconnect deletes local credentials; revoke remote authorization in GitHub settings (Manage Authorized GitHub Apps link).

Save a .blend file and choose Link GitHub Project. Select authorized repository, branch/commit and up to five explicit doc paths separated by semicolons. Browse linked directory and copy listing. Every AI request explicitly opts in with Include Linked GitHub Documentation; reads current resolved commit and selected UTF-8 documents, with repo/commit/file hashes. Content is treated as untrusted data; no credentials or binary files sent. Simple secret-pattern filter is not a comprehensive DLP system; select only documents you are permitted to share. Local links contain names/paths only, not cached contents. Existing ChatGPT authentication and per-request paid API consent unchanged. 

Limits: no live GitHub authorization yet, no app registration performed, Windows protected storage only, read-only REST operations, synchronous directory/list reads, 1000 directory entries and 2000 items per paginated endpoint max, five docs/24 KB each/60k total. Binary assets, Git LFS transfer, clone/pull/push/commit, branch creation, release publishing, automatic startup instructions and write operations remain future milestones. GitHub account authorization is independent from ChatGPT sign-in. No project repo modifications, no Rain interaction.

Official docs:
https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-user-access-token-for-a-github-app
https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/refreshing-user-access-tokens
https://docs.github.com/en/rest/apps/installations

## Development update · 2026-12-14

Browse Linked Repository can list branches or filter the current directory by a case-insensitive substring. Copy Repository Listing uses only the current project, account, app, repository and ref. To change the linked ref use Link GitHub Project. No checkout or remote changes.
