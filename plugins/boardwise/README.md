# BoardWise

General, educational guidance for licensed professionals (nurses, physicians, therapists, counselors and other licensees) dealing with a state licensing board: complaints, notices of investigation, CE/CEU audits, deadlines, documents to gather, and procedural next steps.

BoardWise provides general information, not legal advice, and does not create an attorney-client relationship.

## What's included

- **BoardWise MCP server** (`https://boardwise.online/mcp`): read-only tools that explain notices, pull dates out of pasted notice text, list commonly requested documents, outline response letters, and link to BoardWise's public state and profession guides. No sign-in is required.
- **`boardwise-matter-navigator` skill**: tells the assistant when to use each tool, which details to ask for, and the limits it must keep (no predictions, no invented deadlines, no requests for patient information).

The tools never ask for or store case files. Text you paste for deadline extraction is processed in memory and not saved. See the [privacy policy](https://boardwise.online/privacy-policy).

## Install

**Antigravity**

```bash
agy plugin install https://github.com/boardwiseonline/boardwise-plugin
```

**Claude Code**

```bash
claude plugin marketplace add boardwiseonline/boardwise-plugin
```

```bash
claude plugin install boardwise@boardwise
```

## Try it

- "I got a letter from my state nursing board. What does it mean?"
- "Find the deadlines in this board notice."
- "What documents do I need for a CE audit?"

## Support

support@boardwise.online · https://boardwise.online/contact

## License

Copyright 2026 BoardWise. Licensed under the [Apache License, Version 2.0](LICENSE).

BoardWise and the BoardWise logo are trademarks of BoardWise. The license does not grant permission to use them (see section 6 of the license). Forks and modified versions must not use the BoardWise name or logo, and must not present themselves as BoardWise or as endorsed by BoardWise.
