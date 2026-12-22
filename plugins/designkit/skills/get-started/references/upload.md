# Upload a local attachment

1. Call `designkit_prepare_upload` with the actual basename `filename` and
   `media_type` (`image`, `video` or `file`). Respect returned `max_bytes`.
2. Use Antigravity's available file/HTTP tools to immediately POST the file
   to the returned `upload_url` as multipart field `file`. No Authorization
   header is required; the URL contains a single-use upload ticket.
3. Accept success only if HTTP succeeds, `code` is `0`, and `result.url` is
   an HTTP/HTTPS URL. Submit that URL with `filename` and `media_type` in
   `attachments` when creating, updating or answering a task.

The upload URL must use HTTPS, the exact `/upload` path and the same host as
the configured Designkit MCP server (`https://designkitmcp.designkit.com`).
Do not follow upload redirects or print, cache, parse, rewrite or present
the ticket. Never add an OAuth header to an upload request.

Supported uploads include JPG/JPEG/PNG images, MP4/MOV videos, spreadsheets,
Word, PDF, presentations, text, audio, CSV and Markdown; the returned schema
and validation response determine supported extensions and limits. Submit at
most 10 images, or one video with at most 9 images, or one ordinary file alone.
Do not silently drop files or mix ordinary files with images/videos.

For `invalid_upload`, correct the multipart request and reuse the URL only
when the response permits it. For `invalid_upload_ticket` or `upload_failed`,
request a fresh ticket and retry once. After an unknown upload result, do not
automatically reuse the single-use URL.

If local upload tools are unavailable, explain the limitation and ask for a
public file URL or offer the Designkit room link. Do not read credentials or
fall back to private unauthenticated endpoints.
