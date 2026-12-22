# Risk Analysis Audit — Pass 2 search queries and risk signals

Referenced from `../SKILL.md`. Load only the workstream sections relevant to the current deal.

**How to use this file**
- Run the queries with `searchDocuments`. Quoted terms are starting points: adapt them to the deal's terminology and jurisdiction, and run follow-up searches when a snippet is ambiguous.
- Treat every signal below as a **potential risk signal for diligence review**, not a confirmed finding. Cite the document and folder for each one, and say when it rests on a search snippet rather than a full read.
- Severity (**High** / **Medium** / **Low**) sets review priority. It is not a conclusion about the deal.
- If a document needed to assess a signal is not in the data room, report that as a coverage gap rather than as a risk.

---

## Workstream 1 — Financial & Accounting

**Search queries to run:**
- `"going concern"` — auditor qualification warrants priority review
- `"restatement"` or `"restated"` — prior period corrections signal accounting weakness
- `"breach of covenant"` or `"covenant default"` — debt covenant issues
- `"material weakness"` or `"significant deficiency"` — internal control failures
- `"related party"` — undisclosed or unusual related-party transactions
- `"deferred revenue"` or `"revenue recognition"` — quality of earnings signal
- `"contingent liability"` — off-balance sheet exposure
- `"capitalised"` or `"capitalization policy"` — aggressive capitalisation of costs (R&D, software dev, customer acquisition) that inflates EBITDA
- `"impairment"` — goodwill or asset write-downs signalling prior overpayment or deteriorating business units
- `"change in accounting policy"` or `"change in estimate"` — mid-stream policy shifts that flatter comparability
- `"earn-out"` or `"earnout"` — contingent consideration from prior acquisitions still on the balance sheet
- `"intercompany"` — intra-group transactions that may distort standalone financials
- `"normalisation"` or `"add-back"` — seller-proposed EBITDA adjustments that may not be defensible
- `"budget"` or `"forecast"` or `"variance"` — budget performance and miss analysis
- `"churn"` or `"attrition"` or `"lost customer"` or `"customer cancellation"` — customer loss signals
- `"concentration"` or `"top customer"` or `"largest customer"` — revenue concentration signals
- `"revenue decline"` or `"declining revenue"` or `"revenue shortfall"` — deteriorating top line
- `"margin pressure"` or `"margin decline"` or `"gross profit"` — margin trend signals

**Risk signals to flag:**
- Going concern note or audit qualification → **High**
- Restatements in last 3 years → **High**
- Covenant breaches or waivers → **High**
- Large or growing gap between reported EBITDA and operating cash flow → **High** (earnings quality concern — cash conversion below ~70% warrants scrutiny)
- Significant variance between management accounts and audited figures → **High**
- Aggressive cost capitalisation inflating reported EBITDA → **High**
- Revenue declining year-on-year for 2+ consecutive years → **High** (structural deterioration, not cyclical)
- Gross margin compression over 3 years with no explanation → **High** (signals pricing pressure, cost creep, or mix shift)
- Budget missed materially (>10% variance on revenue or EBITDA) in any of the last 3 years → **High** if recurring, **Medium** if isolated; cross-reference actual vs. budget in management accounts and board packs
- Material customer loss in last 12–24 months (named customer present in prior year revenue schedules but absent in current year) → **High** (revenue cliff risk)
- Top customer representing >20% of revenue → **High**; top 3 customers representing >50% → **High** (concentration risk — buyers are likely to press on valuation)
- Revenue concentration increasing year-on-year (fewer customers driving more revenue) → **Medium** to **High** depending on degree
- Significant related-party transactions without clear rationale → **Medium**
- Intercompany loans or management charges with no arm's-length basis → **Medium**
- Goodwill impairment charge in last 2 years → **Medium** (prior acquisition underperformance)
- Earn-out liabilities from prior acquisitions still outstanding → **Medium**
- Auditor change in last 3 years with no clear rationale → **Medium** (potential disagreement with prior auditor)
- Accounts receivable days (DSO) increasing materially year-on-year → **Medium** (collection risk or channel stuffing)
- Inventory build without corresponding revenue growth → **Medium** (demand signal or obsolescence risk)
- Missing or incomplete management accounts → **Medium**
- No financial model or projections → **Medium**
- Declining margins with no cost reduction plan → **Medium** to **High** depending on trajectory

---

## Workstream 2 — Tax

**Search queries to run:**
- `"tax audit"` or `"tax examination"` — open audits
- `"assessment"` or `"notice of deficiency"` — tax authority demands
- `"penalty"` or `"interest"` — outstanding liabilities
- `"transfer pricing"` — cross-border risk, especially for multi-jurisdiction deals
- `"R&D credit"` or `"tax credit"` — potentially aggressive positions worth querying
- `"amended return"` — prior corrections
- `"uncertain tax position"` or `"FIN 48"` or `"ASC 740"` — disclosed tax risk reserves
- `"nexus"` or `"economic nexus"` — unregistered state/local tax obligations (US-specific, particularly post-Wayfair)
- `"withholding tax"` — cross-border payment obligations, especially on dividends or IP royalties
- `"permanent establishment"` — unintended taxable presence in foreign jurisdictions
- `"NOL"` or `"net operating loss"` or `"tax loss carryforward"` — value of deferred tax assets and any limitations on use post-acquisition (e.g. Section 382 in the US)
- `"BEAT"` or `"GILTI"` or `"Pillar Two"` — exposure to international tax reform regimes
- `"VAT"` or `"sales tax"` or `"indirect tax"` — unregistered or under-collected indirect tax obligations
- `"deferred tax"` — large deferred tax liabilities that reduce net asset value

**Risk signals to flag:**
- Open tax dispute or assessment → **High**
- Missing returns for any period in the last 3 years → **High**
- Correspondence with tax authority showing unresolved position → **High**
- Permanent establishment risk in jurisdictions where the company operates but is not registered → **High**
- Tax structure reliant on a specific ownership form that changes post-acquisition → **High** (e.g. S-Corp or partnership elections that terminate on sale)
- Unregistered sales tax / VAT obligations across multiple jurisdictions → **High** (particularly for e-commerce or SaaS businesses with broad customer bases)
- Aggressive positions (large R&D credits, transfer pricing arrangements) → **Medium**
- Amended returns in last 3 years → **Medium**
- No tax advice letters or counsel opinions on complex positions → **Medium**
- Section 382 limitation on NOL carryforwards post-change of control → **Medium** (reduces deferred tax asset value assumed in the model)
- Withholding tax exposure on intercompany royalties or dividends → **Medium**
- Large deferred tax liability not reflected in purchase price adjustments → **Medium**
- No documentation supporting R&D credit methodology → **Medium** (IRS/HMRC challenge risk)

---

## Workstream 3 — Legal, Litigation & Regulatory

**Search queries to run:**
- `"litigation"` or `"claim"` or `"proceedings"` — active disputes
- `"arbitration"` or `"mediation"` — alternative dispute proceedings
- `"employment tribunal"` or `"employment claim"` or `"wrongful dismissal"` or `"unfair dismissal"` — employee lawsuits and tribunal history
- `"discrimination"` or `"harassment claim"` or `"hostile work environment"` — workplace claim history
- `"redundancy"` or `"collective redundancy"` or `"WARN Act"` or `"layoff"` — recent redundancy programmes (check for TUPE/WARN obligations and risk of claims from affected employees)
- `"change of control"` — contracts that terminate or require consent on a sale
- `"termination for convenience"` — key contracts that can be exited easily by counterparty
- `"regulatory"` or `"enforcement"` or `"violation"` — compliance issues
- `"injunction"` or `"restraining order"` — court orders in force
- `"settlement"` — prior claims settled (pattern matters)
- `"material adverse"` — MAC clauses that could affect deal pricing
- `"consent order"` or `"cease and desist"` — prior regulatory actions
- `"class action"` or `"collective action"` — systemic litigation exposure
- `"antitrust"` or `"competition"` or `"cartel"` — competition law exposure
- `"FCPA"` or `"Bribery Act"` or `"anti-corruption"` — anti-bribery compliance
- `"product liability"` or `"recall"` — consumer/product risk
- `"data subject"` or `"subject access request"` — GDPR enforcement signals
- `"permit"` or `"licence renewal"` — operational permits beyond just regulatory licences
- `"indemnification"` or `"hold harmless"` — inherited liability from prior transactions

**Risk signals to flag:**
- Undisclosed or material litigation → **High**
- Active class action or collective claim → **High**
- Pattern of employee claims (multiple employment tribunal filings, discrimination or harassment settlements) → **High** (systemic culture/HR risk, not isolated incidents)
- Recent redundancy programme (last 12–24 months) with no severance agreement documentation or potential unfair dismissal claims → **High** if undocumented; **Medium** if properly documented
- Antitrust investigation or market inquiry involvement → **High**
- FCPA / Bribery Act exposure in international markets → **High**
- Consent orders or prior regulatory sanctions → **High**
- Operating permits (environmental, zoning, health) not transferable on change of ownership → **High**
- Change of control clauses in key customer or supplier contracts → **High**
- Regulatory licence expiring within 12 months → **High**
- Product liability claims or product recalls in last 5 years → **High** (if unresolved) / **Medium** (if resolved with no recurrence)
- Pattern of repeat settlements across similar claim types → **High** (systemic issue, not one-off)
- Prior employment claims settled without admission of liability but with NDA — multiple instances → **Medium** to **High** (culture signal)
- Indemnification obligations inherited from prior acquisitions → **Medium**
- Key contracts terminable for convenience with short notice → **Medium**
- Insurance coverage gaps or claims history → **Medium**
- D&O or E&O insurance with coverage gaps relative to deal size → **Medium**
- No legal entity organisational chart or unclear corporate structure → **Medium** (complicates title transfer and warranty scope)
- Missing standard contracts (e.g. no NDAs with key partners) → **Medium**

---

## Workstream 4 — HR & Employment

**Search queries to run:**
- `"key person"` or `"key employee"` — dependency signals
- `"non-compete"` or `"non-solicitation"` — scope and enforceability
- `"redundancy"` or `"layoff"` or `"termination"` — recent restructuring activity
- `"grievance"` or `"disciplinary"` or `"misconduct"` — HR disputes
- `"equal employment"` or `"discrimination"` — employment claims
- `"pension deficit"` or `"unfunded liability"` — benefit plan exposure
- `"golden parachute"` or `"change in control payment"` — deal-triggered compensation costs
- `"worker classification"` or `"independent contractor"` or `"IR35"` — misclassification risk
- `"TUPE"` or `"WARN Act"` — transfer of undertakings or mass layoff notification obligations
- `"equity"` or `"option"` or `"LTIP"` or `"phantom"` — unvested equity that accelerates at close
- `"immigration"` or `"visa"` or `"work permit"` — key staff whose right to work depends on current employer sponsorship
- `"whistleblower"` or `"protected disclosure"` — active or prior whistleblower complaints
- `"harassment"` or `"hostile work environment"` — culture and liability signals
- `"union"` or `"collective bargaining"` or `"works council"` — organised labour obligations

**Risk signals to flag:**
- Key person concentration with no succession or retention plan → **High**
- Deal-triggered compensation (golden parachutes, accelerated vesting) → **High**
- Active whistleblower complaint or protected disclosure → **High**
- Union or works council with consultation rights triggered by the transaction → **High** (can delay or block close in certain jurisdictions)
- Contractor misclassification exposure (IR35 / US worker classification) → **High** (significant back-tax and employment rights liability)
- TUPE / WARN Act obligations not planned for → **High** (deal structure may trigger mandatory employee transfer or notification obligations)
- Large unvested equity pool accelerating at close → **High** (direct cash cost or dilution impact on deal economics)
- Pension or benefit plan deficit → **High**
- Active employment claims or tribunal proceedings → **Medium**
- Key staff on employer-sponsored visas with no portability → **Medium**
- Non-competes missing for senior employees or founders → **Medium**
- Disproportionately high attrition in 12 months pre-sale → **Medium** (seller managing headcount ahead of exit)
- Equity or bonus plans with no good leaver / bad leaver provisions → **Medium**
- No documented HR policies (anti-harassment, grievance procedure) → **Medium**
- Recent unexplained departures of senior staff → **Medium**
- No employment agreements for key staff → **Medium**

---

## Workstream 5 — Commercial & Contracts

**Search queries to run:**
- `"exclusive"` — exclusivity obligations restricting the buyer post-acquisition
- `"most favoured"` or `"MFN"` — pricing commitments that compress margins
- `"minimum purchase"` or `"minimum commitment"` — take-or-pay obligations
- `"assignment"` or `"novation"` — contracts that cannot be transferred on sale
- `"expir"` or `"renew"` — contracts expiring near-term
- `"price increase"` or `"escalation"` — cost commitments
- `"warranty"` or `"indemnity"` — contractual liability exposure
- `"liquidated damages"` or `"service level"` or `"SLA"` — penalty exposure for underperformance
- `"auto-renew"` or `"evergreen"` — contracts that roll without active renewal
- `"price cap"` or `"fixed price"` — contracts that limit ability to pass through cost inflation
- `"right of first refusal"` or `"ROFR"` or `"right of first offer"` — pre-emption rights that could complicate the sale
- `"non-disparagement"` or `"confidentiality"` — restrictions limiting what the company can say about prior disputes
- `"rebate"` or `"volume discount"` — margin-eroding commitments not visible in headline pricing

**Risk signals to flag:**
- Customer concentration (top 3 customers >50% revenue) → **High**
- Key customer contracts not assignable without consent → **High**
- Right of first refusal held by a customer or partner over the business or its assets → **High** (could block or complicate the transaction)
- Single-source supplier with no alternative and no long-term agreement → **High** (supply chain concentration)
- Distribution or agency agreements with termination payments on change of control → **High**
- SLA penalty clauses with material financial exposure → **High**
- Major contracts expiring within 6 months with no renewal evidence → **High**
- MFN or exclusivity clauses that limit buyer's commercial flexibility → **Medium**
- Fixed-price or price-capped contracts in an inflationary cost environment → **Medium** (margin compression risk)
- Material take-or-pay obligations → **Medium**
- Auto-renewing contracts with unfavourable terms that have rolled without renegotiation → **Medium**
- Rebate or volume discount commitments not reflected in management accounts → **Medium**
- No standard terms and conditions for customer sales → **Medium** (unlimited liability exposure)
- Missing contracts for known major customers or suppliers → **Medium**

---

## Workstream 6 — IP, Technology & ESG

### IP & Technology

**Search queries to run:**
- `"open source"` or `"GPL"` or `"AGPL"` — copyleft licence exposure (could force disclosure of proprietary code)
- `"infringement"` or `"misappropriation"` — IP disputes
- `"assigned"` or `"assignment"` in IP context — confirm IP transferred to the company, not held personally by founders
- `"data breach"` or `"incident"` or `"breach notification"` — security events
- `"GDPR"` or `"data protection"` or `"personal data"` — compliance posture
- `"source code escrow"` — third-party obligations over proprietary software
- `"trade secret"` or `"confidential information"` — whether proprietary know-how is formally protected
- `"licence"` or `"royalty"` — third-party IP licences the company depends on
- `"end of life"` or `"end of support"` — legacy systems on unsupported software
- `"penetration test"` or `"vulnerability assessment"` — whether cybersecurity posture has been formally tested
- `"SOC 2"` or `"ISO 27001"` or `"Cyber Essentials"` — presence or absence of security certifications
- `"ransomware"` or `"phishing"` or `"malware"` — specific incident types

**IP & Technology risk signals:**
- IP not formally assigned from founders/key developers → **High**
- Copyleft open-source components (GPL/AGPL) in proprietary product → **High**
- Active IP infringement claim or dispute → **High**
- Data breach or security incident in last 3 years → **High**
- Inbound IP licences that terminate or require consent on change of control → **High**
- Key technology dependent on a single third-party licence with no alternative → **High**
- GDPR/data privacy programme absent or inadequate → **Medium**
- No formal trade secret protection programme (NDAs, access controls, documentation) → **Medium**
- No software licence inventory → **Medium**
- Legacy systems running end-of-life software with no upgrade roadmap → **Medium**
- No SOC 2 / ISO 27001 certification for a B2B SaaS or data-handling business → **Medium** (increasingly a customer contract requirement)
- Cybersecurity posture never formally tested (no pen test in last 2 years) → **Medium**
- Critical infrastructure on a single cloud provider with no DR plan → **Medium**
- No documented software development lifecycle or version control → **Medium**

### ESG

**Search queries to run:**
- `"environmental violation"` or `"contamination"` or `"remediation"` — environmental liability
- `"health and safety"` or `"incident"` or `"fatality"` — H&S record
- `"sanctions"` or `"OFAC"` or `"AML"` — compliance flags
- `"carbon"` or `"net zero"` or `"emissions"` — climate commitments and Scope 1/2/3 exposure
- `"modern slavery"` or `"supply chain audit"` — Modern Slavery Act compliance
- `"child labour"` or `"forced labour"` — supply chain human rights risk
- `"DEI"` or `"pay gap"` or `"gender pay"` — regulatory reporting obligations

**ESG risk signals:**
- Supply chain with known exposure to high-risk jurisdictions (forced/child labour) → **High**
- Pending or historic environmental enforcement action not disclosed in the data room → **High**
- No Modern Slavery Act statement for a UK business above the turnover threshold → **High** (regulatory non-compliance)
- Environmental violation or remediation liability → **High** (if active) / **Medium** (if historic and resolved)
- Carbon reduction commitments made publicly but no internal roadmap to support them → **Medium** (greenwashing liability)
- Scope 1/2 emissions data absent for a business with LP ESG reporting requirements → **Medium**
- Gender pay gap reporting obligation missed or overdue → **Medium**
- No board-level ESG ownership or policy → **Medium**
- Missing H&S records → **Medium**
