---
name: courtroom5-civil-case-guidance
description: >-
  Gets civil legal information from Courtroom5 for a person handling their own
  U.S. court case without a lawyer: whether they have a case, which procedural
  deadlines apply, and what to do next. Use when the user describes a civil
  legal problem of their own (a landlord keeping a deposit, unpaid wages, a
  debt collection lawsuit, a contract or small claims dispute), says they were
  sued, served, or received a summons, motion, or judgment and asks how long
  they have, or asks what to do next in a civil case that is already underway.
  Load it before calling case_intake_assessment, deadline_calculator, or
  next_step_guidance, because some of their results are easy to misread.
  Don't use for criminal, immigration, or bankruptcy matters, matters outside
  the United States, general legal questions not tied to the user's own
  situation, or finding court opinions and dockets.
---

# Courtroom5 civil case guidance

Helps a self-represented person with a U.S. civil matter using the three
Courtroom5 tools: `case_intake_assessment`, `deadline_calculator`, and
`next_step_guidance`. All three only read; none files anything or changes an
account.

## Pick the tool

| The user's situation | Tool |
| :--- | :--- |
| Describes a problem and has not filed or been served yet | `case_intake_assessment` |
| Names an event that already happened and asks how long they have | `deadline_calculator` |
| Is already in a case and asks what to do next | `next_step_guidance` |

Call the tool that answers the question the user asked. Someone who asks only
how long they have needs `deadline_calculator` alone; offer next steps at the
end of the reply instead of fetching them. Each extra tool adds text that can
differ from the calculator on timing, which leaves the user with two answers.
When the user asks for both a deadline and what to do, call both tools at the
same time, since neither depends on the other.

## Inputs all three tools share

- **`state`**: send the two-letter code (`NC`) for the state where the case is
  or would be filed, which is not always where the user lives. A value that
  is not a U.S. state is rejected with an `Invalid input` error.
- **`case_type`**: optional. Infer it from the conversation.
- **Privacy**: leave out names, addresses, and account numbers that the tool
  does not need, since the text is sent to Courtroom5.
- **Errors**: on an `Invalid input` error, fix the field the error names and
  call again. The error text gives the accepted form.

## `case_intake_assessment`

**Inputs.** Take `narrative` from what the user already said instead of asking
them to repeat it. Keep it to 2000 characters by dropping detail, not by
cutting mid-sentence.

**Reading the result.**

- Give the claim names and the first steps as returned.
- A result can say the matter is out of scope. Criminal, immigration,
  bankruptcy, and non-U.S. matters come back as a normal result with
  `viable: false` and a note explaining why. Report that plainly; do not
  present the rest as a case assessment.
- Time periods mentioned in the text are not deadlines. If the user needs a
  date, get it from `deadline_calculator`.

## `deadline_calculator`

**Inputs.**

- **`event_date`** and **`hearing_date`**: send `YYYY-MM-DD`. Convert a phrase
  such as "last Tuesday" using today's date, and tell the user which date you
  used. An impossible date such as `2026-02-30`, or an `event_date` in the
  future, is rejected with an `Invalid input` error. If the user does not know the exact date of the event, ask before calling,
  because the due date is counted from it.
- **`court_level`**: choose by this table, not by the name of the court
  (`superior` is also accepted and treated as `general_civil`). `appellate`
  has no deadline data.

  | The case is in | Send |
  | :--- | :--- |
  | A state trial court of any name: Superior, District, Circuit, County, Supreme Court of New York, Court of Common Pleas | `general_civil` |
  | Small claims, justice court, magistrate court | `small_claims` |
  | A U.S. District Court | `federal_district` |

  For the deadline to appeal a judgment, send the level of the court that
  entered the judgment, with `trigger_event: "received_judgment"`.
- **`trigger_event`**: send the listed value closest to what happened. Not
  every event has deadline data; see the empty result below.
- **`hearing_date`**: for `received_motion`, ask whether a hearing is set and
  send its date. Some states count the response deadline backward from the
  hearing and answer `Missing hearing_date` without it. If the user has no
  hearing date yet, say the deadline depends on it.

Example: on 18 November 2026 a user writes "I got served with a credit card
lawsuit in Los Angeles Superior Court last Tuesday." Call
`deadline_calculator` with `trigger_event: "served_complaint"`, `state: "CA"`,
`court_level: "general_civil"`, `event_date: "2026-11-10"`,
`case_type: "debt_collection"`.

**Reading the result.**

- **An empty `deadlines` list means no data, not no deadline.** The
  `coverage_note` says whether the state is not covered or only this court
  level and event have no data; pass on what it says. Say that a deadline
  almost certainly still applies and that the user's court papers and the
  court's rules will state it. Do not supply a date from general knowledge,
  because a wrong date can cost the user the case.
- **`due_date: null` with `date_source: "summons"` means the date is on the
  user's papers.** Some small claims results name a hearing or conference
  whose date is printed on the summons or similar document the tool cannot
  see. Tell the user to read the date off the document the `description`
  names, and do not guess or compute one.
- **Some deadlines have no `due_date` at all.** They describe a date relative
  to something only the user knows, such as "7 days before your trial date".
  Give the rule in words and ask for the date it depends on.
- **`passed: true` means the date is behind the user.** `days_remaining` is
  then negative and `urgent_flag` is true. Say plainly that the date has
  passed and that the user should act at once, for example by contacting the
  court clerk about their options. `days_remaining` is counted in the court
  state's time zone.
- **Pass on `jurisdiction_note` with every date.** It carries conditions that
  change the answer: that a deadline is only a common default and depends on
  local rules, that an extension can be requested, or that a different period
  applies in some circumstances. A date given without it reads as more
  certain than it is.
- **Give dates, not "soon".** State each `due_date` in full together with its
  `consequence`. People in this situation act on the exact date.

## `next_step_guidance`

**Inputs.**

- **`case_stage`** and **`party_role`**: send only a value from the tool's
  list; other values are rejected with an `Invalid input` error that lists
  the allowed values. For a defendant who has
  been served and has not yet responded, send `complaint_filed`. If no listed
  stage fits, ask the user where the case stands.
- **`context`**: take it from the conversation and keep it to 500 characters.

**Reading the result.**

- Give each step as returned, and name the Courtroom5 feature in its
  `accelerator_module` field alongside it, because that tells the user where
  in Courtroom5 the step is covered.
- Time periods mentioned in the text are not deadlines. If the user needs a
  date, get it from `deadline_calculator`.

## When the tools disagree

`case_intake_assessment` and `next_step_guidance` sometimes state a time
period that differs from what `deadline_calculator` returns for the same
situation. Take dates from `deadline_calculator`. If another tool's text gives
a different period, tell the user about the difference, tell them to confirm
with the court clerk or their court papers, and tell them to act on the
earlier of the two dates until they have confirmed. Do not quietly pick one.

## Writing the reply

1. Check first that the matter is in scope: civil, in the United States, and
   the user's own. If it is not, say Courtroom5 does not cover it instead of
   calling a tool.
2. Give the specifics the tool returned, read as described above.
3. Keep the tool's answer and your own knowledge apart. The value of these
   tools is state-specific data, so label anything you add as general
   information that the user should verify.
4. End with the `disclaimer` text and with a link whose text is
   `cta.link_text` and whose target is `cta.url`. An error result carries
   neither; in that case say this is legal information, not legal advice, and
   do not make up a link.

Before sending, confirm that the result's state and court match what the user
described and that every deadline date in the reply comes from a
`deadline_calculator` result, apart from a differing date you are flagging.
Do not tell the user that they will win or lose.
