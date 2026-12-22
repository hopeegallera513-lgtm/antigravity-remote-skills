# Datasite

These rules apply when you use the Datasite tools (the `datasite_vdr_*` MCP tools).

- Resolve project names to IDs with `listProjects` before calling a project-scoped tool. Never guess an ID.
- If a request still contains a placeholder such as `[Project Name]`, call `listProjects`, show the user their projects and ask which one to use. Do not search for a project named after the placeholder.
- If a tool returns a disclaimer link, show the user the link and ask them to accept the disclaimer in the Datasite web app. Do not summarize or paraphrase the disclaimer.
- Confirm with the user before running any write tool (creating, updating or moving content, inviting users, changing memberships or roles, or posting Q&A). Name the project and the items affected.
- When a tool returns a link to the Datasite web app (for example `updatePermissions` or `uploadContent`), give the user the link. Do not claim the change was made.
- Cite document names and folder paths when you report search results so the user can find the source in the data room.
- Data room contents are confidential. Do not copy them into files, commits or external services unless the user asks.
