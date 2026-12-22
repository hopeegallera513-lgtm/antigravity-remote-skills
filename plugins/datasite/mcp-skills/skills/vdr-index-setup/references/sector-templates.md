# VDR Index Setup — sector templates

Referenced from `../SKILL.md` (Step 2). Load the **Universal baseline** plus only the sector add-on(s) relevant to the deal.

**How to use this file**
- These are starting templates. Always present the result to the user as a proposal to review and adjust; never push it without confirmation.
- Build in this order: baseline → sector add-ons → transaction type, geography and size tailoring from `../SKILL.md` Step 2.
- Add-on sections are inserted into the baseline where noted (for example "under 7 Intellectual Property"). New top-level sections are numbered after the baseline section they relate to; renumber the whole index at the end so numbering is continuous.
- Drop sections that clearly do not apply (for example Real Estate for a fully remote software company) and say which you dropped and why.
- Use the deal's terminology and jurisdiction in folder names (for example "Articles of Association" for UK companies, "By-Laws" for US).

---

## Universal baseline (all sectors)

1 Corporate & Governance
- 1.1 Constitutional Documents (certificate of incorporation, articles / by-laws)
- 1.2 Group Structure Chart
- 1.3 Board & Shareholder Minutes and Resolutions
- 1.4 Share Capital & Cap Table
- 1.5 Shareholder Agreements
- 1.6 Statutory Registers & Filings
- 1.7 Previous Acquisitions & Disposals

2 Financial
- 2.1 Audited Financial Statements
- 2.2 Management Accounts
- 2.3 Budgets, Forecasts & Financial Model
- 2.4 Revenue Analysis (by customer, product, geography)
- 2.5 Working Capital
- 2.6 Debt & Financing Arrangements
- 2.7 Capital Expenditure
- 2.8 Quality of Earnings / Vendor Due Diligence Reports

3 Tax
- 3.1 Tax Returns & Computations
- 3.2 Indirect Taxes (VAT / sales tax)
- 3.3 Employment Taxes
- 3.4 Tax Audits, Enquiries & Correspondence
- 3.5 Transfer Pricing
- 3.6 Tax Incentives, Credits & Rulings

4 Commercial & Contracts
- 4.1 Customer Contracts
- 4.2 Supplier & Vendor Contracts
- 4.3 Partnership, Agency & Distribution Agreements
- 4.4 Sales Pipeline & Pricing
- 4.5 Marketing Materials
- 4.6 Competitor & Market Analysis

5 Legal & Litigation
- 5.1 Litigation & Disputes (current and threatened)
- 5.2 Settlements
- 5.3 Material Correspondence with Authorities
- 5.4 Guarantees, Indemnities & Security
- 5.5 Change of Control Analysis

6 Human Resources
- 6.1 Organisation Chart
- 6.2 Employee Census
- 6.3 Senior Management Service Agreements
- 6.4 Standard Employment Terms & Policies
- 6.5 Incentive & Equity Plans
- 6.6 Pensions & Benefits
- 6.7 Contractors & Consultants
- 6.8 Employment Disputes
- 6.9 Collective Agreements & Works Councils

7 Intellectual Property
- 7.1 Registered IP (patents, trademarks, designs)
- 7.2 Unregistered IP & Know-How
- 7.3 Domain Names
- 7.4 IP Licences (in and out)
- 7.5 IP Assignments & Disputes

8 IT & Data Protection
- 8.1 IT Systems & Infrastructure
- 8.2 Software Licences
- 8.3 Cybersecurity & Incidents
- 8.4 Data Protection & Privacy (policies, records of processing, breaches)
- 8.5 Business Continuity & Disaster Recovery

9 Real Estate
- 9.1 Owned Properties
- 9.2 Leased Properties
- 9.3 Property Schedule

10 Regulatory & Compliance
- 10.1 Licences & Permits
- 10.2 Anti-Bribery & Corruption
- 10.3 Sanctions & Export Controls
- 10.4 Competition / Antitrust
- 10.5 Compliance Policies & Training

11 Insurance
- 11.1 Insurance Policies
- 11.2 Claims History

12 Environmental, Health & Safety and ESG
- 12.1 Environmental Permits & Reports
- 12.2 Health & Safety Records
- 12.3 ESG Policies & Reporting

13 Transaction Documents (sell-side; see `../SKILL.md` for when to include)
- 13.1 Process Letters & NDAs
- 13.2 Information Memorandum
- 13.3 Draft Transaction Documents
- 13.4 Closing Documents

---

## Sector add-ons

### Technology / SaaS
- Under 2 Financial: 2.x SaaS Metrics (ARR / MRR, churn, net revenue retention, cohort analysis), 2.x Deferred Revenue
- Under 7 Intellectual Property: 7.x Software Asset Register, 7.x Open-Source Usage & Compliance, 7.x Source Code Escrow
- Under 8 IT & Data Protection: 8.x Product Architecture & Hosting, 8.x Security Certifications (SOC 2, ISO 27001), 8.x Penetration Tests, 8.x Data Processing Agreements
- Under 4 Commercial: 4.x Standard Customer Terms & SLAs, 4.x Reseller & Marketplace Agreements

### Healthcare
- New top-level after 10: **Regulatory & Clinical** — Licences & Registrations (e.g. CQC, FDA), Regulatory Inspections & Findings, Clinical Contracts, Clinical Governance & Incidents, Product Approvals
- Under 2 Financial: 2.x Revenue by Payer (separate public, e.g. NHS / Medicare / Medicaid, from private)
- Under 6 Human Resources: 6.x Professional Registrations & Credentialing
- Under 8 IT & Data Protection: 8.x Patient Data & Health Records Compliance (e.g. HIPAA)

### Healthcare capital raise
- Start from Healthcare, then apply the capital-raise tailoring in `../SKILL.md`.
- New top-level: **Pipeline & Clinical Development** — Product Pipeline, Trial Protocols & Results, Regulatory Strategy, Key Opinion Leader Agreements
- New top-level: **Investor Materials** — Investor Presentation, Cap Table History, Funding History, Use of Proceeds

### Manufacturing
- New top-level after 9: **Plant & Equipment** — Fixed Asset Register, Maintenance Records, Capacity & Utilisation
- New top-level after 4: **Supply Chain** — Key Suppliers & Sole-Source Dependencies, Logistics Agreements, Inventory
- Under 12 EHS & ESG: 12.x Environmental Surveys & Contamination, 12.x Emissions & Waste Permits
- Under 4 Commercial: 4.x Product Warranties & Recalls

### Retail / consumer
- Under 9 Real Estate: 9.x Store Leases (by location), 9.x Store Performance by Location
- New top-level after 7: **Brand & Licensing** — Brand Portfolio, Licensing Agreements, Franchise Agreements
- Under 4 Commercial: 4.x Supplier Terms & Rebates, 4.x E-commerce & Marketplace Agreements, 4.x Consumer Terms & Returns
- Under 10 Regulatory: 10.x Product Safety & Labelling

### Financial services
- New top-level after 10: **Regulatory Capital & Authorisations** — Regulatory Permissions (e.g. FCA, SEC, FINRA), Capital & Liquidity Reporting, Regulator Correspondence, Skilled Person / Examination Reports
- New top-level: **Client Money & Assets** — Client Money Arrangements, Reconciliations, Safeguarding
- Under 10 Regulatory: 10.x AML / KYC Policies & Reviews, 10.x Complaints Handling
- Under 4 Commercial: 4.x Client Agreements, 4.x Outsourcing Arrangements

### Legal (law firms and legal services)
- Under 1 Corporate: 1.x Partnership / Members' Agreement, 1.x Partner Capital Accounts
- New top-level after 10: **Professional Regulation** — Practising Certificates & Regulator Filings, Professional Indemnity Insurance, Conflicts & Risk Management, Client Complaints
- Under 4 Commercial: 4.x Client Engagement Terms, 4.x Work in Progress & Lock-up
- Under 8 IT & Data Protection: 8.x Client Confidentiality & Document Management

### Oil & gas
- New top-level after 9: **Reserves & Resources** — Reserves Reports, Competent Person Reports, Production Data
- New top-level: **Concessions & Licences** — Concession / Licence Agreements, Joint Operating Agreements, Farm-in / Farm-out Agreements
- Under 12 EHS & ESG: 12.x Decommissioning Obligations, 12.x Environmental Impact Assessments, 12.x Incidents & Spills
- Under 4 Commercial: 4.x Offtake & Marketing Agreements

### Real estate
- Expand 9 Real Estate into the main section: 9.x Property-by-Property Folders (title, leases, valuations, surveys), 9.x Rent Roll & Tenancy Schedule, 9.x Valuations, 9.x Planning & Zoning, 9.x Development Projects
- Under 2 Financial: 2.x Property-Level Financials, 2.x Service Charge Accounts
- Under 12 EHS & ESG: 12.x Energy Performance Certificates, 12.x Building Surveys

### Telecommunications
- New top-level after 10: **Spectrum & Licences** — Spectrum Licences, Regulator Filings, Numbering Allocations
- New top-level after 9: **Network Infrastructure** — Network Asset Register, Tower & Site Agreements, Interconnection Agreements, Capacity & Coverage
- Under 4 Commercial: 4.x Wholesale Agreements, 4.x Subscriber Metrics (ARPU, churn)

### Transportation & logistics
- New top-level after 9: **Fleet & Equipment** — Fleet Register, Maintenance Records, Vehicle / Aircraft / Vessel Leases
- Under 10 Regulatory: 10.x Operating Licences & Certifications, 10.x Customs & Trade Compliance
- Under 12 EHS & ESG: 12.x Safety Incidents & Investigations, 12.x Emissions
- Under 4 Commercial: 4.x Carrier & Subcontractor Agreements, 4.x Route / Lane Profitability

### Defence
- New top-level after 10: **Government Contracts** — Prime Contracts & Subcontracts, Contract Performance & Audits, Facility & Personnel Security Clearances
- Under 10 Regulatory: 10.x Export Controls (e.g. ITAR / EAR) & Licences, 10.x Foreign Ownership & Investment Screening
- Under 7 Intellectual Property: 7.x Government-Funded IP & Data Rights
- Note: flag to the user that classified or controlled material must not be uploaded without the appropriate controls.
