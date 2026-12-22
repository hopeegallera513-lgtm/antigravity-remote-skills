---
name: docusign-debug
description: Diagnose and fix Docusign integration errors in authentication, template mapping, envelope creation, and status retrieval. Use when a developer supplies a failure or unexpected behavior.
---

Locate the failing application path and collect the smallest useful evidence: sanitized error code and message, HTTP status, environment, relevant SDK version, and request shape. Do not request raw tokens, secrets, private keys, or agreement contents.

Investigate using the current official API/authentication documentation at https://developers.docusign.com/docs/esign-rest-api/ and https://developers.docusign.com/platform/auth/.

- Authentication: check environment alignment, grant flow, configured redirect URI, required consent/scopes, token expiry, and account permissions without displaying credentials.
- Account/base URI: verify the selected account and its documented API base URI; distinguish authorization from resource-not-found failures.
- Templates: compare actual role names, required fields, and recipient mapping to the request rather than guessing replacements.
- Status: inspect the actual response and application interpretation. Distinguish envelope lifecycle status from transport or webhook delivery errors.
- MCP connection: first distinguish configuration, authentication, tool discovery, and tool execution failures. Use only discovered tool names and schemas. Do not assume an HTTP connection alone proves authenticated tool access.

State the evidence supporting the diagnosis; label unresolved hypotheses. Make the smallest justified fix and verify it through the original application path. Check whether an earlier write succeeded before replaying it. Do not weaken permission settings or switch to production as a workaround.

Report cause, fix, observed verification, and any remaining blocker. If needed, identify whether clearer docs, an additional tool, or better error context would have prevented the issue.

For Agreement Manager extraction testing or Docusign package operations, inspect the existing workspace skills (`ds-testing`, `ds-agreement-manager-workflow`, `ds-agm-autopilot`, `ds-package-autopilot`) before proposing a parallel workflow. These belong to the Docusign CLI; verify the installed version and command help. Their scope differs from testing an eSignature application. Use user-reviewed expected data for extraction tests rather than treating the extraction output as ground truth.

A 403 alone does not establish the wrong account: investigate consent/scopes, entitlements, user permissions, and account/environment alignment. Give a confirmed cause only when evidence supports it.
