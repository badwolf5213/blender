# Aurora AI Studio — native integration prototype

This is a bundled startup UI module, not an add-on or MCP integration. It is included by the existing CMake scripts installation rule and registered alongside other built-in UI panels.

## Use

Build and install the fork normally. Before launching, set OPENAI_API_KEY in your local process environment using your own API project key. Optionally set OPENAI_MODEL (default: gpt-5-mini). Do not put secrets into source code, shell scripts committed to Git, or project files. In the 3D View press N, select Aurora AI, and choose Ask Aurora AI. Online access must be enabled. Explicitly opt in if you want selected-object metadata included.

The request goes directly to the OpenAI Responses API over HTTPS. No Bridge, MCP, web login or separate background application is required. API billing is separate from ChatGPT subscriptions. This is an API-powered assistant, not the ChatGPT website or its conversation history. Conversation history lives in process memory until cleared or the app closes; subsequent prompts include up to twelve previous messages. The request sets store=false; this does not override applicable API retention policies.

## Scope and limitations

This initial implementation provides chat, optional read-only scene metadata, and copy/clear controls. No generated code is run and no scene changes are made. The synchronous request can temporarily block the UI; the network timeout is 25 seconds per blocking socket operation, not a guaranteed total request deadline. A production implementation should use a nonblocking transport with cancellation and a total deadline, followed by validated scene-edit operations, undo/checkpoints and image reference support. This prototype has not been built or tested in the application runtime.

## Smoke test

1. Build and install the branch; launch with factory settings and check that the 3D View sidebar loads.
2. Without a key, open the panel and confirm a prompt produces a configuration error without editing the scene.
3. Restart with a restricted API key and a supported model, enable online access, and ask a simple modeling question.
4. Confirm a text response appears, Copy Response returns full text, and Clear Conversation clears the visible response and history.
5. Select a mesh and opt in to metadata; ask for its polygon count. Repeat with online access disabled and verify the request is refused.
6. Confirm no objects are created or changed and the default upstream UI still works.

Do not merge until runtime tests pass.
