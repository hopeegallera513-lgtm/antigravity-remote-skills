# Validation evidence

Candidate: 0.2.1. Prepared November 6, 2026.

- All three skills were discovered in the Antigravity App and standalone IDE.
- Build planning was compared in fresh same-model sessions with equivalent starter files, with and without the skill. The comparison prompted improvements to authentication, source verification and uncertain-send guidance. A revised-skill replay was observed; it does not establish general accuracy or speed gains.
- The test skill ran the actual sample checks. The debug skill repaired an isolated status-progression defect without changing the assertions; independent checks confirmed the fix.
- The latest companion sample suite passed 16 tests, including a local HTTP lost-response recovery fixture. That fixture verified one accepted POST followed by read-only reconciliation and no duplicate send. It did not induce a real Docusign outage.
- A separate application-code sandbox runner authenticated with PKCE, inspected the actual QA template, sent one approved test envelope, and read completed status after the user signed it. The sample web UI remains mock-only.
- The separately configured sandbox MCP connection exposed 42 tools in the App and IDE, and each performed a successful getEnvelope read. getUserInfo also succeeded after controlled cached-expiry refresh and on the following day without a new sign-in. These checks do not validate every exposed tool or grant type.
- No account IDs, recipient details, tokens, OAuth codes or private test receipts are included in this candidate.

The optional bundled token-configuration example has been validated separately. The default plugin is skills-only and does not automatically configure MCP or refresh an access token. Browser-OAuth testing used a separate local client registration, not a public registration included with this package.

Strict packaging results and archive integrity are recorded in the companion release report, outside this installable plugin directory.
