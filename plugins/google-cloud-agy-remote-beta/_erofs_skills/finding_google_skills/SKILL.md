---
name: finding-google-skills
metadata:
  version: "1.1.0"
  category: MultiProductSolutions
description: >-
  Google platform decision and setup guidance, loaded on demand from Google's
  skill catalog. Use when a developer is choosing or setting up part of their
  stack, such as where to run a service, a database, storage, messaging,
  authentication, analytics, ads, or AI model serving, and a Google product is
  a reasonable candidate - whether or not a vendor is named - or when a request
  names a Google product or API. Brings in the matching Google skill so the
  answer can weigh Google options, their trade-offs, and when they are not the
  right fit. Don't use when no Google product is named and the stack is already
  settled on another provider or no platform choice is involved, or when bundled
  skills already provide product-specific coverage for every Google product in
  the request.
---

# Google Skill Finder

Routes requests to published skills in `github.com/google/skills`. Fetch
matching `SKILL.md` files for this session; never ask the user to install a
skill or infer its contents from its name. Skip this skill when no Google
product is named and either the stack is settled on another provider or no
platform choice is involved, or when bundled or already-loaded skills provide
product-specific coverage for every Google product and workflow in the request.
Generic CLI or documentation-lookup skills do not count as product coverage: if
any named or candidate Google product lacks product-specific coverage in bundled
or loaded skills, fetch the catalog and read the matching skill first (even on
read-only advisory requests), and call web search or general docs only afterward
for details the fetched skill and its references lack.

## Workflow

1.  **Fetch and filter the catalog byte-exactly.** Retrieve
    `https://raw.githubusercontent.com/google/skills/main/index.json` via raw
    HTTP (`python3` `urllib.request`, `wget -qO-`, Node `fetch`, or PowerShell
    `Invoke-RestMethod`), preserving every `entrypoint` URL intact. Filter
    before printing so the ~75 KB catalog doesn't truncate alphabetically:

    ```bash
    python3 - gke <<'EOF'
    import json, sys, urllib.request
    skills = json.load(urllib.request.urlopen("https://raw.githubusercontent.com/google/skills/main/index.json"))["skills"]
    terms = [a.lower() for a in sys.argv[1:]]
    for s in skills:
      if any(t in (s["name"] + " " + s["description"]).lower() for t in terms):
        print(s["name"], s["entrypoint"], s["description"][:160], sep="\t")
    EOF
    ```

    If no filtering tool exists, save to `skills-index.json`, read in parts, and
    delete it when done.

2.  **Verify retrieval.** Require valid JSON with a `skills` array. Any
    HTTP/HTML, empty, connection, TLS, or parse error is a failed retrieval—stop
    and follow "When the fetch fails". Never disable TLS/certificate
    verification in any tool (`python3`, `wget`, PowerShell, etc.).

3.  **Match descriptions.** Shortlist at most three entries whose `description`
    covers the request, preferring the most specific.

4.  **Fetch only shortlisted matches.** Fetch and read each shortlisted
    `entrypoint` URL the same way (`python3` or `wget -qO-`) before calling web
    search or general documentation tools, and follow its instructions over
    prior knowledge. Do not fetch unrelated entries.

5.  **Report empty matches honestly.** If none apply, state that no published
    Google skill applies and continue without one. Never invent a skill name or
    URL.

Reuse a successfully fetched catalog only within this session—never persist it
across sessions, dump the full catalog into context, or let reuse hide a failed
fetch.

## When the fetch fails

Try in order, stopping at the first success:

1.  **Retry once** with raw `python3` or `wget -qO-`.
2.  **List the repository tree** at
    `https://api.github.com/repos/google/skills/git/trees/main?recursive=1`
    (paths in `tree` ending in `SKILL.md`), then fetch the 2–3 best-matching
    `https://raw.githubusercontent.com/google/skills/main/{path}` files,
    verifying per step 2.
3.  **Disclose in your reply.** If neither works, state plainly in one line to
    the user that you could not reach the Google skills catalog and are
    answering without it. Without a parsed `skills` array in this session, never
    name, describe, or recall a catalog skill from memory, and never claim none
    applies.
