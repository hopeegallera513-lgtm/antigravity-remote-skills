# Alizé

Alizé gives your Antigravity agents the law itself: official legislation, case
law, regulatory and parliamentary texts, searchable in any language and citable
down to the page.

Instead of answering legal questions from model memory, the agent searches
Alizé's curated corpus, reads the actual text and cites its official source.

## What you get

- **More than 20 million official documents** from over 300 sources, updated
  daily.
- **Full legal databases** for the European Union, Luxembourg, Belgium and
  Spain, plus French law, the European Court of Human Rights, Benelux and
  financial and sectoral regulators from many countries.
- **The law as it stands.** Consolidated texts with their in-force status:
  searches return the version in force by default.
- **Any language in, the authoritative text out.** Ask in any language;
  documents come back in their original language, each with its official
  source link.
- **Built for agents.** Every response is sized for a context window and says
  when it was cut and how to read the rest.

## Requirements

An Alizé account whose subscription includes AI Search. To get one, visit
[alize.eu](https://alize.eu) or write to [info@alize.eu](mailto:info@alize.eu).

## Setup

1. Install Alizé from the Antigravity Marketplace.
2. On first use, Antigravity opens Alizé's sign-in page in your browser. Sign in
   with your Alizé account, or through your organization's Microsoft sign-in
   where your organization uses it.
3. Review the access requested, approve it, and follow the prompt in
   Antigravity to finish connecting.

You can disconnect Antigravity at any time from your Alizé account.

## Tools

All tools are read-only.

| Tool | What it does |
|---|---|
| `list_jurisdictions` | The jurisdictions Alizé covers, with the kinds of document each holds |
| `list_types` | The searchable document types in one family, with a description and language for each |
| `alize_search` | Keyword and semantic search with reranking inside one document type, 5 results per page |
| `alize_flat_search` | A collection listed by subject or by date, metadata only, 25 results per page |
| `alize_search_in_doc` | The passages inside one document that best answer a question |
| `alize_regex_in_doc` | Exact wording inside one document, such as an article number or a defined term |
| `read_page` | The full text of one page of one document |

The plugin also ships the `alize-legal-research` skill, which shows the agent
how to move from the catalog to a cited answer.

## Example workflows

**Find and quote a provision.**
"How does Article 5.73 of the Belgian Civil Code define good faith in the
performance of a contract?" The agent finds the consolidated Civil Code, opens
the page holding Article 5.73 and quotes it with its official link.

**Trace a rule into the case law.**
"Find the Luxembourg Cour de cassation ruling holding that a bank can incur
civil liability for breaching its anti-money laundering obligations." The agent
searches the case law of the right court and reads the decisive passage.

**Work across EU and national law.**
"Under Directive 2016/680, what rights does a data subject have when the police
process their personal data?" The agent reads the directive in force and cites
the articles that grant each right.

## Security and privacy

- **Read-only.** The plugin searches and reads. It never creates, changes, sends
  or shares anything.
- **Public law only.** Documents your organization keeps in Alizé are never
  reachable through the plugin.
- **Your access, and no more.** Every call is checked against your Alizé
  subscription, and disconnecting takes effect on the next call.
- **European hosting.** Alizé runs in the European Union, encrypted in transit
  and at rest. Your questions are not stored and never used to train models.

Privacy policy: [alize.eu/lu/en/privacy-policy](https://alize.eu/lu/en/privacy-policy/)

## License

The files in this repository are licensed under the [Apache License 2.0](LICENSE).
The license covers these files only, not the Alizé service, its API or its legal
database, and grants no right to use the Alizé name or logo as trademarks.

## Support

[info@alize.eu](mailto:info@alize.eu)
