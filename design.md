# Design — Insurance Broker Management UI in Odoo 19 (Birthmark Rebuild)

| Item | Detail |
|---|---|
| Deliverable | `design.md` — Gate 3 (UI/UX Design) |
| Status | **APPROVED 14 Dec 2026** (build authorised). **Kenyan-based** UX confirmed: KES amounts, `dd/mm/yyyy` dates, `+254` contacts, IRA/Kenya statutory labels preserved (P-1, §12) |
| Date | 14 Dec 2026 |
| Predecessors | `prd.md` (Gate 2 — screens/fields/buttons evidence `[VID t=mm:ss]`), `architecture.md` (Gate 3 — models/services) |
| Platform | Odoo 19 Enterprise web client, app **Insurance Broker** |

**Design principles**
P-1 *Familiar vocabulary, native controls:* keep the broker/Birthmark words users know (Policy Register, Risk Note, Passed By, Debit Note…) but every interaction is standard Odoo (create/edit/save semantics, many2one search, notebook tabs, status bars, smart buttons, chatter). Birthmark chrome listed in §2 is translated, never cloned.
P-2 *Money visible, one screen:* every money form shows totals, current balance and approval state without opening another window (Birthmark's `Show Current Account Balance`/`Show Allocation Breakdown` toggles become always-on info boxes).
P-3 *Maker–checker is visible:* Passed/Approved stamps and a red `NOT APPROVED` banner (Birthmark) become an Odoo status bar + banner widget; preparers literally cannot click Approve greyed out for them.
P-4 *Print options before print:* the one Birthmark wizard worth keeping (`Printing Options`) survives as an Odoo wizard — users already understand it `[VID 25:15]`.
P-5 *Search everywhere the same way:* Birthmark's name-field + code-box + Search modal becomes one Odoo pattern: many2one with code in dropdown, quick search by name/code/ref (e.g. `Search (Proposal No.)`, `Search (Ref. No.)`, `Search Vehicle(s)` by reg/chassis/engine).

---

## 1. Application & menu tree (mirrors Birthmark top bar `[VID 02:00]`)

```
Insurance Broker (app)
├─ Dashboard                       (KPIs §7 — new, replaces empty Birthmark home)
├─ Underwriting
│   ├─ Clients                     (PRD FR-CLI; was "Clients Information")
│   ├─ Sub Agents / Groups
│   ├─ Insurance Companies
│   ├─ Policy Classes (Products)
│   ├─ Premium Calculators         (settings per class, §13.2)
│   ├─ Insured Items
│   ├─ Policies                    (was Policy Register + list)
│   ├─ Policy Transactions         (drafts/approvals queue)
│   ├─ Nil Endorsements            (saved search: zero-premium endorsements)
│   ├─ Renewals                    (saved search by renewal_date)
│   ├─ Motor Vehicles  │  Fleets  │  Makes
│   ├─ Motor Certificates ▸        [GAP placeholder]
│   ├─ Motor Valuations ▸          [GAP placeholder]
│   ├─ Family Members              (principal + listing)
│   ├─ Family Groups
│   └─ Settings ▸                  (Other Underwriting Settings — config)
├─ Claims                          [GAP placeholder — PRD D-3, menu only]
├─ Accounting (native app extended)
│   ├─ Receipts  ├─ Payments  ├─ Premium Remittance ▸  ├─ Commission Invoices
│   ├─ Fee Notes (General Invoices)  ├─ Claim Credit Notes [GAP]
│   ├─ Post-Dated Cheques  ├─ Collections / Follow-Up Notes
│   ├─ Petty Cash  ├─ Suppliers ▸  ├─ Journals ▸ (Journal Vouchers)
│   ├─ Premium Finance (Inhouse) ▸ [GAP placeholder]
│   ├─ Bank Reconciliation (native)  └─ Insurer Statement Reconciliation
│   └─ (native) Chart of Accounts · Main/Sub Accounts · Modes of Payments
├─ Medical Fund                    (family members/groups shortcuts; fund screens [GAP])
├─ Reports
│   ├─ Clients ▸ · Insurers ▸ · Sub Agents ▸ (List/Statement/Balances/Commissions Schedule)
│   ├─ Suppliers ▸
│   ├─ Policy Classes List · Policies List · Nil Endorsements List
│   ├─ Medical Policies Data Sheet · Marine Declaration Report   [menu-only]
│   ├─ Production Reports ▸ (Production List…)
│   ├─ Commissions Reports ▸ (Booked Business Commissions…)
│   ├─ Claims List/Schedules · Claim Ratios Report                 [menu-only]
│   ├─ Accounting Reports ▸ · Daily Analysis · Management Summaries ▸
│   └─ IRA Reports ▸ (Spread of Business, Premiums & Commissions)
├─ Documents (DMS)                 (attachments workspace by DMS file no.)
├─ CRM                             [GAP placeholder]
├─ Payroll (WageNet)               [GAP placeholder]
├─ Business Development            [GAP placeholder]
└─ Configuration (System Admin)
    ├─ Company Information · Branches · Users & Roles · Password Policy
    └─ SMS/Email Templates · Modes of Payments · Numbering
```
System Utilities actions that are personal (Change Password, Log Out, Left Messages = Discuss) stay in the Odoo user menu; `Approvals List` becomes *My Approvals* smart button/dashboard card; `Leave Applications` = HR app if installed, else placeholder (`[DECISION]` PRD §17).

## 2. Birthmark chrome → Odoo translation (applies to every screen)

| Birthmark element (verbatim) | Odoo design |
|---|---|
| `Control: Add / Edit / Save / Delete / Cancel / Close` button clusters (every form) | **Removed.** Odoo create/edit/save semantics; record actions become header buttons only where they are real actions (Approve, Allocate, Print Cheque…). `Close Screen` = native back/list. |
| Grey/blue/read-only field states, `Save` boxed-bold, `Saving.` red text | Native readonly fields (grey), primary-button styling on the one true primary action; saving feedback = Odoo loading indicator |
| `Validation Messages` bar with `Policy Details Saved.` etc. | Transient success toasts + chatter entries; blocking problems = `UserError` listing **all** issues + inline field errors (never silent) |
| Name field + code box + `Search` → modal (`Enter Name to Search`, `Code\|Name\|Select`) | Many2one dropdown (search by name *and* code: client code, `CR-####`, class code, `ITEMS####`, `PYM#`); code shown as secondary line/badge next to field (Birthmark's small code boxes preserved as readonly companions) |
| Orange pill `Loading, please wait...`, `Processing...` button | Odoo loading bars/spinners; long reports stream into preview with progress |
| Red section headings, blue section boxes | Odoo group boxes with bold labels; required sections (Client, Dates, Insurer) first |
| Footer `Powered By Birthmark Limited. +254… (User:Jones Musya)` | **Dropped** in UI (logged user is in Odoo top bar). Brand line retained **only on printed reports** as the broker letterhead (BR-12) |
| `0 Assignment(s)` on home | Dashboard *My Tasks/Approvals* counters (§7) |
| Report viewer (`Close Preview/Print/PDF/Export/Find…/1 of 7/100%`) | Odoo native report preview (same verbs, no custom viewer) |

## 3. Clients (was Clients Details)

**Form** (`res.partner` broker view), header: Name, `40%/80% KYC` badge (P-2: amber <100%, tooltip lists missing fields — ★weights PRD OQ-12), Client Code (`F0011`), status Active.
Notebook tabs mirroring Birthmark: **Client's Info.** | **Client's Account** | **DMS-Files** | **Insured Items** | **Registered Mails** | (chatter).
- *Client's Info.:* groups exactly as `24:45` — Account No. block (Abbrev./Number/AccountNo/File No./DateOpened), Contact Details, Other Contacts/PIN/Occupation (Introduced By, Occupation, P.I.N.), Client Type (Individual/Corporate radio toggling Additional Details groups: DOB/Passport/I.D. vs Physical Address/Incorporation No.), Classification (Branch, Segment, Sub Agent/Group, A/C Currency, DMS File No.).
- *Client's Account:* date From/To + `Load Transactions` (primary button) + account-type filter (All/Debit Notes/Credit Notes/Payments) → embedded list `REF NO. | DATE | NARRATION | DEBIT | CREDIT | BALANCE | TYPE | Open(→)`; opening `Balance BF` computed row pinned on top; footer totals. `Open` = smart-link to source move/payment. This list is also the printable Client Statement (§6).
- *DMS-Files:* attachments o2m grouped by `DMS File No.`
- *Insured Items:* smart list of `broker.insured.item` for the client.
- *Registered Mails:* `mail.message` list (emails sent/received incl. debit-note mailings).

**List view:** Name, Code, Type, Branch, Segment, Sub-Agent, KYC % (red < threshold), Mobile, Email, Account Balance (computed from open moves — `S` perf note: stored via scheduled recompute if dataset grows).

## 4. Insured Items & Vehicles

**Insured Item form:** header tabs `Item Details | Search / Load Policies` (second = list of items with their policies). Fields §7.3 PRD: Client (m2o+code), ClientID (readonly companion), Description, Ref. No. (`ITEMS####` readonly), Type radio (Motor Vehicle(s)/General Description/Family — selecting Motor reveals vehicle picker; Family reveals family group), Sum Insured. Buttons: attachments (Save/Open Attachment → native attach), `Standard Templates` (description prototypes — small selection `[GAP contents]`), `Policy Register` smart button (create policy prefilled).
**Motor Vehicle form:** `Vehicle Details | View Vehicle Policies` tabs (second = policies covering this vehicle). Fields §7.9 PRD in two columns (identity: Reg/Make/Model/Body/Colour; mechanical: Chassis [spelled correctly in Odoo UI]/Engine/Fuel/Seats/CC/Tonnage/Year; values: Value/Windscreen/Radio Cassette). Search panel pattern (P-5): global search fields for Reg/Chassis/Engine/Make/Model/Body/Colour/Fleet on the list view (favourite filters).
**Vehicles list (transaction picker):** Birthmark `Insured Vehicles List` becomes a many2one/o2m inline list with checkboxes (`Mark All Vehicles`), `Create New Vehicle` / `Select Existing Vehicle` header buttons, `Remove Vehicle(s) From This Transaction` row action — columns as §7.9 incl. `W/SCREEN`, `R/SYSTEM`.

## 5. Family & Medical

**Family Member form:** tabs `Principal Member Details | Search For Insured Member` (list). Fields §7.4 PRD; required marks on Member Name/Family Name/DOB (red `*` in Birthmark → Odoo required). DOB = native date picker. Listing sidebar (§7.4 `CODE|NAME|Type|DOB`) = embedded o2m list under principal. Header buttons: `Spouse/Dependant(s)`, `Beneficiaries` → open related lists (smart buttons with counts). `Group Name` many2one with quick-create.
**Spouse/Dependant form:** same fields + **Relationship** radio group (Spouse/Child/Father/Mother/Father In-law/Mother In-law) as required selection; principal shown readonly at top.
**Beneficiaries:** o2m list (screen `[GAP]` — design assumes name/share/% `[INFERRED]`, probe at build).

## 6. Policy, Terms, Transaction (the core screens)

### 6.1 Policy Register form (`broker.policy`)
Header: Proposal No. (readonly, e.g. `101-MED/2026/05/36`), Policy Status badge (`CURRENT`), branch. Layout two-column like Birthmark `13:45`:
- *Policy Details:* Client's Name (m2o+code `F0011`), Insured's Name(s), Insured Item(s) (o2m/smart), Policy No., Policy Class (m2o+code `101-MED`), Sub Agent/Group, Client Segment; sub-box *Insured's PIN and Occupation (Where Client and Insured are different)*.
- *ClientID/Proposal/Sum Insured* readonly strip; *Policy Branch/Status* (Branch, Policy Status, both search fields); *Client's Other Details* (Client's Branch, DMS File No., A/C Currency+code).
- *Insurance Dates:* Date From, Date To → computed Cover Days, RenewalDate (readonly, BR-7).
- *Insurance Company / Companies where Co-Insured:* insurer m2o+code (`CR-0022`) + **`Co-Insurance Breakdown`** button → popup grid (insurer, % share, Σ must =100, validates) `[GAP layout assumed]`.
Header actions (Birthmark Control translated): primary **Save** implicit; buttons: `Insured Items` (smart), `Policy Terms` (notebook below), `Change Insurer` (wizard: new insurer + reason → chatter + terms unchanged `[GAP flow]`), `D.M.S.` (attachments), `Policy Transactions` (smart list), `Policy History/DMS/Find Policy` → History tab (chatter/versions) + `Search (Proposal No.)` global action. Notebook below form: **Terms** (below), **Transactions**, **Documents**, **History**.

### 6.2 Policy Terms editor
Left: heading list (`Name | Order No | Code | Select` → inline o2m editable rows, drag-reorder = Order No). Right: layout selector (Single/Double/Triple columns — note correct spelling) + rich-text body per heading. Header buttons: `Add or Remove a Specific Heading` (add/remove row), `Create Standard Headings` (apply class template), `Delete All Headings` (danger, confirm). Save = native; confirmation toast `Policy Clauses Details Updated.`

### 6.3 Policy Transaction form (`broker.transaction`) — flagship screen
Header: Ref. No. (`DFT1261` → `CIC/MPC 3697` on approval), state status bar `Draft → Passed → Approved`, red `NOT APPROVED` banner until approved. Left summary card (Birthmark `Policy Standard Details`): Client, Insured, ClientID, Class+Code, Policy No., Insured Item, DMS File No., Insurer ID+Name, Co-Insurance Breakdown summary, Transaction Users (Passed By/Approved By with avatars+times).
Notebook (Birthmark tabs kept 1:1):
1. **Transaction Type:** Proposal No. (readonly), Transaction Date, Transaction Type dropdown, Endorsement Type dropdown, Transaction Cover Dates group, Reference Numbers group (Prefix/Number/Ref. No./Insurer Ref. No.), Group/Sub-Agent/Branch/Department group.
2. **Insured Items:** `List of Items/Description` table (§7.9 columns) + Sum Insured total + `Review Insured Items` button (opens §4 picker in popup).
3. **Premium Computations:** sub-toggle `Show Premiums | Show Commissions` (segmented control); Currency (`KSHS`); Calculator Options radios (Standard/Motor Fleet/Detailed/Last Expense — Detailed marked default); Sum Insured/Exchange Rate/Premium Rate + basis radios (Percent/Per Mille/No Rate); boxes exactly as Birthmark `25:00`: *Basic/Annual Premium* (Basic, Annual ☐, Pro-Rate), *Statutory Charges* (Training Levy, P.H.C.F., Stamp Duty), *Additional Charges/Broker Discount* (Other Charges, Policy Charges, Broker Discount), *Premium Amounts Payable* (**Due Premium** big, **Net Premium**). Editable lines only in Draft state; `Recalculate` button (service call).
4. **Premium Payment Plan:** instalment grid (date/amount) `[GAP assumed]` — design reserves the tab; layout frozen at probe P-3.
Header actions (translated Control rows): `Policy Terms` (jump), `Invoice Details` (preview generated move), `Medical Cards Notes` `[GAP]`, **`Printing Options`** (wizard §8), `View Drafts` (filter), **`Approve Transaction`** (primary when Passed; maker–checker guard §6.4), `Valuation Register`, `Motor Certificate`, `Detailed Premium` (full breakdown print), `Premium History` (list), `Open D.M.S.`, `Open C.R.M.` `[GAP]`, `Allocate Credit Note` (wizard → credit-note allocation when Note Type = Credit), `Go Back To Policy Register` (breadcrumb). Footer of form: Policy Terms Format dropdown + Debit/Credit radio + `Search (Ref. No.)` (global action, P-5).

### 6.4 Approval interaction (all money docs)
`Passed By` stamps on save-complete; **Approve** button visible to Approver group, disabled+tooltip `You cannot approve your own entry` for preparer; approver sees `Approve` primary. Approved → status bar green, banner clears, ref number finalises, chatter entry `Approved by X`. (Odoo `approval` flow visuals, custom states per architecture §8.)

## 7. Dashboard (replaces empty Birthmark home)

Cards (all clickable saved searches): **KYC < threshold clients** (count), **Policies renewing ≤30d**, **Draft transactions awaiting approval** (`NOT APPROVED`), **Unallocated receipts**, **Premium collections due** (open DN ageing by branch/insurer), **Commissions receivable**, **Post-dated cheques due**. Chart: production by month/branch (Odoo pivot/graph). `0 Assignment(s)` → *My Approvals* + *My Activities* counters.

## 8. Printing Options wizard (kept 1:1 — PRD FR-DOC-01)

Modal wizard sections exactly as Birthmark (screenshot-faithful labels):
- *Report To Print:* Debit Note / Risk Note / Invoice radios.
- *Copies:* Client's Copy / File Copy radios + `Show Copy Name` checkbox (copy name prints as watermark/header line).
- *Premium Tabulation:* ☐ Show Premium Breakdown · ☐ Show Basic Premium Breakdown · ☐ Show Net Payable Amount · ☐ Show Premium Rate Used.
- *Insured Items:* Show/Hide radios + ☐ Sub-Totals + ☐ Total Sum Insured.
- *Policy Terms (Limits, Clauses Etc.):* Show Policy Terms on Main Report / Do Not Show Policy Terms.
Buttons: **Preview** (primary) · Preview Insured Items Only · Preview Policy Terms Only · **Send Debit Note on Email** · Close. Defaults per report type stored per user (last-used wins).

## 9. Receipts & Payments screens

**Receipt form** (extends `account.payment` view): Receipt Type radios (From a Client preselected…), Client Details (Branch/Client+code/Currency), Date + Narration, Amount (+ computed Amount In Words in words-box), Receipt No. + `Search(Receipt No.)` action, Payment Mode (m2o `PYM#` + name) + Mode Ref. field `Cash/ChqNo./Mpesa/EFT Code`, Institution, GL bank account (journal/account — Birthmark's GL dropdown becomes account field with the §7.14 list as seed accounts), Passed/Approved stamps, info boxes: *Current Account Balance* (client balance live), *Allocation Breakdown* (allocated DN list — ADR-10 wizard result). Right pane `Receipt Allocation` (Birthmark) = the allocation wizard §10. Footer actions: **Allocate**, **Approve Txn.**, **Send SMS**, **Email Receipt**, `Import Receipts from Ms.Excel` (wizard: column mapping client/ref/amount/mode → draft receipts), Preview (receipt QWeb), Cancel Receipt (state guard).
**Payment form:** mirror with Payment Type radios (7 values), Schedule No., Payee (for cheque), `Show 'Received By' Options on Payment Voucher` checkbox (adds Received By line on voucher), **Print Cheque** button, Preview Voucher. `Allocate` for insurer payments allocates against commission/remittance lines. Amount-in-words on voucher/cheque (§6 reports).

**Allocate wizard (receipts):** grid of open debit notes (`Ref | Date | Narration | Due | Allocated [editable] | Balance`) prefilled FIFO `[INFERRED default, ★ probe]`, total allocated vs receipt amount validation (cannot exceed), Apply → reconciliation + breakdown shown on form.

## 10. Report parameter screens (shared pattern)

One design for Insurer Statement / Production / Commissions / Payments / Receipts / IRA forms (Birthmark §7.15): *Search Options* radios (varies per report exactly as inventoried), Name/Code lookup pair, Date Range, Report Display Options (Just A List / Group By… / specialized toggles), primary action labelled per report (`View Statement(s)`, `View Production List`, `View Commission List`, `Preview`…), `Processing…` state. Output opens in Odoo report preview (Birthmark viewer verbs preserved). Insurer Statement adds *Balances To Show* (Zero/Debit/Credit) + *Statement Format* (Summarized/Detailed) — both kept verbatim.

## 11. Printed report layouts (QWeb)

Common letterhead (BR-12): VIB logo left; `YOUR BROKER LTD / Head Office – Demo House, 1st Floor / P.O. Box 1000 - 00100 Nairobi / Tel: 0700 000 000 / Email: info@example.com` right. Footer: `Regulated by the Insurance Regulatory Authority (I.R.A.)` + page numbers.
- **Invoice / Debit Note** (from `26:25` vector — Debit Note layout probe P-5): Account block (code, name, postal, town, email, mobile), header grid (DATE / POLICY NO. / OUR REF / TYPE / MOBILE), Insured block (name, occupation, PIN, ID), Risk Covered + Policy Period strip, items table (§7.11 columns), Premium Computation box honoring wizard toggles (breakdown lines with `(0.2%)`/`(0.25%)` annotations, `Total Premium From Client`, `Premium Figures in KSHS (Kenya Shillings)`), Insurer line, sign-off `PREPARED BY: <Passed By> / <Branch>` + `Authorised By:` + stamp box (uploaded stamp image per branch) + `Accounts Due on Demand.`
- **Risk Note:** same header; Cover Summary paragraph (from Terms heading 1); Vehicle(s)/Items table; then Terms sections in order (Limits of Cover, Excess Limits, Special Clauses, Exclusions…) respecting wizard layout columns; Premium Computation + Insurer + sign-off as above (p.2 content `30:40`).
- **Receipt:** broker letterhead, Receipt No./Date, Received From (client), Amount + Amount-in-words, Mode + ref, allocation table (notes settled), Passed/Approved lines, `Send SMS` tick-box state shown.
- **Payment Voucher/Cheque:** Payee, amount + words, narration, `Received By` line only if wizard flag on.
- **Lists (Receipts/Payments/Production/Commissions) & IRA Spread:** letterhead + title + search-by line + date range; section subtotals + grand totals in KES; grouping headers (branch/department/agent/user per wizard choice); signing footer on IRA filing.

## 12. Terminology & microcopy to preserve

Keep verbatim (user training): *Passed By, Approved By, NOT APPROVED, Co-Insurance Breakdown, Policy Terms Format, Premium Collections/Follow Up Notes, Nil Endorsements, Spread of Business, Training Levy, P.H.C.F., Accounts Due on Demand, Show Current Account Balance, Allocation Breakdown.* Fix Birthmark typos silently in UI (`Chasis`→Chassis, `Tripple`→Triple, `Uderwriting`→Underwriting) but keep stored legacy labels where they appear on filed documents.
Money: `#,##0.00` KES; dates `dd/mm/yyyy`; percentages for levies shown in line labels `(0.2%)`, `(0.25%)` as Birthmark prints them.

## 13. Placeholders for un-demonstrated areas

Menu items from §1 marked `[GAP]` render as disabled-with-tooltip entries (`Coming in Phase 5 — PRD ★OQ-x`) or simple list stubs, so navigation matches Birthmark without implying modelled behaviour: Claims, Medical Fund (beyond Family), WageNet, CRM, Business Dev., Resources, Motor Certificates/Valuations, Premium Finance, Claim Credit Notes. Premium Calculators settings screen (§1) is a class-level form section (calculator type + rate table o2m) designed now, filled when ★OQ-4 tariffs arrive.

## 14. Traceability (PRD → Design)

FR-HOME/UTIL→§1/§7 · FR-CLI→§3 · FR-ITM/VEH→§4 · FR-FAM→§5 · FR-POL→§6.1/6.2 · FR-TXN→§6.3/6.4 · FR-DOC→§8/§11 · FR-RCP→§9/§10 · FR-PAY→§9 · FR-ACC→§1 Accounting/§9 GL fields · FR-DMS→§1/§3 tab · FR-COM→§9 actions · FR-RPT→§10/§11 · FR-ADM/SEC→§1 Configuration/§6.4 · BR-12 letterhead→§11.

## 15. Gate Statement

This document is the complete Gate-3 design deliverable. **Approved 14 Dec 2026:** build proceeds per `architecture.md` §15 (Phase 0 probes first for `[GAP]` screens). Anything marked `[GAP]` above is a placeholder by design — it becomes a real screen only after its PRD ★ discovery.
