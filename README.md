# EasyRoute connector for Make — development preview

**EasyRoute — AI models at better prices.** [Pricing](https://easyroute.space/en/pricing)

Standard PAYG example, no subscription (2026-12-28, USD per 1M tokens): DeepSeek V4.1 Flash — $0.158349 input / $0.633398 output. [Current pricing](https://easyroute.space/en/pricing).


<img src="assets/logo-original-approved.png" alt="EasyRoute" width="64">

[Русский](README.ru.md) · [Open EasyRoute](https://easyroute.space/go/github_make) · [API documentation](https://easyroute.space/en/docs)

This is a configuration candidate for a custom app, not an installed or verified Make app, and not a Technology Partner. No external submission, credentials, paid inference, purchase or account changes have occurred. It is not a one-click import; paste the separate JSON blocks into Make's app editor.

## Modules

| Module | Type | Endpoint | Output |
|---|---|---|---|
| Create a Chat Completion | Action | POST /v1/chat/completions | Completion ID, requested/returned model, text, finish reason, reported usage |
| List Models | Search | GET /v1/models | Separate bundle per model, default limit 10 |
| Make an API call | Universal | versioned relative API path | Response body and status |

User-provided API key is a Make password parameter. Connection validation fetches the model list rather than generating text. List success does not guarantee model availability or sufficient balance. The chat module accepts only nonstreaming text messages with system/user/assistant roles, max_completion_tokens 1–8192 (default 200); requested gateway timeout is 90 seconds, Make candidate timeout 110 seconds. Unexpected returned model ID or non-text output fails validation; returned IDs are not proof of model provenance. No standalone embeddings, audio, image, video or tool modules are claimed. EasyRoute usage is metered separately and Make may consume plan credits. Do not retry metered calls without inspecting actual usage.

## Configure privately

1. Use an authorized existing Make workspace. Custom Apps → Create app. Enter internal name easyroute if available, label EasyRoute, description/theme/language per components/app-metadata.json. Confirm namespace. The included canonical black-orange logo is a brand reference only. Any Make-specific app icon must satisfy Make’s rendering requirements and receive separate owner approval before upload; no variant is included.
2. Paste Base and Common Data from base.json and common.json. Create one Basic API key connection; paste connection Parameters and Communication. No real keys in JSON.
3. Create action, search and universal modules as specified in module-metadata.json, choosing the same connection. Paste each module's static, mappable, communication, interface and samples block into the matching tab. Do not publish.
4. Verify syntax in Make editor; confirm one-based IML array index, fixed host, redacted authorization and both disabled redirects. In particular test universal module path validation for mapped values; never send credentials externally. No custom Host or Authorization fields are exposed. Test only documented paths; do not try billing or account mutations. The versioned relative-path validator excludes encoded and dot-segment paths; real Make validation is pending.
5. Run the private acceptance tests outlined below only with an expressly approved restricted key and spending cap.

## Acceptance before public review

- Positive connection/list with restricted test key and negative connection with invalid dummy key. Check 1 and 10 model bundles. The public API does not document list pagination; don't invent it.
- One synthetic metered chat prompt, "Reply OK", 16–32 max tokens after cost approval. Verify text, returned model, usage and EasyRoute logs. Do not send customer messages. Test mismatch/malformed handling only in permitted isolated environment.
- Universal GET /v1/models plus rejection of absolute and network-path URLs, dot/percent paths, control characters, custom Host/Authorization and redirects. Review whether Make would retry a metered action automatically, particularly on a rate limit.
- Separate scenario produces safe API error (invalid argument) and recent history. Never provoke rate-limit abuse. Put list at end of route to avoid paid fan-out. Use fictional data, redact secrets, keep inactive. Check Make's scenario retention/permissions/confidential settings; user text is sent to EasyRoute and could be retained according to workspace/service terms.

## Offline validation

Run PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v. Ten local HTTP fixture and static checks pass: positive/negative credentials, list/limit reference, text and usage, mismatched/invalid response, fixed path security and no redirect at reference transport, JSON validity, no real keys. They do NOT run the proprietary Make engine or paid inference. See test-results.txt. Real Make registration, editor, IML runtime, user acceptance and Marketplace verification remain pending.

API docs https://easyroute.space/en/docs · models https://easyroute.space/en/models · pricing https://easyroute.space/en/pricing · rules https://easyroute.space/en/docs/rules.

## License

Original integration source code and associated documentation: [MIT](LICENSE). The approved original logo is included unmodified; no Make-specific preview or replacement logo is supplied. A required platform-specific variant needs separate owner approval. EasyRoute branding is excluded from MIT; see [BRAND-ASSETS.md](BRAND-ASSETS.md).
