# Smart File Renaming — naming conventions

Referenced from `../SKILL.md` (Step 4). Use the conventions below to propose new names. They are designed to be:
- **Scannable** — buyers can understand what a file is without opening it
- **Sortable** — date formats ensure chronological sort order
- **Consistent** — all files of the same type follow the same pattern

### Financial documents
| Document type | Convention | Example |
|---|---|---|
| Audited annual accounts | `[Company] - Audited Accounts - FY[YYYY].pdf` | `Apex Ltd - Audited Accounts - FY2024.pdf` |
| Management accounts (monthly) | `[Company] - Management Accounts - [Mon YYYY].pdf` | `Apex Ltd - Management Accounts - Mar 2025.pdf` |
| Management accounts (quarterly) | `[Company] - Management Accounts - Q[N] FY[YYYY].pdf` | `Apex Ltd - Management Accounts - Q3 FY2025.pdf` |
| Financial model / projections | `[Company] - Financial Model - [YYYY-MM-DD].xlsx` | `Apex Ltd - Financial Model - 2025-03-01.xlsx` |
| Board pack / management presentation | `[Company] - Board Pack - [Mon YYYY].pdf` | `Apex Ltd - Board Pack - Jan 2025.pdf` |

### Tax documents
| Document type | Convention | Example |
|---|---|---|
| Federal / national tax return | `[Company] - [Jurisdiction] Tax Return - FY[YYYY].pdf` | `Apex Ltd - Federal Tax Return - FY2024.pdf` |
| State / local tax return | `[Company] - [State] Tax Return - FY[YYYY].pdf` | `Apex Ltd - California Tax Return - FY2024.pdf` |
| VAT return | `[Company] - VAT Return - [Q/Period] [YYYY].pdf` | `Apex Ltd - VAT Return - Q4 2024.pdf` |
| Tax correspondence | `[Company] - [Authority] Correspondence - [YYYY-MM-DD].pdf` | `Apex Ltd - HMRC Correspondence - 2024-11-15.pdf` |

### Corporate documents
| Document type | Convention | Example |
|---|---|---|
| Certificate of incorporation | `[Company] - Certificate of Incorporation.pdf` | |
| Articles of association / by-laws | `[Company] - Articles of Association.pdf` | |
| Board minutes | `[Company] - Board Minutes - [YYYY-MM-DD].pdf` | `Apex Ltd - Board Minutes - 2024-09-12.pdf` |
| Shareholder agreement | `[Company] - Shareholder Agreement - [YYYY].pdf` | |
| Cap table | `[Company] - Cap Table - [YYYY-MM-DD].xlsx` | |

### Contracts — use counterparty name as the primary identifier
| Document type | Convention | Example |
|---|---|---|
| Customer / client contract | `[Client Name] - [Contract Type] - [YYYY].pdf` | `Tesco PLC - Master Services Agreement - 2023.pdf` |
| Vendor / supplier contract | `[Supplier Name] - [Contract Type] - [YYYY].pdf` | `AWS - Cloud Services Agreement - 2024.pdf` |
| Employment agreement | `[Last Name, First Name] - Employment Agreement - [YYYY].pdf` | `Smith, James - Employment Agreement - 2022.pdf` |
| Consulting / contractor agreement | `[Name] - Consulting Agreement - [YYYY].pdf` | |
| Lease agreement | `[Property Address or Name] - Lease Agreement - [YYYY].pdf` | `123 High Street London - Lease Agreement - 2021.pdf` |
| NDA | `[Counterparty] - NDA - [YYYY-MM-DD].pdf` | |

### IP and regulatory documents
| Document type | Convention | Example |
|---|---|---|
| Patent | `Patent - [Title or Ref No] - [YYYY].pdf` | |
| Trademark registration | `Trademark - [Mark Name] - [Jurisdiction] - [YYYY].pdf` | |
| Regulatory licence | `[Licence Type] - [Issuing Body] - Expires [YYYY-MM-DD].pdf` | `Customs Broker Licence - CBP - Expires 2026-04-30.pdf` |
| Insurance policy | `[Insurer] - [Policy Type] - [YYYY-YYYY].pdf` | `AXA - D&O Insurance - 2024-2025.pdf` |

### When date is unknown
If you cannot determine the year from folder context or content search, use `[YYYY]` as a placeholder rather than guessing — this is a signal for the deal team to complete.

