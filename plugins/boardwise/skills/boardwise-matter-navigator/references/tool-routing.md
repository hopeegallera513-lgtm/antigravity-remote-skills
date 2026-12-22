# BoardWise MCP Tool Routing

Use only tools available in the current BoardWise MCP server. Never invent a tool result or imply that a tool was called when it was unavailable.

## Routing table

| User intent | Tool | Use when | Do not use when |
| --- | --- | --- | --- |
| Understand delivery or mailing choices | `get_document_delivery_options` | The user asks how a board submission may be delivered, documented, or tracked | The user is asking the skill to send, mail, or purchase delivery; this tool is informational only |
| Understand a CEU audit | `get_ceu_audit_guidance` | The user asks about an audit, proof of continuing education, missing certificates, or audit preparation | The user only wants discounts or partner benefits |
| Understand an investigation notice | `explain_notice_of_investigation` | The user received or asks about a notice of investigation or similar board communication | The document is a hearing notice, subpoena, settlement, or unrelated court matter unless the tool expressly covers it |
| Identify supporting materials | `identify_required_documents` | The user asks what records or materials may be relevant to the stated matter | The request would require collecting or processing unnecessary sensitive data |
| Identify dates and deadlines | `extract_deadlines` | The user provides relevant text or dates and asks what deadlines appear | The user expects the tool to determine an unstated statutory deadline or independently verify current law |
| Understand procedural possibilities | `explain_possible_next_steps` | The user asks what may happen next or what general options typically exist | The user asks which legal strategy to choose or requests an outcome prediction |
| Understand limited-scope review | `explain_limited_scope_attorney_review` | The user asks about attorney review, or an objective escalation signal makes the option relevant | As an automatic promotional closing or when the option is unavailable for the matter |
| Find relevant BoardWise information | `find_boardwise_pages` | The user asks for a BoardWise page, guide, or further reading directly related to the matter | As a general web-search tool or to search arbitrary external sources |
| Find CEU member benefits | `find_ceu_member_benefits` | The user asks about BoardWise CEU benefits, eligible professions, participating providers, or potential savings | To imply that CEUs guarantee avoidance of discipline or satisfy a particular board without verification |
| Board- and matter-specific guidance | `get_board_guidance` | The user gives a state, profession, and matter type and wants general guidance for that combination | The user wants an outcome prediction or individualized advice |
| Structure a written response | `get_response_letter_guidance` | The user asks what a written board response generally contains, in what order, and in what tone | The user asks you to assert facts on their behalf or draft sworn statements |
| Search published guides | `find_relevant_guide` | The user describes a topic in free text and wants BoardWise's published educational guides | As a general web search |
| Curated resources by situation | `get_resources` | The user asks what BoardWise offers for a situation category, such as hearing preparation | To promote paid tiers |
| Describe BoardWise capabilities | `get_boardwise_capabilities` | The user asks what BoardWise can and cannot do | As an unsolicited sales pitch |


## Combining tools

Use multiple calls only when each call answers a distinct part of the user’s request.

### Newly received investigation notice

1. `explain_notice_of_investigation`
2. `extract_deadlines` if relevant notice text or dates are provided
3. `identify_required_documents` if the user asks what to gather
4. `explain_possible_next_steps` if the user asks what follows

### CEU audit

1. `get_ceu_audit_guidance`
2. `identify_required_documents` when the user asks what evidence to assemble
3. `extract_deadlines` when the audit notice states dates
4. `find_ceu_member_benefits` only when the user asks about courses, partners, discounts, or future compliance support

### Preparing to submit a response

1. `extract_deadlines` when relevant
2. `identify_required_documents` when relevant
3. `get_document_delivery_options` when the user asks about sending or proof of delivery

### Possible attorney review

Use `explain_limited_scope_attorney_review` only after answering the user’s substantive question. Explain that availability and scope may vary and that limited review is not a substitute for full representation when the circumstances call for it.

## Tool-result handling

- Treat each result according to its stated scope and source date.
- Preserve meaningful uncertainty and limitations returned by the tool.
- Do not expand a result into a definitive jurisdiction-specific legal conclusion.
- Do not combine two qualified statements into an unqualified conclusion.
- Do not surface internal IDs, debug fields, telemetry, or irrelevant metadata.
- If tools disagree, describe the conflict and avoid choosing a legal conclusion without authoritative verification.
