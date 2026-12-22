---
name: docusign-build
description: Build or extend Docusign integration code in an application, including template-based signing and envelope status. Use for implementation requests, rather than requests only to send an agreement.
---

Help the developer implement a working application feature, not merely perform its business action through MCP.

1. Inspect the application's language, framework, dependency versions, authentication approach, and existing Docusign integration. Ask only for requirements that cannot be inferred.
2. Read `references/developer-resources.md` in this skill for authoritative starting points and `references/cli-skills.md` when Agreement Manager or package workflows are involved. Retrieve the current relevant documentation before choosing API parameters, SDK methods, OAuth scopes, or deployment requirements. If retrieval fails, identify what remains unverified instead of inventing details.
3. Select authentication for the actual application: do not infer JWT solely from a backend server or the absence of a login screen. Explain the tradeoff between Authorization Code Grant and JWT using current Docusign guidance; establish whether actions run as each end user or one consenting service user. Do not equate an account ID with a JWT response field. Resolve account information using the documented authenticated user-info flow.
4. Define the smallest requested feature and identify required configuration: environment, integration key, account, template, recipient roles, and redirect URI as applicable. Explain how the developer supplies secrets locally; do not ask for them in chat or commit them.
5. Implement using the project's conventions and the documented SDK/API. Resolve account and API base URI from authenticated account information; do not assume one account or hardcode a production shard. Keep developer and production settings separate. Verify any proposed SDK version from official package metadata and include the direct source and checked version; do not use an unverified “latest 6.x” claim. Treat signature/date tabs according to their documented type, not as generic text fields.
6. For template-based signing, inspect the actual template roles and required fields through available tools or user-supplied metadata. Do not invent role names, IDs, or field mappings.
7. Use available MCP tools only for capabilities exposed in the current session. Do not assume the server provides documentation search, configuration management, code generation, or deployment tools. A successful MCP send does not validate the generated application code.
8. Verify the feature through its application path. Reuse relevant tests, distinguish mocked from live results, and record the remaining manual steps. For live sends, establish the developer environment, intended test recipients, and user authorization before sending. Do not retry an ambiguous send until its outcome is checked, to avoid duplicate envelopes.

Report the changed behavior, checks performed, remaining configuration, and any capability gaps encountered. Deployment preparation can identify requirements; actually deploying or changing production settings requires user authorization.

For a mock implementation, visibly label every simulated status. Bind agreement IDs to server-side customer records, make repeated create requests return the existing simulated agreement, and provide an observable status progression. Verify the browser event-handler closures, error recovery, and table headings as well as the API. Do not report a rendered button as proof of a complete workflow.

If local setup is unclear, run `node scripts/check-project.mjs <project-path>` from this skill directory. It reads package metadata and checks CLI/runtime availability without reading secret values or contacting Docusign.

When reporting results, cite actual files or source URLs. Do not invent skill step references or turn a conditional authentication tradeoff into a universal rule. Describe what each observed check establishes, not what mocks generally might establish.

Before delivering a plan, check these observed failure points:
- Fetch the relevant official page with an available web/read tool. A link copied from the resource list is not evidence that its contents were checked. If retrieval is unavailable, label the affected technical claim unverified and do not report it as a current requirement.
- Separate the user acting through the API from the person signing a document. A signing recipient does not necessarily need a Docusign API login. Select OAuth by the API actor and client type. Public Authorization Code Grant uses PKCE without a client secret; confidential clients can securely hold a secret. Do not say every authorization-code flow needs a secret or every web app uses the same flow. JWT needs consent; do not universally require admin consent when individual consent can apply.
- For uncertain creation, persist a unique transactionId before POST, then reconcile the same account with the documented transaction_ids lookup. Recipient email and a time window alone do not establish identity or prove a send never occurred. An empty lookup is not authorization to retry. State the documented lookup window and a manual reconciliation path; never weaken duplicate prevention.
- Verify the official SDK package name as well as its version when recommending a dependency. Avoid an unverified package/version suggestion if native fetch meets the requested scope.
