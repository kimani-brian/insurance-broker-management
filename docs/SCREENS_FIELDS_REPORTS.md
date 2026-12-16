# Birthmark9 → Odoo 19: Screens, Fields and Reports (master functional spec)

Client: Your Broker Ltd (Nairobi). Legacy system: **Birthmark Insurance System v9.0** ("Birthmark9").
Target: Odoo 19 module `insurance_broker_management` only. The short-lived `insurance_broker_suite`
bridge (CRM / Documents / Payroll) was dropped on 16 Dec 2026 — see §0.3.
Built from: six analyst reports of the screen-share recording (`docs/video/part_1…part_6`), the older `prd.md`, and a read of the Odoo module source (models, views, menus, reports, `tests/test_broker_flow.py`).

Use this document as the single functional spec for developers and QA. Every Birthmark screen is mapped to an Odoo screen/field, every difference is listed in §7 (gap analysis), and every calculation has a test reference in §5.

**Contents:** [0 How to read](#0-how-to-read-this-document) · [1 Global conventions](#1-global-conventions-and-how-odoo-replaces-each) · [2 Menu tree](#2-complete-menu-tree-of-birthmark9-and-the-odoo-implementation) · [3 Screen catalogue](#3-screen-catalogue-by-module) · [4 Reports](#4-reports-catalogue) · [5 Business rules](#5-business-rules-and-calculations) · [6 PRD corrections](#6-corrections-to-prdmd-consolidated-deltas) · [7 Gap analysis](#7-gap-analysis-birthmark-vs-the-odoo-module) · [8 Open questions](#8-open-questions-still-needing-the-client-deduplicated)

---

## 0. How to read this document

### 0.1 Source parts and time convention

| Tag | File | Video window | Main content |
|---|---|---|---|
| P1 | `part_1_0000-1500.md` | 00:00–14:59 | Client ledger, Search Engine, Client's Info., Insured Items, Family Members, Spouse/Dependants, Policy Register |
| P2 | `part_2_1500-3000.md` | 15:00–29:59 | Policy Terms, Policy Transactions (4 tabs), vehicles, premium computations, Detailed Calculator, Printing Options, Invoice, Risk Note |
| P3 | `part_3_3000-4500.md` | 30:00–44:59 | Risk Note (cont.), Payments, Receipts, Accounting menu, Reports menu |
| P4 | `part_4_4500-6000.md` | 45:00–59:59 | Receipts (GL list), Claims menu, Reports sub-menus, Receipts List, Excel remittance sheet |
| P5 | `part_5_6000-7500.md` | 01:00:00–01:14:59 | Excel (cont.), Insurer Statement, Production List, Booked Business Commissions, Reports/Medical Fund menus |
| P6 | `part_6_7500-end.md` | 01:15:00–01:29:10 | Chart of Accounts, Account Breakdown, Payments List, Final Accounts, IRA reports, WageNet, all remaining menus |

Times: P1–P4 use `mm:ss` (video time), P5–P6 use `hh:mm:ss`. Example `(P3 36:42)` = part 3 at 36 min 42 s. Times can be ±5 s.

### 0.2 Evidence tags

| Tag | Meaning |
|---|---|
| **V** | Read from pixels on screen (default for anything without a tag). |
| **N** | Narration only (the transcript is poor quality: treat as a hint). |
| **A** | Arithmetic re-computed from on-screen figures. |
| **I** | Inferred by an analyst or by me; not directly shown. |
| **PRD** | Only in `prd.md`, never seen in the six parts. |
| **NOT SHOWN** | Never on screen (field mandatory-ness, menu children, output pages, etc.). |
| **CODE** | Statement about the Odoo module, from reading its source. |

Mandatory fields: Birthmark rarely shows `*`. Only the Family principal form (Member Name, Family Name, Date Of Birth), the Transaction Date (red `*` when blank) and the Client form in Add mode (Name, DateOpened: red labels) show it. Everywhere else the column "Mandatory?" says `NOT SHOWN`.

### 0.3 Scope note (16 Dec 2026)

This document records **everything** observed, including menus that were opened but never demonstrated
(Claims Mgt., Medical Fund Mgt., WageNet(Payroll), Document Mgt.(DMS), CRM System, Business Dev.,
Resources). The **build** is limited to insurance management: §2.1, §2.2, §2.4, §2.6 and §2.11 only.
The other sections stay as discovery evidence, not as a backlog, and the module has no CRM, Documents,
Payroll or HR dependency.

### 0.4 Redaction note

Personal data is redacted as in the parts: individual clients are initials (e.g. `F.W.K.`), phones/IDs/PINs/e-mails are masked, the logged-in staff user is not named here (footer shows `(User:<logged-in user>)`). Record codes (ClientID, `ITEMS####`, `ME##`/`FM##`, `RE####`, `PA####`, `CR-####`, class codes, vehicle regs, policy numbers) and all money amounts are kept because they are the test vectors. Corporate client and insurer names are kept. **`prd.md` §7.4–7.11 contains unmasked personal data (client name, PIN, ID, phone, e-mail); do not copy from it.**

### 0.4 Conventions used in tables

* `Odoo field` is written `model.field` (e.g. `broker.policy.date_from`, `res.partner.pin_no`). `GAP` = no Odoo equivalent. `GAP (view)` = the model has the field but no view shows it.
* `IB ▸` means the Odoo root menu **Insurance Broker** (`menu_broker_root`).
* Severity words High / Med / Low are used only in §7.
* Birthmark spelling mistakes (`REFRENCE`, `Chasis`, `Defination`, `Prefred`, `Tripple`, `WITHTHOLDING`) are quoted exactly in the Birthmark column and are **not** to be copied into Odoo labels, except where a printed document must match.

---

## 1. Global conventions and how Odoo replaces each

| # | Birthmark convention (evidence) | Odoo replacement | Gap? |
|---|---|---|---|
| 1.1 | **Login page** "Birthmark Insurance System : Version 9.0 / Birthmark 9.0 - Login", tenant `Your Broker Ltd`, user + password (no labels), button busy text `Signing You In. Please Wait...`, link `Forgot Password?`. No company/branch selector, no 2FA visible (P1 00:24). | Odoo login (`web.login`), "Reset Password" link. | None needed. Branding only. |
| 1.2 | **Top menu bar** (navy, white text): `System Utilities │ Underwriting │ Claims Mgt. │ Accounting │ Medical Fund Mgt. │ Reports │ WageNet(Payroll) │ Document Mgt.(DMS) │ CRM System │ Business Dev. │ System Admin │ Resources`. Drop-downs turn dark navy with bright-green bold text on hover; `▸` marks a sub-menu; thin separators group items. Menus overlay open forms without navigating. | One Odoo app **Insurance Broker** whose first-level children are the same names (see §2). Visibility by group: Accounting = accountant/approver/manager; System Admin = manager (**CODE**). | `Resources` missing; Claims and Medical Fund are placeholders. |
| 1.3 | **Footer** (navy): `Powered By Birthmark Limited. ☎ +254 20 0000000 ✉ info@example.com (User:<name>)`. | Odoo shows the user avatar top-right. | Not needed. |
| 1.4 | **Home page**: network-graph background, `Birthmark9` / `Structured with Precision`, bell + `0 Assignment(s)` (blue) top-centre (P1 01:48, P3 39:12). | `IB ▸ Dashboard` (`broker.dashboard`: awaiting approval, renewals 30 days, unallocated receipts, KYC<80 %, open debit total, booked commissions) (**CODE**). | "Assignments" counter is not on the dashboard (CRM activities). Low. |
| 1.5 | **Page colours**: pale-teal page, white panel, blue-bordered sections, red bold section headings, green `Control` / `Validation Messages` headings; grey = read-only/system field, white = editable, blue text in grey box = read-only value after save/load; active tab/button yellow. | Standard Odoo form styling (groups, `readonly`). | Cosmetic. |
| 1.6 | **Button pattern "Control row"**: `Add │ Edit │ Save │ Delete │ … │ Cancel │ Close` + `Search (<key>)` box + `Search`. States: **idle** (record loaded, grey fields) = Add/Edit/Delete/…/Close on, Save/Cancel greyed; **Add or Edit mode** = only Save/Cancel/Close (+ sometimes `Go Back…`) on and every document action greyed; after Save = back to idle with fields grey and blue. Payments form opens already in Add mode (Add greyed). (P1 §2.6, §2.8, §2.9; P2 §2.3; P3 §2.5–2.6.) | Odoo form view: Edit/Save/Discard are implicit; document actions in `<header>` with `invisible="state != …"`. `Search (Code)` = list search box. `Close` = breadcrumb. | Behavioural equivalence only; see per-screen tables. |
| 1.7 | **Validation Messages** box (green heading, bottom of every maintenance form). Blue text = success (`Principal Member Details Saved.`, `Family Member Details Saved.`, `Policy Details Saved.`); red list headed `Please Correct the following errors:` with bullets (`Member Name must be Entered`, `Family Name must be Entered`, `Date Of Birth Must be entered`). Empty on every other screen (P1 10:06, 09:54). | Odoo notifications (green toast) and field-level required validation / `UserError` dialog. | None. Messages need not be copied verbatim. |
| 1.8 | **Required markers**: red `*` beside a field label, disappearing once filled (client-side); in Add mode the Client form turns `Name` and `DateOpened` labels red. | `required="1"` fields with Odoo red outline. | Per-screen differences in §3. |
| 1.9 | **Lookup popup** (every `Search` button): floating ~230 px modal, title `Enter <X> to Search` (`Name`, `Insured Item Description`, `Policy Class Name`, `Insurer Name`, `Calculator Description`), text box (auto-focus), `Search` + `Close`, grey-blue table headed `Code │ Name` (+ `Others` for accounts) with a `Select` button per row, yellow row on hover, footer `Powered by Birthmark Ltd.`. The Payment Mode lookup lists rows immediately; the client lookup starts empty and needs typing. Lists are sorted by name, not code. (P1 §2.11, P3 §2.7.) | `many2one` fields with type-ahead and "Search More…". Sort by name (`_order`), search by name or code via `name_search`/`_rec_name`. | Client lookup in Odoo should also search by ClientID (**CODE**: search view does, m2o does not). Low. |
| 1.10 | **Report viewer** ("Main Report"): toolbar `Close Preview │ Print │ PDF (PortableDocFormat) ▾ │ Export`; second row icon strip, `Find…` box, page `n of N`, zoom `100%`; letterhead on every page; `Export` downloads a PDF (`Payments List.pdf`) (P6 §2.2). Footer `Page n of N`. Toolbar page count can differ from footer (`1 of 2` vs `Page 1 of 1`, P5 §2.6). | QWeb PDF report served by `ir.actions.report` (browser PDF viewer: find, zoom, print, download). | No in-app viewer, no Excel/CSV export option (Birthmark dropdown showed only PDF; presenter says figures are "exported to Excel", P6 §2.6 N). Low. |
| 1.11 | **Letterhead** (all printed documents): logo `VIB` + `YOUR BROKER LTD`; right block `Head Office – Demo House, 1st Floor / P.O. Box 1000 - 00100 Nairobi / Tel: 0700 000 000 / Email: info@example.com`. Documents end `Accounts Due on Demand.` (invoice) and `Regulated by the Insurance Regulatory Authority (I.R.A.)`. Blue round stamp `YOUR BROKER LIMITED / P.O. BOX 1000 - 00100 NAIROBI` (note `LIMITED` in the stamp, `LTD` in the letterhead). | `base.main_company` seeded with the same address (`broker_master_data.xml`) and templates `report_broker_document`, `report_broker_generic` print it; the stamp is a dashed box with company name. | Real logo image and stamp artwork missing (Low). |
| 1.12 | **Busy indicators**: orange rounded pill `Loading, please wait...` mid-screen (and full navy page while switching screens); the pressed button changes text and goes red: `Saving.`, `Processin…`/`Processing...`, `Signing You In. Please Wait...`. | Odoo spinner / button disabled while RPC runs. | None. |
| 1.13 | **Dates** `dd/mm/yyyy`, masked inputs `__/__/____`; popup calendar shows only **Mo–Fr** columns, header `November, 2026`, today boxed, footer `Today: November 26, 2026`. System "today" in the recording = **26/11/2026**. | Odoo date widget (locale en_GB / `%d/%m/%Y`); standard calendar with weekends. | Weekend-less picker deliberately not copied. |
| 1.14 | **Numbers**: amounts shown with thousands separator and 2 dp; **credits are negative** in client-ledger and GL listings (leading `-`), in parentheses `(84.00)` in Receipts List / Insurer Statement balances; `Figures in KSHS (Kenya Shillings )` red sub-line on list reports; currency label `KSHS (Kenya Shillings)`. | `_fmt` helper in `broker_report_wizard.py` prints `1,234.00`; statements print credit as `-x` (client) and keep payable sign negative (insurer) (**CODE**). | Brackets for negatives not used. Low. |
| 1.15 | **Tab strips** as buttons (active = yellow): Clients (`Client's Info. │ Client's Account │ DMS-Files │ Insured Items │ Registered Mails │ Close Screen`), Policy Transactions (`Transaction Type │ Insured Items │ Premium Computations │ Premium Payment Plan`), Insured Items (`Insured Item Details │ Search For Insured Items / Load Policies │ Close Screen`), Family (`Principal Member Details │ Search For Insured Member │ Close Screen`), Motor Vehicle Details (`Vehicle Details │ View Vehicle Policies │ Close Screen`), Staff (`Staff Details │ Staff Other Details │ Staff Search │ Close Screen`). | Notebook pages / stat buttons. | `Registered Mails`, `Search For Insured Member`, `Staff Other Details` have no counterpart. |
| 1.16 | **Maker–checker stamps**: `Passed By` (stamped with the logged-in user when the record is saved) and `Approved By` (red `NOT APPROVED` until approved) on Transactions, Receipts and Payments; `Approve Txn.` button. Legacy data shows Passed By = Approved By = same user: **self-approval was possible** (P2 20:54, P4 receipts list). | `state` draft → passed → approved with `passed_by` / `approved_by`; `check_maker_checker()` blocks self-approval unless user is manager or the company switch is off (**CODE**). | Deliberate tightening plus an extra `Passed` step (§7 G-27). |
| 1.17 | **Document number families**: client `F0011` (letter + 4 digits, per-letter counter **I**: `F0029` and `G0029` both exist), insured item `ITEMS####`, member `ME##` (principal) / `FM##` (dependant), policy proposal `101-MED/2026/05/36`, DMS file `EF3831`, draft txn `DFT1261`, approved txn `CIC/MPC 3697`, credit note `APA/MPC 997`, receipt `RE1320`, payment `PA7642`, insurer `CR-0022`, payment mode `PYM3`, journal voucher `JV751`, policy terms heading code `3760859`. | Sequences in `broker_sequences.xml` (ITEMS, ME, EF, DFT, RE, PAY, REM, CR-) plus on-the-fly per-insurer DN sequences (**CODE**). | Prefix `PAY` ≠ `PA`; `FM` missing; DN counters per-prefix ≠ Birthmark global (§7 G-05, G-08). |

---

## 2. Complete menu tree of Birthmark9 and the Odoo implementation

Legend: ✅ implemented, 🟡 partial/approximate (reason given), ❌ NOT IMPLEMENTED (reason). Source of each menu: the part that showed it open (P1 §2.3–2.4, P3 §2.3–2.4, P4 §2.1–2.3, P5 §2.3, P6 §2.1). Spelling is exactly as on screen (`Defination(s)` is Birthmark's).

`IB ▸` = **Insurance Broker** root menu. Items marked "(extra)" exist in Odoo but not in Birthmark.

### 2.1 System Utilities (11 items, no separators; P1 00:12)

| Birthmark item | Odoo menu path | Status |
|---|---|---|
| Search Engine | `IB ▸ System Utilities ▸ Search Engine` → opens the **Clients** list only (`action_broker_client`) | 🟡 searches clients only; Birthmark searches 11 entity types (§3.1.2) |
| Change Password | not in the broker menu; native user preferences ▸ Account Security | 🟡 native |
| SMS System | `IB ▸ System Utilities ▸ SMS System` → `sms.sms_sms_action` | ✅ (SMS log) |
| SMS Templates | `IB ▸ System Utilities ▸ SMS Templates` → `sms.sms_template_action` | ✅ |
| Compose And Send Email | none (use chatter "Send message" / mail composer) | ❌ no menu entry; native composer exists |
| Email Templates | `IB ▸ System Utilities ▸ Email Templates` → `mail.action_email_template_tree_all` | ✅ |
| Left Messages | none | ❌ internal "left message" (call-back note) feature not demonstrated; native Discuss could replace |
| Left Messages List | none | ❌ same |
| Approvals List | `IB ▸ System Utilities ▸ Approvals List (Transactions)` and `… (Receipts)` | 🟡 no Payments or other approvals |
| Leave Applications | none | ❌ HR leave not wired (would be `hr_holidays` Time Off) |
| Log Out | native user menu | 🟡 native |

### 2.2 Underwriting (P1 §2.4, P6 §2.1)

Birthmark groups (thin separators): 1 Clients/Sub Agents/Insurers; 2 Classes/Calculators; 3 Items/Register/Transactions/Nil; 4 Renewals; 5 Motor; 6 Certificates/Valuations; 7 Family; 8 Other Settings.

| Birthmark item | Odoo menu path | Status |
|---|---|---|
| Clients Information | `IB ▸ Underwriting ▸ Clients Information` (`res.partner`, `is_broker_client`) | ✅ |
| Clients Sub Agents / Groups | `IB ▸ Underwriting ▸ Clients Sub Agents / Groups` (`is_sub_agent`) | ✅ |
| Insurance Companies | `IB ▸ Underwriting ▸ Insurance Companies` (`is_insurer`) | ✅ |
| Policy Classes (Insurance Products) | `IB ▸ Underwriting ▸ Policy Classes (Insurance Products)` (`broker.policy.class`) | ✅ |
| Premium Calculators | `IB ▸ Underwriting ▸ Premium Calculators` (`broker.calculator`) | ✅ (CALC1 fully seeded, others rate row only) |
| Insured Items | `IB ▸ Underwriting ▸ Insured Items` | ✅ |
| Policy Register | `IB ▸ Underwriting ▸ Policy Register` (default filter *Current*) | ✅ |
| Policy Transactions | `IB ▸ Underwriting ▸ Policy Transactions` | ✅ |
| Nil Endorsements | `IB ▸ Underwriting ▸ Nil Endorsements` (endorsement type flagged `is_nil`) | ✅ |
| **Policy Renewals ▸** | `IB ▸ Underwriting ▸ Policy Renewals` | 🟡 3 of 8 children below |
| ┣ Renewal List (Policies Due for Renewal) | `… Policy Renewals ▸ Renewal List (Policies Due for Renewal)` (filter renewal ≤ today+30 d, group by month) | ✅ |
| ┣ Generate Renewal Notices | none | ❌ renewal-notice generation not built |
| ┣ Validate Renewal Notices | none | ❌ |
| ┣ Renewal Follow Up Notes | none | ❌ (chatter on policy could hold notes) |
| ┣ Renewals SMS | none | ❌ |
| ┣ Renewals Emails | none | ❌ |
| ┣ Generated Renewals List | none | ❌ |
| ┗ Un-Renewed Policies List | `… Policy Renewals ▸ Un-Renewed Policies List` (status lapsed/expired and renewal date passed) | ✅ |
| Motor Vehicles | `IB ▸ Underwriting ▸ Motor Vehicles` | ✅ |
| Motor Vehicle Fleets | `IB ▸ Underwriting ▸ Motor Vehicle Fleets` | ✅ |
| Motor Vehicle Makes | `IB ▸ Underwriting ▸ Motor Vehicle Makes` | ✅ |
| **Motor Certificates Management ▸** (PRD also writes `Motor Vehicle Certificates Management`) | none | ❌ children NOT SHOWN; certificates not built |
| **Motor Valuations Management ▸** | none | ❌ children NOT SHOWN; `Valuation Register` button on Policy Transactions not built |
| Family Members | `IB ▸ Underwriting ▸ Family Members` | ✅ |
| Family Members' Groups | `IB ▸ Underwriting ▸ Family Members' Groups` | ✅ |
| **Other Underwriting Settings ▸** | `IB ▸ Underwriting ▸ Other Underwriting Settings` | 🟡 |
| ┣ Clients' Corporate Types | `… ▸ Clients' Corporate Types` | ✅ |
| ┣ Clients' Divisions / Categories | `… ▸ Clients' Divisions / Categories` | ✅ |
| ┣ Policy Clauses Headings | `… ▸ Policy Clauses Headings` (`broker.terms.template`) | ✅ |
| ┣ Renewal Status Definations | `… Policy Renewals ▸ Renewal Status Definitions` (placed under Renewals, not Other Settings) | ✅ (different parent) |
| ┗ Policy Classes Categories | none | ❌ no class-category master (needed for Production `Group By Policy Categories`, `Policy Category` search) |
| (extra) Endorsement Types, Client Segments | `… Other Underwriting Settings ▸ Endorsement Types / Client Segments` | Birthmark keeps `Client's Segments` under Business Dev. |

### 2.3 Claims Mgt. (14 items, first opened P4 45:59; no screen opened in the whole video)

Separators: 1 Main Categories / Types / Configuration; 2 Register / Memos / Documentation / Progress; 3 Documents Types / Other Details; 4 Status / Memo Templates; 5 Settlement Partners / Modes; 6 Search.

| Birthmark item | Odoo path | Status |
|---|---|---|
| Claims Main Categories; Claim Types; Claim Types Configuration; Claims Register; Claims Memos/Letters; Claim Documentation; Claim Progress Updates; Claim Documents Types; Claim Other Details; Claim Status Definations; Claim Memo Templates; Claim Settlement Partners ▸ (children NOT SHOWN); Claim Settlement Modes; Claim Search | `IB ▸ Claims Mgt.` is a single placeholder (`broker.coming.soon` dialog) | ❌ none of the 14 screens built: **discovery pending**, no screen was demonstrated |

### 2.4 Accounting (P3 §2.3, P4 §2.1, P6 §2.1)

| Birthmark item | Odoo menu path | Status |
|---|---|---|
| Chart of Accounts | `IB ▸ Accounting ▸ Chart of Accounts` → `account.action_account_form` | 🟡 native chart (Kenya `l10n_ke` + broker accounts); not the broker 5-digit chart (§7 G-28) |
| Main Accounts | `IB ▸ Accounting ▸ Main Accounts / Bank Journals` → `account.action_account_journal_form` | 🟡 journals = Birthmark "main accounts" (I) |
| Sub Accounts | none | ❌ no separate sub-account screen (NOT SHOWN in video) |
| Modes of Payments | `IB ▸ Accounting ▸ Modes of Payments` (`broker.payment.mode`) | ✅ |
| Receipts | `IB ▸ Accounting ▸ Receipts` | ✅ |
| Payments | `IB ▸ Accounting ▸ Payments` | ✅ |
| Post Dated Cheques | `IB ▸ Accounting ▸ Post Dated Cheques ▸ Receipts / Payments` (cheque/bankers-cheque modes dated in the future) | 🟡 approximation; Birthmark screen NOT SHOWN |
| Premium Collections/Follow Up Notes | `IB ▸ Accounting ▸ Premium Collections / Follow Up Notes` → `account_reports.action_account_report_followup` | 🟡 native follow-up report |
| **Premium Remittance ▸** | `IB ▸ Accounting ▸ Premium Remittance` | ✅ |
| ┣ Verify Receipts Allocations | `… ▸ Verify Receipts Allocations` (receipts, default filter *Unallocated*) | ✅ (I) |
| ┣ Remittance Schedules | `… ▸ Remittance Schedules` (`broker.remittance.schedule`) | ✅ |
| ┣ Remittance Schedule Transactions | `… ▸ Remittance Schedule Transactions` (`broker.remittance.line`) | ✅ |
| ┗ (extra) Insurer Debit Notes (Payable) | `… ▸ Insurer Debit Notes (Payable)` | extra |
| Commission Invoice | `IB ▸ Accounting ▸ Commission Invoice` (wizard `broker.commission.invoice.wizard`) | ✅ |
| Fee Notes (General Invoices) | `IB ▸ Accounting ▸ Fee Notes (General Invoices)` → customer invoices | 🟡 native invoices |
| Claim Credit Notes | `IB ▸ Accounting ▸ Claim Credit Notes` (all customer credit notes) | 🟡 not claim-specific |
| Petty Cash | `IB ▸ Accounting ▸ Petty Cash` (posted lines of journal `PC`) | 🟡 list of lines, no voucher screen |
| Suppliers (Other Creditors) | `IB ▸ Accounting ▸ Suppliers (Other Creditors)` (`is_supplier_broker`) | ✅ |
| Suppliers' Transactions | `IB ▸ Accounting ▸ Suppliers' Transactions` → vendor bills | 🟡 native |
| Suppliers' Groups | `IB ▸ Accounting ▸ Suppliers' Groups` → partner categories | 🟡 native |
| **Journal Voucher Transactions ▸** (children NOT SHOWN) | `IB ▸ Accounting ▸ Journal Voucher Transactions` → journal entries (`account.action_move_journal_line`) | 🟡 single native list |
| **Premium Finance (Inhouse) ▸** (children NOT SHOWN) | none | ❌ (chart has `12500 Premium Financing`; payment mode `PYM19 IPF`) |
| Bank Reconciliation | `IB ▸ Accounting ▸ Bank Reconciliation` → `account_reports…bank_reconciliation` | ✅ native |
| Insurer Statement Reconciliation | `IB ▸ Accounting ▸ Insurer Statement Reconciliation` → Insurer Statement wizard | 🟡 statement only, no reconciliation UI |
| (extra) Bank Statements; Booked Commissions; Import Receipts from Ms.Excel | `IB ▸ Accounting ▸ …` | Birthmark has Import as a button on the Receipts form |

### 2.5 Medical Fund Mgt. (7 items, P5 01:01:30; the broker does not use it, P3 §2.6 N)

Fund Accounts; Fund Fee Notes; Fund Other Transactions │ Fund Accounts List; Fund Account Statement; Fund Accounts Balances │ Fund Fee Note Types → `IB ▸ Medical Fund Mgt.` placeholder. ❌ **all 7 NOT IMPLEMENTED** (no screen shown; Receipt Type `Fund Receipt` and Payment Type `Pay Fund` exist as selection values only; chart account `14021 Fund Accounts`).

### 2.6 Reports (17 top items; P4 §2.3, P5 §2.3, P6 §2.1)

Separator groups: Clients/Insurers/Sub Agents/Suppliers │ Classes/Policies/Nil │ Medical Data Sheet/Marine │ Production/Commissions │ Claims List/Ratios │ Accounting/Daily/Management │ IRA. `Management Summary Reports`, `Claims List / Schedules`, `Claim Ratios Report`, `Daily Analysis Report` have **no sub-menu arrow** (P5), the PRD wrongly wrote `Management Summary Reports ▸`.

| Birthmark item | Odoo menu path | Status |
|---|---|---|
| **Clients Reports ▸** | `IB ▸ Reports ▸ Clients Reports` | |
| ┣ List of All Clients | `… ▸ List of All Clients` (client list) | ✅ |
| ┣ Clients Statement | `… ▸ Clients Statement` (wizard `client_statement`) | ✅ |
| ┣ Debtors Summary Report | `… ▸ Debtors Summary / List` (wizard `debtors`) | 🟡 one report for both; layout NOT SHOWN |
| ┣ Debtors List | same menu entry | 🟡 |
| ┣ Clients KYC Compliance Report | `… ▸ Clients KYC Compliance Report` (`kyc`) | ✅ layout NOT SHOWN |
| ┗ (extra) Aged Receivables (Odoo) | native | extra |
| **Insurers Reports ▸** | `IB ▸ Reports ▸ Insurers Reports` | |
| ┣ List of My Insurers | none (Insurance Companies list under Underwriting) | ❌ as report |
| ┣ Insurer Statement (Transactions List) | `… ▸ Insurer Statement` (one entry) | 🟡 variant NOT SHOWN |
| ┣ Insurer Statement (As Per Allocation) | same | 🟡 variant NOT SHOWN |
| ┣ Insurer Statement (Detailed) | same, `Statement Format = Detailed` | ✅ |
| ┣ Insurers' Ageing Balances | none (ageing box is inside Insurer Statement; native *Aged Payables*) | ❌ separate report |
| ┣ Insurers' Balances Summary Report | none (Insurer Statement with *All Insurers*) | ❌ |
| ┗ (extra) Aged Payables (Odoo) | native | extra |
| **Sub Agents Reports ▸** (Sub Agents List; Sub Agents Statement; Sub Agents Balances; Sub Agents Commissions Schedule) | none | ❌ no sub-agent commission model; outputs NOT SHOWN |
| **Suppliers Reports ▸** (Suppliers List; Supplier Statement; Suppliers Balances) | none (native Partner Ledger / Aged Payables) | ❌ as menu |
| Policy Classes List (Products List) | `IB ▸ Reports ▸ Policy Classes List (Products List)` | ✅ list |
| Policies List | `IB ▸ Reports ▸ Policies List` | ✅ list/pivot |
| Nil Endorsements List | `IB ▸ Reports ▸ Nil Endorsements List` | ✅ |
| Medical Policies Data Sheet | none | ❌ NOT SHOWN |
| Marine Declaration Report | none | ❌ NOT SHOWN |
| **Production Reports ▸** | `IB ▸ Reports ▸ Production Reports` | |
| ┣ Production List (Debit And Credit Notes List) | `… ▸ Production List (Debit And Credit Notes List)` | ✅ (gaps §4.9) |
| ┣ Production Vs Collections Reports | none | ❌ NOT SHOWN |
| ┣ Production / Collections / Remittances / Commissions List | none | ❌ NOT SHOWN |
| ┗ Production Analysis - By Policy Classes / By Insurers / By Departments / By Clients / By Sub Agents | none as menu; partly available as Production List *Group By* options | 🟡 |
| **Commissions Reports ▸** | `IB ▸ Reports ▸ Commissions Reports` | |
| ┣ Booked Business Commissions List | `… ▸ Booked Business Commissions List` | ✅ (gaps §4.10) |
| ┣ Expected Commissions Summary | none (pivot on Expected list) | ❌ |
| ┣ Expected Commissions List | `… ▸ Expected Commissions List` (state *booked*) | 🟡 definition (I) |
| ┣ Received Commissions List | `… ▸ Received Commissions List` | 🟡 |
| ┗ Commission Statements | none | ❌ NOT SHOWN |
| Claims List / Schedules; Claim Ratios Report | none | ❌ claims not built |
| **Accounting Reports ▸** | `IB ▸ Reports ▸ Accounting Reports` | |
| ┣ Chart of Accounts | `IB ▸ Accounting ▸ Chart of Accounts` (list); no printed CoA | 🟡 |
| ┣ Account Ledgers (Breakdown) | `… ▸ Account Ledgers (Breakdown) / General Ledger` (native) | 🟡 |
| ┣ Receipts List | `… ▸ Receipts List` | ✅ (gaps §4.5) |
| ┣ Payments List | `… ▸ Payments List` | ✅ (gaps §4.6) |
| ┣ Fee Notes (General Invoices) List | none (Fee Notes menu) | 🟡 |
| ┣ Fund Fee Notes List | none | ❌ |
| ┣ Journal Vouchers (JVs) List | `… ▸ Journal Vouchers (JVs) List` (Journal Audit) | 🟡 |
| ┣ Claim Credit Notes List | none (Claim Credit Notes menu) | 🟡 |
| ┣ Final Accounts (TB, PLA & Balance Sheet) | `… ▸ Final Accounts: Trial Balance / Profit And Loss / Balance Sheet` (3 native reports) | 🟡 one form in Birthmark |
| ┗ General Ledger Transactions | same native General Ledger menu as Account Ledgers | 🟡 |
| Daily Analysis Report | `IB ▸ Reports ▸ Daily Analysis Report` (clone of Production List) | 🟡 Birthmark layout NOT SHOWN |
| Management Summary Reports | `IB ▸ Reports ▸ Management Summary Reports` → native executive summary | 🟡 |
| **IRA Reports ▸** Premiums And Commissions; Spread of Business | `IB ▸ Reports ▸ IRA Reports ▸ …` | ✅ (gaps §4.11–4.12) |
| (extra) Partner Ledger; Report Centre (all broker reports) | `IB ▸ Reports ▸ …` | extra |

### 2.7 WageNet(Payroll) (13 items, P6 01:23:27) (not built — out of scope)

| Birthmark item | Odoo menu path | Status |
|---|---|---|
| Payroll Settings | none | ❌ (statutory deductions would live here; NOT SHOWN) |
| Earnings; Allowances/Benefits; Non-Statutory Deductions | `IB ▸ WageNet(Payroll) ▸ Earnings / Deductions (Salary Rules)` (`hr_payroll.action_salary_rule_form`) | 🟡 one menu for three |
| Departments; Designations | none (native Employees ▸ Configuration) | ❌ not in the broker menu |
| Pension Schemes | none | ❌ |
| Staff Members | `IB ▸ WageNet(Payroll) ▸ Staff Members` (`hr.open_view_employee_list_my`) | 🟡 field map §3.14 |
| Standard Salary Figures | none (contracts) | ❌ |
| Salary Advances | none | ❌ |
| Monthly Payroll Schedule | `IB ▸ WageNet(Payroll) ▸ Monthly Payroll Schedule` (payslip batches) | 🟡 |
| Annual Payroll Schedule | none | ❌ |
| Payroll Reports ▸ (children NOT SHOWN) | none | ❌ |

### 2.8 Document Mgt.(DMS) (6 items, P6 01:25:51) (not built — out of scope)

| Birthmark item | Odoo menu path | Status |
|---|---|---|
| Save/File Document | none | ❌ |
| Document Types | none | ❌ |
| View/Search Documents | `IB ▸ Document Mgt.(DMS) ▸ View/Search Documents` (`documents.document_action`) | ✅ |
| E-Files | none | ❌ |
| E-Files Categories | none | ❌ |
| View/Search Files | none | ❌ |

### 2.9 CRM System (11 items, P6 ~01:25:42) (not built — out of scope)

| Birthmark item | Odoo menu path | Status |
|---|---|---|
| Assignments Register | none | ❌ (the bell `0 Assignment(s)` counter on Home) |
| Assignments List (To Do List) | `IB ▸ CRM System ▸ Assignments List (To Do List)` → currently `crm.crm_lead_action_pipeline` | 🟡 **points at the CRM pipeline, not an activity list** (§7 G-34) |
| Assignments' Types; Assignments' Status Definations (greyed/disabled in Birthmark) | none | ❌ |
| Clients Portal Setup; Feedback List; Feedback Types | none | ❌ |
| Incoming Mails Register; Outgoing Mails Register; Registered Mails List; Mail Types | none | ❌ (Client form tab `Registered Mails`) |

### 2.10 Business Dev. (12 items, P6 01:24:51) (not built — out of scope)

| Birthmark item | Odoo menu path | Status |
|---|---|---|
| Business Leads Register | `IB ▸ Business Dev. ▸ Business Leads Register` (`crm.crm_lead_all_leads`) | ✅ |
| Business Leads Progress Mgt. | `IB ▸ Business Dev. ▸ Business Leads Progress Mgt. (Pipeline)` | ✅ |
| Quotations; Quotations List; Quotations' Templates; Quotations' Status Definations | none (`sale` not a dependency) | ❌ |
| Business Dev. Targets / Budgets | none | ❌ |
| Client's Segments | `IB ▸ Underwriting ▸ Other Underwriting Settings ▸ Client Segments` | 🟡 different parent |
| Business Leads Status | none (CRM stages exist natively) | ❌ |
| Enquiries' Types; PQs/Bids Types; Targeted Proposals Types | none | ❌ |

### 2.11 System Admin (4 items; **PRD only**, never opened in the video, P6 §2.1)

| Birthmark item | Odoo menu path | Status |
|---|---|---|
| Company Information | `IB ▸ System Admin ▸ Company Information` (`res.company`) | ✅ |
| Company Branches | `IB ▸ System Admin ▸ Company Branches` (`broker.branch`) | ✅ |
| System Users | `IB ▸ System Admin ▸ System Users` | ✅ |
| Secure Passwords Options | `IB ▸ System Admin ▸ Settings (Statutory Rates, Accounts, Controls)` (general settings; password policy is a native auth setting) | 🟡 |

### 2.12 Resources (4 items, P6 01:25:45)

Home Page Background; Learn Birthmark9; Post a Question; Request Training → none. ❌ **NOT IMPLEMENTED** (vendor help/training links with no business function; replace with Odoo Help/Knowledge if wanted).

### 2.13 Odoo-only top-level entries

`IB ▸ Dashboard`. Odoo menus have no "Close"/"Home" concept.

---
## 3. Screen catalogue by module

Reading guide for each screen: **Purpose / reached from** → **Field table** `[Birthmark label │ type │ mandatory? │ example/options │ Odoo field or GAP]` → **Buttons** → **Grids** → **Messages and state rules** → **Part conflicts** (where the parts disagree, the later or hi-res evidence wins and is named).

### 3.1 System Utilities

#### 3.1.1 Search Engine (`System Utilities ▸ Search Engine`; P1 00:30, 00:54; P2 20:12, 24:42)

Purpose: one global look-up across entities, then `Open` the account. Title `Search Engine` (red). Three header panels + a search row.

| Birthmark label | Type | Mandatory? | Options / example | Odoo equivalent |
|---|---|---|---|---|
| **Search For** | radio, one choice, default `Client` | – | Row 1: `Client`, `Insured`, `Reg.No.`, `Policy No.`, `Proposal`, `Insured Item`; Row 2: `Insurer`, `Supplier`, `Agent`, `Fund`, `Motor Certificate` | **GAP**: menu opens the Clients list only. Native equivalents per entity: Reg.No. → `broker.vehicle` search view; Policy No./Proposal → `broker.policy` search; Insured Item → `broker.insured.item`; Insurer/Supplier/Agent → partner lists; Fund and Motor Certificate: none |
| **Search By** | radio, default `Name` | – | `Name`, `Acc.No.`, `Other Options` (+ dropdown `Select Option`, disabled until `Other Options` is chosen; values NOT SHOWN) | client search view field "Name / Acc. No. / PIN" (`res.partner` search: name, `broker_client_code`, `pin_no`), also `national_id`, `phone` |
| `Type what you want to search for here` | text, auto-focus | – | `<first-name fragment>` (redacted) | search box |
| `Show Account Balance` | checkbox, off | – | when on, Balance column is filled | client list column `credit` ("Balance") |
| Buttons | `Search`, `Advanced Policy Search`, `Close Screen` | | | `Advanced Policy Search` = Policy Register filters/group-by (GAP: no dedicated dialog) |

Result grid: `Account No. │ Name │ Other Details │ Balance │ [Open]`. A 3-row result for a first-name search: `F0006 F.M.S.`, `F0011 F.W.K.`, `K0018 K.F.L. & M.S.O.O.` (joint clients use `&` in the name; `Balance` empty while the checkbox is off) (P2 24:42).

#### 3.1.2 Other System Utilities items

Only the menu was shown (§2.1). No screen for SMS System, SMS Templates, Compose And Send Email, Email Templates, Left Messages (List), Approvals List or Leave Applications was opened.

---

### 3.2 Underwriting

#### 3.2.1 Clients Details (`Underwriting ▸ Clients Information`)

Tab strip `Client's Info. │ Client's Account │ DMS-Files │ Insured Items │ Registered Mails │ Close Screen`; red `NN% KYC Data Compliant` at right (`40%` for A0013 P1 00:00, `80%` for F0011 P2 20:18). Odoo: `IB ▸ Underwriting ▸ Clients Information` (`res.partner` form `view_broker_client_form`).

**Client's Info. tab** (P1 01:00–01:45; Add mode seen, nothing saved; P2 20:18 for the filled view).

| Birthmark label | Type | Mandatory? | Example / options / default | Odoo field |
|---|---|---|---|---|
| Abbrev. | text, grey (system) | – | `F` (first letter of name) | part of `res.partner.broker_client_code` (not separate) |
| Number | text, grey (system) | – | `0011` | part of `broker_client_code` |
| AccountNo | text, grey (system) | – | `F0011` = Abbrev+Number | `res.partner.broker_client_code` (auto on create: letter + max(number of that letter)+1; **per-letter**, I) |
| File No. + checkbox `Create new File No.` | text + checkbox | no | blank | `res.partner.broker_dms_file_no` (read-only on form); **GAP** for "Create new File No." (what it creates is an open question) |
| Name | text; label red in Add mode | **yes** (red label) | – | `res.partner.name` (required) |
| DateOpened | date; label red in Add mode; **a second, unlabelled box** to its right | **yes** (red label) | `29/03/2021` | `res.partner.broker_date_opened` (defaults to today on create); second box **GAP** (purpose unknown) |
| Postal Address | text | no | pre-filled `P.O. Box` in Add mode; `P.O. BOX … - 00100` | `res.partner.street` (no `P.O. Box` pre-fill: GAP Low) |
| Town / City | text | no | `NAIROBI` | `res.partner.city` |
| Mobile No. | text | no | masked | `res.partner.phone` |
| Tel.(Fixed Line) | text | no | blank | **GAP** (no second phone on form) |
| Email Address | text | no | masked | `res.partner.email` |
| Other Contacts | text | no | blank | `res.partner.broker_other_contacts` |
| Contact Person | text | no | blank | `res.partner.broker_contact_person` |
| Introduced By | text | no | blank | `res.partner.introduced_by_id` (many2one partner; Birthmark is free text) |
| Occupation | text | no | `INSURANCE CONSULTANT` | `res.partner.occupation` |
| P.I.N. | text | no | masked `A00588****S` | `res.partner.pin_no` |
| Client Type | radio `Individual Client` / `Corporate Client`, **neither ticked** in blank and in the F0011 record | no | enables the matching section below (otherwise grey) | `res.partner.broker_client_type` (default `individual`; Odoo shows the section only for the chosen type) |
| Gender | dropdown `-Select Gender-` (next to Individual) | no | – | `res.partner.broker_gender` (male/female) |
| Corporate Type | dropdown `-Select Corporate Type-` | no | – | `res.partner.broker_corporate_type_id` (`broker.corporate.type`; seed: LIMITED COMPANY, PARTNERSHIP, SOLE PROPRIETOR, NGO / SOCIETY, SCHOOL / INSTITUTION: invented, real list NOT SHOWN) |
| **Individual Client Additional Details** (grey until Individual) | | | | |
| Date of Birth | masked date | no | `dd/mm/1986` | `res.partner.broker_dob` |
| Passport No. | text | no | blank | `res.partner.passport_no` |
| I.D. Number | text | no | masked | `res.partner.national_id` |
| Residential Add. | text | no | – | **GAP** |
| Place of Work | text | no | – | **GAP** |
| **Corporate Client Additional Details** (grey until Corporate) | | | | |
| Physical Address | textarea | no | – | `res.partner.broker_physical_address` (Char) |
| Incorporation No | text | no | – | `res.partner.broker_incorporation_no` |
| Date of Registration | date | no | – | **GAP** |
| **Management Details** | | | | |
| Group/Agent | dropdown `-Select Group/Agent-` | no | – | `res.partner.sub_agent_id` |
| Branch | dropdown | no | default `Head Office` | `res.partner.broker_branch_id` (no default applied; setting `broker_default_branch_id` exists but is not read: GAP Low) |
| Staff Incharge | dropdown | no | – | **GAP** (could map to `res.partner.user_id`) |
| Currency | dropdown | no | default `Kenya Shillings` in Add mode | **GAP** (company currency used) |
| Division/Category | dropdown | no | – | `res.partner.broker_division_id` (`broker.client.division`) |
| Prefred Ins. Co. [sic] | dropdown, grey in Add mode | no | – | **GAP** |
| Dormant Account | checkbox | no | off | **GAP** |
| Send Notifications | checkbox | no | off | **GAP** |
| Send a thank you SMS | checkbox | no | off | **GAP** |
| Send a thank Email | checkbox | no | off | **GAP** |
| (Odoo extra) Client Segment | – | – | policy shows `DIRECT CLIENT / DIRECT` | `res.partner.client_segment_id` |

**Control** `Add │ Edit │ Save │ Delete │ Balance BF │ Find Client │ Cancel │ Close`, then `Search (Client ID)` + `Search`.
Idle: Add, Edit, Delete, Balance BF, Find Client, Close on; Save, Cancel off. Add mode: Save, Cancel, Close on; everything else (incl. `Search (Client ID)`) off. `Close` → Home (P1 01:48).
Odoo: Add/Edit/Save/Delete native; `Search (Client ID)` = list search; `Balance BF` (opening balance entry, I) and `Find Client` (advanced search, I) = **GAP**.

**Client's Account tab = "Client Account Transactions Listing"** (P1 00:00–00:20; P2 20:24–20:30, 24:48)

| Birthmark label | Type | Example | Odoo |
|---|---|---|---|
| (title bar) client name | read-only, red on grey | `A.G.G.` | client name on form |
| (id box) | read-only | `A0013` | `broker_client_code` |
| Date From | date | `01/01/2026` (also `01/01/2025`) | `broker.report.wizard.date_from` (client form button *Client Account Transactions Listing*, defaults 1 Jan) |
| Date To | date | `26/11/2026` (= today) | `broker.report.wizard.date_to` |
| View Client's | dropdown `-Account-` (other values NOT SHOWN) | – | GAP |
| `Load Transactions` | button | – | `res.partner.action_broker_client_statement` (opens PDF) + list `broker_move_ids` on the tab |
| per-row `Open` | button | opens the source document (I) | GAP (list rows open the invoice) |

Grid `REF.NO. │ DATE │ NARRATION │ DEBIT │ CREDIT │ BALANCE │ TYPE │ [Open]`; first row `.` / `.` / `Balance BF` (red) / 0.00 / 0.00 / opening balance / `BF`; credits negative; balance red; refs blue and wrapped (`SANLAMSMC` / `3521`); no totals row, no paging. Type codes: `BF`, `DN`, `CN`, `PA`. **`PA` = a Payment (Accounting ▸ Payments)**: the ledger row `PA7642` (50,000.00, 19/11/2026) is the same document as row 19 of the Payments List (A.G.G. → SANLAM, KDK 119E, `PA7642`, 50,000.00) (**cross-part finding** P1 §2.5 ↔ P6 §3.1; closes P1 open question 4). The row date (19/11) is the payment date, the "paid on 17/11/26" is inside the narration.

Test vectors (running balance = previous + debit + credit, credit negative) **A**:

| Client / window | Rows | Result |
|---|---|---|
| A0013, 01/01–26/11/2026 (P1) | BF 173,209.00 → +122,298 (DN SANLAMSMC 3521, 02/02) = 295,507 → −17,077 (CN SANLAMSMC 858, 11/02) = 278,430 → −5,977 (CN SANLAMSMC 906, 04/05) = 272,453 → +204,416 (DN SANLAMSMC 4422, 11/11) = 476,869 → −50,000 (PA7642) = **426,869** | all 5 steps ✓ |
| F0011, 01/01/2025–26/11/2026 (P2) | BF 0.00 → +48,518 (DN CIC/MPC 2640, 26/03/2025) → −10,000 (PA5398) = 38,518 → −10,600 (PA5500) = 27,918 → −17,918 (PA5654) = 10,000 → −10,000 (PA5741) = 0.00 → +48,518 (DN CIC/MPC 3697, 25/03/2026) = 48,518 → −13,000 (PA7266) = **35,518** | 4 instalments = 48,518 ✓ |
| F0011, 01/01–26/11/2026 | BF 0.00, 3697 DN 48,518, PA7266 −13,000 → 35,518 | ✓ (BF is 0 because 2025 debit was fully paid) |

Narration patterns: DN/CN = `<policy class name> <reg>` (the A0013 class names include the insurer: `SANLAM ENHANCED MOTOR COMMERCIAL KDB176Q`; the F0011 class is `MOTOR PRIVATE - COMP.`). PA = `PREMIUM PAYMENT FOR <reg> THROUGH MPESA REF NO. <ref> PAID ON dd/mm/yy at h:mm AM/PM INSURER RCPT NO. <no> DATED dd/mm/yyyy`; older rows use `DATED ON`, some have blank insurer receipt (PA5654).
Odoo (**CODE** `_client_statement`): same columns, `DN`/`CN` from move type, `PA` for **any** `account.payment` (incl. client receipts), `JV` otherwise; narration for DN/CN is `insurer + class + items` (adds the insurer name even when the class does not include it); ref for payments is the Odoo payment name, not `RE####`/`PA####` (§7 G-08, G-45).

Other tabs: `DMS-Files` (Odoo: page "DMS-Files": attach in chatter), `Insured Items` (stat button), `Registered Mails` (**GAP**), `Close Screen`. Contents of DMS-Files and Registered Mails NOT SHOWN (cursor moved to DMS-Files at P1 00:18, nothing opened).

#### 3.2.2 Insured Items (`Underwriting ▸ Insured Items`; P1 02:18–03:00, 11:30; the creation of ITEMS1875 fell in a recording gap 04:36–08:48)

Tabs `Insured Item Details │ Search For Insured Items / Load Policies │ Close Screen`.

| Birthmark label | Type | Mandatory? | Example | Odoo field |
|---|---|---|---|---|
| Client's Name + `Search` | read-only text + lookup popup `Enter Name to Search` | yes (cannot type, must use Search) | – | `broker.insured.item.client_id` (required) |
| ClientID | read-only | – | filled by Search | related code not shown on form (GAP Low) |
| Items Description | text; focus after client chosen | NOT SHOWN | `medical`, `KDA 514J` | `broker.insured.item.description` (required) |
| Ref. No. | read-only, system | – | `ITEMS414`, `ITEMS1875` (after save) | `broker.insured.item.item_code` (sequence `ITEMS` + 4 digits: `ITEMS0001`) |
| Insured Items Type | radio `Motor Vehicle(s)` / `General Description` / `Family`; none selected in Add mode | NOT SHOWN | – | `broker.insured.item.item_type` (motor/general/family; default motor) + `vehicle_id` (motor) / `family_group_id` (family) |
| SumInsured | read-only blue numeric, `0.00` in Add | – | – | `broker.insured.item.sum_insured` (editable in Odoo) |

Panel `List of Items/Description` (red): the client's existing items (empty list in the demo; columns NOT SHOWN). Odoo: list view of the same model.
**Control** `Add │ Edit │ Save │ Delete │ Insured Items │ Policy Register │ Save Attachment │ Open Attachment │ Standard Templates │ Cancel │ Close`. Idle: all but Save/Cancel; Add mode: only Save/Cancel/Close and the Client `Search`. Odoo mapping: Save/Open Attachment = `attachment_ids` (many2many binary); `Insured Items` = list; `Policy Register` = client stat button; `Standard Templates` = **GAP**.
Lookups seen: `Enter Name to Search` (client). `ITEMS414 = KDA 514J`, `ITEMS1875 = medical` both belong to F0011.

#### 3.2.3 Family Members: Principal Member Details (`Underwriting ▸ Family Members`; P1 08:54–11:24)

Tabs `Principal Member Details │ Search For Insured Member │ Close Screen`. Left panel the form; right panel **Family Members Listing** (grid `CODE │ NAME │ Type │ DOB`, principal row bold; after both saves: `ME32 │ <name> │ PRINCIPAL │ 01/01/1986`, `FM25 │ Phoebe │ CHILD │ 01/01/2000`, dependant row blue non-bold).

| Birthmark label | Type | Mandatory? | Example | Odoo field |
|---|---|---|---|---|
| Member Code | read-only | – | blank → `ME32` | `broker.family.member.member_code` (sequence prefix `ME`, 2 digits, **used for every member** incl. dependants) |
| Member Name | text | **yes** (`*`) | `<first name>` (typed lower case; redacted) | `member_name` (required) |
| Family Name | text, **mirrors Member Name as you type** | **yes** (`*`) | same | `family_name` (required, no mirroring) |
| Gender | radio Male/Female | no | Female | `gender` |
| Date Of Birth | masked `dd/mm/yyyy` | **yes** (`*`) | `01/01/1986` | `date_of_birth` (optional in Odoo: GAP) |
| Mobile No. (section Contacts) | text | no | masked | `mobile` |
| Email Address | text | no | masked | `email` |
| ID. No. (section Other Details) | text | no | masked | `id_no` |
| PassPort No. | text | no | blank | `passport_no` |
| Group Name (section Family Group) | dropdown `-Select Family Group-` | no | – | `group_id` (`broker.family.group`) |

**Control** `Add │ Edit │ Save │ Delete │ Cancel │ Close`, `Search (Code)` + `Search`; under the listing buttons `Spouse/Dependant(s)` and `Beneficiaries` (grey until a principal is saved).
Messages: red `Please Correct the following errors:` + `Member Name must be Entered` / `Family Name must be Entered` / `Date Of Birth Must be entered` (09:54, shown although the fields looked filled: unexplained, second Save worked at 10:00); orange `Loading, please wait...`; blue `Principal Member Details Saved.` (10:06). After save: inputs grey, Add/Edit/Delete/Close/Search on, Save/Cancel off. `*` markers disappear per field once filled.
Odoo: `IB ▸ Underwriting ▸ Family Members` form: principal fields + notebook-less "Spouse/Dependants" editable list (`dependant_ids`); `Beneficiaries` = members with `member_role = beneficiary` (no separate button). Link to the medical policy: via insured item type `family` + `family_group_id` (Birthmark link is a Open Question).

#### 3.2.4 Spouse/Dependants (button `Spouse/Dependant(s)` on the principal screen; P1 10:12–11:12)

| Birthmark label | Type | Mandatory? | Example | Odoo field |
|---|---|---|---|---|
| Member Code | read-only | – | → `FM25` | `member_code` (gets `ME##`, not `FM##`: GAP) |
| Member Name | text | NOT SHOWN (no `*`) | `Phoebe` | `member_name` |
| Gender | radio | – | Female | `gender` |
| Date Of Birth | masked + datepicker | – | `01/01/2000` | `date_of_birth` |
| ID. No. | text | – | masked | `id_no` |
| PassPort No. | text | – | blank | `passport_no` |
| Relationship | radio, 3 × 2: `Spouse │ Father │ Father In-law` / `Child │ Mother │ Mother In-law` | – | `Child` | `member_role` (spouse, child, father, mother, father_in_law, mother_in_law) |

No Family Name, Mobile, Email or Family Group on this form; the dependant is attached to the principal selected before (display of the link NOT SHOWN). Odoo `principal_id` + required `family_name` (Birthmark has none: should default from the principal).
Control `Add │ Edit │ Save │ Delete │ Cancel │ Close`, `Search (Code)`. Save button turns red `Saving.`; message blue `Family Member Details Saved.`; listing columns `CODE │ NAME │ Type │ (blank) │ [Select]`. `Close` returns to Principal.

#### 3.2.5 Policy Register (`Underwriting ▸ Policy Register`, also `Insured Items ▸ Policy Register`; P1 12:06–14:30; P2 15:06, 16:42, 17:36)

Layout: left box `Policy Details`; right boxes `ClientID/Proposal No./Sum Insured`, `Policy Branch/Status`, `Client's Other Details`; bands `Insured's PIN and Occupation (Where Client and Insured are different)`, `Insurance Dates`, `Insurance Company / Companies where Co-Insured`, `Control`. Odoo form `view_broker_policy_form`.

| Birthmark label | Type | Mandatory? | Demo value | Odoo field |
|---|---|---|---|---|
| Client's Name + `Search` | read-only + popup `Enter Name to Search` | yes | `F.W.K.` (F0011) | `broker.policy.client_id` (required) |
| Insured's Name(s) | text (editable), auto-copied from client | NOT SHOWN | same | `insured_name` (set on create from client) |
| Insured Item(s) + code + `Search` | read-only name + code + popup `Enter Insured Item Description to Search` (lists only that client's items) | yes | `medical` / `ITEMS1875` | `broker.policy.item_ids` (lines → `broker.insured.item`, with `insured_value`) |
| Policy No. | text (editable) | no (blank after save) | blank; motor example `01/070/1/001813/2022/03` | `policy_no` |
| Policy Class + code + `Search` | popup `Enter Policy Class Name to Search` | yes | `MEDICAL` / `101-MED` | `policy_class_id` (required) + `class_code` |
| Sub Agent/Group + code + `Search` | popup NOT opened | no | `INDIVIDUAL` / `N/A` (auto default) | `sub_agent_id` (no default) |
| Client Segment + code + `Search` | popup NOT opened | set before save | `DIRECT CLIENT` / `DIRECT` | `client_segment_id` is **related to the client and read-only** (Birthmark edits it per policy: GAP) |
| Insured's PIN | text, auto from client | no | `A00588****S` | `insured_pin` (not auto-copied; printing falls back to client PIN) |
| Occupation | text, auto from client | no | `INSURANCE CONSULTANT` | `occupation` (same) |
| ClientID | read-only | – | `F0011` | not on policy form (GAP Low) |
| Proposal No. | read-only, blank until Save | – | `101-MED/2026/05/36` | `proposal_no` (`<ClassCode>/<year of Date From>/<month of Date From, 2 digits>/<per-class sequence>`) |
| Sum Insured | read-only | – | `0` / `0.00` | `sum_insured` (stored sum of `item_ids.insured_value`) |
| Branch Name + `Search` | popup NOT opened | – | `Head Office` (default) | `branch_id` (no default) |
| Policy Status + `Search` | popup NOT opened | – | `CURRENT` (default) | `policy_status` (current/renewed/lapsed/cancelled/expired; default current) |
| Client's Branch | read-only | – | `HEAD OFFICE` | GAP |
| A/C Currency | read-only | – | `Kenya Shillings` | `currency_id` (hidden unless multi-currency) |
| DMS File No. | read-only, right of A/C Currency, blank → `EF3831` after Save | – | `EF3831` (motor policy `EF1117`) | `dms_file_no` (sequence `EF` + 4 digits, set on create) |
| Date From | date | yes | `26/11/2026` | `date_from` (required) |
| Date To | date; probably auto = From + 12 m − 1 d (I) | yes | `25/11/2027` | `date_to` (required, **no auto default**: GAP) |
| Cover Days | read-only | – | `365` | `cover_days` = To − From + 1 |
| RenewalDate | read-only | – | `26/11/2027` | `renewal_date` = To + 1 |
| Insurance Company / Companies where Co-Insured + code + `Search` + button `Co-Insurance Breakdown` (grey until co-insurance) | popup `Enter Insurer Name to Search` | yes | `CIC GENERAL INS. CO. LTD` / `CR-0022` | `insurer_line_ids` (`broker.policy.insurer`: insurer, code, `share_percent`; shares must total 100) |

Fill order seen: Client → (auto: insured name, PIN, occupation, sub-agent, branch, status, client branch, currency) → Insured Item → Policy Class → Client Segment → Date From/To → (auto Cover Days, RenewalDate) → Insurer → Save → (auto Proposal No., DMS File No.).
**Control row 1** `Add │ Edit │ Save │ Delete │ Insured Items │ Policy Terms │ Change Insurer │ D.M.S. │ Policy Transactions │ Cancel │ Close`; **row 2** `Policy History │ Policy Summary │ Find Policy`, `Search (Proposal No.)` + `Search`.

| Birthmark button | Odoo |
|---|---|
| Insured Items | header button `Insured Items` (`action_view_items`) |
| Policy Terms | page "Policy Terms" on the policy + `Create Standard Headings`, `Delete All Headings` |
| Change Insurer | header `Change Insurer` (wizard `broker.change.insurer.wizard`, logs old → new in chatter) |
| D.M.S. | page "D.M.S." (`attachment_ids`) |
| Policy Transactions | stat button *Transactions* and header `Policy Transactions: New` |
| Policy History | chatter (tracks only `policy_status`): partial |
| Policy Summary | **GAP** |
| Find Policy / Search (Proposal No.) | search view `view_broker_policy_search` (proposal, policy no., client, insured, class, branch) |
| (Odoo extra) Renew Policy | `action_renew`: creates the renewal transaction (see §5 R21) |

States: idle = Save/Cancel grey, all else on; after save all fields grey/blue. Message `Policy Details Saved.` (blue). Policy Register is for **new business**; renewals are Policy Transactions on the existing policy (BR-18, P2 18:10–20:00 N).

Lookup data seen (for seeding/test):

| Lookup | Rows |
|---|---|
| Client `Enter Name to Search` (`Code │ Name`) | F0006 F.M.S.; F0011 F.W.K.; K0018 K.F.L. & M.S.O.O. |
| Insured Item | ITEMS414 KDA 514J; ITEMS1875 medical |
| Policy Class (sorted by name; code formats are inconsistent) | `021/AR ALL RISKS`, `0100/AV AVIATION - TPO`, `703MP BIMA YA GARI`, `023-BURG BURGLARY INSURANCE`, `0008BSMC BUSINESSMAN COMBINED`, `0072-CRLIAB CARRIERS LIABILITY`, `0811CMS COMESA YELLOW CARD`, `027/CI COMPUTER INSURANCE`, … `101-MED MEDICAL`; motor private comp `102/MPC` |
| Insurer (sorted by name) | CR-0003 AAR INSURANCE CO. LTD; CR-0061 ABSA LIFE; CR-0043 AFRICA MERCHANT ASSURANCE CO.LTD; CR-0053 AIG Insurance (USD); CR-0015 AIG KENYA INSURANCE CO. LTD; CR-0035 APA INSURANCE CO. LTD; CR-0042 BRITAM GENERAL INS.CO. LTD; CR-0057 CANNON GENERAL INSURANCE (CO.) LTD; CR-0022 CIC GENERAL INS. CO. LTD (an insurer can exist per currency: `AIG Insurance (USD)`) |

#### 3.2.6 Policy Terms (`Policy Register ▸ Policy Terms`, also on Policy Transactions; P2 15:18–16:48)

Title `<client> - MEDICAL(medical) - Policy Terms`. Left panel `Select Heading to view the description/Details`, grid `Name │ Order No │ Code │ [Select]`:

| Name | Order No | Code |
|---|---|---|
| COVER SUMMARY | 1 | 3760859 |
| LIMITS OF COVER | 2 | 3760861 |
| EXCESS LIMITS | 3 | 3760862 |
| SPECIAL CLAUSES | 4 | 3760863 |
| EXCLUSIONS | 5 | 3760860 |

Left Control: `Add or Remove a Specific Heading │ Create Standard Headings │ Delete All Headings`. Right: `Layout/Columns` radio `Single │ Double │ Tripple` [sic], `Selected Heading` (red name, `.` when none), large resizable text area, right Control `Edit │ Save Changes │ Cancel │ Close`.

| Birthmark | Odoo |
|---|---|
| Name / Order No / Code | `broker.policy.terms.name`, `.order_no`, `.code` (7-digit sequence `broker.policy.terms`) |
| Layout/Columns Single/Double/Tripple | `.layout` single/double/triple (printed as 1/2/3 CSS columns) |
| Selected Heading text | `.body` (Html) |
| Create Standard Headings | `broker.policy.action_create_standard_terms` (copies `broker.terms.template` for the class or all classes) |
| Delete All Headings | `action_delete_terms` (with confirm) |
| Add or Remove a Specific Heading | add/remove a row in the terms list (no dedicated dialog) |

State matrix: no heading selected → Select buttons, Edit, Close on; Edit mode → row teal, only Save Changes, Cancel, Close on (Edit, left buttons and every Select grey), text area white; after save (`FAMILY MEDICAL COVER` typed in COVER SUMMARY) → read-only, Edit on. Validation Messages empty. Narration: clauses are typed one by one or pasted from the insurer's document (P2 16:41 N). The motor risk note prints only Cover Summary, Limits of Cover, Excess Limits, Special Clauses (no Exclusions, no amounts under limits/excess).

#### 3.2.7 Policy Transactions (`Underwriting ▸ Policy Transactions`, `Policy Register ▸ Policy Transactions`, ledger `Open`; P2 17:42–25:12)

Title `Policy Transactions`. Four tab buttons: `Transaction Type │ Insured Items │ Premium Computations │ Premium Payment Plan`. Odoo form `view_broker_transaction_form` (notebook with the same four pages; "Show Premiums / Show Commissions" sub-pages).

**Left panel "Policy Standard Details"** (all read-only, same on every tab)

| Birthmark label | Medical draft (17:54) | Motor txn `CIC/MPC 3697` (20:54) | Odoo |
|---|---|---|---|
| Client's Name / Insured's Name | F.W.K. / F.W.K. | same | `client_id` (related), insured name not shown (GAP Low) |
| Client ID | F0011 | F0011 | via `client_id`; code not shown (GAP Low) |
| Policy Class / Class Code | MEDICAL / 101-MED | MOTOR PRIVATE - COMP. / 102/MPC | `policy_class_id` (class code GAP Low) |
| Policy No. | blank | 01/070/1/001813/2022/03 | GAP (field `policy_id.policy_no` not on form) |
| Insured Item | medical | KDA 514J | items page |
| DMS File No. | EF3831 | EF1117 | GAP |
| Insurer ID / Insurer's Name | CR-0022 / CIC GENERAL INS. CO. LTD | same | `insurer_id` (name only; ID GAP Low) |
| Co-Insurance Breakdown (box, empty in both) | – | – | policy insurer lines |
| Transaction Users: Passed By / Approved By | blank / blank | F.K. / F.K. | `passed_by` / `approved_by` (red "NOT APPROVED" ribbon) |

**Transaction Type tab**

| Birthmark label | Type | Mandatory? | Example / options | Odoo field |
|---|---|---|---|---|
| Proposal No. | read-only | – | `101-MED/2026/05/36`; `102/MPC/2022/03/97` | `proposal_no` (related) |
| Transaction Date | date, mask `__/__/____` | **yes** (red `*` when blank) | `26/11/2026`; `25/03/2026` (6 days before cover start 31/03) | `trans_date` (required, default today) |
| Transaction Type | dropdown `-Select Transaction Type-` | NOT SHOWN | `RENEWAL BUSINESS` (options NOT SHOWN, never opened) | `trans_type`: NEW BUSINESS / RENEWAL BUSINESS / ENDORSEMENT |
| Endorsement Type | dropdown `-Select Endorsement Type-` | NOT SHOWN | `RENEWAL` (options NOT SHOWN) | `endorsement_type_id` (visible only for ENDORSEMENT; seed: RENEWAL, ADDITIONAL PREMIUM, RETURN PREMIUM, EXTENSION OF COVER, CHANGE OF SUM INSURED, CHANGE OF VEHICLE, CANCELLATION, NIL ENDORSEMENT: **seed values are invented**) |
| ☐ Add To Expected Endorsements Tasks | checkbox (seen only on blank first render) | – | – | `add_to_expected_endorsements` |
| ☐ This Credit Note Cancels Cover | checkbox, greyed | – | – | `cancels_cover` (credit notes; lapses policy on approval) |
| Date From / Date To | date, white in draft, grey when approved | NOT SHOWN | `26/11/2026`–`25/11/2027`; `31/03/2026`–`30/03/2027` | `date_from`, `date_to` (defaulted from policy) |
| Cover Days | read-only | – | `365` (30/03/2027 − 31/03/2026 + 1) **A** | `cover_days` |
| Renewal Date | read-only | – | `26/11/2027`; `31/03/2027` | `renewal_date` |
| Prefix | read-only | – | `DFT` → `CIC/MPC` | not split (GAP Low) |
| Number | read-only | – | `1261` (then `1262`) → `3697` | not split |
| Ref. No. | read-only | – | `DFT1261` → `CIC/MPC 3697` (prefix + space + number) | `ref_no` (draft `DFT####`; on approval `<insurer dn_prefix>/<class dn_suffix> NNNN`, original in `draft_ref`) |
| Insurer Ref. No. | text | – | blank | `insurer_ref_no` |
| Sub Agent/Group + code + `Search` | lookup | NOT SHOWN | `INDIVIDUAL` / `N/A` | `sub_agent_id` |
| Client Segment + code + `Search` | lookup | NOT SHOWN | `DIRECT CLIENT` / `DIRECT` | `client_segment_id` |
| Branch + code + `Search` | lookup | NOT SHOWN | `Head Office` / `HO` | `branch_id` |
| (section title says "…/ Department") | – | – | no Department row exists (P2 §5 #2) | section title kept in Odoo, no Department field |
| (Odoo extra) Note type Debit/Credit radios | – | – | Birthmark Control row 3 radios `Debit Note / Credit Note` | `note_type` |

**Control block**
Row 1 `Add │ Edit │ Save │ Delete │ Policy Terms │ Invoice Details │ Medical Cards Notes │ Printing Options │ View Drafts │ Cancel │ Close`;
Row 2 `Approve Txn. │ Valuation Register │ Motor Certificate │ Detailed Premium │ Premium History │ Open D.M.S. │ Open C.R.M. │ Allocate Credit Note │ Go Back To Policy Register`;
Row 3 `Policy Terms Format` dropdown (`Birthmark 7 - Format`), radios `Debit Note / Credit Note`, `Search (Ref. No.)` + `Search`.
States: **new draft / edit mode** only Save, Cancel, Close, Go Back To Policy Register on; **approved record, view mode** everything on except Save, Cancel, Approve Txn., Allocate Credit Note; Debit Note radio ticked; `Search (Ref. No.)` = `CIC/MPC 3697`. The approved record still has Edit and Delete enabled (can it be changed? NOT SHOWN).

| Birthmark button | Odoo |
|---|---|
| Save | draft saved; `Save & Pass (Maker)` sets state `passed` and stamps `passed_by` |
| Approve Txn. | `action_approve` (checker; posts DN + insurer debit note(s)) |
| Policy Terms | via policy |
| Invoice Details (extra text e.g. bank details; NOT opened, P2 27:03 N) | **GAP** |
| Medical Cards Notes; Valuation Register; Motor Certificate | **GAP** (screens NOT SHOWN) |
| Printing Options | `action_printing_options` (§3.2.10) |
| View Drafts | search filter *View Drafts (unapproved)*; menu `Approvals List (Transactions)` |
| Detailed Premium | header `Detailed Premium` (opens calculator wizard) (I: Birthmark button vs the `Detailed Calculator` button on Premium Computations is unclear) |
| Premium History | `action_premium_history` = policy's transaction list |
| Open D.M.S. / Open C.R.M. | **GAP** |
| Allocate Credit Note | **GAP** |
| Go Back To Policy Register | `action_open_policy` |
| Policy Terms Format | `terms_format` (standard/compact; Birthmark values NOT SHOWN) |
| Cancel | `action_cancel` (not for approved); extra `Send Back`, `Reset to Draft` |

**Insured Items tab** (P2 21:12, 22:18): heading `List of Items/Description`; grid `REGNO │ MAKE │ MODEL │ BODY │ VALUE │ CHASIS NO`; row `KDA 514J │ TOYOTA │ VITZ │ STATION WAGON │ 680,000.00 │ KSP130-2091114`; box `Sum Insured` (read-only) `680,000.00`; button `Review Insured Items` (grey on approved txn, on in draft). Odoo: `broker.transaction.item` editable list `item_id, reg_number, make_name, model_name, body_type, chassis_number, windscreen_value, radio_value, insured_value`; `sum_insured` is computed from the lines and editable. Changing a vehicle value flows to Sum Insured and then Premium Computations; the basic premium must then be re-keyed (P2 21:57 N). A new draft (`DFT1262`) is pre-filled from the previous transaction (basic 48,300; levies 97/121; due 48,518; net 43,930; vehicle KDA 514J): Odoo `action_renew` copies basic premium, commission rate, calculator and items.

**Premium Computations tab** (P2 22:24–24:55). Sub-header `Premiums and Commissions`: toggle buttons `Show Premiums` (yellow) / `Show Commissions` (never clicked; layout NOT SHOWN), label `Currency KSHS (Kenya Shillings)` (red).

| Section | Birthmark label | Type / mode | Observed | Odoo field |
|---|---|---|---|---|
| Premium Calculator Options | `Standard Calculator` ◉ / `Detailed Calculator` ○ / `Motor Fleet Premium Calculator` ○ / `Last Expense Premium Calculator` ○ ; button `Detailed Calculator` (on only when that radio is on) | radio | Standard for the draft; all greyed on approved record | `calculator` (standard/detailed/motor_fleet/last_expense; the two last are selectable but **not implemented**) |
| Sum Insured/Premium Rate/Currency Exchange Rate | Sum Insured | amount, editable in draft | `680,000.00` | `sum_insured` |
| | Exchange Rate | number | `0` (draft) / `0.00` (approved) | `exchange_rate` (default 1.0) |
| | Premium Rate | number | `0` | `premium_rate` |
| | Percent / Per Mille / No Rate | radio | `No Rate` | `rate_basis` percent/permille/none (default none) |
| Basic/Annual Premium | **Basic Premium** (label becomes **Renewal Premium** on a RENEWAL BUSINESS txn) | amount, editable | `48,300.00` | `basic_premium` (label "Basic / Renewal Premium") |
| | Pro-Rate Premium | **checkbox** (greyed, unticked) | – | `pro_rate` (when on: basic = annual × cover days / 365) |
| | Annual Premium | amount, editable | `48,300.00` | `annual_premium` |
| Statutory Charges | Training Levy | amount, **editable (white) in the draft** | `97.00` | `training_levy` (**computed, read-only**: GAP) |
| | P.H.C.F. | amount, editable | `121.00` | `phcf` (computed) |
| | Stamp Duty | amount, editable | `0.00` | `stamp_duty` (computed) + `charge_stamp_duty` toggle |
| Additional Charges/Broker Discount | Other Charges | amount | `0.00` | `other_charges` |
| | Policy Charges | amount | `0.00` | `policy_charges` |
| | Broker Discount | amount | `0.00` | `broker_discount` |
| Premium Amounts Payable | Due Premium | read-only (always) | `48,518.00` | `due_premium` |
| | Net Premium | read-only (always) | `43,930.00` | `net_premium` (= Due − commission) |

Behaviour: switching Standard → Detailed zeroes every amount and greys them (Sum Insured stays); opening/closing the Detailed Premium Calculator **without** `Update Premiums` restores 48,300 / 97 / 121 / 48,518 / 43,930 (24:25); on the approved record everything is grey. In Odoo the calculator radio does not zero fields; `Update Premiums` writes `annual_premium`, `basic_premium`, `policy_charges` (= flat charges), `rate_basis = none`, `calculator = detailed`.
Odoo adds a **Show Commissions** page: `commission_rate`, `commission_amount`, `commission_wht`, `net_commission`, per-insurer `commission_line_ids`.
Arithmetic **A** (golden vector, RENEWAL): Due = 48,300 + 97 + 121 + 0 + 0 + 0 − 0 = **48,518.00**; Net = 48,518 − 4,588 (= 9.5 % × 48,300 = 4,588.50, see §5 R3) = **43,930.00**.

**Detailed Premium Calculator** (separate page; P2 23:36–24:20). Header `Premium Calculator` + grey name + code + `Select` (lookup `Enter Calculator Description to Search`, `Code │ Name`); bottom `Update Premiums` (grey until a rate is applied) and `Close`.
Lookup rows (first 8 of more): `CALC2 Commercial Vehicle (Comprehensive)`, `CALC28 Commercial Vehicle (Comprehensive) - Minimum Premium`, `CALC5 Domestic Package Premium Calculator`, `CALC6 Fire Policy Premium Calculator`, `CALC14 Office Combined`, `CALC1 Private Vehicle (Comprehensive)`, `CALC15 Private Vehicle (Comprehensive) - Minimum Premium`, `CALCStd1 Standard Calculator`. Odoo seeds CALC1, 2, 5, 6, 14, 15, 28 (`broker.calculator`); **no `CALCStd1`**; only CALC1 has rows.

Result grid `DESCRIPTION │ VALUES │ RATE │ PREMIUM │ [Select]` for `CALC1` on vehicle `KDA 514J` (sum insured 680,000):

| Section | Row | VALUES | RATE | PREMIUM | Odoo `broker.calculator.line` |
|---|---|---|---|---|---|
| SUM INSURED | KDA 514J | 680,000.00 | | | wizard `sum_insured` |
| PREMIUM RATE | Rate Percent (%) | 680,000.00 | 0.00 | 0.00 | kind `rate` |
| | Broker Rate Percent (%) | 680,000.00 | 0.00 | 0.00 | **GAP** (no row) |
| BASIC PREMIUM (green) | | | | 0.00 | `main_premium` |
| (additions) | Windscreen | 0.00 | 10 | 0.00 | addon, base windscreen, rate 10 (Odoo fills value 15,000 from the vehicle; Birthmark showed 0.00 until `Select`) |
| | Radio Cassette | 0.00 | 10 | 0.00 | addon, base radio, rate 10 |
| | Excess Protector (Private) | 680,000.00 | 0.25 | **1,700.00** | addon, base sum insured, 0.25 |
| | R.S.C.C. - Riot, Strikes And Civil Commotion | 680,000.00 | 0 | 0.00 | addon rate 0 |
| | P.V.T. - Political Violence & Terrorism | 680,000.00 | 0 | 0.00 | addon rate 0 |
| | Courtesy Car | 680,000.00 | 0 | 0.00 | addon rate 0 |
| LESS FROM BASIC PREMIUM | NCD - No Claim Discount | 1,700.00 | 0 | 0.00 | kind `less` (% of main + additions) |
| BASIC PREMIUM AFTER ADDITIONS | Total Basic Premium (green) | | 0.00 | **1,700.00** | `basic_premium` |
| STATUTORY CHARGES | Stamp Duty | 0.00 | 0 | **40.00** | not in wizard (engine adds on NEW) |
| | Training Levy | 1,700.00 | 0.2 | **3.00** (3.40) | engine |
| | P.H.C.F. | 1,700.00 | 0.25 | **4.00** (4.25) | engine |
| ADD TO TOTAL PREMIUM | AA Card; Personal Accident; Policy Charge | 0.00 | 0 | 0.00 each | kind `charge` (flat) |
| | Premium Rate Difference Amount (green) | | | 0.00 | – |
| LESS FROM TOTAL PREMIUM | Broker Discount | 0.00 | 0 | 0.00 | `broker_discount` (not in wizard) |
| TOTAL PREMIUM PAYABLE | Total Premium From Client (green) | | | **1,747.00** | `due_premium` |

**A**: 680,000 × 0.25 % = 1,700.00; 3.40 → 3; 4.25 → 4; 1,700 + 40 + 3 + 4 = **1,747.00**. The demo never pressed `Select` on a rate row or `Update Premiums`: the grid showed the tariff template. `Select` per row toggles an add-on (I).

**Premium Payment Plan tab**: never opened in the video (P2 §2.7). Odoo: `broker.payment.plan` (Due Date, Amount, Paid); no cap on instalments. Evidence on instalments: F0011's 2025 premium was settled in **four** payments (P2), narration says "up to 3, usually 1" (P3 N).

#### 3.2.8 Policy Transaction Vehicle(s) (button `Review Insured Items`; P2 21:36–22:12)

Title `Policy Transaction Vehicle(s)`. `Details`: radios `Single Vehicle` / `Fleet of Vehicles` (greyed), `Vehicle Reg. No.` (grey text), buttons `Create New Vehicle`, `Select Existing Vehicle` (grey), `ItemsCode` read-only `ITEMS414`. Control `Add │ Save │ Remove Vehicle(s) From This Transaction │ Cancel │ Close`. `Insured Vehicles List`: checkbox `Mark All Vehicles`; grid `[☐] │ REGNO │ MAKE │ MODEL │ BODY │ VALUE │ W/SCREEN │ R/SYSTEM │ [Open]`: `KDA 514J │ TOYOTA │ VITZ │ STATION WAGON │ 680,000.00 │ 15,000.00 │ 20,000.00`. Odoo: the transaction's Insured Items page (add/remove lines, `windscreen_value`, `radio_value` optional columns); `Create New Vehicle`/`Select Existing`/`Single vs Fleet`/`Mark All` = **GAP** (Odoo selects an insured item whose `vehicle_id` is the vehicle).

#### 3.2.9 Motor Vehicle Details (`Underwriting ▸ Motor Vehicles` or `Open` on the grid above; P2 21:48–21:55)

Header buttons `Vehicle Details │ View Vehicle Policies │ Close Screen`. Left `Details` (white in edit), right `Search Vehicle(s)` (radios `Reg. No.` (default) `Make` `Model` `Colour` `ChasisNo.` `EngineNo.` `Body` `Fleet` `Other Details`, `Search String`, `Search`).

| Birthmark label | Type | Example | Odoo field (`broker.vehicle`) |
|---|---|---|---|
| Reg. Number | text | `KDA 514J` | `reg_number` (required) |
| Make | dropdown | `TOYOTA` | `make_id` (`broker.vehicle.make`) |
| Vehicle Model | text | `VITZ` | `model` |
| Body Type | text | `STATION WAGON` | `body_type` |
| Colour | text | `BLACK` | `colour` |
| Chasis Number [sic] | text | `KSP130-2091114` | `chassis_number` |
| Engine Number | text | `1KR-1414231` | `engine_number` |
| Fuel | text | `PETROL` | `fuel` (selection petrol/diesel/hybrid/electric/other) |
| Seat. Capacity | number | `5` | `seats` |
| CC (Rating) | number | `990` | `cc_rating` |
| Tonnage/PLL | number | `275` (odd for a 5-seat saloon; printed as TONS) | `tonnage` |
| Year MFD | number | `2013` | `year_mfd` |
| Value | amount | `680,000.00` | `value` |
| Windscreen | amount | `15,000.00` | `windscreen_value` |
| Radio System | amount | `20,000.00` | `radio_value` |
| Accessories | amount | `0.00` | `accessories_value` (**GAP (view)**) |
| Fleet Name | dropdown | `-Select Fleet Name-` | `fleet_id` (**GAP (view)**) |
| Other Details | text | blank | `other_details` (**GAP (view)**) |
| Attach Logbook | file chooser | none | `logbook_file` (**GAP (view)**) |
| Log Book Ref. / Log Book Name | text, stay grey | blank | `logbook_ref` / `logbook_name` (**GAP (view)**) |

Control `Add │ Edit │ Save │ Delete │ View Log Book │ Remove Log Book │ Import Fleet │ Cancel │ Close`, `Search(Reg. Number)` + `Search`. View mode: all but Save/Cancel; edit mode: Save/Cancel/Close only. Odoo: `Import Fleet`, `View/Remove Log Book`, `View Vehicle Policies` = **GAP**; vehicle search view has reg, chassis, engine, make, model, owner.

#### 3.2.10 Printing Options (`Policy Transactions ▸ Printing Options`; P2 25:12, 27:18, 28:30; P3 32:36)

Title `Printing Options`. Odoo: wizard `broker.printing.wizard` (`action_printing_options`).

| Section | Control | Debit Note (default, P2 25:12) | Invoice (27:18) | Risk Note (28:30, P3 32:36) | Odoo field |
|---|---|---|---|---|---|
| Report To Print | radio `Debit Note │ Risk Note │ Invoice` (this order) | ● Debit Note | ● Invoice | ● Risk Note | `report_type` (default **risk_note**) |
| Copies | `Client's Copy` / `File Copy` | Client's ● | Client's ● | both **greyed**, none ticked | `copy_type` (hidden for risk note) |
| | Show Copy Name | ☐ | ☑ | greyed ☐ | `show_copy_name` (default **on**) |
| Premium Tabulation | Show Premium Breakdown | ☑ | ☑ | greyed ☑ (forced) | `show_premium_breakdown` (not forced) |
| | Show Basic Premium Breakdown | ☑ | ☑ | ☑ | `show_basic_breakdown` |
| | Show Net Payable Amount | greyed ☐ | greyed ☐ | enabled ☐ | `show_net_payable` (only visible for risk note ✓) |
| | Show Premium Rate Used | ☐ | ☐ | ☐ | `show_rate_used` |
| Insured Items | Show Insured Items / Hide Insured Items | Show ● | Show ● | Show ● | `insured_items_display` |
| | Show Sub-Totals for the Insured Items | ☑ | ☑ | ☑ | `show_item_subtotals` |
| | Show Total Sum Insured for the Insured Items | ☑ | ☑ | ☑ | `show_total_sum_insured` |
| Policy Terms(Limits, Clauses Etc.) | Show Policy Terms on Main Report / Do Not Show Policy Terms | Show ● | both greyed, **Do Not Show ●** | Show ● | `show_terms` (field hidden for invoice but **value stays `show`**: GAP) |
| Control | `Preview`, `Preview Insured Items Only`, `Preview Policy Terms Only`, `Send Debit Note on Email` (label becomes `Send Risk Note on Email` for Risk Note, stays `Send Debit Note on Email` for Invoice), `Close` | | | `Preview` shows red `Processin…` | `action_preview`, `action_preview_items_only`, `action_preview_terms_only`, `action_send_debit_note_email` (always the debit-note mail template, requires an approved txn) |

Rules (P2 §4.12): Invoice forces policy terms off and Net Payable disabled; Risk Note disables copies, forces premium breakdown; send-email label follows the report. Audience (N): the **Invoice** goes to the client (carries the broker bank details, so they pay the broker); the **Risk Note** goes to the insurer asking it to debit the cover, with payment details if the client paid the insurer directly (P2 25:41–28:38, P3 30:11 N).
Viewer: §1 item 1.10. Printed layouts: §4.1–4.3.

---
### 3.3 Accounting

#### 3.3.1 Payments (`Accounting ▸ Payments`; P3 33:06–39:06; nothing was saved in the demo)

Red title `Payments`. Single scrolling form (no tabs) of six blue-bordered sections. **The form opens already in Add mode** (Add greyed; only Save, Cancel, Close on). Defaults: Payment Type `Pay Client`, Branch `Head Office`, Amount `0`, Exch. Rate `0`. Odoo: `IB ▸ Accounting ▸ Payments` (`broker.payment`); default type in Odoo is `Pay Insurer`.

| Section | Birthmark label | Type | Mandatory? | Example / options | Odoo field (`broker.payment`) |
|---|---|---|---|---|---|
| Payment Type | `Pay Client`, `Pay Agent`, `Pay Insurer`, `Direct Payment` / `Pay Fund`, `Pay Supplier`, `Other Payments` (7 radios, 2 rows × 4) | radio | – | `Pay Client` default. With `Pay Client` the **Insurer `Search` is greyed**; with `Direct Payment` **both** Client and Insurer `Search` are enabled (P3 33:12 vs 36:06) | `payee_type` (client/agent/insurer/direct/fund/supplier/other); Odoo does not grey fields by type; `direct` **requires** `insurer_id` (constraint) |
| Client Details | Branch Name | dropdown | `*` NOT SHOWN | `Head Office` (only option seen; `Thika Branch` exists elsewhere) | `branch_id` |
| | Client (name box + code box + `Search`) | grey pair + popup `Enter Name to Search` | NOT SHOWN | empty | `partner_id` (client / payee; required) |
| | Insurer (name + code + `Search`) | grey pair + popup | NOT SHOWN | empty | `insurer_id` |
| | Currency | read-only | NOT SHOWN | empty until a party is chosen | `currency_id` (hidden unless admin) |
| Payment Date And Description | Date | text/date (no calendar icon) | NOT SHOWN | empty; narration: use the date the insurer receipt arrives (N) | `date` (required, default today) |
| | Schedule No | label only, **no input visible** | – | links to a Premium Remittance schedule (I) | `schedule_id` (read-only) |
| | Narration/Description | textarea | NOT SHOWN | empty. Template used in the data: `PREMIUM PAYMENT FOR <REG> THROUGH <MODE> REF NO. <ref> PAID ON <date time> INSURER RCPT NO. <n> DATED <date>` | `narration` (free text) |
| Payment Amount | Amount | number | NOT SHOWN | `0` | `amount` (required, must be > 0 on approval) |
| | Exch. Rate | read-only | – | `0` | `exch_rate` (default 1.0, editable) |
| | Amount In Words | textarea | – | empty | `amount_words` (computed, read-only) |
| Payment No. And Other References | Payment Number | read-only, set on Save | – | format `PA7642` (seen in ledger and Payments List) | `name` (sequence **`PAY`**+4 digits: GAP) |
| | Payment Mode + `Search` | grey text + lookup | NOT SHOWN | `MPESA` (PYM3) | `payment_mode_id` |
| | Cash/Chq No./Mpesa/EFT Code (printed `Cash/ChqNo./Mpesa/EFT Code`) | text | – | M-Pesa code, cheque no. Goes to Payments List `REF NO` | `mode_ref` |
| | Name of Institution e.g. Bank | text | – | – | `institution` |
| | Payee (Name To Appear on Cheque) | text; **white before a mode is chosen, grey after `MPESA`** (P3 36:30→36:42) so editable only for cheque-type modes (I) | – | – | `payee_name` (defaults to partner name, always editable) |
| General ledger Account Details (sic lower-case) | GL Account Name | dropdown `-Select GL Account-` (list not opened on Payments; same 7 as Receipts, I) | NOT SHOWN | – | `journal_id` (defaults: insurer/client → Premium journal, else Main; required unless direct) |
| | GL Account Ref. | read-only | – | empty | GAP (journal short code) |
| (unlabelled) | Passed By / Approved By | read-only | – | stamped on save/approve | `passed_by` / `approved_by` |
| (below Control) | ☐ Show 'Received By' Options on Payment Voucher | checkbox | – | off | `show_received_by` |
| (Odoo extra) | Insurer receipt no. / date | – | – | Birthmark has no field: it types them into Narration | `insurer_receipt_no`, `insurer_receipt_date` (page shown for `direct`; not mandatory) |

**Control** Row 1 `Add │ Edit │ Save │ Delete │ Allocate │ Preview Voucher`; Row 2 `Approve Txn. │ Print Cheque │ Cancel │ Close`; `Search(Payment No.)` + `Search` (grey in add mode). Odoo: `Mark Passed`, `Approve Txn.`, `Allocate` (wizard), `Print Cheque / Voucher` (prints the *Payment Voucher* only: there is no cheque layout), `Cancel`.
**Payment Mode lookup** (P3 36:36; rows sorted by name, scrollable, may continue below RTGS: codes PYM8, PYM10–PYM17 NOT SHOWN). Identical list on Receipts (**P3 41:29 supersedes the PRD claim** that Receipts adds `ORANGE MONEY`):

| Code | PYM4 | PYM18 | PYM1 | PYM2 | PYM6 | PYM19 | PYM9 | PYM3 | PYM5 | PYM7 |
|---|---|---|---|---|---|---|---|---|---|---|
| Name | AIRTEL MONEY | BANKERS CHEQUE | CASH | CHEQUE | EFT | IPF | MASTER CARD | MPESA | ORANGE MONEY | RTGS |

All ten are seeded in `broker_payment_modes.xml`.
Messages: `Validation Messages` empty throughout; which fields are mandatory and the error text are NOT SHOWN.
Narrated procedure (P3 33:12–37:12 N): choose **Direct Payment** (client paid the insurer directly; broker records it so the client's debit is settled) → client → insurer → date → narration (what premium, dates) → **insurer receipt number and date** → amount → mode + reference code → Save → `Allocate` to the specific debit. The insurer receipt matters because insurers report unpaid premiums to the IRA; the receipt clears the broker (licence renewal) (BR-15). In the data the number is often missing (PA5654, row 24 of the Payments List), so it is **not enforced**.

#### 3.3.2 Receipts (`Accounting ▸ Receipts`; P3 39:24–44:42; P4 45:00–54:35; nothing saved)

Red title `Receipts`. Two columns: left = form (~310 px), right = large blank panel **`Receipt Allocation`** (empty in every frame: it fills after `Allocate` / when `Show Allocation Breakdown` is on, I); under it a Passed/Approved box and a checkbox box. Odoo: `IB ▸ Accounting ▸ Receipts` (`broker.receipt`), allocation list shown as a group `Receipt Allocation` when `show_allocation` is on. **There is no Insurer, no Schedule No and no Payee field on Receipts.**

| Section | Birthmark label | Type | Mandatory? | Example / options | Odoo field (`broker.receipt`) |
|---|---|---|---|---|---|
| Receipt Type | `From a Client` (default), `Commission`, `From an Insurer`, `Excess Receipt`, `Fund Receipt`, `Other Receipts` | radio | NOT SHOWN | Commission = paid by the insurer to the broker (goes to the main account); From an Insurer = e.g. a refund; Other Receipts = other agreed amounts; Fund Receipt "not used here"; Excess Receipt unclear (P3 39:30 N) | `receipt_type` (client/commission/insurer/excess/fund/other) |
| Client Details | Branch Name | dropdown | – | `Head Office` | `branch_id` |
| | Client (name + code + `Search`) | grey pair + popup | NOT SHOWN | empty (lookup behaviour for Commission/Insurer types NOT SHOWN) | `partner_id` (client or insurer) |
| | Currency | read-only | – | empty | `currency_id` |
| Receipt Date And Description | Date | text/date | NOT SHOWN | empty | `date` (required, today) |
| | Narration/Description | textarea | NOT SHOWN | state it was paid to the broker, e.g. `PREMIUM PAYMENT FOR <REG> THROUGH MPESA REF NO. <ref> PAID ON dd/mm/yyyy hh:mm AM/PM.`; **do not** enter the insurer receipt no. (money held by the broker) (P3 N) | `narration` |
| Receipt Amount | Amount | number | NOT SHOWN | `0` | `amount` (required) |
| | Exch. Rate | read-only | – | `0` | `exch_rate` |
| | Amount In Words | textarea | – | empty | `amount_words` (computed) |
| Receipt No. And Other References | Receipt Number | read-only | – | `RE####`, assigned at entry (not date order: RE1407 is dated 02/11) | `name` (`RE`+4 digits ✓) |
| | Payment Mode + `Search` | lookup | NOT SHOWN | same PYM list (`CASH / PYM1` highlighted at 41:29) | `payment_mode_id` |
| | Cash/Chq No./Mpesa/EFT Code | text | – | printed as `REF. NO.` in the Receipts List | `mode_ref` |
| | Name of Institution e.g. Bank | text | – | the **customer's** bank/institution; optional (N) | `institution` |
| General ledger Account Details | GL Account Name | native `<select>` | NOT SHOWN | 8 options in this order: `-Select GL Account-`, `Banks Control`, `EQUITY MAIN`, `NCBA - Commissions`, `NCBA - Premiums`, `NCBA FLOAT` (no hyphen: **PRD's `NCBA - FLOAT` is wrong**), `NCBA MAIN`, `Petty Cash`. Alphabetical, never defaulted on screen; nothing was chosen | `journal_id` (bank/cash journals `NCBA - Premiums`, `NCBA MAIN`, `NCBA - Commissions`, `EQUITY MAIN`, `NCBA FLOAT`, `Petty Cash`; **defaults by type**: client/excess → `NCBAP`, else `NCBAM`; `Banks Control` is an account, not a journal) |
| | GL Account Ref. | read-only | – | empty (no code ever shown) | GAP |
| (right box) | Passed By / Approved By | read-only | – | blank | `passed_by` / `approved_by` |
| (right box) | ☐ Show Current Account Balance | checkbox | – | off | `show_balance` (+ `client_balance`) |
| (right box) | ☑ Show Allocation Breakdown | checkbox | – | **on by default in view mode**; both greyed in Add mode | `show_allocation` (default on) |

**Control** Row 1 `Add │ Edit │ Save │ Delete │ Cancel Receipt │ Allocate │ Preview │ Cancel`; Row 2 `Approve Txn. │ Send SMS │ Email Receipt │ Import Receipts from Ms.Excel │ Close`; `Search(Receipt No.)` + `Search`.
States: **browse** (inputs grey with blue text) = Add, Edit, Delete, Cancel Receipt, Allocate, Preview, Approve Txn., Send SMS, Email Receipt, Import…, Close, Search on; Save, Cancel off. **After `Add`** = only Save, Cancel, Close on, all document actions and the two checkboxes grey; defaults `From a Client`, Branch `Head Office`, Amount `0`, Exch. Rate `0` (read-only).
Odoo buttons: `Mark Passed`, `Allocate`, `Send SMS` (sms composer), `Email Receipt` (template `Receipt Email`), `Cancel Receipt`, `Approve Txn.`; `Import Receipts from Ms.Excel` = menu `Accounting ▸ Import Receipts from Ms.Excel` (wizard accepts Excel/CSV: date, client code/name, amount, mode, ref, narration, institution); **`Preview` (a printable receipt) = GAP: no receipt report exists**.
**Allocation** (narrated, screen NOT SHOWN, P3 42:47–43:26 N): after Save → `Allocate` → choose client (`Search`) → `Load Transaction` → tick the debit(s) the money was paid for → `Allocate`. Grid columns, partial and over-allocation: NOT SHOWN. Odoo: wizard `broker.allocate.wizard` (`Load Transactions` fills oldest-first; editable *Allocate* amount per open item; blocks over-allocation); applies exact partial reconciliations on approval.
Example (N, P3 38:19): cover debited 48,000, client pays 20,000: allocated → outstanding **28,000** (the transcript's "8,000" is an error **A**); not allocated → still 48,000. Rule: allocate **every** receipt and payment, also for insurer-direct payments (BR-14/BR-22, P3 43:41 N).

#### 3.3.3 Chart of Accounts (`Accounting ▸ Chart of Accounts` = edit screen, NOT SHOWN; printed via `Reports ▸ Accounting Reports ▸ Chart of Accounts`, P6 01:15:32–01:15:46)

No parameter form (opens directly). Heading `CHART OF ACCOUNTS`, right `Date Printed : 26/11/2026`, `Page 1 of 3` (pages 2–3 NOT SHOWN). Group heading (`11  FIXED ASSETS`), red header `NUMBER │ DESCRIPTION │ TYPE │ CURRENCY │ STATUS`, rows numbered continuously 1–43 across groups. `TYPE`: `Ledger Account`, `Cash Book` (bank accounts), `Petty Cash Account`. `CURRENCY` always `KSHS`, `STATUS` always `ACTIVE`. Page 1 (P6 §2.3):

| Group | Accounts (NUMBER description [type if not Ledger Account]) |
|---|---|
| 11 FIXED ASSETS | 11010 Motors Vehicle · 11020 Furniture & Fittings · 11030 Office Equipments · 11035 Software · 11036 Impairment - Untangible Assets · 11040 Buildings · 11050 Computer & Accessories · 11060 Telephone Equipments · 11061 Accumulated depreciation - computers · 11062 Accumulated depreciation - Furniture |
| 12 CURRENT ASSETS | 12010 Trade Debtors · 12011 Trade receivables - Miscellaneous debtors · 12012 Trade receivables - Commissions · 12013 Trade receivables - Administration fees · 12020 Sundry Debtors · 12025 Receivables - Administration fees · **12030 NCBA - Premiums [Cash Book]** · **12032 NCBA - Commissions [Cash Book]** · 12040 Withholding Tax · 12045 Investments / Treasury Bonds · 12050 Staff Debtors · **12060 Petty Cash [Petty Cash Account]** · 12090 Investments · 12100 Cash - Office Float · 12110 Deposit · 12120 Staff Loan · **12123 NCBA FLOAT [Cash Book]** · **12124 NCBA MAIN [Cash Book]** · **12125 EQUITY  MAIN [Cash Book]** (two spaces) · 12130 Accrued Interest · **12140 Banks Control [Cash Book]** · 12410 Prepayments · 12430 Outstanding Income · 12440 Security Deposit · 12450 Accrued Income (lookup spells `Accured Income`) · 12500 Premium Financing · 12600 VAT Receivable |
| 14 CURRENT LIABILITIES | 12014 Miscellaneous Credits (12xxx code listed under group 14) · 14010 Trade Creditors · 14011 Sundry Creditors · 14019 OTHER CREDITORS - <first name> (a person's name is embedded in the account name) · 14020 Other Creditors · 14021 Fund Accounts |
| seen only in the Account Breakdown lookup | 14130 Accruals · 21011 Administration Fees (income) · 22090 Advertising (expense); list continues NOT SHOWN. Pattern (I): first digit 1 = balance sheet, 2 = income/expense; no group 13; groups 15–19 and 2x–5x NOT SHOWN |

Odoo: native chart (`l10n_ke`) plus five seeded accounts with **different 6-digit codes** (`210700` Premiums Clearing - Insurers, `400910` Commission Income, `400920` Policy / Admin Fees Income, `112000` Withholding Tax Advance on Sales, `120010` Banks Control) and six journals named as the Birthmark bank accounts. No mapping from the broker's 5-digit codes exists yet (§7 G-28).

#### 3.3.4 Account Breakdown (`Reports ▸ Accounting Reports ▸ Account Ledgers (Breakdown)`; P6 01:16:10–01:17:10)

Purpose: transaction-level ledger of **one GL account** over a period (the P&L drill-down; directors review expense lines, N). Title `Account Breakdown`.

| Panel | Birthmark label | Type | Mandatory? | Example / options | Odoo equivalent (native General Ledger) |
|---|---|---|---|---|---|
| Select Branch And Account Name | Branch + `Search` | read-only + popup | not marked | `All Branches` | no branch filter (analytic not set up): GAP |
| | Account + `Search` | read-only + popup `Enter Name to Search` (grid `CODE │ Name │ Others │ Select`, alphabetical: 14130 Accruals, 12130 Accrued Interest, 11061 Accumulated depreciation - computers, 11062 …Furniture, 12450 Accured Income, 21011 Administration Fees, 22090 Advertising…) | needed to load | `Accumulated depreciation - computers` | Account filter |
| | ☐ Show Figures in Foreign Curency [sic] | checkbox, disabled | – | off | multi-currency option |
| Branch and Account Codes | Code | read-only | – | `11061` | – |
| | Type | dropdown | – | `-All Transactions-` (other values NOT SHOWN) | journal filter |
| | Currency | read-only, red | – | `Kenya Shillings` | – |
| Date Range | Date From | text + calendar | – | default `01/11/2026`, set to `01/07/2026` | date range |
| | Date To | text + calendar | – | `30/11/2026` (**month end, although today is 26/11**) | date range |
| Control | `Load Data` (grid on screen), `Preview` (PDF, layout NOT SHOWN), `Close Screen` | | | | report view + PDF export |

Result grid `TRANSNO. │ DATE │ DEBIT │ CREDIT │ BALANCE │ NARRATION │ ENTRYTYPE │ TYPE │ [Open]`; red rows = system B/F and C/D, blue rows = transactions; credits negative; `Open` opens the journal (target NOT SHOWN). Sample (account 11061, 01/07–30/11/2026) **A**:

| TRANSNO. | DATE | DEBIT | CREDIT | BALANCE | NARRATION | ENTRYTYPE | TYPE |
|---|---|---|---|---|---|---|---|
| `.` | 01/07/2026 | 0.00 | 0.00 | −550,289.34 | Balance B/F | BF | |
| JV751 | 31/07/2026 | 0.00 | −5,190.06 | −555,479.40 | DEPRECIATION ON OFFICE MACHINES - JULY 2026 | GLJV | GA |
| JV762 | 31/08/2026 | 0.00 | −5,190.06 | −560,669.46 | … AUGUST 2026 | GLJV | GA |
| JV780 | 30/09/2026 | 0.00 | −5,190.06 | −565,859.52 | … SEPTEMBER 2026 | GLJV | GA |
| `..` | 01/07/2026 | 0.00 | −15,570.18 | −565,859.52 | Balance C/D | BD | |

3 × 5,190.06 = 15,570.18 = C/D credit; the C/D row is dated with **Date From**, carries the period movement in Credit and the closing balance in Balance. No Oct/Nov depreciation JV yet (not posted by 26/11).

#### 3.3.5 Final Accounts form (`Reports ▸ Accounting Reports ▸ Final Accounts (TB, PLA & Balance Sheet)`; P6 01:19:21–01:20:33)

One form drives three reports; **no output was ever shown**.

| Section | Birthmark label | Type | Example / options | Odoo equivalent |
|---|---|---|---|---|
| Select Report To View | `Trial Balance` (default) / `Profit And Loss Account` / `Balance Sheet` | radio | cycled in the demo, other values unchanged | three native menus (`Final Accounts: Trial Balance / Profit And Loss / Balance Sheet`) |
| Branch | Name + `Search`, Code | read-only | `All Branches` / `ALL` | no branch filter |
| Report Mode | `Year To Date (YTD - From First Day of the Financial Year)` (default) / `Period Activity (Report Only on Transactions within the Dates)` | radio | – | native reports use a date range (YTD = from 1 Jan) |
| Financial Year | Select Financial Year | dropdown | `2026` | native fiscal year |
| Date Range | Date From | read-only (derived from the year, I) | `01/01/2026` | – |
| | Date To | editable | `26/11/2026` (today) | – |
| Control | `View Report`, `Close` | | | |

Presenter (N): month-end key accounts; figures exported to Excel for directors; payroll figures flow into the income statement and trial balance.

#### 3.3.6 Premium Remittance (Birthmark has screens `Premium Remittance ▸ Verify Receipts Allocations / Remittance Schedules / Remittance Schedule Transactions` that were **never opened**)

The only remittance artefact seen is the broker's manual Excel sheet (§4.14, rules §5 R12–R14). `Payments ▸ Schedule No` and the Receipts List display options `Showing Earnings And Payable Amounts (Summary)` and `Showing List Of Policies Payable Per Insurer` are probably Birthmark's built-in version (I, never run). Odoo: `broker.remittance.schedule` (insurer, date, lines loaded from client-paid insurer debit notes; `Clear Schedule` pays the insurer per line from the Premium journal and moves retained commission Premium → Main by journal entry); fields §4.14.

---

### 3.4 Claims Mgt. and Medical Fund Mgt.

Only the drop-down menus were shown (§2.3, §2.5). **No claim or fund screen, field or report was demonstrated.** Odoo has placeholders only. Discovery is pending: do not invent fields. (Claims List / Schedules and Claim Ratios Report "are used mainly by the insurance-technical person", P5 01:14:55 N.)

### 3.5 WageNet(Payroll)

#### 3.5.1 Staff Member Details (`WageNet ▸ Staff Members`; P6 01:23:39–01:23:51, opened empty, read-only, no example data)

Top buttons `Staff Details │ Staff Other Details │ Staff Search │ Close Screen` (`Staff Other Details` content NOT SHOWN). Odoo: Employees (`hr.employee`); native field names below are **I** (not verified in this repo; `l10n_ke_hr_payroll` is a dependency).

| Section | Birthmark label | Type | Odoo (native / I) |
|---|---|---|---|
| Personal Info. | Staff No. | text, grey until Add | `hr.employee.registration_number` / barcode |
| | Surname, Other Names | text | `name` (split lost) |
| | Fullname, Initials | text (derived, I) | `name` |
| Gender / … (heading illegible) | Gender | radio Male/Female | `gender` |
| | Date of Birth; Age (computed) | date; read-only | `birthday` |
| | Marital Status | dropdown (options NOT SHOWN) | `marital` |
| Contacts | Mobile No.; Personal Email; Official Email | text | `mobile_phone`, `private_email`, `work_email` |
| Next of Kin | Name of Kin; Relationship; Mobile/Tel No.; Email (Kin) | text | `emergency_contact`, `emergency_phone` (relationship/email GAP) |
| Identification Numbers | ID No.; P. Port No.; KRA PIN; NSSF No.; SHIF No. | text | `identification_id`, `passport_id`, `l10n_ke_kra_pin`, `l10n_ke_nssf_number`, `l10n_ke_shif_number` (verify after install) |
| Other Details | Education Background; Past Work Experience-; DMS File No. | textarea, textarea, text | resume lines / `certificate`; DMS link GAP |

Control `Add │ Edit │ Save (disabled) │ Delete │ D.M.S. │ Cancel (disabled) │ Close`, `Search (Code)` + `Search`. No salary fields here (they live in `Standard Salary Figures`, NOT SHOWN).

#### 3.5.2 Payroll Schedule (`WageNet ▸ Monthly Payroll Schedule`; P6 01:24:03–01:24:33; never populated)

| Label | Type | Example | Odoo (`hr.payslip.run` batch, I) |
|---|---|---|---|
| Year | dropdown | `2026` | batch date range |
| Month | dropdown | `JANUARY` (default even though it is November) | batch date range |
| `Load Payroll` (enabled) | button | pulls the month's schedule into the grid | Generate Payslips |
| `Delete Payroll`, `Add/Remove One Staff`, `Review Payroll Figures`, `Approve Payroll`, `Close And Post Payroll`, `Preview` | buttons, disabled until a payroll is loaded (I) | `Close And Post Payroll` posts to the GL (wages in the income statement and trial balance, N) | delete batch / add-remove payslip / compute / confirm / validate + post (`hr_payroll_account`) / print |
| `Close Screen` | button, enabled | | |
| ☐ Show Detailed Schedule | checkbox | off | – |
| Footer `Created By: │ Approved By: │ Payroll Status:` | blank | status values NOT SHOWN | batch state |

Flow (N): select period → load → adjust/review → approve → close; run at month end; last month already loaded. **The PRD's "print cheques" is a transcription artefact; there is no `Print Cheque` on this screen.** Statutory rules (PAYE bands, NSSF tiers, SHIF %, housing levy), `Payroll Settings`, `Standard Salary Figures`, `Salary Advances`, `Annual Payroll Schedule`, `Payroll Reports`: NOT SHOWN.

### 3.6 Document Mgt.(DMS), CRM System, Business Dev., Resources

Menu only (§2.8–2.10, §2.12). No screen, field or report was opened. Related field-level facts: policies and clients carry an `EF####` / file number and a `DMS-Files` tab; `Registered Mails` is a client tab; `Open D.M.S.` / `Open C.R.M.` are buttons on Policy Transactions; Staff has `DMS File No.`.

### 3.7 System Admin (PRD only)

`Company Information`, `Company Branches`, `System Users`, `Secure Passwords Options` were never opened in the six parts. Odoo mapping in §2.11.

---
## 4. Reports catalogue

All broker list reports in Odoo are produced by **one wizard**, `broker.report.wizard` (file `models/broker_report_wizard.py`), which builds a preformatted dict (title, subtitle, headers, groups of rows with optional subtotal, totals) and prints it with the generic QWeb template `report_broker_generic`. Menu entries only preset `report_type`. Documents (Invoice, Risk Note, Debit Note) use `broker.printing.wizard` + template `report_broker_document`; the payment voucher uses `report_payment_voucher`. Wizard fields (**CODE**): `report_type`, `search_by` (all/branch/client/insurer/department/group_agent/policy_class/policy_category), `partner_id`, `insurer_id`, `branch_id`, `policy_class_id`, `date_from` (default first of current month), `date_to` (default today), `display_option` (just_list + 8 group-bys), `balances_to_show` (single choice, default debit), `statement_format`, `insurer_scope` (one/all), `show_policy_count_per_class`.
Differences common to all list reports (not repeated below): Birthmark has one dedicated parameter form per report and an in-app viewer (§1.10); the Odoo wizard is a single shared form; Odoo defaults `Date To` to today whereas Birthmark defaults to month end (30/11/2026) except Receipts List (see conflict note in §4.5) and the IRA forms (full calendar year).

### 4.1 INVOICE (client's money document; P2 26:24–27:12, 27:18)

Parameters: Printing Options with `Invoice`, `Client's Copy`, `Show Copy Name` ticked (§3.2.10). Preview `1 of 1`.
Layout (boxed table), reference `CIC/MPC 3697`:

| Block | Content |
|---|---|
| Letterhead | §1.11. Title `INVOICE` (left) and the transaction ref `CIC/MPC 3697` (right, bold). |
| ACCOUNT | ClientID `F0011`, client name, `P.O. BOX … - 00100`, `NAIROBI`, **`EMAIL : <mobile number>`** (Birthmark label bug: the EMAIL label holds the phone number on the Invoice). Right: `DATE 25/03/2026` (transaction date, 6 days before inception), `POLICY NO. 01/070/1/001813/2022/03`, `OUR REF 102/MPC/2022/03/97`, `TYPE RENEWAL`, `MOBILE : <masked>`. |
| INSURED | name; `OCCUPATION : INSURANCE CONSULTANT`; right `P.I.N. NO. A00588****S`, `ID NO : 2420****`. |
| RISK COVERED | `MOTOR PRIVATE - COMP.`; right `POLICY PERIOD : 31/03/2026 TO 30/03/2027`. |
| VEHICLE(S) INSURED | `REG NO. │ MAKE │ MODEL │ CHASIS NO. │ ENGINE NO. │ C.C. │ YEAR │ SEATS │ TONS │ VALUE` → `KDA 514J │ TOYOTA │ VITZ │ KSP130-2091114 (wraps) │ 1KR-1414231 │ 990 │ 2013 │ 5 │ 275 │ 680,000.00` |
| PREMIUM COMPUTATION | red `CLIENT'S COPY` (from Show Copy Name); `Basic Premium 48,300.00` (blue) · `Stamp Duty 0.00` · `Training Levy (0.2%) 97.00` · `P.H.C.F. (0.25%) 121.00` (underlined) · **`Total Premium From Client 48,518.00`** (blue bold, double underline) · italic `Premium Figures in KSHS (Kenya Shillings)` |
| INSURER | `CIC GENERAL INS. CO. LTD` |
| Footer | `PREPARED BY : F.K.` · `Head Office` · `Authorised By :` + round blue stamp; centred `Accounts Due on Demand.`; page bottom `Regulated by the Insurance Regulatory Authority (I.R.A.)` |

Not on the invoice: bank details, due date, separate invoice number, VAT lines. Bank details must be addable (narration 27:03–28:19 N; probably through `Invoice Details`, never opened).
**Odoo**: `report_broker_document` with `report_type = invoice`. Column/line gaps: (1) no bank details / `Invoice Details` block (BR-19; Med, §7 G-17); (2) `show_terms` stays `show` for invoices so Limits/Clauses print (should be forced off); (3) title is centred and the ref is in the right block (cosmetic); (4) `CLIENT'S COPY` printed under the title and again in the premium heading (Birthmark: only in the premium box); (5) `TYPE` prints `RENEWAL BUSINESS` (Birthmark `RENEWAL`); (6) EMAIL shows the e-mail (do **not** copy Birthmark's phone-in-EMAIL bug); (7) extra line `Total Sum Insured`; (8) stamp is a dashed text box, no logo; (9) the Birthmark `Prepared By` prints a short staff name and branch: Odoo prints `passed_by` and branch ✓.

### 4.2 RISK NOTE (insurer-facing; P2 28:42–29:48; P3 30:00–32:30)

Parameters: Printing Options `Risk Note` (copies greyed, premium breakdown forced). Title `RISK NOTE` centred (no ref in the title). Rows:
1 **ACCOUNT** as the invoice but `MOBILE : <masked>` and `EMAIL : <real e-mail>`; right `DATE 25/03/2026`, **`Risk Note No CIC/MPC 3697`**, `POLICY NO.`, `OUR REF`, `TYPE RENEWAL`. 2 **INSURED**. 3 **RISK COVERED** + policy period. 4 **COVER SUMMARY** `Indemnity against loss of or damage to and legal liability to third parties arising out the use of sp[…] motor vehicles, owned and or operated by the insured and/or on their behalf.` (typo "out the use" is data). 5 **VEHICLE(S) INSURED** (same 10 columns/row). 6 **LIMITS OF COVER** bullets without amounts: Third Party Property Damage; Third Party Bodily Injury; Passenger Liability (a) Any One Passenger (b) Any One Event; Authorised Repair; Medical Expenses; Towing Charges; Windscreen; Radio Cassette. 7 **EXCESS LIMITS** (no amounts): Own Damage; Theft with tracking device; Theft With Anti-Theft Device; Theft Without Anti-Theft Device; Third Party Property Damage; Young and Inexperienced Drivers. 8 **SPECIAL CLAUSES** `inclusive of excess protector`, `inclusive of PVT`. 9 **PREMIUM COMPUTATION** `Basic Premium 48,300.00 / Stamp Duty 0.00 / Training Levy (0.2%) 97.00 / P.H.C.F. (0.25%) 121.00 / Total Premium Due From Client 48,518.00` + `Premium Figures in KSHS (Kenya Shillings)` (**"Due From"**, the invoice says "From"). 10 **INSURER**. Footer as invoice. No EXCLUSIONS block, no commission or net premium, no sum insured other than vehicle VALUE. Viewer shows `1 of 1` (one long page; PRD's "2 pp." is wrong).
Arithmetic **A**: 48,300 + 0 + 97 + 121 = 48,518.00 (0.2 % × 48,300 = 96.60 → 97; 0.25 % = 120.75 → 121).
**Odoo**: same template, `report_type = risk_note`; prints `Risk Note No`, `Total Premium Due From Client` ✓. Gaps: terms print **after** the vehicle table in heading order (Birthmark prints COVER SUMMARY before the vehicle table, the other headings after); vehicle `chasis` wraps naturally; unknown Birthmark order of other terms.

### 4.3 DEBIT NOTE (never previewed in the video)

Option exists (default report in Printing Options, P2 25:12) but its layout, `File Copy` layout, `Preview Insured Items Only`, `Preview Policy Terms Only` and `Send … on Email` output are **NOT SHOWN**. Odoo prints the same template with title `DEBIT NOTE` and `REF. NO.`; an accounting-style debit note is also the posted `account.move` (journal `BDN`). Needs a sample from the broker before sign-off.

### 4.4 Client account transactions listing (on screen, not a printout)

See §3.2.1 (columns, test vectors, `Open`). Odoo: client form button *Client Account Transactions Listing* → `broker.report.wizard(report_type=client_statement)`; title `CLIENT ACCOUNT TRANSACTIONS LISTING`, columns `REF NO. │ DATE │ NARRATION │ DEBIT │ CREDIT │ BALANCE │ TYPE`, BF row, running balance, no totals ✓ (matches Birthmark's no-totals). Gaps in §7 G-08, G-45.

### 4.5 RECEIPTS LIST (`Reports ▸ Accounting Reports ▸ Receipts List`; P4 54:41–58:00; P5 01:01:22)

**Parameter form** (red heading `Receipts List`):

| Section | Label | Type | Options / value | Odoo wizard field |
|---|---|---|---|---|
| Search Options | `All Receipts / Branch / Client / Insurer` | radio | `All Receipts` | `search_by` (Odoo offers 8 values; only **client** and **branch** are filtered; **insurer is ignored**) |
| Name/Code | Name (read-only + `Search`), Code | grey | `Show All` / `ALL` | `partner_id`, `branch_id` |
| Date Range | Date From | date | `01/11/2026` | `date_from` |
| | Date To | date | `30/11/2026` on first display (P4 54:41), edited to `25/11/2026`; P5 01:01:30 shows `25/11/2026` after the earlier run. **Conflict**: P4 (fresh form) wins for the default: month end | `date_to` (today) |
| Report Display Options | `Just A List` (default) / `Receipts List - Showing Allocation Totals` / `…Showing Earnings And Payable Amounts` / `…Showing Earnings And Payable Amounts Summary` / `…Showing List Of Policies Payable Per Insurer` | radio | only the default was run | **GAP**: not implemented |
| (own box) | ☐ Show Clients' Receipts Only | checkbox, disabled with `Just A List` | – | GAP |
| Control | `View Receipts List`, `Close` (turns red `Processing...`) | | | `View Report` |

**Output** (7 pages, `Page n of 7`): title block `RECEIPTS LIST` / blue `SEARCH BY - ALL RECEIPTS` / `01/11/2026  To  25/11/2026`; blue section headings `CLIENTS' RECEIPTS`, `COMMISSIONS RECEIPTS`, `MISCELLANEOUS RECEIPTS`, each repeating the header row and red `Figures in KSHS (Kenya Shillings )`. Columns: (unlabelled row no.) `DATE │ CLIENT ID │ NAME │ RCPT NO. │ MODE OF PAYMENT │ REF. NO. │ NARRATION │ ACCOUNT │ RECEIPT AMOUNT │ ACCOUNT BALANCE │ PASSED BY`. Rows numbered continuously across sections (1–52, 53–58, 59–60), sorted by **receipt date ascending** (not by number), each section ends with red bold `SUB TOTAL` under RECEIPT AMOUNT, **no grand total** seen (page 7 unseen). `PASSED BY` = the logged-in user on every row. Negative balances in brackets `(84.00)`. **`ACCOUNT BALANCE` is the client's outstanding ledger balance at report time (same value repeated for the same client**: G0029 `6,589.00` on RE1321 and RE1337; K0005 `57,444.00` on RE1404/1405) (I).

Sample rows (individuals as initials; narration `PREMIUM PAYMENT FOR <REG> THROUGH MPESA REF NO. <ref> PAID ON dd/mm/yyyy hh:mm AM/PM.`; ACCOUNT `NCBA - Premiums`):

| # | Date | Client ID | Name | Rcpt | Mode | Ref | Amount | Balance |
|---|---|---|---|---|---|---|---|---|
| 1 | 02/11/2026 | J0171 | J.W.N. | RE1320 | MPESA | UK2RP0QDUX | 20,000.00 | 0.00 |
| 2 | 02/11/2026 | G0029 | G.K.K. | RE1321 | MPESA | UK22Y0NG2G | 6,569.00 | 6,589.00 |
| 3 | 02/11/2026 | W0008 | W.W.N. | RE1407 | MPESA | UJV2K0W6LE | 24,000.00 | 0.45 |
| 4 | 03/11/2026 | P0050 | P.M.K. | RE1322 | MPESA | UK3DH0FX11 | 25,000.00 | 43,306.00 |
| 15 | 06/11/2026 | T0019 | T.C.K. | RE1333 | EFT | FTC26310GCHXP | 20,000.00 | 47,750.00 |
| 16 | 06/11/2026 | A0027 | AFRICA WINTER SAFARIS LIMITED | RE1334 | EFT | FTX26310JCWRX | 17,117.00 | 1,082,407.00 |
| 17 | 06/11/2026 | J0004 | J.N.M.K. | RE1335 | CHEQUE | 101309 | 93,293.00 | 678,813.37 |
| 19 | 09/11/2026 | T0028 | THAYU GARDENS RESIDENTS' ASSOCIATION NGONG | RE1338 | CHEQUE | 395 | 20,000.00 | 637,409.00 |
| 24 | 11/11/2026 | G0038 | GEOTRONICS ENGINEERING LTD | RE1343 | CHEQUE | 1908 | 111,500.00 | 112,294.00 |
| 33 | 16/11/2026 | G0003 | G.W.K. | RE1401 | EFT | FTC26318OBKHJ | 29,385.00 | 1,446,721.72 |
| 52 | 25/11/2026 | K0041 | KENNEDY O. ODODA/LIN-CAP CREDIT LTD | RE1430 | MPESA | UKPOE3VFP3 | 10,847.00 | 0.00 |
| | | | **SUB TOTAL (Clients' Receipts, 52 rows)** | | | | **779,465.00** | (rows 26–32, 39–47 never on screen: not re-addable) |

Commissions Receipts (Name = insurer, no Client ID; narration `<INSURER> - COMMISSION RECEIPT`) **A**:

| # | Date | Insurer | Rcpt | Mode | Ref | ACCOUNT | Amount |
|---|---|---|---|---|---|---|---|
| 53 | 06/11 | DEFINITE ASSURANCE CO. LTD | RE1336 | EFT | FT263108TFBF | **NCBA - Premiums** (anomaly) | 1,389.00 |
| 54 | 17/11 | DEFINITE ASSURANCE CO. LTD | RE1410 | EFT | FT263217ND4W | NCBA MAIN | 1,389.00 |
| 55 | 18/11 | APA INSURANCE CO. LTD | RE1411 | EFT | FTX26322MBXYZ | NCBA MAIN | 2,437.00 |
| 56 | 18/11 | DIRECTLINE ASSURANCE CO. LTD. | RE1412 | EFT | FT26322W311K | NCBA MAIN | 6,888.00 |
| 57 | 20/11 | CIC GENERAL INS. CO. LTD | RE1419 | EFT | FT26324SFJYL | NCBA MAIN | 128,732.60 |
| 58 | 25/11 | MADISON INSURANCE COMPANY LTD. | RE1431 | EFT | FTB261124UIDM | NCBA MAIN | 28,952.00 |
| | | | | | | **SUB TOTAL** | **169,787.60** ✓ (1,389 + 1,389 + 2,437 + 6,888 + 128,732.60 + 28,952) |

Miscellaneous Receipts: 59 `19/11` `Miscellaneous Credits` RE1417 MPESA UKJH62USTI `PREMIUMS FOR [person] PAID THROUGH MPESA REF NO. UKJH62USTI` NCBA - Premiums 3,565.00; 60 `24/11` `Pension Income` RE1429 CHEQUE 035453 `PENSION INCOME - GA LIFE` NCBA MAIN 23,466.00; **SUB TOTAL 27,031.00** ✓. `NCBA - Commissions` is never used (0 rows). Receipt numbers are not date-monotonic (RE1407 dated 02/11 sits between RE1321 and RE1322; gap RE1345–RE1400).
**Odoo** (`_receipts_list`): same 11 headers, the three section titles, subtotal row, date ascending, `PASSED BY` ✓. Gaps: `ACCOUNT BALANCE` prints a *running sum of the receipts listed for that client* (not the ledger balance) (**High**); no row numbers; narration cut at 60 characters; only approved receipts; five Report Display Options and `Show Clients' Receipts Only` missing; Insurer search ignored; section mapping: commission+insurer types → COMMISSIONS, other+fund → MISCELLANEOUS (Birthmark's rule NOT SHOWN); no grand total (Birthmark also none).

### 4.6 PAYMENTS LIST (`Reports ▸ Accounting Reports ▸ Payments List`; P6 01:17:16–01:18:51)

**Parameter form**: `Search Options` radios `All Payments` (default) / `Branch` / `Insurer`; `Name`/`Code` (`Show All` / `ALL`, Search disabled while All); `Date From 01/11/2026`, `Date To 30/11/2026`; `Report Display Options` `Just A List` (default) / `Premium Payments Showing Allocation Totals` / `Premium Payments Showing Earnings` (the last two never run); `View Payments List`, `Close`. Odoo: `search_by = insurer` only filters (branch ignored); display options GAP.
**Output** `PAYMENTS LIST / SEARCH BY - ALL PAYMENTS / 01/11/2026 To 30/11/2026`, 3 pages; blue section `DIRECT PAYMENTS` + red `Figures in KSHS (Kenya Shillings )`; columns `DATE │ PAID FROM │ PAID TO │ PAYMENT NUMBER │ NARRATION │ BRANCH │ INS. REF. │ REF NO │ AMOUNT`; rows numbered 1–24, sorted by date ascending; `PAID FROM` = the client (payer), `PAID TO` = insurer short code (`CIC`, `SANLAM`, `MD` (Madison?), `UAP`); `BRANCH` = `Head Office` on all rows; `INS. REF.` blank on all rows; red `SUB TOTAL 1,115,533.00`; footer `Page n of 3`. `REF NO` wraps the M-Pesa/bank reference. Narration template as §3.3.1; mode wording `MPESA`, `IPF`, `CHQ NO. 965 BANKED ON 02/10/2026`; some rows `TENDER BOND FOR <entity>`. All 24 rows (initials; PAID TO insurer; **A** sum = 1,115,533.00):

| # | Date | Paid from | To | Payment no. | Amount | | # | Date | Paid from | To | Payment no. | Amount |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 04/11 | DELIGHT PROMOTIONS LTD (via IPF) | CIC | PA7619 | 242,084.00 | | 13 | 12/11 | S.W.G. | MD | PA7631 | 95,054.00 |
| 2 | 05/11 | E.L.A. / Cooperative Bank | CIC | PA7620 | 28,371.00 | | 14 | 16/11 | K.M. | CIC | PA7636 | 30,000.00 |
| 3 | 05/11 | E.L.A. / Cooperative Bank | CIC | PA7621 | 30,000.00 | | 15 | 16/11 | M.M.N. | CIC | PA7635 | 40,000.00 |
| 4 | 05/11 | C.N.M. & C.W.W. | SANLAM | PA7622 | 100,000.00 | | 16 | 17/11 | JOSMIS SUPPLIERS LTD | SANLAM | PA7637 | 29,834.00 |
| 5 | 06/11 | THIKA MOTOR DEALERS (K) LTD (tender bond) | MD | PA7623 | 3,014.00 | | 17 | 18/11 | J.W.W. / Equity Bank | MD | PA7638 | 50,000.00 |
| 6 | 06/11 | B.M.K. | MD | PA7626 | 55,000.00 | | 18 | 18/11 | J.W.W. / Equity Bank | MD | PA7639 | 50,000.00 (first digit hard to read; consistent with total) |
| 7 | 06/11 | OLCHANI HOUSE LTD | MD | PA7624 | 35,409.00 | | 19 | 19/11 | A.G.G. (KDK 119E) | SANLAM | **PA7642** | 50,000.00 |
| 8 | 06/11 | B.M.K. | MD | PA7625 | 50,000.00 | | 20 | 23/11 | L.M.M. (cheque 965) | MD | PA7655 | 35,554.00 |
| 9 | 11/11 | E.L.A. / Cooperative Bank | CIC | PA7627 | 30,000.00 | | 21 | 23/11 | J.B.K. & L.W.W. / NCBA Bank | MD | PA7657 | 35,000.00 |
| 10 | 11/11 | E.L.A. / Cooperative Bank | CIC | PA7628 | 30,000.00 | | 22 | 23/11 | K.K.K. | MD | PA7656 | 20,000.00 |
| 11 | 12/11 | THIKA MOTOR DEALERS (K) LTD (tender bond) | MD | PA7629 | 3,014.00 | | 23 | 24/11 | J.M.C. / NCBA | MD | PA7658 | 50,185.00 |
| 12 | 12/11 | THIKA MOTOR DEALERS (K) LTD (tender bond) | MD | PA7630 | 3,014.00 | | 24 | 29/11 | P.G.K.M. | UAP | PA7168 | 20,000.00 |

By insurer **A**: CIC (rows 1,2,3,9,10,14,15) 430,455.00; SANLAM (4,16,19) 179,834.00; MD (5–8,11–13,17,18,20–23) 485,244.00; UAP 20,000.00 = 1,115,533.00. Data anomalies (do not "fix"): row 24 dated 29/11/2026 (after the run date 26/11), number PA7168 out of sequence and `PAID ON 29/11/25`; rows 9–10 remit premiums paid 28/08 and 28/09; row 18's insurer receipt text says year 2025. System therefore allows forward/back dating and out-of-order numbers (OQ).
**Odoo** (`_payments_list`): same nine headers; gaps (**High**): `PAID FROM` prints branch/company name and `PAID TO` the partner (for a `direct` payment the partner is the client, so both columns are wrong; insurer should be `PAID TO`); `INS. REF.` prints the insurer's **name** instead of a reference; narration cut at 60 chars and lacks the insurer receipt no./date (stored in separate fields); no SUB TOTAL; sections by payment type (Birthmark: one `DIRECT PAYMENTS` section); cleared remittance schedules are appended as `DIRECT PAYMENTS` rows; numbers print `PAY####`.

### 4.7 INSURER STATEMENT: Summarized (`Reports ▸ Insurers Reports ▸ Insurer Statement …`; P5 01:03:10–01:04:30)

**Parameter form** `Insurer Statement` (the same form is shown for the 3 menu variants `(Transactions List)`, `(As Per Allocation)`, `(Detailed)`; which variant maps to which output was not demonstrated):

| Section | Label | Type | Options / example | Odoo field |
|---|---|---|---|---|
| (top row) | `One Insurer / All Insurers / Select Insurers` | radio | `One Insurer` | `insurer_scope` (**one/all only**; `Select Insurers` GAP) |
| Insurer's Name | Name + code + `Search` | grey name, narrow code box, button | `APA INSURANCE CO. LTD` / `CR-0035`; lookup `Enter Name to Search` (`Code │ Name`) | `insurer_id` |
| Balances To Show (Applicable for All Insurers Option) | `Zero Balances`, `Debit Balances`, `Credit Balances` | three **checkboxes**, disabled while `One Insurer` | – | `balances_to_show` (single choice, default debit: GAP) |
| Date Range | Date From / Date To | date | `01/11/2026` / `30/11/2026` | `date_from` / `date_to` |
| Statement Format | `View Summarized Statement` / `View Detailed Statement` | radio | summarized default | `statement_format` |
| Control | `View Statement(s)` (red `Processing...`), `Close` | | | |

**Output**: letterhead; left rounded box `A/C NO. CR-0035 / APA INSURANCE CO. LTD / P.O. BOX / mombasa [sic] / TEL: FAX: / Email`; right (blue) `From 01/11/2026 To 30/11/2026` + `Kenya Shillings`. Columns (right-aligned numerics): `DATE │ REFRENCE [sic] │ NAME │ DESCRIPTION │ POLICY NO. │ GROSS AMOUNT │ ADMIN. FEES │ NETT. COMM. │ NETT AMOUNT │ BALANCE`. Sign convention: **what the broker owes the insurer is negative**; credit notes positive; a commission receipt from the insurer is negative here; commission netted per DN (Nett comm. positive on DN, negative on CN).

| Date | Refrence | Name | Description | Policy no. | Gross | Nett comm. | Nett amount | Balance |
|---|---|---|---|---|---|---|---|---|
| 01/11 | BFO | | Balance Brought Forward | | (1,971,669.71) | | (1,971,670.00) | (1,971,670.00) |
| 02/11 | APA/MPC 4387 | M.N.W. | MOTOR PRIVATE - COMP. KDJ955V | 30/700/0173390 | (54,645.00) | 5,168.00 | (49,477.00) | (2,021,147.00) |
| 03/11 | APA/MPC 4392 | J.K.G. | … KDE 869L | 30/700/0172275 | (54,243.00) | 5,130.00 | (49,113.00) | (2,070,260.00) |
| 06/11 | APA/MPC 4408 | S.G.R.O. | … KDJ050L | 30/700/0173392 | (62,342.00) | 5,890.00 | (56,452.00) | (2,126,712.00) |
| 06/11 | APA/MPC 997 | S.G.R.O. | CREDIT NOTE Endorsement - KDJ050L | 30/700/0173392 | 14,063.00 | (1,330.00) | 12,733.00 | (2,113,979.00) |
| 09/11 | APA/MPC 998 | S.G.R.O. | CREDIT NOTE Endorsement - KDJ050L | 30/700/0173392 | 4,018.00 | (380.00) | 3,638.00 | (2,110,341.00) |
| 11/11 | APA/MPC 4423 | J.B.W. | … KDR863T | 30/700/0172686 | (60,270.00) | 5,700.00 | (54,570.00) | (2,164,911.00) |
| 12/11 | APA/MPC 4424 | M.N.N. | … KCV032S | (blank) | (65,092.00) | 6,156.00 | (58,936.00) | (2,223,847.00) |
| 18/11 | RE1411 | NCBA MAIN | APA - COMMISSION RECEIPT | | (2,437.00) | | (2,437.00) | (2,226,284.00) |

Totals line (unlabelled): Gross `-2,252,617.71` (minus sign, not brackets) │ Admin `0.00` │ Nett comm. `26,334.00` │ Nett amount `(2,226,284.00)`. **Ageing box** `1-30 Days │ 31-60 Days │ 61-90 Days │ 91-120 Days │ Over120 Days │ AMOUNT DUE` → `(270,985.00) │ (340,645.00) │ (102,920.00) │ -428,318.00 │ -1,083,415.71 │ (2,226,283.71)` (last cell red). Footer `Page 1 of 1` (toolbar `1 of 2`).
Arithmetic **A**: Nett = Gross + Nett comm. per row (−54,645 + 5,168 = −49,477 ✓ … all 7); running balance −1,971,670 − 49,477 = −2,021,147 … = −2,226,284 ✓; Σ Nett comm. = 5,168 + 5,130 + 5,890 − 1,330 − 380 + 5,700 + 6,156 = 26,334 ✓; ageing buckets sum 2,226,283.71 (0.29 below the ledger because the BF row has gross 1,971,669.71 vs nett 1,971,670.00). **The ageing bucket rule cannot be derived** (1-30 = 270,985 equals neither November gross debits 278,511 nor net 254,614).

### 4.8 INSURER STATEMENT: Detailed (P5 01:04:10–01:04:24)

Same header/address box. 17 columns: `DATE │ REFRENCE │ NAME │ DESCRIPTION │ TYPE │ POLICY NO. │ PREMIUM │ S.DUTY │ COMM. │ W/TAX │ ADMIN. │ T/LEVY │ PHCF │ D.PAY. │ PYMNTS. │ OTHERS │ NETT`. Type codes `BF`, `DN`, `CN`, `RE`. `S.DUTY`, `ADMIN.`, `D.PAY.`, `PYMNTS.` empty in this data; the commission receipt amount sits in `OTHERS`. Same 9 lines:

| Ref | Type | Premium | Comm. | W/Tax | T/Levy | PHCF | Nett |
|---|---|---|---|---|---|---|---|
| BFO | BF | | | | | | (1,971,670.00) |
| APA/MPC 4387 | DN | (54,400.00) | 5,440.00 | (272.00) | (109.00) | (136.00) | (49,477.00) |
| APA/MPC 4392 | DN | (54,000.00) | 5,400.00 | (270.00) | (108.00) | (135.00) | (49,113.00) |
| APA/MPC 4408 | DN | (62,000.00) | 6,200.00 | (310.00) | **(152.00)** | **(190.00)** | (56,452.00) |
| APA/MPC 997 | CN | 14,000.00 | (1,400.00) | 70.00 | 28.00 | 35.00 | 12,733.00 |
| APA/MPC 998 | CN | 4,000.00 | (400.00) | 20.00 | 8.00 | 10.00 | 3,638.00 |
| APA/MPC 4423 | DN | (60,000.00) | 6,000.00 | (300.00) | (120.00) | (150.00) | (54,570.00) |
| APA/MPC 4424 | DN | (64,800.00) | 6,480.00 | (324.00) | (130.00) | (162.00) | (58,936.00) |
| RE1411 | RE | | | | | | (2,437.00) (Others) |

**A**: Nett = Premium + Comm + W/Tax + T/Levy + PHCF (−54,400 + 5,440 − 272 − 109 − 136 = −49,477 ✓ all rows). Summarized Gross = Premium + T/Levy + PHCF (+S.Duty): 54,400 + 109 + 136 = 54,645 ✓; Nett comm. = Comm − W/Tax: 5,440 − 272 = 5,168 ✓. Levies per row (0.2 %/0.25 %, half-up): 54,400 → 108.8→109 / 136 ✓; 64,800 → 129.6→130 / 162 ✓; 14,000 → 28 / 35 ✓. **Anomaly**: DN 4408 shows premium 62,000 but levies 152 / 190 = 0.2 %/0.25 % of **76,000** (62,000 + 14,000, the later CN premium), not of 62,000 (124 / 155); gross 62,342 includes them. Cause unknown (manual levy override? Odoo cannot reproduce: levies are computed). Detailed totals/ageing NOT SHOWN.
**Odoo** (`_insurer_statement`): headers for both formats are exactly Birthmark's (typo `REFRENCE` kept), BF row `BF0`, DN/CN/RE/DP/PAY/JV rows from the **payable ledger**, summarized nett = ledger balance of each insurer-bill/credit line, `NETT. COMM.` = commission − WHT for retained-commission insurers, `TOTALS` row, ageing table with the six Birthmark column titles (buckets computed from unreconciled payable lines by age at `date_to`; Birthmark rule unknown), `All Insurers` + balances filter, address block reduced to `A/C NO. <code> <name> | From … To … | Kenya Shillings`. Gaps: no `Select Insurers`, balances as one choice, no P.O. Box/town/tel/fax in the block, BF gross vs nett not split, commission receipts of type **Commission** post to the insurer's *receivable* so they may not appear (the statement reads *payable* lines; only type *From an Insurer* is payable) (verify, §7 G-31), `Transactions List` / `As Per Allocation` variants absent.

### 4.9 PRODUCTION LIST (Debit And Credit Notes List) (`Reports ▸ Production Reports`; P5 01:06:28–01:11:22)

**Parameter form**: `Search Options` 8 radios `All / Branch / Client / Insurer / Department / Group/Agent / Policy Class / Policy Category` (`All`); `Name`/`Code` (`Show All` / `ALL`, Search greyed while All); `Date From` (default `01/11/2026`, entered `23/11/2026`) and `Date To` (`30/11/2026` → `25/11/2026`) with the weekday-only calendar; `Report Display Options` (one group of 9 radios in two rows): `Just A List` / `Group By Transaction Type` / `Group By Clients` / `Group By Insurers` / `Group By Sub Agents` // `Group By Policy Categories` / `Group By Departments` / `Group By System Users` / `Show Risk Notes Emails Report` (output of every option except Just A List: NOT SHOWN); `View Production List`, `Close`. Odoo: `search_by` (department has no filter; policy_category wrongly filters by client; group_agent uses `partner_id`), `display_option` (adds `Group By Branch`, lacks `Show Risk Notes Emails Report`).
**Output** `PRODUCTION LIST / 23/11/2026 To 25/11/2026`, 1 page, red `KSHS`. Columns `DATE │ INSURED │ INSURER │ INSURED ITEMS │ POLICY NO. │ TYPE │ TRANS NO. │ PREMIUM │ COMM. │ ADMIN. │ LEVIES │ OTHERS │ TOTAL`; a continuous sequence number is glued before the date (1…14). **Even with `Just A List` the report is grouped by organisational unit** (headings `DIRECTOR SUPPORT - TMD`, `Head Office`, `Thika Branch`) with a blue `Branch Totals │ <group>` line after each group and a final red `Currency Totals │ KSHS`. Which attribute puts a document in `DIRECTOR SUPPORT - TMD` is unknown (OQ).

| # | Date | Insured | Ins. | Items | Type | Trans no. | Premium | Comm. | Levies | Total |
|---|---|---|---|---|---|---|---|---|---|---|
| | | **DIRECTOR SUPPORT - TMD** | | | | | | | | |
| 1 | 24/11 | THIKA MOTOR DEALERS (K) LTD | MD | KDZ937S | NEW | MDEMC 4471 | 81,000.00 | 8,100.00 | 405.00 | 81,405.00 |
| | | Branch Totals / DIRECTOR SUPPORT - TMD | | | | | 81,000.00 | 8,100.00 | 405.00 | 81,405.00 |
| | | **Head Office** | | | | | | | | |
| 2 | 23/11 | K.O.O./LIN-CAP CREDIT LTD | DEF | KCY985S | REFUND | DEF/MPC 1002 | (1,750.00) | (175.00) | (8.00) | (1,758.00) |
| 3 | 23/11 | K.O.O./LIN-CAP CREDIT LTD | DEF | KCY985S | REFUND | DEF/MPC 1003 | (1,750.00) | (175.00) | (8.00) | (1,758.00) |
| 4 | 23/11 | PIONEERS BUSINESS ENTERPRISES LTD | CIC | ALL RISKS | RENEWAL | CICALLRSK 4461 | 5,000.00 | 500.00 | 23.00 | 5,023.00 |
| 5 | 23/11 | PIONEERS … | CIC | burglary | RENEWAL | CICBURG 4462 | 11,250.00 | 2,250.00 | 51.00 | 11,301.00 |
| 6 | 23/11 | PIONEERS … | CIC | FIRE AND PERILS | RENEWAL | CICFPR 4463 | 9,731.00 | 2,433.00 | 43.00 | 9,774.00 |
| 7 | 23/11 | PIONEERS … | CIC | PUBLIC LIABILITY | RENEWAL | CICPL 4464 | 5,000.00 | 1,000.00 | 23.00 | 5,023.00 |
| 8 | 23/11 | PIONEERS … | CIC | PVT | RENEWAL | CICPVT 4465 | 5,000.00 | 500.00 | 23.00 | 5,023.00 |
| 9 | 23/11 | S.W.N. | MD | KCS 875P | RENEWAL | MDEMC 4466 | 93,250.00 | 9,325.00 | 420.00 | 93,670.00 |
| 10 | 23/11 | H.N.W. | DEF | KMFK793H | NEW | DEF/PCI 4467 | 3,500.00 | 350.00 | 56.00 | 3,556.00 |
| 11 | 24/11 | GEOTRONICS ENGINEERING LTD | SANLLIANZ [sic] | KBT645Q | RENEWAL | SANLLIANZ/MC TP 4469 | 13,000.00 | 1,300.00 | 99.00 | 13,099.00 |
| | | Branch Totals / Head Office | | | | | 142,231.00 | 17,308.00 | 722.00 | 142,953.00 |
| | | **Thika Branch** | | | | | | | | |
| 12 | 23/11 | S.T.K. | DEF | KDK890B | NEW | DEFPSV TPO 4468 | 7,921.00 | 792.00 | 76.00 | 7,997.00 |
| 13 | 25/11 | C.N.M. | DEF | KCW714H | ADDITIONAL | DEF/MPTP 4470 | 2,569.00 | 257.00 | 11.00 | 2,580.00 |
| 14 | 25/11 | G.G.N. | GA | KDT383H | NEW | GA/MPC 4472 | 77,000.00 | 7,700.00 | 387.00 | 77,387.00 |
| | | Branch Totals / Thika Branch | | | | | 87,490.00 | 8,749.00 | 474.00 | 87,964.00 |
| | | **Currency Totals / KSHS** | | | | | **310,721.00** | **34,157.00** | **1,601.00** | **312,322.00** |

`ADMIN.` and `OTHERS` are 0.00 on every row (omitted above); long policy numbers wrap (`MOI/702/292423/2026` etc.; blank for rows 4–8, 11, 12, 14).
Arithmetic **A**: Row TOTAL = PREMIUM + ADMIN + LEVIES + OTHERS (**commission is not added**): 81,000 + 405 = 81,405 ✓. Head Office premium −1,750 −1,750 + 5,000 + 11,250 + 9,731 + 5,000 + 5,000 + 93,250 + 3,500 + 13,000 = 142,231 ✓; comm. 17,308 ✓; levies 722 ✓; total 142,953 = 142,231 + 722 ✓. Thika: 7,921 + 2,569 + 77,000 = 87,490 ✓. Currency: 81,000 + 142,231 + 87,490 = 310,721 ✓; total 312,322 ✓ (the presenter's "312,3xx"). **LEVIES composition** (all 14 rows tie): `round_half_up(0.2 % × premium) + round_half_up(0.25 % × premium) + KES 40 stamp duty on NEW and on the SANLLIANZ renewal row`: 81,000 → 162 + 203 (202.5↑) + 40 = 405; 77,000 → 154 + 193 (192.5↑) + 40 = 387; 3,500 → 7 + 9 (8.75↑) + 40 = 56; 7,921 → 16 + 20 + 40 = 76; 13,000 → 26 + 33 (32.5↑) + 40 = 99 (RENEWAL!); renewals without stamp: 5,000 → 10 + 13 (12.5↑) = 23; 11,250 → 23 (22.5↑) + 28 = 51; 9,731 → 19 + 24 = 43; 93,250 → 187 (186.5↑) + 233 = 420; ADDITIONAL 2,569 → 5 + 6 = 11; REFUND 1,750 → 4 (3.5↑) + 4 = 8, negated. Implied commission rates: 10 % (most), 20 % (burglary 11,250, public liability 5,000), 25 % (fire and perils 9,731 → 2,432.75 → 2,433). `Rate %` is integer. Debit-note numbers (4461…4472) are **one global running counter** across insurers/classes, assigned in creation order (4468 dated 23/11 before 4469 dated 24/11); credit/refund notes have a separate counter (`APA/MPC 997`, `998`; `DEF/MPC 1002`, `1003`).
Narration (N, 01:09:46–01:11:24): the list is shared with directors/branch members **daily**; it fills automatically once underwriting books the cover, but export and e-mail are manual.
**Odoo** (`_production`): the 13 columns and the `Branch Totals` / `Currency Totals KSHS` labels exist; `LEVIES` = training levy + PHCF + stamp ✓; `ADMIN` = policy charges, `OTHERS` = other charges − discount, `TOTAL` = due premium ✓ (same as Birthmark when admin = policy charges). Gaps: **credit notes are not negated** (premium, commission, levies, total positive for `note_type = credit`: High); `Just A List` prints one group `All` (no branch grouping, no row numbers); `TYPE` prints NEW BUSINESS / RENEWAL BUSINESS / ENDORSEMENT instead of NEW / RENEWAL / REFUND / ADDITIONAL; ties ordered by id; the unit `DIRECTOR SUPPORT - TMD` has no Odoo counterpart (branch master has Head Office, Thika Branch only).

### 4.10 BOOKED BUSINESS COMMISSIONS LIST (`Reports ▸ Commissions Reports`; P5 01:12:28–01:13:28)

**Form**: identical to §4.9 **without** Report Display Options: 8 Search Options, Name/Code, Date Range (defaults `01/11/2026`–`30/11/2026`, set `23/11/2026`–`25/11/2026`), `View Commission List`, `Close`.
**Output** `Booked Business Commissions List / 23/11/2026 To 25/11/2026` (blue bold). **14 columns**: `Date │ Insured │ Insurer │ Policy No. │ Business │ Trans No. │ Basic Premium │ Rate % │ Comm. │ W.Tax │ Net Comm. │ Admin Fees │ Others │ Total Income` (no `Type` column; `Business` = NEW/RENEWAL/REFUND/ADDITIONAL; the PRD's `Vt Tax` is `W.Tax`). Row number glued to the date. Same three branch headings, each followed by `KSHS` and a `Totals │ KSHS` line. Rows are sorted by date; ties in database order (differs from the Production List order).

| # | Date | Insured | Ins. | Business | Trans no. | Basic prem. | Rate % | Comm. | W.Tax | Net comm. | Total income |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 24/11 | THIKA MOTOR DEALERS (K) LTD | MD | NEW | MDEMC 4471 | 81,000.00 | 10 | 8,100.00 | 405.00 | 7,695.00 | 7,695.00 |
| | | Totals KSHS (DIRECTOR SUPPORT - TMD) | | | | 81,000.00 | | 8,100.00 | 405.00 | 7,695.00 | 7,695.00 |
| 2 | 23/11 | PIONEERS … | CIC | RENEWAL | CICALLRSK 4461 | 5,000.00 | 10 | 500.00 | 25.00 | 475.00 | 475.00 |
| 3 | 23/11 | PIONEERS … | CIC | RENEWAL | CICBURG 4462 | 11,250.00 | 20 | 2,250.00 | **113.00** | 2,137.00 | 2,137.00 |
| 4 | 23/11 | H.N.W. | DEF | NEW | DEF/PCI 4467 | 3,500.00 | 10 | 350.00 | **18.00** | 332.00 | 332.00 |
| 5 | 23/11 | PIONEERS … | CIC | RENEWAL | CICFPR 4463 | 9,731.00 | 25 | 2,433.00 | 122.00 | 2,311.00 | 2,311.00 |
| 6 | 23/11 | S.W.N. | MD | RENEWAL | MDEMC 4466 | 93,250.00 | 10 | 9,325.00 | 466.00 | 8,859.00 | 8,859.00 |
| 7 | 23/11 | PIONEERS … | CIC | RENEWAL | CICPVT 4465 | 5,000.00 | 10 | 500.00 | 25.00 | 475.00 | 475.00 |
| 8 | 23/11 | PIONEERS … | CIC | RENEWAL | CICPL 4464 | 5,000.00 | 20 | 1,000.00 | 50.00 | 950.00 | 950.00 |
| 9 | 23/11 | K.O.O./LIN-CAP | DEF | REFUND | DEF/MPC 1002 | (1,750.00) | 10 | (175.00) | **(9.00)** | (166.00) | (166.00) |
| 10 | 23/11 | K.O.O./LIN-CAP | DEF | REFUND | DEF/MPC 1003 | (1,750.00) | 10 | (175.00) | (9.00) | (166.00) | (166.00) |
| 11 | 24/11 | GEOTRONICS ENGINEERING LTD | SANLLIANZ | RENEWAL | SANLLIANZ/MCTP 4469 | 13,000.00 | 10 | 1,300.00 | 65.00 | 1,235.00 | 1,235.00 |
| | | Totals KSHS (Head Office) | | | | 142,231.00 | | 17,308.00 | 866.00 | 16,442.00 | 16,442.00 |
| 12 | 23/11 | S.T.K. | DEF | NEW | DEFPSV TPO 4468 | 7,921.00 | 10 | 792.00 | **40.00** | 752.00 | 752.00 |
| 13 | 25/11 | G.G.N. | GA | NEW | GA/MPC 4472 | 77,000.00 | 10 | 7,700.00 | 385.00 | 7,315.00 | 7,315.00 |
| 14 | 25/11 | C.N.M. | DEF | ADDITIONAL | DEF/MPTP 4470 | 2,569.00 | 10 | 257.00 | 13.00 | 244.00 | 244.00 |
| | | Thika Totals row: **NOT SHOWN** (page cut off); expected 87,490.00 / 8,749.00 / 438.00 / 8,311.00 **A** | | | | | | | | | |

`Admin Fees` and `Others` are 0.00; `Total Income = Net Comm. + Admin Fees + Others`. WHT = 5 % × commission, **rounded half-up to whole shillings**, negative on refunds: 2,250 → 112.5 → **113**; 350 → 17.5 → **18**; 2,433 → 121.65 → 122; 9,325 → 466.25 → 466; (175) → (8.75) → **(9)**; 792 → 39.6 → 40; 257 → 12.85 → 13. Net = Comm − W.Tax. Head Office WHT 25 + 113 + 18 + 122 + 466 + 25 + 50 − 9 − 9 + 65 = 866 ✓; 17,308 − 866 = 16,442 ✓. Grand totals expected **A**: 310,721 / 34,157 / WHT 1,709 (405 + 866 + 438) / net 32,448.
Cadence (N): not sent on its own (commission is already a column of the Production List); month-end reporting adds expected commission and paid vs outstanding.
**Odoo** (`_commissions`): wrong header set (**15 columns**, includes `Type`, `Vt Tax`; `Business` prints the class name; should be 14 with `W.Tax` and `Business` = NEW/RENEWAL/…); default grouping by **insurer** (Birthmark: by branch with the same headings and `Totals KSHS`); no totals rows; `Rate %`, WHT, net from `broker.commission.line` ✓ (half-up WHT); `Basic Premium` is not negated on credit notes while the commission line is; no `DIRECTOR SUPPORT - TMD` group; admin/others 0.

### 4.11 I.R.A. Report - Premiums And Commissions (`Reports ▸ IRA Reports ▸ Premiums And Commissions`; P6 01:20:45–01:22:21)

Form: `Date From 01/01/2026`, `Date To 31/12/2026` (calendar year), ☐ `Show the Number of Policies Per Class` (unchecked in the demo), `Preview`, `Close`.
Output `IRA Report - Premiums And Commissions / 01/01/2026 To 31/12/2026`, 2 pages (page 2 NOT SHOWN), bordered table `Policy Class │ Premiums │ Commissions` (a `No.` column appears only when the checkbox is on), red `Kenya Shillings`, row numbers. Page 1 (29 rows; policy classes are **insurer-specific in places**):

| # | Policy Class | Premiums | Commissions | Comm ÷ Prem |
|---|---|---|---|---|
| 1 | ALL RISKS | 78,199.00 | 7,768.00 | 9.93 % |
| 2 | BURGLARY INSURANCE | 351,093.00 | 69,880.00 | 19.90 % |
| 3 | CARRIERS LIABILITY | 235,093.00 | 46,800.00 | 19.91 % |
| 4 | CONTRACTOR PLANT & MACHINERY | 79,105.00 | 15,750.00 | 19.91 % |
| 5 | DOMESTIC PACKAGE | 467,281.00 | 93,014.00 | 19.91 % |
| 6 | EDUCATION POLICY | 668,500.00 | 266,186.00 | 39.82 % |
| 7 | EMPLOYER LIABILITY - (COMMON LAW) | 48,711.00 | 9,683.00 | 19.88 % |
| 8 | ENHANCED MOTOR COMMERCIAL CIC | 1,685,463.00 | 167,787.00 | 9.95 % |
| 9 | ENHANCED MOTOR COMMERCIAL Madison | 14,360,645.00 | 1,429,576.00 | 9.95 % |
| 10 | FIDELITY GUARANTEE | 5,063.00 | 500.00 | 9.88 % |
| 11 | FIRE - LOSS OF PROFITS | 42,737.00 | 10,627.00 | 24.87 % |
| 12 | FIRE AND PERILS | 1,371,468.00 | 341,313.00 | 24.89 % |
| 13 | FIRE DOMESTIC | 289,070.00 | 71,944.00 | 24.89 % |
| 14 | GOLFER'S POLICY | 7,934.00 | 790.00 | 9.96 % |
| 15 | GOODS IN TRANSIT (ALL RISK) | 16,072.00 | 1,600.00 | 9.96 % |
| 16 | INSTITUTIONAL VEHICLES | 1,322,997.00 | 131,695.00 | 9.95 % |
| 17 | LIVESTOCK | 458,816.00 | 45,673.00 | 9.95 % |
| 18 | MEDICAL | 10,473,377.00 | 1,042,628.00 | 9.96 % |
| 19 | MONEY | 5,063.00 | 500.00 | 9.88 % |
| 20 | MOTOR ASSET | 1,225,836.00 | 122,011.00 | 9.95 % |
| 21 | MOTOR COMMERCIAL - COMP. | 6,074,608.00 | 604,640.00 | 9.95 % |
| 22 | MOTOR COMMERCIAL OWN GOODS - M/CYCLE | 6,529.00 | 650.00 | 9.96 % |
| 23 | MOTOR COMMERCIAL-T. P. O. | 836,529.00 | 83,012.00 | 9.92 % |
| 24 | MOTOR CYCLE - COMP. | 15,108.00 | 1,500.00 | 9.93 % |
| 25 | MOTOR CYCLE - TPO | 3,556.00 | 350.00 | 9.84 % |
| 26 | MOTOR PRIVATE - COMP | 13,976,131.00 | 1,386,904.00 | 9.92 % |
| 27 | MOTOR PRIVATE- COMP- MADISON | 150,675.00 | 15,000.00 | 9.96 % |
| 28 | MOTOR PRIVATE- T. P. O. | 758,894.00 | 74,839.00 | 9.86 % |
| 29 | MOTOR PSV - COMP | 8,076.00 | 800.00 | 9.91 % |

Page 1 sums **A**: premiums 55,022,629.00, commissions 6,043,420.00. If both IRA reports cover the same base (unconfirmed), page 2 = Spread totals − page 1 = 8,384,013.00 / 1,016,374.00. Whether `Premiums` is basic or gross premium is unknown. Use (N): the IRA licence-renewal worksheet (Excel, downloaded from the IRA) is populated from these reports; Birthmark's several motor classes are summed by hand into the IRA's single motor class (FR-RPT-05).
**Odoo** (`_ira_premiums`): groups by policy class, always prints a `No.` (policy count) column and a TOTAL row; premiums = `basic_premium`, commission = `commission_amount` of **approved transactions by transaction date** (not credit-note-signed). Gaps: the checkbox is wired to the *Spread* report instead of this one (**High**, §7 G-09); `No.` should be optional; no insurer-specific class variants; credit notes unsigned; no consolidated "Motor" line; defaults 1st-of-month..today instead of the calendar year.

### 4.12 I.R.A. Report - Spread of Business (P6 01:22:27–01:23:21)

Form: `Date From 01/01/2026`, `Date To 31/12/2026`, `Preview` (red `Processing...`), `Close`; **no policy-count checkbox**.
Output `IRA REPORT - SPREAD OF BUSINESS / 01/01/2026 To 31/12/2026`, 1 page; columns `Insurance Company │ No. │ Premiums │ Commissions`, red `Kenya Shillings`; **23 insurer rows** (PRD said "20+") **A** (names in capitals as printed):

| # | Insurance Company | No. | Premiums | Commissions | Rate |
|---|---|---|---|---|---|
| 1 | ABSA LIFE | 1 | 668,500.00 | 266,186.00 | 39.82 % |
| 2 | AFRICA MERCHANT ASSURANCE CO.LTD | 1 | 41,225.00 | 4,100.00 | 9.95 % |
| 3 | APA INSURANCE CO. LTD | 65 | 4,687,817.00 | 653,424.00 | 13.94 % |
| 4 | BRITAM GENERAL INS.CO. LTD | 4 | 253,859.00 | 32,923.00 | 12.97 % |
| 5 | CANNON GENERAL INSURANCE LTD | 1 | 67,994.00 | 6,765.00 | 9.95 % |
| 6 | CIC GENERAL INS. CO. LTD | 129 | 12,082,398.00 | 1,289,401.00 | 10.67 % |
| 7 | DEFINITE ASSURANCE CO. LTD | 298 | 3,141,925.00 | 311,833.00 | 9.92 % |
| 8 | DIRECTLINE ASSURANCE CO. LTD. | 143 | 2,120,187.00 | 206,617.00 | 9.75 % |
| 9 | FIRST ASSURANCE COMPANY LTD. | 2 | 42,691.00 | 4,250.00 | 9.96 % |
| 10 | GA INSURANCE. CO. LTD | 12 | 368,755.00 | 36,686.00 | 9.95 % |
| 11 | GEMINIA INSURANCE CO. LTD. | 2 | 67,302.00 | 6,700.00 | 9.96 % |
| 12 | HERITAGE INSURANCE CO. LTD. | 14 | 957,319.00 | 162,439.00 | 16.97 % |
| 13 | JUBILEE ALLIANZ GENERAL INSURANCE | 7 | 310,648.00 | 41,800.00 | 13.46 % |
| 14 | JUBILEE INSURANCE COMPANY | 6 | 1,363,421.00 | 135,731.00 | 9.96 % |
| 15 | KENYA ORIENT INSURANCE | 1 | 7,534.00 | 750.00 | 9.95 % |
| 16 | MADISON INSURANCE COMPANY LTD. | 246 | 26,362,859.00 | 2,680,581.00 | 10.17 % |
| 17 | NCBA INSURANCE | 1 | 529,736.00 | 105,473.00 | 19.91 % |
| 18 | OLD MUTUAL GENERAL INSURANCE (K) LTD | 16 | 1,019,614.00 | 112,358.00 | 11.02 % |
| 19 | PACIS INSURANCE CO. LTD | 15 | 791,299.00 | 146,160.00 | 18.47 % |
| 20 | PIONEER GENERAL INSURANCE LTD | 18 | 684,582.00 | 73,986.00 | 10.81 % |
| 21 | SANLAM ALLIANZ GENERAL INSURANCE (K) LTD | 18 | 2,241,770.00 | 223,122.00 | 9.95 % |
| 22 | SANLAM GENERAL INS. CO. LTD | 41 | 4,849,163.00 | 482,925.00 | 9.96 % |
| 23 | UAP INSURANCE COMPANY LTD | 21 | 746,044.00 | 75,584.00 | 10.13 % |
| | **Totals** | **1,062** | **63,406,642.00** | **7,059,794.00** | 11.13 % |

Σ of the 23 rows equals the printed totals (1,062 / 63,406,642.00 / 7,059,794.00) **A**; ABSA LIFE = the `EDUCATION POLICY` row of §4.11 (668,500 / 266,186), proving both reports use the same base. Effective commission by class (derived, not stored): ≈ 9.9–10 % motor, medical, misc.; ≈ 19.9 % burglary, carriers, contractors plant, domestic package, employer's liability; ≈ 24.9 % fire; 39.82 % education (life). So **commission % cannot be hard-coded**.
**Odoo** (`_ira_spread`): columns `Insurance Company │ No. │ Premiums │ Commissions` and a TOTAL row ✓; shares co-insurance (`share_percent`) ✓; distinct policies per insurer ✓. Gaps: when `Show the Number of Policies Per Class` is ticked the report switches to *insurer / class* rows (Birthmark's Spread has no checkbox); credit notes unsigned; default dates.

### 4.13 Chart of Accounts and Account Breakdown

Full field/column/sample specification in §3.3.3 and §3.3.4. Odoo: native chart list and native General Ledger; no printed Chart of Accounts report in the Birthmark layout (`NUMBER │ DESCRIPTION │ TYPE │ CURRENCY │ STATUS`, `Date Printed`), no `Balance B/F`/`C/D` rows exactly as Birthmark (native GL has opening/closing lines), no branch filter.

### 4.14 Excel "Premiums Payable to Insurers - 17.11.2026.xlsx" (the broker's manual remittance schedule; P4 58:16–59:59; P5 01:00:18–01:01:12)

Not a Birthmark screen but **the spec for the Odoo remittance feature** (FR-PAY-03) and a UAT vector. One sheet `Sheet1`. Row 1 `YOUR BROKER LTD`, row 2 `PREMIUMS PAYABLE TO INSURANCE COMPANIES - 17TH NOVEMBER 2026` (merged A:G), header row 3, data rows 4–40 (37 clients), totals row 41 (C–G).

| Col | Header (exact) | Meaning / formula |
|---|---|---|
| A | `NO.` | running number |
| B | `CLIENT` | |
| C | `PREMIUMS PAID BY CLIENT` | amount the client paid (receipt amount) |
| D | `COMMISSIONS RETAINED FROM PREMIUMS PAID` | **net** commission kept by the broker, normally `=(C−40)*100/100.45*0.1*0.95` |
| E | `PREMIUMS REMITTED TO INSURER` | `=C−D` (formula bar E4 `=C4-D4`) |
| F | `INSURER'S PREMIUM` | `=E−G` (= paid − gross commission) (inferred, G/F formula bars not opened) |
| G | `WITHTHOLDING TAX` [sic] | `=(C−40)*100/100.45*0.1*0.05` (5 % of gross commission; inferred, fits all 37 rows) |
| H | `POLICY NO. / REG NO.` | |
| I | `TYPE OF COVER` | `MOTOR` / `MEDICAL` |
| J | `INSURER` | `APA`, `CIC`, `DEFINITE`, `JUBILEE HEALTH`, `MADISON` (sheet is grouped by insurer) |

Formula bar D36 (Jubilee Health medical, C36 = 142,701.00): **`=(C36-40)*100/100.45*0.1*0.95`** → (142,701 − 40) = 142,661 ÷ 1.0045 = **142,021.90** basic × 0.1 = **14,202.19** gross commission × 0.95 = **13,492.08** retained ✓; WHT = 14,202.19 × 0.05 = **710.11** ✓. `40` = stamp duty; `100.45/100` = 1 + 0.2 % + 0.25 %; `0.1` = 10 % commission; `0.95` = after 5 % WHT. Second check row 3 (25,000.00): basic 24,960 ÷ 1.0045 = 24,848.18; commission 2,484.82; WHT 124.24; retained 2,360.58 ✓.

All 37 rows **A** (E = C − D, F = E − G, to the cent; displayed values are rounded, sheet carries unrounded numbers, ±0.03 on re-addition):

| No. | Client | C Paid | D Retained | E Remitted | F Insurer's prem. | G WHT | Insurer |
|---|---|---|---|---|---|---|---|
| 1 | D.M.M. | 39,536.00 | 3,739.09* | 35,796.91 | 35,600.31 | 196.60 | APA |
| 2 | GEOTRONICS ENGINEERING LTD | 111,500.00 | 10,545.05* | 100,954.95 | 100,400.15 | 554.80 | APA |
| 3 | P.M.K. | 25,000.00 | 2,360.58 | 22,639.42 | 22,515.18 | 124.24 | CIC |
| 4 | F.O.O. | 15,081.00 | 1,422.49 | 13,658.51 | 13,583.64 | 74.87 | CIC |
| 5 | G.W.K. | 30,500.00 | 2,884.52* | 27,615.48 | 27,463.86 | 151.62 | CIC |
| 6 | E.N.M. (receipt says HOME INSURANCE; sheet says MOTOR; policy `01/031/1/000704/2025/11`) | 53,781.00 | 5,086.31* | 48,694.69 | 48,427.19 | 267.50 | CIC |
| 7 | J.W.N. | 20,000.00 | 1,887.71 | 18,112.29 | 18,012.94 | 99.35 | DEFINITE |
| 8 | G.K.K. | 6,569.00 | 617.48 | 5,951.52 | 5,919.02 | 32.50 | DEFINITE |
| 9 | M.M.N. | 10,000.00 | 941.96 | 9,058.04 | 9,008.46 | 49.58 | DEFINITE |
| 10 | S.K.K. | 2,569.00 | 239.18 | 2,329.82 | 2,317.23 | 12.59 | DEFINITE |
| 11 | S.W.M. | 1,045.00 | 95.05 | 949.95 | 944.95 | 5.00 | DEFINITE |
| 12 | Z.K.N. | 4,581.00 | 429.46 | 4,151.54 | 4,128.93 | 22.60 | DEFINITE |
| 13 | E.M.M. | 2,581.00 | 240.31 | 2,340.69 | 2,328.04 | 12.65 | DEFINITE |
| 14 | V.W.L. | 12,082.00 | 1,138.87 | 10,943.13 | 10,883.19 | 59.94 | DEFINITE |
| 15 | J.M. | 1,560.00 | 143.75 | 1,416.25 | 1,408.68 | 7.57 | DEFINITE |
| 16 | S.M.W. | 1,581.00 | 145.74 | 1,435.26 | 1,427.59 | 7.67 | DEFINITE |
| 17 | T.C.K. | 20,000.00 | 1,887.71 | 18,112.29 | 18,012.94 | 99.35 | DEFINITE |
| 18 | M.N.L. | 2,081.00 | 193.03 | 1,887.97 | 1,877.81 | 10.16 | DEFINITE |
| 19 | H.A.O. | 1,000.00 | 90.79 | 909.21 | 904.43 | 4.78 | DEFINITE |
| 20 | H.A.O. | 45.00 | 0.47 | 44.53 | 44.50 | 0.02 | DEFINITE |
| 21 | P.W.N. | 2,436.00 | 226.60 | 2,209.40 | 2,197.47 | 11.93 | DEFINITE |
| 22 | G.K.K. | 8,578.00 | 807.48 | 7,770.52 | 7,728.02 | 42.50 | DEFINITE |
| 23 | J.W.N. | 10,770.00 | 1,014.78 | 9,755.22 | 9,701.81 | 53.41 | DEFINITE |
| 24 | P.M.N. | 10,600.00 | 998.71 | 9,601.29 | 9,548.73 | 52.56 | DEFINITE |
| 25 | L.K.N. | 4,581.00 | 429.46 | 4,151.54 | 4,128.93 | 22.60 | DEFINITE |
| 26 | D.M.M. | 2,081.00 | 193.03 | 1,887.97 | 1,877.81 | 10.16 | DEFINITE |
| 27 | S.T.K. | 7,997.00 | 752.53 | 7,244.47 | 7,204.86 | 39.61 | DEFINITE |
| 28 | J.O.N. | 1,050.00 | 95.52 | 954.48 | 949.45 | 5.03 | DEFINITE |
| 29 | K.G.C. | 4,290.00 | 401.94 | 3,888.06 | 3,866.90 | 21.15 | DEFINITE |
| 30 | K.M.W. | 6,569.00 | 617.48 | 5,951.52 | 5,919.02 | 32.50 | DEFINITE |
| 31 | K.M.W. | 12,469.00 | 1,175.47 | 11,293.53 | 11,231.67 | 61.87 | DEFINITE |
| 32 | B.K.N. | 5,065.00 | 475.24 | 4,589.76 | 4,564.75 | 25.01 | DEFINITE |
| 33 | S.M.W. (medical `IND0131017IND0`) | 142,701.00 | 13,492.08 | 129,208.92 | 128,498.81 | 710.11 | JUBILEE HEALTH |
| 34 | W.W.N. | 24,000.00 | 2,269.79* | 21,730.21 | 21,610.95 | 119.26 | MADISON |
| 35 | J.N.M.K. (VARIOUS) | 93,293.00 | 8,823.13* | 84,469.87 | 84,005.69 | 464.18 | MADISON |
| 36 | N.M.N. | 20,000.00 | 1,891.49* | 18,108.51 | 18,009.16 | 99.35 | MADISON |
| 37 | G.W.K. | 29,385.00 | 2,779.07* | 26,605.93 | 26,459.86 | 146.07 | MADISON |
| 41 | **Totals** | **746,957.00** | **70,533.32** | **676,423.68** | **672,713.00** | **3,710.69** | |

`*` = the 8 rows (Nos. 1, 2, 5, 6, 34–37) where D equals `C*100/100.45*0.1*0.95` (**no −40**), e.g. row 1: 39,536 / 1.0045 × 0.095 = 3,739.09 (with −40 it would be 3,735.31), while G still uses (C−40): so D is not one uniform column formula; likely renewals without stamp duty (I). The other 29 rows match the −40 formula.
Totals: E41 `=SUM(E4:E40)` = 676,423.68 = C41 − D41 (746,957.00 − 70,533.32) ✓; F41 672,713.00 ≈ E41 − G41 = 672,712.99.
Block 2 (rows 44–50) `GROSS MEDICAL PREMIUMS FOR THAYU GROUP TO BE REMITTED`: `No. │ Category │ Name │ Relationship │ Premiums Paid Kshs.`: principal R.M.M. `self` 20,000.00; spouse J.K.T., child M.N., child N.K. (blank); `TOTAL PREMIUMS PAID` 20,000 (`E50 =SUM(E46:E49)`). Ties to receipt RE1338 (09/11/2026, cheque 395, 20,000.00).
Block 3 (rows 53–59) `SUMMARY OF PAYMENTS TO BE DONE`: APA 136,751.86 (`D54 =SUM(E4:E5)`); CIC 112,608.10 (`D55 =SUM(E6:E9)`); DEFINITE 146,940.28 (D56 formula not shown, consistent with `=SUM(E10:E35)`); JUBILEE HEALTH 129,208.92 (`D57 =E36`); MADISON 170,914.53 (`D58 =SUM(E37:E40)+E50`: sheet rows 37–40 = clients 34–37 **plus the 20,000 Thayu premium remitted gross**); total **696,423.68** (`D59 =SUM(D54:D58)`) = E41 + 20,000.00 ✓ (sum of rounded values 696,423.69). Checks **A**: APA 35,796.91 + 100,954.95 = 136,751.86 ✓; CIC 22,639.42 + 13,658.51 + 27,615.48 + 48,694.69 = 112,608.10 ✓; MADISON 21,730.21 + 84,469.87 + 18,108.51 + 26,605.93 = 150,914.52 + 20,000 = 170,914.52 (shown ...53).
The summary uses column **E** (not F): the insurer receives premium net of commission **plus** the WHT (E = F + G); the broker keeps D (net-of-WHT commission). Process (N, P4 46:31–54:11): roughly weekly, once ~KES 500,000 has accumulated in `NCBA - Premiums`: prepare this schedule → pay each insurer (Payments, from the Premium account) → move retained commission to the Main account so the Premium account returns to zero → **allocate** the payment.
**Odoo** (`broker.remittance.schedule` / `.line`): per insurer; lines = unpaid insurer debit notes with the client-paid fraction; columns `Premiums Paid by Client`, `Commission Retained`, `Withholding Tax`, `Remit to Insurer`; `Clear Schedule` creates one outbound payment per line (Premium journal) and one journal entry Premium → Main for `total_paid − total_remit`. Equivalence: Birthmark E = Odoo `remit_amount` (insurer bill = premium net of commission + WHT when `broker_wht_remit`); Odoo `commission_amount` = paid − remit (= Birthmark D). **Gaps**: no per-line `INSURER'S PREMIUM` (F), `POLICY NO. / REG NO.`, `TYPE OF COVER`, no printable/Excel schedule with the title block and `SUMMARY OF PAYMENTS TO BE DONE`; no gross-medical-group block (Thayu); whole-shilling commission (Odoo) vs unrounded cents (Excel): expect ≤ 1 KES per line difference; Excel's −40 inconsistency is not reproduced; the Birthmark system options (`Earnings And Payable Amounts`, `List Of Policies Payable Per Insurer`) are not built.

### 4.15 Reports seen as menu items only (no parameter form, output or layout shown)

List of All Clients, Clients Statement (Birthmark form), Debtors Summary Report, Debtors List, Clients KYC Compliance Report; List of My Insurers; Insurer Statement (Transactions List) / (As Per Allocation); Insurers' Ageing Balances; Insurers' Balances Summary Report; Sub Agents List / Statement / Balances / Commissions Schedule; Suppliers List / Statement / Balances; Policy Classes List; Policies List; Nil Endorsements List; Medical Policies Data Sheet; Marine Declaration Report; Production Vs Collections; Production / Collections / Remittances / Commissions List; Production Analysis by Policy Classes / Insurers / Departments / Clients / Sub Agents; Expected Commissions Summary / List; Received Commissions List; Commission Statements; Claims List / Schedules; Claim Ratios Report; Fee Notes (General Invoices) List; Fund Fee Notes List; Journal Vouchers (JVs) List; Claim Credit Notes List; General Ledger Transactions; Final Accounts outputs (TB, P&L, Balance Sheet); Daily Analysis Report; Management Summary Reports. Odoo builds `debtors`, `kyc`, `daily_analysis` from guesses: the debtors report prints `CLIENT ID │ NAME │ 0-30 │ 31-60 │ 61-90 │ OVER 90 │ OUTSTANDING │ UNALLOCATED CREDIT` and the KYC report `CLIENT ID │ NAME │ KYC DATA COMPLIANT │ STATUS (≥ 80 % = COMPLIANT)`; both need Birthmark samples before UAT.

---
## 5. Business rules and calculations

Format: rule → arithmetic and evidence → Odoo implementation (**CODE**) → test in `tests/test_broker_flow.py` (class `TestBrokerFlow`, tests `test_01 … test_11`), or **untested**. Evidence tags as §0.2.

### 5.1 Dates, numbering and identity

| ID | Rule | Arithmetic / evidence | Odoo implementation | Test |
|---|---|---|---|---|
| R1 | **Cover Days = Date To − Date From + 1; RenewalDate = Date To + 1 day.** Default policy period 12 months (To = From + 1 year − 1 day, I). | 26/11/2026 → 25/11/2027 = 364 + 1 = **365**, renewal 26/11/2027 **A**; txn 31/03/2026 → 30/03/2027 = 365, renewal 31/03/2027 **A** (P1, P2) | `broker.policy` and `broker.transaction` compute `cover_days`, `renewal_date`. No auto Date To. | `test_02` (policy 365 and 26/11/2027). Transaction dates and auto Date To: **untested** |
| R2 | **Code families.** ClientID = letter + 4-digit number (per-letter counter, I: `F0029` and `G0029` both exist); `ITEMS####`; `ME##`/`FM##`; DMS `EF####` allocated at policy save; Proposal `<ClassCode>/<YYYY>/<NN>/<seq>` (class code may contain `/`: `102/MPC/2022/03/97`; the 3rd segment is `05` for a Nov-2026 medical policy and `03` for a March policy: meaning unknown; the 4th is a per-class counter, not reset yearly: 36, 97). | P1 §4 rule 5; P2 §4 rule 9 | `_next_client_code` (letter + max+1, not locked); sequences `ITEMS`+4, `ME`+2, `EF`+4; proposal = `class.code/start.year/start.month(2)/per-class sequence` | `test_02` (proposal starts `102/MPC/2026/`, client `F0001`). Others **untested** |
| R3 | **Draft / approved reference.** Draft `DFT####` global counter (1261 → 1262); approved `<insurer prefix>/<class suffix> <number>`: `CIC/MPC 3697`; **the number is one global counter across all insurers and classes** (`CIC/MPC 3697` Mar-2026; `APA/MPC 4387`…`GA/MPC 4472` Nov-2026; 4461…4472 in creation order); **credit/refund notes have their own counter** (`APA/MPC 997/998`, `DEF/MPC 1002/1003`); receipts `RE####` and payments `PA####` in creation order, not date order (RE1407 dated 02/11 after RE1322). | P2 §4.9; P5 §4.9, §5 #15; P4 §4.4 | `DFT`+4 sequence; on approval one **per-prefix** sequence `<prefix> NNNN` (restarts at 0001 per insurer/class; credit notes use the same sequence); receipts `RE`+4; payments `PAY`+4 | `test_03` (regex `^CIC/MPC \d{4}$` only). Global counter, credit-note counter, `PA` prefix: **untested / not implemented** |

### 5.2 Premium, statutory charges, commission

| ID | Rule | Arithmetic / evidence | Odoo implementation | Test |
|---|---|---|---|---|
| R4 | **Training Levy = 0.2 % and P.H.C.F. = 0.25 % of Basic Premium, each rounded half-up (away from zero) to a whole shilling, separately** (the PRD's "half-even" is wrong). | 48,300 → 96.60 → **97**; 120.75 → **121** (not discriminating). **.5 cases** that discriminate: 5,000 × 0.25 % = 12.5 → **13**; 11,250 × 0.2 % = 22.5 → **23**; 13,000 × 0.25 % = 32.5 → **33**; 77,000 × 0.25 % = 192.5 → **193**; 81,000 × 0.25 % = 202.5 → **203**; 93,250 × 0.2 % = 186.5 → **187** (half-even would print 12/22/32/192/202/186, contradicting printed levies 23, 51, 99, 387, 405, 420). Credit/refund: same rounding on the magnitude, negated (1,750 → 4 + 4 = (8)). Detailed calc: 1,700 → 3.40 → 3, 4.25 → 4. (P5 §2.9, §4 #6; P2 §2.8 **A**) | `premium_service._whole_up` (`ROUND_HALF_UP`) for both levies; rates from company settings (0.2 / 0.25) | `test_01` asserts 97 and 121 only. **.5 vectors untested: add** (§5.7) |
| R5 | **Stamp Duty = KES 40 flat on new business; 0.00 on the golden renewal.** Not simply NEW vs RENEWAL: the data shows 40 inside LEVIES on one **RENEWAL** (SANLLIANZ MC TP, 13,000 → 99 = 26 + 33 + 40) but not on CIC/MD renewals, ADDITIONAL or REFUND lines; in the Insurer Statement `S.DUTY` is its own column. Excel formula subtracts 40 from the amount paid. | 81,000 → 162 + 203 + 40 = 405 ✓; 13,000 → 26 + 33 + 40 = 99 ✓; 2,569 ADDITIONAL → 5 + 6 = 11 (no stamp) **A**; CALC1 template stamp `40.00` (P2 §2.8, P5 §4 #7) | `charge_stamp_duty` defaults to `trans_type == 'new'`, user may switch it on for a renewal; amount `company.broker_stamp_duty` (40) | `test_01` (new: 40, due 48,558), `test_04` (new → 40, DN 48,558). Renewal override: **untested** |
| R6 | **Due Premium = Basic + Training Levy + P.H.C.F. + Stamp Duty + Other Charges + Policy Charges − Broker Discount.** Row total on the Production List = Premium + Admin + Levies + Others (**commission excluded**). | 48,300 + 97 + 121 + 0 + 0 + 0 − 0 = **48,518.00**; new business 48,300 + 97 + 121 + 40 = 48,558 **A**; Production row 81,000 + 405 = 81,405 | `price_premium()` → `due_premium` (stored) | `test_01`, `test_03` (48,518), `test_04` (48,558) |
| R7 | **Commission = Basic × rate %**, rate per transaction: 10 % default, 20 % (burglary, public liability), 25 % (fire and perils) on the vectors; IRA classes show 9.9 %, 19.9 %, 24.9 %, 39.8 % (education/life) and insurer-specific classes. Rounded to whole KES. **Rounding of .5 is not evidenced**: the golden vector 48,300 × 9.5 % = 4,588.50 appears as 4,588 (net premium 43,930 = 48,518 − 4,588), which is consistent with half-even/down on the commission **or** with an unrounded commission and the net rounded half-up (43,929.50 → 43,930). No other commission in the vectors ends in .5 (2,432.75 → 2,433; 792.1 → 792; 256.9 → 257). | **A** | `_whole` (`ROUND_HALF_EVEN`) on `basic × rate / 100`; rate = `policy_class.default_commission_rate` copied to the transaction, editable | `test_01` (4,588; 81,000 × 10 % = 8,100). Open question OQ-9 |
| R8 | **Withholding tax on commission = 5 % of commission, rounded half-up to whole KES, sign follows the document (negative on credit notes/refunds).** | 8,100 → **405**; 2,250 → 112.5 → **113**; 350 → 17.5 → **18**; 2,433 → 121.65 → 122; 9,325 → 466.25 → 466; (175) → 8.75 → **(9)**; 792 → 39.6 → 40; 4,588 → 229.4 → **229** (P5 §2.11 **A**). The Excel shows 5 % to the cent (196.60). Booked list `W.Tax` and insurer statement `W/TAX` are whole shillings. | `_whole_up(commission × wht_rate/100)`; credit lines multiplied by −1 | `test_01` (405; 229), `test_03` (229). `.5` and negative cases **untested** |
| R9 | **Net Commission = Commission − WHT; Total Income = Net Commission + Admin Fees + Others; Net Premium = Due − Commission.** Retention is 10 % commission less 5 % WHT = **9.5 % of basic** (Excel `0.1 × 0.95`). | 8,100 − 405 = 7,695 ✓; 11,250 × 20 % = 2,250 − 113 = 2,137 ✓; (175) + 9 = (166) ✓; Net premium 48,518 − 4,588 = **43,930** (screen) ; 48,518 − 4,588.50 = 43,929.50 | `net_commission`, `net_premium`, `broker.commission.line.total_income` | `test_01` (7,695; 43,930), `test_03` (4,588 / 229 / 4,359) |
| R10 | **Standard vs Detailed calculator.** Standard = premium computed off-system; user types Basic and picks `No Rate` (majority use, esp. commercial motor). Detailed = pick a calculator, rate × sum insured and add-ons; levy base = *Total Basic Premium after additions*. Switching to Detailed zeroes the fields; `Update Premiums` writes back. | CALC1: 680,000 × 0.25 % = 1,700.00; levies 3.40→3, 4.25→4; stamp 40; total **1,747.00 = 1,700 + 40 + 3 + 4** **A** (P2 §2.8) | `broker.calculator.wizard`; `action_update_premiums` writes annual/basic premium (+ flat charges into `policy_charges`) | **untested** |
| R11 | **Pro-Rate Premium** checkbox (greyed in the demo): effect not shown. | – | `pro_rate` → basic = annual × cover days / 365 (Odoo's guess) | **untested**; rule unconfirmed |
| R12 | **Sum insured propagation.** Changing a vehicle value updates the transaction Sum Insured; basic premium must be re-keyed/recalculated. A renewal draft inherits previous values (basic, levies, vehicle). | P2 21:57–22:55 N; DFT1262 pre-filled with 48,300 / 97 / 121 / 48,518 / 43,930 | `broker.transaction.sum_insured` computed from items; `action_renew` carries basic premium, rate, calculator; items copied on create | **untested** |
| R13 | **Premium instalments.** PRD: "up to 3, usually 1". Observed: F0011's 2025 DN (48,518) settled by **four** payments (10,000 + 10,600 + 17,918 + 10,000). The Premium Payment Plan tab itself was never opened. | **A** | `broker.payment.plan` (no cap, no link to receipts) | **untested** |

### 5.3 Money flow

| ID | Rule | Arithmetic / evidence | Odoo implementation | Test |
|---|---|---|---|---|
| R14 | **Allocation is mandatory** for every receipt and every payment (client-paid and insurer-direct) so that debtors/outstanding premium is right. Outstanding = debit − allocated; an unallocated receipt leaves the debit fully outstanding. In Odoo allocation only reduces the debit **on approval**. | 48,000 debited, 20,000 paid: allocated → **28,000**; not allocated → 48,000 (P3 BR-G). Odoo: 48,518 − 20,000 = **28,518**; excess receipt remainder stays as client credit (−1,482) | `broker.allocate.wizard`, `reconcile_exact` (exact partial reconciliation), `broker.allocation` | `test_05` (residual 48,518 before approval, 28,518 after, payment_state partial → paid, credit −1,482), `test_06` (12,000 + 8,000 split), `test_07` (over-allocation blocked) |
| R15 | **Premium account vs Main account (statutory).** Client premium receipts always to the Premium account (`NCBA - Premiums`); commission receipts to the Main account (`NCBA MAIN`); premium must never sit in Main. As practised: `NCBA - Commissions` never used; retained commission is moved Premium → Main at remittance. Evidence: 52/52 client rows → Premiums; 5/6 commission receipts → Main; **one exception** RE1336 (DEFINITE commission 1,389.00 → `NCBA - Premiums`); misc: premiums → Premiums, pension income → Main. The GL is **chosen manually** in Birthmark (never defaulted on screen). | P3 BR-I; P4 §4.4 | Receipt default journal `NCBAP` for client/excess else `NCBAM`; approval blocks client/excess receipts not in the Premium journal unless manager | `test_05` (receipt journal = premium journal; Main balance 4,359 after clearing). The *block* for non-managers: **untested** |
| R16 | **Direct payment** (client pays the insurer): record Payment Type `Direct Payment`, allocate to the client's debit; insurer debit note settled too. | `test_08` figures: client DN 48,518 paid; insurer bill 0.00 residual; insurer still owes retained commission net of WHT **4,359.00** | `broker.payment` (`direct`): journal entry Dr insurer payable / Cr client receivable, reconciles both sides | `test_08` |
| R17 | **Insurer receipt evidence (BR-15).** Direct/insurer payments should carry the insurer's receipt number and date (broker's proof of clearance for IRA outstanding-premium reports / licence renewal). Birthmark does **not enforce it** (PA5654 blank; PA7168 none) and embeds it in the narration `INSURER RCPT NO. n DATED d`. | P3 BR-E; P6 §3.1 | fields `insurer_receipt_no/date` on `broker.payment` (page only for direct), written into the entry reference; not required | `test_08` stores them. **No enforcement test** |
| R18 | **Remittance formulas (Excel).** Basic = (Paid − 40) ÷ 1.0045; Gross commission = 10 % × Basic; WHT = 5 % × gross; **D Retained = gross − WHT = (C − 40)×100/100.45×0.1×0.95; E Remitted = C − D = F + G; F Insurer's premium = C − gross commission; G WHT.** Payments to insurers use **E** (insurer receives premium net of commission **plus** the WHT it withholds). | D36: 142,701 → basic 142,021.90 → gross 14,202.19 → D **13,492.08**, G **710.11**, E 129,208.92 ✓. Row 3: 25,000 → D 2,360.58, G 124.24 ✓. APA 136,751.86; CIC 112,608.10; MADISON 170,914.53 (incl. +20,000 Thayu gross); total **696,423.68** = E41 676,423.68 + 20,000 | Insurer debit note = premium net of commission + WHT (`broker_wht_remit`); `broker.remittance.line.remit_amount` / `paid_amount` / `commission_amount` / `wht_amount`; `Clear Schedule` pays and transfers `paid − remit` Premium → Main | `test_05`: remit **44,159** (= 43,930 + 229), paid 48,518, commission retained 4,359, main balance 4,359. The 37-row Excel vector: **untested** |
| R19 | **Excel anomalies.** 8 rows (1, 2, 5, 6, 34–37) have D without the −40 while G uses it; E.N.M. receipt says HOME INSURANCE but sheet says MOTOR; commission is 10 % for **all** insurers and classes (including medical) in the sheet; group medical (Thayu) is remitted **gross** and added to MADISON. | P4 §4.1 | not modelled | **untested** |
| R20 | **Weekly clearing.** About weekly, once ~KES 500,000 has accumulated in the Premium account: schedule → pay insurers → move commission to Main → Premium account back to zero. Manual, not automatic. | P4 §4.5 N | manual `Clear Schedule` | `test_05` |
| R21 | **Renewals skip the Policy Register.** Renewal = new Policy Transaction (type RENEWAL BUSINESS, endorsement RENEWAL) on the existing policy; on approval the policy period advances. | P2 18:10 N | `action_renew`, `_apply_to_policy` (renewal debit note: policy dates and status current; credit note with `cancels_cover`: status cancelled) | `test_03/04/05` create RENEWAL/NEW transactions on an existing policy. `action_renew` and the policy-date advance: **untested** |
| R22 | **Maker–checker.** Passed By stamped by the maker; Approved By by the checker; legacy data allows the same person (self-approval). Odoo is stricter by design. | P2 §4.10 | `passed` state; `check_maker_checker` (managers or company switch may override) | `test_03` (maker cannot approve; double approval blocked), `test_05` (receipt maker cannot approve) |
| R23 | **Co-insurance.** Shares must total 100 %; premium, levies, stamp, commission split per share (last share takes rounding); one insurer debit note per insurer. | – | `broker.policy.insurer.share_percent`, `_share_amounts`, one bill per insurer | `test_09` (60/40, clearing nets to 0) |
| R24 | **Commission settlement mode** (Odoo extension): *retained* (net remittance) or *invoiced* (gross remittance + commission invoice). Birthmark Excel shows retained at the broker; `Commission Invoice` menu and receipt type `Commission` show insurers also pay commission. | – | `res.partner.broker_commission_mode`, `broker.commission.invoice.wizard` | `test_10` (gross bill 48,518; invoice 4,359 = 4,588 − 229) |
| R25 | **Credit notes / nil endorsements.** Credit note flips signs; `This Credit Note Cancels Cover` lapses the policy; nil endorsements are zero-premium and approved without a note. | P5 CNs 997/998 | `note_type = credit` (`out_refund`/`in_refund`), nil path in `action_approve` | **untested** |

### 5.4 Ledgers and reports

| ID | Rule | Arithmetic / evidence | Odoo implementation | Test |
|---|---|---|---|---|
| R26 | **Client ledger.** Balance(n) = Balance(n−1) + Debit + Credit (credits negative). BF = sum before Date From. Types BF/DN/CN/PA. | §3.2.1 vectors (426,869; 35,518) **A** | `_client_statement` (receivable ledger) | `test_11` (last balance `28,518.00`) |
| R27 | **Insurer statement.** Payable negative; Nett amount = Gross + Nett comm. (DN: Gross = Premium + T/Levy + PHCF (+ S.Duty); Nett comm. = Comm − W/Tax); running balance; commission receipt reduces the payable; ageing 1-30 … Over120 → AMOUNT DUE (rule unknown). | §4.7–4.8 **A** (−54,400 + 5,440 − 272 − 109 − 136 = −49,477; final −2,226,284) | `_insurer_statement` from the payable ledger | `test_11` builds only. Figures and ageing: **untested** |
| R28 | **GL account ledger.** B/F + transactions + C/D; credits negative; monthly fixed depreciation JV 5,190.06 (`GLJV`, type `GA`). | −550,289.34 − 3 × 5,190.06 = −565,859.52; C/D credit 15,570.18 | native General Ledger | n/a (native) |
| R29 | **IRA reports.** Premiums & Commissions by policy class, Spread by insurer with number of policies; both date-driven; totals foot: 1,062 / 63,406,642.00 / 7,059,794.00; overall commission rate 11.13 % **A**. | §4.11–4.12 | `_ira_premiums`, `_ira_spread` | `test_11` (spread total commission `4,588.00`) |
| R30 | **Production List levies composition and totals** (§4.9); **Booked list WHT/net** (§4.10); weekly/daily/monthly report cadence (N). | **A** | `_production`, `_commissions` | `test_11` builds only. Sign of credit notes, levies composition, branch grouping: **untested** |
| R31 | **KYC %**: percentage per client (`40 %` for A0013, `80 %` for F0011); fields and weights unknown. F0011 had Name, address, town, mobile, e-mail, PIN, occupation, DOB, ID filled; Passport, fixed line empty; Client Type not ticked. | P1 §4 rule 9; P2 20:18 | `_compute_kyc_percent`: equal weight over 9 fields (7 for companies) | **untested** |
| R32 | **Payroll posting.** Month schedule → Load → Review → Approve → Close And Post to the GL. Statutory deductions NOT SHOWN. | P6 B6-11 | Odoo payslip batches via `hr_payroll_account` | **untested** |

### 5.5 Rule summary by test

| Test | Covers |
|---|---|
| `test_01_golden_vector` | R4 (97/121), R5 (stamp new 40), R6, R7 (4,588; 8,100), R8 (229; 405), R9 (43,930; 7,695) |
| `test_02_policy_dates_and_codes` | R1 (policy), R2 (proposal prefix, client code) |
| `test_03_maker_checker_and_documents` | R3 (DN ref regex), R6, R9, R22, document posting, clearing nets to zero, commission line 4,588 / 229 / 4,359 |
| `test_04_new_business_has_stamp_duty` | R5 |
| `test_05_receipt_allocation_and_remittance` | R14, R15 (journal), R18, R20, R22 (receipt) |
| `test_06_split_allocation_is_exact` | R14 |
| `test_07_over_allocation_blocked` | R14 |
| `test_08_direct_payment_settles_client_and_insurer` | R16, R17 (fields only) |
| `test_09_co_insurance_split` | R23 |
| `test_10_invoiced_commission_mode` | R24 |
| `test_11_reports_build` | R26 (last balance), R27/R29/R30 (build only), IRA commission total |

### 5.6 Rules never demonstrated (do not implement from guesses)

Late/back dating rules (row 24 of the Payments List is future-dated), cheque-mode behaviour (`Print Cheque`), `Excess Receipt` meaning, receipt/payment mandatory fields and error text, who may edit an approved transaction, KYC weights, ageing rule, per-insurer commission/stamp rules, Premium Finance (IPF) process, claims, medical fund, certificates, valuations, payroll statutory rules.

### 5.7 Test vectors to add (derived from the video; none exists in the test file today)

| # | Vector | Expected | Rule |
|---|---|---|---|
| T1 | `price_premium(5000, 'renewal', commission_rate=10)` | training 10, phcf **13**, due 5,023, comm 500, wht 25, net comm 475 | R4, R8 |
| T2 | basic 11,250 renewal, 20 % | training **23**, phcf 28, due 11,301, comm 2,250, wht **113**, net 2,137 | R4, R8 |
| T3 | basic 9,731 renewal, 25 % | training 19, phcf 24, due 9,774, comm **2,433**, wht 122, net 2,311 | R4, R7 |
| T4 | basic 77,000 new, 10 % | training 154, phcf **193**, stamp 40, due 77,387, comm 7,700, wht 385 | R4, R5 |
| T5 | basic 3,500 new, 10 % | training 7, phcf **9**, stamp 40, due 3,556, comm 350, wht **18** | R4, R8 |
| T6 | basic 13,000, renewal with `charge_stamp_duty = True`, 10 % | levies 26 + 33 + 40 = 99, due 13,099, comm 1,300, wht 65 | R5 |
| T7 | credit note basic 1,750, 10 % | premium (1,750), levies (8), total (1,758), comm (175), wht **(9)**, net (166) | R4, R8, R25 |
| T8 | Excel D36: paid 142,701 | commission retained 13,492.08, WHT 710.11 (document the ≤ 1 KES difference from whole-shilling rounding) | R18 |
| T9 | Detailed CALC1, sum insured 680,000, Excess Protector selected, NEW | basic 1,700; levies 3 + 4; stamp 40; due **1,747** | R10 |
| T10 | Production List for T1–T7 transactions in one branch | row totals = premium + admin + levies + others; credit rows negative; branch and currency totals | R6, R30 |
| T11 | Payments List: direct payment with insurer receipt | `PAID FROM` = client, `PAID TO` = insurer code, narration with `INSURER RCPT NO. … DATED …`, sub-total | §4.6 |
| T12 | Receipts List: client with two receipts | `ACCOUNT BALANCE` equals client ledger balance, not running receipts | §4.5 |

---

## 6. Corrections to `prd.md` (consolidated DELTAS)

PRD references: `§7.x` = screen sections, `§10` = golden vectors, `BR-n`/`FR-…` as in the PRD. Evidence = part and time.

| # | PRD statement | Corrected fact | Evidence |
|---|---|---|---|
| **Global / menus** | | | |
| 1 | §7.1 Claims, Medical Fund, WageNet, DMS, CRM, Business Dev., Resources "never opened: contents GAP" | Menus were opened: Claims 14 items, Medical Fund 7, WageNet 13, DMS 6, CRM 11, Business Dev. 12, Resources 4 (full lists §2). No screen behind Claims, Medical Fund, DMS, CRM, BD, Resources was opened | P4 45:59; P5 01:01:30; P6 §2.1 |
| 2 | §7.1 Reports sub-menus only named | Sub-menu contents known: Clients 5, Insurers 6, Sub Agents 4, Suppliers 3, Production 8, Commissions 5, Accounting 10, IRA 2 | P4 §2.3; P5 §2.3; P6 §2.1 |
| 3 | `Management Summary Reports ▸` | No sub-menu arrow (also `Claims List / Schedules`, `Claim Ratios Report`, `Daily Analysis Report`) | P5 §5 #4 |
| 4 | §7.1 Accounting menu list | Four master items at the top (`Chart of Accounts`, `Main Accounts`, `Sub Accounts`, `Modes of Payments`), 9 separator groups, `Premium Remittance ▸` has 3 children | P3 §2.3 |
| 5 | Underwriting menu | Adds `Policy Renewals ▸` (8 items) and `Other Underwriting Settings ▸` (5 items); `Motor Certificates Management ▸` has a single spelling | P1 §2.4; P6 §2.1 |
| 6 | Search Engine only a menu item; Login not described | Login screen and the whole Search Engine form (11 entities, 3 search modes, `Advanced Policy Search`, `Show Account Balance`, result grid) documented | P1 00:24–00:54; P2 24:42 |
| 7 | Date picker not described | Mo–Fr columns only; keep the standard Odoo picker | P1 10:42; P6 01:16:22 |
| 8 | PIN/ID/phone/e-mail in clear (§7.4–7.11) | Real-person data: mask | P1 §5 #18 |
| **Clients, items, family** | | | |
| 9 | §7.2 ledger refs `SANLAMHSMC 3521 / 9422` | `SANLAMSMC 3521` (02/02/2026) and `SANLAMSMC 4422` (11/11/2026) | P1 §5 #1, #3 |
| 10 | §7.2 `CN −17,077.00`, `CN 5,977.00` | `SANLAMSMC 858` (11/02, KDK 119E, −17,077.00) and `SANLAMSMC 906` (04/05, KDB176Q, **−5,977.00**) | P1 §5 #2 |
| 11 | §7.2 `PA/642 … KDX 119F … UKHML283A5 … 17/11/26` | `PA7642`, reg `KDK 119E`, M-Pesa `UKHML2B3A5`, row date **19/11/2026** (17/11/26 12:30 PM only in the narration) | P1 §5 #4 |
| 12 | `PA` meaning unknown | `PA` = Payments-screen number: ledger `PA7642` = Payments List row 19 (cross-part) | P1 §2.5; P6 §3.1 |
| 13 | Ledger header `View Client's Account: [dropdown]` | Label `View Client's`, value `-Account-`; name+ID in a title strip, not inputs | P1 §5 #7 |
| 14 | §7.2 form from the 24:45 view only | Full form: Abbrev., Number, AccountNo, File No. + `Create new File No.`, DateOpened ×2 boxes, Residential Add., Place of Work, Date of Registration, Management Details (Group/Agent, Branch, Staff Incharge, Currency, Division/Category, `Prefred Ins. Co.`, Dormant Account, Send Notifications, thank-you SMS, thank Email); Control `Add Edit Save Delete Balance BF Find Client Cancel Close` | P1 §5 #5 |
| 15 | Client Type radios | `Individual Client` / `Corporate Client`, neither ticked by default; the Additional-Details sections are disabled until chosen | P1 §5 #6 |
| 16 | §7.3 Insured Items | + state matrix, Client's Name lookup-only, `Sum Insured 0.00` in Add, popup `Enter Name to Search`; `ITEMS414/KDA 514J`, `ITEMS1875/medical` | P1 §5 #10 |
| 17 | §7.4 calendar on the principal form | The calendar was on the **Spouse/Dependants** DOB | P1 §5 #11 |
| 18 | §7.4 only `Principal Member Details Saved.` | + red error block (3 bullets, exact text), `*` markers, Family Name mirrors Member Name, `Spouse/Dependant(s)` and `Beneficiaries` grey until saved | P1 §5 #12 |
| 19 | §7.5 Spouse/Dependants radios on one line | 3 × 2 layout, prefix `FM` (FM25), message `Family Member Details Saved.`, red `Saving.`, listing has no DOB column, no Family Name/contacts | P1 §5 #13 |
| **Policy Register, terms, transactions** | | | |
| 20 | §7.6 client popup heading `ClientID/Proposal No./Sum Insured` | That is the **panel** heading; popup `Enter Name to Search`, grid `Code │ Name │ Select` | P1 §5 #14 |
| 21 | §7.6 omits DMS File No. and lookups | `DMS File No. = EF3831` assigned on Save; four lookups with titles and samples | P1 §5 #15–16 |
| 22 | `Proposal No` pattern `{Class}/{YYYY}/{??}/{seq}` | Two real patterns: `101-MED/2026/05/36`, `102/MPC/2022/03/97`; the 3rd segment is not the current month (05 vs Nov) | P1 §5 #19; P2 §5 #17 |
| 23 | §7.7 Policy Terms | + state matrix (Edit greys Select and left buttons), `Selected Heading` shows `.`, the motor txn prints only Cover Summary, Limits, Excess, Special Clauses | P2 §5 #15 |
| 24 | §7.8 Transaction Type `NEW`, `RENEWAL` | Existing record: Transaction Type `RENEWAL BUSINESS`, Endorsement Type `RENEWAL` (two dropdowns); `NEW` text NOT SHOWN | P2 §5 #1 |
| 25 | §7.8 fields only | + checkboxes `Add To Expected Endorsements Tasks`, `This Credit Note Cancels Cover`; `Transaction Date` mandatory; **no Department row**; Date From/To editable in drafts only; `Prefix`/`Number`/`Ref. No.` split; `Insurer Ref. No.` free text | P2 §5 #2, #18 |
| 26 | `Approve Transaction` | `Approve Txn.`; full enable/disable matrix per state | P2 §5 #3 |
| 27 | State machine Draft → Approved | `Passed By` is stamped on save, `Approved By` red `NOT APPROVED`; legacy data shows self-approval | P2 §5 #19 |
| 28 | `Pro-Rate Premium` amount field | A (greyed) **checkbox** | P2 §5 #4 |
| 29 | §7.8 premium fields | + label `Renewal Premium` on renewals, `Currency KSHS`, `Detailed Calculator` button, Exchange Rate `0/0.00`, radios zero the fields on Detailed | P2 §5 #5 |
| 30 | FR-TXN-03 Detailed Calculator "vehicle tariff" | Separate page, calculator lookup (CALC1, 2, 5, 6, 14, 15, 28, CALCStd1 …), row/section structure, `Select` per row, `Update Premiums`, levy base = Total Basic after additions, sample 1,747.00 | P2 §5 #8 |
| 31 | §7.9 Insured Vehicles List | Title `Policy Transaction Vehicle(s)`, `Single Vehicle/Fleet` radios, `ItemsCode`; Motor Vehicle Details + Accessories, Fleet Name, Other Details, Attach Logbook, Log Book Ref./Name, View/Remove Log Book, Import Fleet, `Search(Reg. Number)` | P2 §5 #12 |
| **Premium maths** | | | |
| 32 | §10 "Net Premium = 48,300 × 0.905 + 218 = 43,929.50" hypothesis | Retention = 10 % commission × 0.95 (5 % WHT) = 9.5 % of basic; screen 43,930 = 48,518 − 4,588 | P2 §5 #6; P4 §4.2 |
| 33 | BR-13 stamp "presumed KShs 40, confirm" | **40.00** confirmed (CALC1 template; Excel `-40`) | P2 §5 #7; P4 §5 #2 |
| 34 | BR-13 stamp eliminated on RENEWAL | Not that simple: 40 inside LEVIES on a SANLLIANZ renewal; absent on CIC/MD renewals, ADDITIONAL, REFUND. Mark unproven | P5 §5 #6 |
| 35 | §10 "levies and commission round **half-even**" | Levies and WHT round **half-up per levy** (12.5→13, 22.5→23, 32.5→33, 192.5→193, 202.5→203, 186.5→187; WHT 112.5→113). The PRD examples (96.60, 120.75) do not discriminate. Commission .5 not evidenced | P5 §5 #7; P3 §3.1 |
| 36 | BR-3 "tax of exactly 5 %" | 5 % rounded half-up to whole KES on the Booked list (2,250 → 113), refunds negative; Excel to the cent | P5 §5 #9 |
| 37 | §10 commission 10 % | Per class/insurer: 10 %, 20 %, 25 %, up to 39.82 % (education/life) | P6 §5 #10 |
| 38 | BR-20 instalments up to 3 | Four instalments seen (F0011 2025); plan tab never opened | P2 §4.11 |
| **Printing and documents** | | | |
| 39 | §7.10 printing options generic | Option matrix per report (§3.2.10): radio order, copies disabled for Risk Note, Invoice forces no terms, `Show Net Payable` risk-note-only, button label follows report | P2 §5 #9; P3 §5 #9 |
| 40 | §7.11 Invoice lines | Confirmed + `CLIENT'S COPY` red in the premium box, no bank details, title shows the txn ref, `EMAIL` label holds the phone number (bug), `DATE` = transaction date | P2 §5 #10 |
| 41 | §7.12 Risk Note "2 pp." | Viewer shows `1 of 1`; `Risk Note No` label; MOBILE and a real EMAIL; **no EXCLUSIONS** on this motor note; Limits/Excess bullets have no amounts; `Total Premium Due From Client`; letterhead text | P2 §5 #11; P3 §5 #10 |
| **Receipts, payments, accounts** | | | |
| 42 | §7.13 receipts lookup "adds PYM5 ORANGE MONEY" | Identical list on Payments and Receipts (PYM4, 18, 1, 2, 6, 19, 9, 3, 5, 7 …), sorted by name | P3 §5 #1 |
| 43 | GL name `NCBA - FLOAT` | `NCBA FLOAT` (no hyphen); dropdown order `Banks Control, EQUITY MAIN, NCBA - Commissions, NCBA - Premiums, NCBA FLOAT, NCBA MAIN, Petty Cash` | P3 §5 #2; P4 §5 #8 |
| 44 | Payments screen state | Opens in Add mode; Insurer `Search` disabled for `Pay Client`, both enabled for `Direct Payment`; Payee grey after MPESA; `Schedule No` is a label only; two exact button rows | P3 §5 #6 |
| 45 | Receipts screen | Two-pane layout with blank `Receipt Allocation`; browse vs add states; `Cancel Receipt` ≠ `Cancel`; no Insurer/Schedule/Payee; defaults of the two checkboxes; `RE####` | P3 §5 #7; P4 §5 #9 |
| 46 | FR-PAY-03 remittance to be built from scratch | Birthmark already has `Premium Remittance ▸` (Verify Receipts Allocations, Remittance Schedules, Remittance Schedule Transactions) and a `Schedule No` on Payments | P3 §5 #3 |
| 47 | FR-ACC-01 seven bank/cash accounts | Real chart: 43+ accounts on page 1 of 3, 5-digit codes, 3 types (`Ledger Account`, `Cash Book`, `Petty Cash Account`); `12014 Miscellaneous Credits` under group 14; `12040 Withholding Tax` is an asset | P6 §5 #7 |
| 48 | BR-21 `NCBA - Commissions` unused | Corroborated (0 rows); commission receipts go to `NCBA MAIN`; one anomaly RE1336 on `NCBA - Premiums` | P4 §5 #13 |
| 49 | FR-PAYR-01 "no payroll screen"; "print cheque(s)" | Staff Member Details and Payroll Schedule shown; buttons are `Delete Payroll … Close And Post Payroll`; no Print Cheque | P6 §5 #8 |
| **Reports** | | | |
| 50 | §7.15 Excel formula `=(C36-40)*100/100.45*0.45*…*0.95` | **`=(C36-40)*100/100.45*0.1*0.95`** (no 0.45 factor) | P4 §5 #1 |
| 51 | §7.15 Excel columns | + exact headers (`WITHTHOLDING TAX`), rows 4–40 data, row 41 totals, `E=C−D`, `F=E−G`, Thayu medical block, Summary of Payments block (696,423.68) | P4 §5 #4; P5 §5 #12 |
| 52 | Receipts List `SUB TOTAL 798,405.00` on p.6 | Clients 779,465.00; Commissions 169,787.60; Miscellaneous 27,031.00 | P4 §5 #5 |
| 53 | Receipts List sections / columns | Third section `MISCELLANEOUS RECEIPTS`; leading unlabelled row-number column; name column holds insurer/category; full parameter form with 5 display options and `Show Clients' Receipts Only` | P4 §5 #6–7 |
| 54 | `ACCOUNT BALANCE` semantics unknown | Client's current outstanding balance (same value repeated per client; brackets = credit) | P4 §5 #15 |
| 55 | §7.15 Insurer Statement "output not shown" | Summarized (10 columns + ageing box) and Detailed (17 columns) shown | P5 §5 #1, #17 |
| 56 | `Balances To Show` radios | Three **checkboxes**, disabled unless `All Insurers`; `Select Insurers` is a third scope radio; Name has a code box | P5 §5 #2 |
| 57 | One insurer report | Six insurer reports in the menu | P5 §5 #3 |
| 58 | Production List | Full 14-row output, default dates 01/11–30/11, always grouped by branch/unit with `Branch Totals`/`Currency Totals`, continuous row numbering, DN counter global | P5 §5 #5 |
| 59 | Booked Business Commissions "15 columns incl. Type and Vt Tax" | **14** columns, `W.Tax`, no `Type`, `Business` = NEW/RENEWAL/REFUND/ADDITIONAL; branch groups with `Totals KSHS`; no display options | P5 §5 #8 |
| 60 | Receipt numbering `RE####` | Allocated at entry (RE1407 dated 02/11 > RE1322 dated 03/11); DN one global sequence; credit/refund separate | P5 §5 #15 |
| 61 | DN/CN/PA type codes | Insurer statement types `BF`, `DN`, `CN`, `RE`, columns `D.PAY.`, `PYMNTS.` | P5 §5 #16 |
| 62 | §7.15 IRA "Premiums And Commissions … Output = Spread of Business" | Two different reports: by **policy class** (29 rows on page 1 of 2; optional policy count) and by **insurer** (23 rows + totals 1,062 / 63,406,642.00 / 7,059,794.00; PRD "20+" and omitted ABSA LIFE) | P6 §5 #1–2 |
| 63 | Payments List `[?]` | Columns `DATE │ PAID FROM │ PAID TO │ PAYMENT NUMBER │ NARRATION │ BRANCH │ INS. REF. │ REF NO │ AMOUNT`, 24 rows, `SUB TOTAL 1,115,533.00`, `PA####`, Export = PDF | P6 §5 #3 |
| 64 | New screens absent from §7 | Account Breakdown, Final Accounts form, report viewer behaviour, Staff Member Details, Payroll Schedule | P6 §5 #9 |
| 65 | Date defaults | Month-end `Date To` on Payments List, Account Breakdown, Receipts List (first display); today on Final Accounts; calendar year on IRA forms | P6 §5 #11; P4 54:41 |

---
## 7. GAP ANALYSIS (Birthmark vs the Odoo module)

Severity: **High** = wrong numbers or wrong regulatory/management output, or a core workflow impossible; **Med** = visible feature or field missing, or behaviour differs in a way users will notice; **Low** = cosmetic, convenience or not demonstrated. IDs are stable labels (referenced elsewhere in this document); the table is sorted High → Low. "Evidence" points to the section of this document.

### 7.1 Prioritised gaps

| ID | Sev. | Area | Birthmark | Odoo today (CODE) | Recommended fix |
|---|---|---|---|---|---|
| G-01 | **High** | Reports: credit/refund sign | Refunds/credit notes are **negative** in Production List and Booked Commissions (`(1,750.00)`, `(175.00)`, `(9.00)`, total `(1,758.00)`); totals net them (§4.9, §4.10) | `_production_rows`, `_commissions`, `_ira_premiums`, `_ira_spread`, daily analysis use `txn.basic_premium`, `commission_amount`, `due_premium` as stored (positive) even when `note_type == 'credit'`; only `broker.commission.line` is signed | Multiply premium, commission, WHT, levies, total by −1 when `note_type == 'credit'` in every list builder and in IRA aggregates. Add T7/T10 tests |
| G-02 | **High** | Production List layout | Always grouped by organisational unit (`DIRECTOR SUPPORT - TMD`, `Head Office`, `Thika Branch`) with `Branch Totals` and red `Currency Totals KSHS`, continuous row numbers, `TYPE` = NEW/RENEWAL/REFUND/ADDITIONAL, `Show Risk Notes Emails Report` option (§4.9) | `Just A List` → single group `All`; no row numbers; `TYPE` = NEW BUSINESS/RENEWAL BUSINESS/ENDORSEMENT; no unit master beyond branch | Default grouping by branch/unit even for `Just A List`; add row numbering; map TYPE (endorsement → ADDITIONAL / REFUND from endorsement type or note type); add the 3rd unit (director-support) to `broker.branch` or a department master once its meaning is confirmed (OQ-36) |
| G-03 | **High** | Booked Business Commissions columns | 14 columns, `W.Tax`, `Business` = NEW/RENEWAL/REFUND/ADDITIONAL, grouped by branch with `Totals KSHS` (§4.10) | 15 columns copied from the wrong PRD (`Type`, `Vt Tax`), `Business` shows the class name, grouped by insurer, no totals rows | Replace headers with Birthmark's 14, group by branch, add per-group and currency totals |
| G-04 | **High** | Commission rate model | Rate differs per class and per insurer (10 %, 20 %, 25 %, 39.8 % life) and IRA classes are insurer-specific; rate shown per transaction (`Rate %`) (§4.9–4.12, R7) | One `default_commission_rate` per policy class, copied to the transaction | Add an insurer × class commission table (`broker.commission.rate`) used to prefill `commission_rate`; keep the per-transaction override. Seed from the broker's agreements (OQ-8) |
| G-05 | **High** | Debit/credit note numbering | **One global counter** for all insurers/classes (`CIC/MPC 3697`, `APA/MPC 4387` … `GA/MPC 4472`); **separate counter** for credit/refund notes (`997`, `998`, `1002`, `1003`) (§5 R3) | One sequence per prefix, restarting at 0001; credit notes share the debit sequence | Use two global sequences (debit, credit) and format `<insurer prefix>/<class suffix> <n>`; add migration step to start from the broker's last numbers (4472 / 1003 at 25/11/2026) |
| G-06 | **High** | Payments List | `PAID FROM` = client, `PAID TO` = insurer code, long narration incl. `INSURER RCPT NO. n DATED d`, blank `INS. REF.`, single `DIRECT PAYMENTS` section, `SUB TOTAL`, `PA####` (§4.6) | `PAID FROM` = branch/company, `PAID TO` = partner (client for direct), `INS. REF.` = insurer name, narration cut at 60, no sub-total, grouped by payee type | Rebuild `_payments_list`: payer = client (or paid-from journal for pay-insurer), payee = insurer short code, append insurer receipt no./date to narration, full narration, subtotal, branch filter |
| G-07 | **High** | Receipts List | `ACCOUNT BALANCE` = client's ledger balance; five display options incl. `Earnings And Payable Amounts` and `List Of Policies Payable Per Insurer`; `Show Clients' Receipts Only`; row numbers (§4.5) | `ACCOUNT BALANCE` = running total of the receipts shown; no display options; narration cut at 60; Insurer search ignored | Use the client's receivable balance at `date_to`; implement display options (they are Birthmark's remittance view, see G-26); filter by insurer; row numbers; full narration |
| G-09 | **High** | IRA Premiums And Commissions | Checkbox `Show the Number of Policies Per Class` belongs to *Premiums And Commissions* (adds a `No.` column); Spread has no checkbox; classes insurer-specific; calendar-year default (§4.11–4.12) | `No.` always printed on Premiums; checkbox switches the **Spread** to insurer/class rows; month-to-today default; credit notes unsigned (G-01) | Swap the checkbox: make `No.` optional on Premiums, remove class breakdown from Spread; default dates 1 Jan–31 Dec; per-insurer class variants (G-04) |
| G-08 | Med | Payment/receipt numbers on ledgers | `PA7642` (payment) and `RE1320` (receipt) shown as ledger refs; type `PA`/`RE`; narration for DN/CN = class name + reg | Payments numbered `PAY####`; client statement prints the Odoo `account.payment` name (e.g. `BNK1/…`) and types every payment `PA` (also client receipts); narration adds the insurer name | Rename sequence prefix to `PA`; show `broker.payment.name` / `broker.receipt.name` as ref, type `RE` for receipts; keep class + item narration without the insurer when the class already names it |
| G-10 | Med | Insurer receipt evidence (BR-15) | Insurer receipt no. and date inside every payment narration; used to clear IRA outstanding-premium reports | Separate fields only on `direct` payments; not required; not printed on Payments List; not on `Pay Insurer` | Show the two fields for `direct` and `insurer` payments, warn (not block) when empty, append to narration/list (G-06) |
| G-11 | Med | Search Engine | 11 entity types × Name/Acc.No./Other, `Advanced Policy Search`, `Show Account Balance`, `Open` (§3.1.1) | Menu opens the Clients list | Add a search wizard/command with entity selector (client, insured, reg no., policy no., proposal, insured item, insurer, supplier, agent) and an account-balance toggle |
| G-12 | Med | Claims Mgt. and Medical Fund Mgt. | 14 + 7 menu items; no screens demonstrated | `Coming Soon` placeholder dialogs | Schedule a discovery session with the claims officer before any build; keep placeholders until then |
| G-13 | Med | Policy renewals workflow | `Generate Renewal Notices`, `Validate Renewal Notices`, `Renewal Follow Up Notes`, `Renewals SMS`, `Renewals Emails`, `Generated Renewals List` | Renewal List and Un-Renewed List only; `Renew Policy` creates the transaction | Add notice generation + SMS/e-mail (use `renewal_status_id`, mail/SMS templates, activities for follow-up notes) |
| G-14 | Med | Motor certificates and valuations | `Motor Certificates Management ▸`, `Motor Valuations Management ▸`, buttons `Motor Certificate`, `Valuation Register` | none | Discovery needed (children NOT SHOWN); CIC issues no certificate, other insurers do (N) |
| G-15 | Med | Missing reports | Sub Agents ×4, Suppliers ×3, Insurers' Ageing Balances, Insurers' Balances Summary, Debtors Summary vs Debtors List, Production Analysis ×5, Production Vs Collections, Production/Collections/Remittances/Commissions List, Expected Commissions Summary, Commission Statements, Medical Policies Data Sheet, Marine Declaration, List of My Insurers (§2.6) | Not built (some partly via pivots, group-bys, native Aged AR/AP) | Build in the order the broker uses them: month-end bundle (Production by class and by insurer, commissions booked/expected/received) first; layouts need samples (OQ-40) |
| G-16 | Med | Printing Options behaviour | Default report = Debit Note; Invoice forces *Do Not Show Policy Terms* and `Show Net Payable` off; Risk Note forces `Show Premium Breakdown`; `Show Copy Name` off for Debit Note, on for Invoice; button label `Send Risk Note on Email` for Risk Note; red `Processin…` (§3.2.10) | Default Risk Note; invoice keeps `show_terms = show` (prints clauses); premium breakdown not forced; `Show Copy Name` default on; email always uses the debit-note template on the posted debit note | Apply `onchange` rules per report type; per-type defaults; mail templates per document; require approved txn only for debit note |
| G-17 | Med | Invoice bank details / `Invoice Details` | A place to add extra text (bank details) to the invoice (NOT opened) | none (email template mentions "NCBA Premium Account (see invoice)") | Add `invoice_notes` on the transaction (or company bank block) printed on the invoice; confirm content with the broker |
| G-19 | Med | Client screen fields | File No. + `Create new File No.`, Staff Incharge, Currency, Preferred Ins. Co., Dormant Account, Send Notifications / thank-you SMS / e-mail, Residential Add., Place of Work, Date of Registration, Tel. (Fixed Line), `Balance BF`, `Find Client`, `Registered Mails` tab, defaults (`P.O. Box`, Branch `Head Office`, Currency KES) (§3.2.1) | Missing (see §3.2.1 GAP cells) | Add the fields (partner `user_id` for Staff Incharge, boolean flags, extra Char/Date fields), an opening-balance wizard, defaults from `broker_default_branch_id` (setting exists but is never read) |
| G-21 | Med | Vehicle screens | Accessories, Fleet Name, Other Details, Attach Logbook, Log Book Ref./Name on the form; `View/Remove Log Book`, `Import Fleet`, `View Vehicle Policies`; `Policy Transaction Vehicle(s)`: Single/Fleet, Create New/Select Existing, Remove Vehicles, Mark All (§3.2.8–3.2.9) | Model has `accessories_value`, `fleet_id`, `other_details`, `logbook_*` but the vehicle form omits them; no import, no vehicle policies button | Add the fields to the vehicle form; Import Fleet wizard (Excel); smart button to policies; "Select existing vehicle" action on the transaction items page |
| G-23 | Med | Detailed calculator | Rows `Broker Rate Percent (%)`, section subtotals (`Total Basic Premium`, `Premium Rate Difference Amount`, `Total Premium From Client` 1,747.00), `Values` column, add-on values 0.00 until `Select`; other calculators (CALCStd1, Motor Fleet, Last Expense) (§3.2.7) | CALC1 seeded except Broker Rate row; wizard shows main/additions/deductions/basic/flat only; prefilled windscreen/radio values (15,000/20,000) from the vehicle; Motor Fleet and Last Expense selectable but not implemented; flat charges written into `policy_charges` | Add the missing row and totals incl. statutory and total-payable preview; clarify Select semantics (OQ-3); hide unimplemented calculators or build them |
| G-25 | Med | Commission rounding | `4,588.50 → 4,588` (golden vector); no other .5 case | `ROUND_HALF_EVEN` on commission (code comment cites the golden vector), half-up on levies and WHT | Ask the broker (OQ-9); if unresolved, keep and document; add tests for 0.5 ties |
| G-26 | Med | Remittance schedule output | Excel columns incl. `INSURER'S PREMIUM`, `POLICY NO. / REG NO.`, `TYPE OF COVER`, insurer grouping, `SUMMARY OF PAYMENTS TO BE DONE`, medical-group block (§4.14) | Lines show paid/commission/WHT/remit; no printable or Excel schedule; no per-insurer summary; medical group not modelled | Add the missing columns to `broker.remittance.line`, an Excel/PDF export and the summary block; decide gross-remit rule for group medical (OQ-29) |
| G-28 | Med | Chart of accounts | 5-digit chart (43+ accounts on page 1 of 3), types `Ledger Account`/`Cash Book`/`Petty Cash Account`, codes `12030 NCBA - Premiums` … `12140 Banks Control`; `Main Accounts`/`Sub Accounts` screens | `l10n_ke` chart + 5 invented 6-digit accounts (`210700`, `400910`, `400920`, `112000`, `120010`) + 6 journals | Obtain pages 2–3, map the broker accounts to `l10n_ke` (D-6) or import the broker's chart; keep journal names as is |
| G-31 | Med | Insurer Statement | `Select Insurers`; three balance checkboxes; menu variants `Transactions List`, `As Per Allocation`; address block with P.O. Box/town/tel/fax; BF gross vs nett; commission receipt from insurer shown as `RE` (§4.7) | One/All only; balances as single choice; short block; BF single value; receipts of type *Commission* post to the insurer's **receivable**, so the payable-ledger statement probably omits them (only type *From an Insurer* is payable) | Decide the ledger treatment of insurer commission receipts; make balances multi-select; add `Select Insurers`; confirm variants with the broker (OQ-35) |
| G-32 | Med | WageNet menu | Payroll Settings, Earnings, Allowances/Benefits, Non-Statutory Deductions, Departments, Designations, Pension Schemes, Standard Salary Figures, Salary Advances, Annual Payroll Schedule, Payroll Reports | Staff Members, Monthly Payroll Schedule, Salary Rules only | Expose Employees ▸ Departments/Jobs, Contracts (salary), payroll configuration and reports; salary advances/pension as rules or contributions; verify Kenyan statutory fields after install |
| G-33 | Med | DMS | 6 menu items; `EF####` file numbers per policy/staff; `DMS-Files` tabs | Only `View/Search Documents`; policy/client "D.M.S." is `ir.attachment`, not Odoo Documents | Link Documents folders/tags to client, policy, staff; create Document Types/E-File categories as tags; show `EF####` on the folder |
| G-34 | Med | CRM System | Assignments Register/List/Types/Status, bell `0 Assignment(s)`, portal, feedback, mail registers | `Assignments List (To Do List)` opens the **CRM pipeline** (`crm.crm_lead_action_pipeline`), same action as Business Leads | Point it to activities (`mail.activity`) and add the counter to the dashboard; defer portal/feedback/mail registers |
| G-42 | Med | Editable statutory fields | `Training Levy`, `P.H.C.F.`, `Stamp Duty` are white (editable) in a draft; P5 shows levies computed on a different base (DN 4408: 152/190 on 76,000) | Computed read-only | Add audited manual overrides (`levy_override` flag) so unusual cases (endorsement bases) can be keyed; default to the computed value |
| G-44 | Med | Receipt printout / cheque | `Preview` on Receipts; `Preview Voucher` and `Print Cheque` on Payments | No receipt report; voucher only; no cheque layout | Add a Receipt PDF (letterhead, allocation breakdown per the two checkboxes); cheque layout once the bank format is known |
| G-52 | Med | Premium Finance (Inhouse) | menu with children; payment mode `IPF`; chart `12500 Premium Financing`; payment of 242,084.00 via IPF | none | Discovery; until then IPF stays a payment mode |
| G-56 | Med | Guessed report layouts | `Daily Analysis`, `Debtors`, `KYC Compliance`, `Management Summary` never shown | Daily Analysis = Production List clone; Debtors/KYC invented layouts | Get printed samples before UAT |
| G-18 | Low | Policy Register | `Policy Summary`, `Policy History`, `Co-Insurance Breakdown` screen, Client's Branch, ClientID display, defaults (Sub Agent `INDIVIDUAL/N/A`, Branch, Status) | Chatter tracks status only; co-insurance in a tab; no summary | Add a Policy Summary report; track more fields; default sub-agent record `INDIVIDUAL` |
| G-20 | Low | KYC % | `40 %` (A0013), `80 %` (F0011), formula unknown | Equal weight over 9 fields (7 for companies); F0011-like data would show 100 % | Calibrate with the broker (OQ-16) |
| G-22 | Low | Family members | `ME##` principal / `FM##` dependant; DOB mandatory for principals; Family Name mirrors Member Name; dependant form has no Family Name | One `ME##` sequence; DOB optional; Family Name required and not mirrored | Add `FM` sequence for non-principals; onchange mirror; require DOB for principals; default family name from principal |
| G-24 | Low | Stamp-duty rule | 40 on NEW and on one SANLLIANZ renewal | Default NEW only + manual switch | Keep; add per-insurer/class default once the rule is known (OQ-5) |
| G-27 | Low | Maker–checker | Self-approval possible; `Passed By` stamped on save | Extra `Passed` state and four-eyes block (managers may override; company switch) | Intentional tightening; keep, document for users, consider auto-pass on save for the maker |
| G-29 | Low | Account Breakdown | Branch filter, `Type` dropdown, `Load Data`/`Preview`, B/F and C/D rows dated Date From | Native General Ledger | Accept native; add analytic branch only if branch reporting is required |
| G-30 | Low | Final Accounts | One form: report radio, YTD vs Period Activity, financial year, branch | Three native reports | Accept native; add presets |
| G-35 | Low | Business Dev. | Quotations ×4, Targets/Budgets, Business Leads Status, Enquiries'/PQs'/Targeted Proposals' Types | Leads and pipeline only | Defer (not demonstrated); `sale` and CRM stages if wanted |
| G-36 | Low | Approvals List | One list for all approvals | Two menu entries (transactions, receipts); payments missing | Add `Approvals List (Payments)` |
| G-37 | Low | UI patterns | Add/Edit/Save/Cancel button matrix, `Validation Messages` box, lookup popups, tab-button strips | Native Odoo form behaviour | Accept; do not reproduce |
| G-38 | Low | Defaults | Currency KES, Branch Head Office, Payment Type `Pay Client`, `Exch. Rate 0`, `Date To` month end, Sub Agent N/A | Different defaults (`Pay Insurer`, `Exch. Rate 1.0`, `Date To` today) | Align where users will notice (Payment Type, branch) |
| G-39 | Low | Home | `0 Assignment(s)` bell | Dashboard stat buttons | Add activity counter |
| G-40 | Low | Report viewer | In-app viewer with Find/Print/PDF/Export | Download PDF | Accept; add Excel export for list reports (OQ-39) |
| G-41 | Low | Premium/Main rule | RE1336 shows a commission receipt posted to `NCBA - Premiums` | Blocks only client/excess receipts outside the Premium journal | Add a warning for commission receipts to the Premium journal |
| G-43 | Low | Transaction left panel | Policy No., Insured Item, DMS File No., Insurer ID, class code, co-insurance box | Insurer name only | Add related read-only fields |
| G-45 | Low | Ledger narration | `<class> <reg>`; M-Pesa narration copied from the payment | Insurer + class + items | See G-08 |
| G-46 | Low | Client code generation | per-letter counter | `max()+1` per letter query, not locked | Use a sequence per letter or a DB lock |
| G-47 | Low | Policy segment / PIN | Client Segment editable on the policy; Insured's PIN and Occupation auto-copied | Segment read-only (related to client); PIN/occupation only used as print fallback | Make segment a stored field defaulted from the client; copy PIN/occupation on client change |
| G-48 | Low | Policy dates | Date To auto = Date From + 12 months − 1 day (I) | manual | Onchange default |
| G-49 | Low | Transaction type list | `RENEWAL BUSINESS` + endorsement types; unseen others | Invented seed lists | Replace with the broker's real lists (OQ-1) |
| G-50 | Low | Insured Items | `List of Items`, `ClientID`, `Standard Templates`, `Policy Register` button | Plain form/list | Add policies smart button; templates later |
| G-51 | Low | Sub Accounts / Main Accounts | Two separate screens | `Main Accounts / Bank Journals` only | Clarify after seeing the screens |
| G-53 | Low | Post Dated Cheques | own screen | Approximated by cheque-mode receipts/payments dated in the future | Confirm screen with the broker |
| G-54 | Low | Utilities | `Compose And Send Email`, `Left Messages (List)`, `Leave Applications`, `Change Password`, `Log Out` | No menu entries (native features) | Add `hr_holidays` Time Off link if wanted; otherwise native |
| G-55 | Low | Resources | Home Page Background, Learn Birthmark9, Post a Question, Request Training | none | Not needed |

### 7.2 Test coverage gaps (rules that have a Birthmark vector but no test)

| Rule | Missing test | Vector |
|---|---|---|
| R4 levy .5 ties | `price_premium` for 5,000 / 11,250 / 13,000 / 77,000 / 81,000 / 93,250 | §5.7 T1–T6 |
| R8 WHT .5 and negative | WHT on 2,250, 350, (175) | T2, T5, T7 |
| R5 stamp on renewal override | renewal with `charge_stamp_duty = True` | T6 |
| R10 detailed calculator | CALC1 → 1,747.00 | T9 |
| G-01 credit-note sign | production/commission rows for a credit note | T7, T10 |
| R3 numbering | global DN counter and credit-note counter | after G-05 |
| R18 remittance vector | Excel D36 and 37-row sheet | T8 |
| R17 insurer receipt evidence | warning when empty | after G-10 |
| R21 renewal | `action_renew` and policy date advance on approval | – |
| R22/R25 | credit note cancels cover; nil endorsement | – |
| R27 insurer statement | figures (−49,477 …) and ageing | §4.7–4.8 |
| R31 KYC | percentage vectors | after OQ-16 |
| §4.6 / §4.5 | Payments List and Receipts List column mapping | T11, T12 |

---

## 8. Open questions still needing the client (deduplicated)

Numbering is stable. Items marked ★ block a build item in §7.

**Premium, charges, commission**

| # | Question |
|---|---|
| OQ-1 ★ | Full option lists of the `Transaction Type` and `Endorsement Type` dropdowns (is there `NEW`? `REFUND`? `ADDITIONAL`?) and when the two checkboxes (`Add To Expected Endorsements Tasks`, `This Credit Note Cancels Cover`) are visible. |
| OQ-2 | Layout of `Show Commissions` (commission %, rate, broker/agent split, WHT). |
| OQ-3 | Detailed calculator: what do the `Select` buttons do (toggle an add-on? prompt a rate?), what exactly does `Update Premiums` write back, what is `Broker Rate Percent (%)`, why are Windscreen/Radio Values 0.00 while the vehicle has 15,000/20,000, why does NCD show 1,700.00, remaining calculator codes, what is `CALCStd1`, what do `Motor Fleet` and `Last Expense` calculators do. |
| OQ-4 | Does `Pro-Rate Premium` convert Annual into Basic (basic = annual × days / 365)? |
| OQ-5 ★ | Stamp-duty rule: why does the SANLLIANZ MC TP renewal carry 40 while CIC/MD renewals do not (per insurer, class, policy year)? Is `S.DUTY` inside LEVIES on the Production List but its own column on the statement? |
| OQ-6 | Commission basis: is commission = rate × (premium − levies − stamp)? Do `Admin Fees` / `Others` ever carry values? |
| OQ-7 | DN `APA/MPC 4408` levies 152/190 equal 0.2 %/0.25 % of 76,000, not of 62,000: manual entry, pre-endorsement premium, or error? |
| OQ-8 ★ | Source of per-insurer/per-class commission rates (Excel uses 10 % for everyone; reports show 10/20/25 %, 39.8 % life). |
| OQ-9 ★ | Commission tie rounding: 48,300 × 9.5 % = 4,588.50 appears as 4,588 — is the commission rounded half-down/half-even, or kept unrounded with the net rounded half-up? Which one appears on the Booked Commissions list? |
| OQ-10 | Instalments: is there a limit (observed four payments), and what does the `Premium Payment Plan` tab contain? |

**Numbering and identity**

| # | Question |
|---|---|
| OQ-11 | Meaning of the 3rd Proposal No. segment (`05` for a Nov-2026 medical policy, `03` for March) and of the Policy No. segments `01/070/1/001813/2022/03`; is the final counter per class (36, 97) and never reset? |
| OQ-12 | Is the ClientID number per letter (inferred from `F0029`/`G0029`)? What decides the `Abbrev.` for joint or corporate names (`K.F.L. & M.S.O.O.`)? |
| OQ-13 | Debit-note, credit-note, receipt and payment counters: global or per branch/user; why gap RE1345–RE1400 and out-of-order RE1407/RE1410–RE1431; why PA7168 dated 29/11/2026? |
| OQ-14 | Was draft `DFT1261` kept or discarded when `DFT1262` was created; at which step is `Passed By` stamped (Add, Save, vehicle step)? |

**Clients, policies, items, family**

| # | Question |
|---|---|
| OQ-15 | Second (unlabelled) box next to `DateOpened`; what does `Create new File No.` create; what do `Balance BF` and `Find Client` do? |
| OQ-16 ★ | How is `NN% KYC Data Compliant` computed (fields, weights)? Data points: A0013 = 40 %, F0011 = 80 %. |
| OQ-17 | How are family members linked to the medical insured item (`ITEMS1875`, type Family)? What do `Beneficiaries`, `Search For Insured Member` do? Why did the principal Save show three "must be entered" errors with filled fields? |
| OQ-18 | What auto-fills `Client Segment` and `Date To` on the Policy Register; is `Policy No.` mandatory at save; is `Insured's Name(s)` editable independently? |
| OQ-19 | Search Engine: `Other Options` dropdown values, `Advanced Policy Search`, format of `Show Account Balance`. |
| OQ-20 | Ledger: what does `Open` do per row type (DN → transaction, PA → payment)? Other `View Client's` values? |
| OQ-23 | Can an **approved** transaction be edited or deleted (the Edit/Delete buttons are enabled on an approved record)? |

**Documents**

| # | Question |
|---|---|
| OQ-21 ★ | `Invoice Details` (bank details), Debit Note layout, `File Copy` layout, `Send … on Email` dialogs; is the `Regulated by … (I.R.A.)` footer on the Risk Note; why no Exclusions and no amounts under Limits/Excess. |
| OQ-22 | Screens never opened: `Premium History`, `Detailed Premium`, `Valuation Register`, `Motor Certificate`, `Medical Cards Notes`, `Policy History`, `Policy Summary`, `Co-Insurance Breakdown`, `Allocate Credit Note`, `Policy Terms Format` values (`Birthmark 7 - Format`, others?). |

**Money**

| # | Question |
|---|---|
| OQ-24 ★ | Which fields are mandatory on Payments/Receipts and what are the error messages; does the Payment Mode list continue beyond RTGS (PYM8, PYM10–PYM17); which modes enable `Payee` and `Print Cheque`? |
| OQ-25 ★ | Allocation screen: grid columns, partial and over-allocation, split across debits, fate of an unallocated remainder. |
| OQ-26 | Effect of `Show Current Account Balance` and `Show Allocation Breakdown` (printout, right panel, or both). |
| OQ-27 | Receipt types `Commission` and `From an Insurer`: does the Client block become an Insurer block? Meaning of `Excess Receipt`. Which receipt types map to which GL account; how is `GL Account Ref.` populated? |
| OQ-28 ★ | WHT: does the insurer withhold 5 % on commission and remit to KRA (Excel pays E = F + G to the insurer)? Does the broker receive a certificate? Is net-of-WHT commission the income figure? |
| OQ-29 | Excel: why do 8 rows omit the −40 in D (1, 2, 5, 6, 34–37)? Row 6 HOME vs MOTOR; is group medical (Thayu) always remitted gross and added to Madison; formulas D56 and column G. |
| OQ-30 | RE1336 (commission to `NCBA - Premiums`): error or practice? Role of `Banks Control`. |
| OQ-31 | Does the system allow back/forward-dated and out-of-sequence documents (Payments List row 24)? |

**Accounting**

| # | Question |
|---|---|
| OQ-32 ★ | Chart of Accounts pages 2–3 and the edit screens (`Main Accounts`, `Sub Accounts`); `Premium Finance (Inhouse)` and `Journal Voucher Transactions` children; Account Breakdown `Type` options and `Preview` layout; Final Accounts outputs (TB, P&L, BS layout, branch totals). |

**Reports**

| # | Question |
|---|---|
| OQ-33 | Receipts List pages 3, 5, 7 (rows 26–32, 39–47, any grand total); outputs of the four non-default display options; exact `ACCOUNT BALANCE` semantics and sign. |
| OQ-34 | Payments List: outputs of `Showing Allocation Totals` / `Showing Earnings`; is `MD` Madison; is `INS. REF.` ever populated; relation to `Premium Remittance`. |
| OQ-35 ★ | Insurer Statement: ageing bucket rule (buckets sum to 2,226,283.71 and cannot be reproduced from the nine lines); which menu variant gives which format; behaviour of `All Insurers`, `Select Insurers` and the balance checkboxes; why toolbar `1 of 2` vs footer `Page 1 of 1`. |
| OQ-36 ★ | Production List: what puts a document under `DIRECTOR SUPPORT - TMD` vs `Head Office` vs `Thika Branch` (salesperson, department, client branch)? Are "branch" and "department" the same master? Outputs of the other 8 Search Options and 8 Group-By options and `Show Risk Notes Emails Report`. |
| OQ-37 | Booked Business Commissions: Thika and grand totals (expected 8,311 / 32,448 net). |
| OQ-38 | IRA: page 2 of Premiums And Commissions (MOTOR PSV onward); same base as Spread (basic or gross premium; policies or transactions counted)? How are motor classes consolidated for the IRA worksheet? |
| OQ-39 | Export dropdown: only `PDF (PortableDocFormat)` seen; are Excel/Word/CSV available? |
| OQ-40 | Layouts of menu-only reports in v1 scope (Debtors, KYC Compliance, Expected/Received Commissions, Commission Statements, Production analyses, Sub Agents/Suppliers reports, Daily Analysis, Management Summary, Claims reports). |

**Other modules and platform**

| # | Question |
|---|---|
| OQ-41 | Claims Mgt. and Medical Fund Mgt.: in scope for v1? (Medical Fund said "not used".) Who demonstrates Claims? |
| OQ-42 | Payroll: statutory deduction rules (PAYE bands, NSSF tiers, SHIF %, housing levy), `Payroll Settings`, `Standard Salary Figures`, `Salary Advances`, `Annual Payroll Schedule`, GL accounts posted to, `Staff Other Details`, Marital Status options. |
| OQ-43 | DMS, CRM System (assignments, portal, feedback, mail registers), Business Dev. (quotations, targets), Resources: screens never opened; in scope? |
| OQ-44 | Login: password policy, branch/company selector, 2FA; was the 00:12–00:24 login a logout or a session timeout? |
| OQ-45 | `Leave Applications` and `Left Messages`: what are they and are they needed? |

---

*Sources:* `docs/video/part_1…part_6.md`, `prd.md`, and `custom_addons/insurance_broker_management/` (models, views, report templates, data, security, tests) ; the CRM/Documents/Payroll bridge that briefly existed was removed on 16 Dec 2026. Nothing in this document was verified by running Odoo; statements marked **CODE** come from reading the source.
