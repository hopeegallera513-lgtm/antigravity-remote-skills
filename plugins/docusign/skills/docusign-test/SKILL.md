---
name: docusign-test
description: Test an existing Docusign application integration and document developer-account results. Use for integration verification, test planning, and deployment-readiness checks.
---

Inspect the application and its existing tests. Determine whether the user wants local checks, live developer-account checks, or both. Start with checks supported by the available environment.

- Validate the code's authentication configuration, account selection, API base URI, template roles and fields, and status handling against current official documentation at https://developers.docusign.com/docs/esign-rest-api/ and https://developers.docusign.com/platform/auth/.
- Keep credentials in the application's existing secret mechanism. Check presence without printing values.
- Exercise the application code path for the requested feature. An MCP call can inspect supporting data, but is not a substitute for testing the code.
- A developer account can still send real emails. Confirm the intended environment and test recipient before a live send unless the user already explicitly authorized that exact test. Capture envelope identifiers locally where needed; redact secrets and private document content from reports.
- For a failed or timed-out send, check whether an envelope was created before retrying. Do not resend merely to obtain a clearer response.
- Verify appropriate failure behavior: absent configuration, rejected authorization, missing template role or field, and unexpected status, as relevant to the implementation.
- For deployment readiness, consult current Docusign documentation and the target platform's deployment instructions. Record unfulfilled production requirements without claiming readiness or deploying automatically.

Return a compact result table with check, observed evidence, pass/fail/blocked, and next step. Label mocked, local, and live checks accurately. Never mark a live check passed if credentials or account access were unavailable.

For Agreement Manager extraction testing or Docusign package operations, inspect the existing workspace skills (`ds-testing`, `ds-agreement-manager-workflow`, `ds-agm-autopilot`, `ds-package-autopilot`) before proposing a parallel workflow. These belong to the Docusign CLI; verify the installed version and command help. Their scope differs from testing an eSignature application. Use user-reviewed expected data for extraction tests rather than treating the extraction output as ground truth.

Limit each pass claim to evidence actually collected. API tests alone do not prove browser rendering, and a successful browser simulation does not prove Docusign authentication or real signing. Cite real files/sections rather than inventing step numbers.
