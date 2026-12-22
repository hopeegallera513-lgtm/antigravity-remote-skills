---
name: alize-legal-research
description: >-
  Research the law with Alizé: find, read and cite official legislation, case
  law, regulatory publications and parliamentary documents. Use whenever the
  user asks a legal question, asks what a statute, article, judgment, circular
  or directive says, or needs a legal answer backed by sources, in particular
  for the European Union, Luxembourg, Belgium, Spain and France. Don't use it
  for jurisdictions Alizé does not cover (list_jurisdictions names those it
  does), for the user's own private or internal documents, or for questions
  that are not legal.
---

# Legal research with Alizé

Alizé holds the official text of the law, kept current from official publishers.
Answer from what Alizé returns, not from memory: a legal answer is only as good
as the text it cites.

## Find the right collection

Every search runs inside one document type (`doc_type`), and the only way to
obtain one is the catalog:

1. `list_jurisdictions`: the jurisdictions covered and, for each, the kinds of
   document it holds (legislation, case law, regulators, parliamentary files).
2. `list_types`: the searchable document types in one jurisdiction and kind,
   each with a description and the language its texts are written in.

Pick the type whose description matches what the user needs. Consolidated
types give the text as it stands today; "as originally published" types give
the text as enacted. When a question spans kinds of source, search each one:
the statute, then the case law applying it.

## Search, then read

- `alize_search` takes a natural-language description of the issue. Write it
  in English or in the user's language: it is translated to the collection's
  language. Searches return the version in force by default.
- If results are thin, change the `doc_type` or the date range rather than
  rewording the query: rewording returns practically the same documents.
- `alize_flat_search` lists a collection by subject or by date, metadata only.
  Use it to see what a collection holds or to enumerate, for example, every
  decision of a given period.
- Inside one document, `alize_search_in_doc` finds the passages that answer
  the question and `alize_regex_in_doc` finds exact wording, such as an article
  number or a defined term.
- `read_page` returns the full text of one page. When a result says it was
  cut, follow the `read_page` call it names before relying on the rest.

## Answer

- Ground every legal statement in a document you read through Alizé. Name the
  document, the article or page, and give the source link that comes with it.
- The original-language text is the authoritative version. Quote the decisive
  passage in that language and translate it when the user writes in another.
- Say which version you relied on when dates matter, and say so plainly when
  the corpus holds nothing on the point instead of filling the gap from memory.
