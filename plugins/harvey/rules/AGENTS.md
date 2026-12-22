# Harvey MCP Usage Guidelines

-   **General legal questions**: `ask_harvey`. Not for case law research or for
    questions about specific documents.
-   **Vault documents**: call `list_vault_projects` for the project ID, then
    `ask_about_vault` with that `vault_project_id`. Never guess an ID.
-   **Research sources**: call `list_knowledge_sources` for the valid types,
    then `ask_with_knowledge_source` with that `knowledge_source_type`.
-   **One project or source per call**: when a task spans several, make one call
    for each and combine the answers.
-   **Calls are stateless**: put all context and jurisdiction in each question.
-   **Citations**: answers carry markers such as `[1]` with no source list. Pass
    on the "Continue in Harvey" link; do not invent sources.
