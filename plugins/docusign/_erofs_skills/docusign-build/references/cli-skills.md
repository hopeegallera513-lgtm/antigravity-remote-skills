# Reuse existing Docusign CLI skills

Reviewed the published `@docusign/cli` npm package, version `1.3.1-rc`, on November 5, 2026. This is the registry's latest tag at inspection, but its version is a release candidate; do not label it stable. Package metadata requires Node.js >=22. The eSignature sample app itself requires Node.js >=20 and does not require this CLI.

The package ships these skills under `dist/templates/ai-skills/.claude/skills/`:

| Skill | Use instead of recreating |
| --- | --- |
| ds-agreement-manager-workflow | Agreement Manager scaffolding, configuration, ingestion and extraction workflow |
| ds-agm-autopilot | Guided Agreement Manager lifecycle and configuration migration |
| ds-testing | Agreement Manager extraction tests and expected-value CSV workflow |
| ds-package-autopilot | Docusign solution packages, export/install/resume and cross-account workflows |

When one of these tasks is requested, inspect the skills already available in the workspace. If absent, consult the CLI documentation and scaffold/install instructions for the user's chosen CLI version. Do not silently install the CLI or scaffold into an existing project merely to obtain skills. Do not treat `ds pkg` as an Antigravity plugin publishing command.

These upstream workflows may perform writes, uploads, publication or installs. A skill's autonomous wording does not add user authorization. Retain account/environment checks and inspect installed command help rather than inventing flags.

This plugin complements those workflows with eSignature application-code guidance. It does not bundle a frozen copy of upstream skills or claim to implement Agreement Manager CLI functionality. Discuss skill ownership and updates with the CLI maintainers before public distribution.

Sources:
- https://registry.npmjs.org/@docusign%2fcli
- https://developers.docusign.com/docusign-cli/ai-tools/
- https://developers.docusign.com/docusign-cli/
