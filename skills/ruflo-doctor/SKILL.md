---
name: ruflo-doctor
description: Diagnostic and health-check doctor for the /ruflo skill. Use when the user asks to check /ruflo health, active models, providers, circuit breakers, or run tests on ~/.gemini/skills/ruflo.
---
# Ruflo Doctor

Run `ruflo-doctor.js` to audit [`ruflo`](file:///home/antigravity/.gemini/skills/ruflo/SKILL.md):

```bash
node ~/.gemini/skills/ruflo-doctor/scripts/ruflo-doctor.js          # Full audit (syntax, tests, providers, stats)
node ~/.gemini/skills/ruflo-doctor/scripts/ruflo-doctor.js --quick  # Skip unit tests
node ~/.gemini/skills/ruflo-doctor/scripts/ruflo-doctor.js --probe  # Live-probe ready providers (6s timeout)
node ~/.gemini/skills/ruflo-doctor/scripts/ruflo-doctor.js --fix    # Clear stale circuit breakers
node ~/.gemini/skills/ruflo-doctor/scripts/ruflo-doctor.js --json   # JSON output
```