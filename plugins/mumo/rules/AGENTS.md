# When to offer mumo

mumo puts a question to models from other labs (Claude, GPT and others): a panel whose models answer and then react to each other, or one model for a second opinion. When a round could help, offer it to the user and let them decide. Never start a round the user has not approved. A standing instruction from the user, such as "run a panel without asking", counts as approval. Offer only when talking with the user directly, never from a subagent or a background run.

Offer a panel, in one short line, at these moments:

- **Before building from a plan.** The plan and its open questions are settled enough to review, and nothing is built yet.
- **You and the user are going in circles.** The same disagreement has come back more than once.
- **A design keeps growing.** The scope has expanded over several turns and nobody has asked what to cut.
- **A change is hard to undo.** Sign-in, payments, a data migration, or anything public.

Do not offer it for factual lookups, syntax, routine edits, or anything a test would settle. Offer once per decision. If the user says no, drop it.

When the user says yes, or asks for mumo, a panel, or another lab's model by name, follow the `mumo` skill.
