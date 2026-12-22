# Connected Designkit task workflow

Use the tools exposed by this plugin's Designkit MCP server. Antigravity may
namespace tool names or load their schemas on demand; resolve the actual
server/tool through the client's MCP discovery rather than inventing a name.
The current discovered schema is the parameter contract.

Before sending a brief or local files, explain that Designkit will process
them. Converse in the user's language and put the intended output language
in the brief. Generation and export may use existing Designkit credits.

## Connect and submit

If tools are missing or authentication fails, ask the user to authenticate
Designkit in Antigravity. Never request credentials, read local OAuth token
files, install another CLI, or call private account APIs. Do not set
`req_model_path`; retain the service's default model routing.

Call `designkit_create_task` for a new design and `designkit_update_task`
with the original `room_id` for a revision. Give each new write a unique
8-128 character ASCII `idempotency_key`. Reuse the same key and identical
arguments after an uncertain write; do not create another room to recover.
Retain the returned `room_id`, `task_id` and `room_url`.

For local files, read [upload.md](upload.md). For supplied public HTTP/HTTPS
URLs, pass the actual URL, `filename` and `media_type` in `attachments`.
Never pass a local path or `file://` URL. Preserve reference order and names.

## Progress and interaction

Call `designkit_get_artifacts` with `room_id` and initially `after_seq=-1`.
Save returned `max_seq` and use it as the next `after_seq`. Retain the last
confirmed cursor across read failures. Show newly returned artifacts before
following `next_action`:

| Value | Next step |
| --- | --- |
| `poll` | Wait a few seconds, query the same room and report meaningful progress. Avoid tight polling. |
| `reply` | Show the actual question, options and previews; wait for the user's choice. |
| `recharge` | Stop and explain the actual account limitation. Provide its account link when needed. |
| `done` | Check `terminal_outcome`; a failed task is not success merely because `is_complete` is true. |

Answer a real returned question with `designkit_answer_task`. Preserve
`task_id`, `sub_task_id` and `last_request_id` (as `request_id`) from that
interaction. Use `message`, actual `select_option_ids` as an array of arrays,
or the returned `custom_card_answer` card type, card ID and user choices.
Do not invent option IDs, costs or user consent. Then query the same room.

After the user resolves a balance limitation and asks to continue, use
`designkit_resume_after_recharge` with the original room/task and returned
`resume_after_seq` as `seq_id`. Resume queries from that cursor. Never
replace the paused task or purchase credits on the user's behalf.

## Deliver actual results

Use returned `structuredContent.artifacts` and MCP `resource_link` values.
Show new images inline only when the client supports it, with original-image
links; otherwise provide clickable original URLs and the room link. Preserve
full URLs and query parameters. Do not claim a preview rendered just because
a URL was returned.

Use video `media_url` for playback/download; `media_cover_url` is its cover.
For files, deliver actual download links. Do not repeat previously delivered
artifacts or invent URLs and completion. ChatGPT-only `designkit_show_images`,
studio and workflow tools are unavailable on this channel.

For presentations, preserve the latest final image for every slide in page
order, including unchanged pages after a partial revision. Read
[pptx.md](pptx.md) when exporting. If page identity is unclear, resolve it
before producing a potentially incomplete deck.

Correct invalid parameters from the real schema/error. Stop on authentication
errors and reconnect. Retry transient reads from the last confirmed cursor;
for uncertain writes keep the original key. Report unresolved uncertainty
instead of starting duplicate tasks. On a user support request,
`designkit_feedback` returns a support link for the real room; it does not
send a message or revise the design.

## Select a bundled preset

Read the chosen expert's bundled preset and its linked guide. Preset IDs and
slash-style aliases describe local workflows; they are not server-side IDs
or registered Antigravity commands. Express the selected workflow through
`message` and actual attachments, not invented preset arguments or tools.
Browsing, critique or selecting a preset alone does not submit a paid task.
