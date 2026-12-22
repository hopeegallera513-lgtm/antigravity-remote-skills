# comethru

Create and run events in your [comethru](https://www.comethru.app) workspace
from Antigravity. Draft an event, set up tickets and registration, review what
is missing before it goes live, message guests and read registrations and
sales, all with the permissions your comethru role already gives you.

## What you need

- A comethru account that belongs to a workspace.
- Antigravity, signed in.

## Install

```sh
agy plugin install comethru
```

Or install directly from this repository:

```sh
agy plugin install https://github.com/The-Garber-Company/comethru-antigravity-plugin
```

The first time a comethru tool runs, Antigravity opens your browser to sign in
to comethru and choose what the connection may do. You can review or revoke the
connection at any time from **Connectors** in the comethru dashboard.

## What's included

| Component | What it does |
|-----------|--------------|
| `comethru` MCP server | `https://www.comethru.app/api/mcp`: events, guests, analytics, sales and reviewed actions |
| `/comethru-events` skill | How to find events, create one step by step and treat guest data |

## Try it

- "Which comethru events can I manage, and how are ticket sales going this month?"
- "Help me create a new comethru event with registration closed. Ask me one question at a time."
- "Review my comethru event draft and tell me what is missing before I publish it."

## Safety

- The connection acts as you, in one workspace, and only within your role.
  Signing in narrows what it may do; it never adds access.
- New events start with registration closed. Publishing, guest messages and
  anything that moves money ask for your confirmation before they happen.
- Guest contact details are personal data and are only returned to the person
  who signed in.

## Support

- Help: https://www.comethru.app/connectors
- Email: support@comethru.events
- Privacy: https://www.comethru.events/privacy-policy/
- Terms: https://www.comethru.events/terms-of-service/

## License

The plugin manifest, MCP configuration, and skill files in this repository are
licensed under the [MIT License](LICENSE). The hosted comethru service and
platform remain proprietary to The Garber Company LLC. The comethru name and
logo belong to The Garber Company LLC; their inclusion identifies this
integration and does not grant a separate trademark license.
