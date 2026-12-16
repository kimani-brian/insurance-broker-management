# PRD — Birthmark Insurance Broker Platform Re-built in Odoo (the broker Insurance)

| Item | Detail |
|---|---|
| Deliverable | `prd.md` — Gate 2 (Product Requirements Document) |
| Status | **APPROVED 14 Dec 2026** by client/owner (build authorised, starting Phase 0 probes + Phase 1 masters per `architecture.md` §15; ★ items in §16 still gate their specific features). **Kenyan-based** deployment confirmed (D-6) |
| Date | 14 Dec 2026 |
| Client (presenter org) | Your Broker Ltd, Nairobi, Kenya — an insurance **broker** (places business with insurers, collects premium, remits, earns commission) `[VID 00:00]` |
| System studied | **Birthmark9** by Birthmark Limited ("Powered By Birthmark Limited. +254 20 0000000 info@example.com"), presented live by Jones Musya (User: Jones Musya) |
| Source evidence | Screen recording `birthmark synced smooth.mp4` — Google Meet "Birthmark Platform Review with Jones (the broker Insurance)", Thu 26 Nov, 11:57–13:26 EAT, 89 min. Attendees: Jones Musya (presenting), Patrick (Mobipine Odoo), Stella (Mobipine Marketing), Perez Mulwa, kevin Thiga, Nicole Kuria, Brian Kimani. Mandate stated in-meeting (WhatsApp `51:05`): *"We shall develop the same features in Odoo."* |
| Platform target | Odoo 19 Enterprise (already running in this workspace: `insurance_odoo_platform`, port **8889**, DB `insurance`, enterprise addons mounted) |
| Companions | `architecture.md` (Gate 3), `design.md` (Gate 3) |

> **Update 15 Dec 2026 — read first.** A frame-by-frame re-analysis of the recording is in `docs/video/part_1…6_*.md` and consolidated in
> `docs/SCREENS_FIELDS_REPORTS.md` (screens, fields, reports, 65 corrections to this PRD, gap analysis). Items in this PRD that were wrong and are
> now corrected in the build: levies/WHT round **half-up** per levy (not half-even; commission 4,588.50→4,588 is kept as the golden vector);
> the IRA *Premiums And Commissions* (by class) and *Spread of Business* (by insurer) are two different reports; one **global** debit-note counter and a
> separate credit-note counter; credit notes are shown **negative** in Production/Commission/IRA; Birthmark allows Approved By = Passed By (our
> maker–checker is stricter and switchable); the 50:00–60:00 remittance Excel formula is `(paid−40)/1.0045×10%×0.95` = commission less 5% WHT.
> Accounting is booked as a broker (premium = pass-through, commission = income): see `docs/ACCOUNTING_DESIGN.md`.
>
> **Scope decision 16 Dec 2026.** The build is insurance management only: Underwriting, Accounting, Reports,
> System Utilities and System Admin. The Claims, Medical Fund, WageNet (Payroll), Document Mgt. (DMS), CRM
> System and Business Dev. menus were opened in the recording but no screen was ever shown; they are recorded
> in `docs/SCREENS_FIELDS_REPORTS.md` as evidence and are **not** implemented or wired to other Odoo apps.

**Evidence tags:** `[VID t=mm:ss]` directly observed in the recording (timestamp = video time) · `[CALC]` derived arithmetic verified against on-screen figures · `[INFERRED]` standard broker practice inferred from observed screens — must be confirmed · `[GAP]` never shown in the video — must not be built on assumption · `[DECISION]` requires named sign-off (§17). Requirement IDs `FR-*` are normative for traceability. Personal data in the demo (real client names/phones/IDs) is redacted in this PRD except record codes needed as test vectors.

---

## 1. Purpose and Problem

your broker runs its entire brokerage on Birthmark9: client onboarding with KYC scoring, insured-item and family-medical administration, policy registration with insurers, premium computation with statutory levies, debit-note/risk-note issuance, premium receipting and allocation, remittance to insurers, commission booking, a full GL accounting module, and regulator (IRA) reporting. The business wants **the same software re-built as a native Odoo 19 system** so it lives on their Odoo platform instead of a legacy desktop-style application (visible form chrome, modal lookups, "Add/Edit/Save" control-button pattern, EPS/PDF report viewer, referenced manual Excel workaround for premiums payable `[VID 58:15]`).

This PRD documents everything the presenter demonstrated — every menu, screen, field, button, tab, table, calculation and report — plus the end-to-end workflows connecting them, so Gate 3 (architecture/design) and the later build have a complete, testable specification. Anything the video did not show is explicitly marked `[GAP]`, not silently invented.

## 2. Goals, Non-Goals, Success

**Goals**
G-1 Replicate every demonstrated Birthmark workflow in native Odoo 19: clients/KYC, insured items & vehicles, family/medical members, policy register & terms, policy transactions & premium computation, risk-note/debit-note/invoice printing & emailing, receipts & allocation, payments & insurer remittance, commission booking, GL accounting, statements, and IRA reporting.
G-2 Preserve the money logic exactly: statutory levies, due/net premium, commission & withholding tax, client-ledger running balance, receipt allocation — verifiable against the video's worked example (§10, the `CIC/MPC 3697` motor policy).
G-3 Preserve controls: maker–checker (Passed By / Approved By) on transactions, receipts and payments; sequential numbering; audit of who saved/approved what.
G-4 Odoo-native UX: no Add/Edit/Save button chrome, no modal popups — standard Odoo forms, many2one lookups, notebook tabs, smart buttons, chatter (see `design.md`).

**Non-goals (v1)**
NG-1 Rewriting Birthmark data — migration of opening balances/policies is a separate workstream (§13), not a v1 build item.
NG-2 Modules never demonstrated (Claims Mgt., Medical Fund Mgt. beyond family members, WageNet Payroll, Business Dev., CRM System screens, Resources) — specified only as menu placeholders until discovery (§16 ★).
NG-3 Direct insurer-portal integrations (CIC/Sanlam portals), M-Pesa STK-push initiation, e-signature — Birthmark shows only **manual reference capture** (M-Pesa code typed in) `[VID 36:45]`.
NG-4 The manual "Premiums Payable to Insurers" Excel `[VID 58:15]` — replaced by system remittance workflow (FR-PAY), not replicated as a spreadsheet.

**Success criteria**
S-1 UAT script replaying the video's exact scenarios passes in Odoo: client `F0011` account listing; principal member `ME32` save; medical policy `101-MED/2026/05/36` register + terms; motor transaction `CIC/MPC 3697` with Due Premium `48,518.00`; Risk Note/Invoice print; M-Pesa receipt allocation; insurer payment; Receipts/Payments/Production/Commissions lists; IRA Spread of Business.
S-2 Money tests: levy/WHT arithmetic matches §10 golden vectors to the cent.
S-3 Maker–checker enforced: preparer cannot approve own transaction/receipt/payment.
S-4 IRA Spread of Business output reconciles to policy transactions for a test period.

## 3. Users and Personas `[VID]`

| Persona | Evidence / needs |
|---|---|
| **Broker User (Jones Musya, presenter)** | Full underwriting + accounting access; demonstrates every module. Footer shows logged user on every screen. |
| **Preparer / Passed By** (e.g. F. K. on demo records) | Creates policies, transactions, receipts, payments; prints risk notes ("PREPARED BY"). Cannot self-approve. |
| **Approver / Approved By** | Second user who approves transactions/receipts/payments (`Approve Txn.`, `NOT APPROVED` flag `[VID 22:20]`). |
| **Underwriter** | Policy register, transactions, premium calculators, insured items/vehicles, renewals, endorsements. |
| **Accountant** | Receipts/Payments, GL, bank & insurer-statement reconciliation, petty cash, journals, commission invoices, fee notes. |
| **Medical Fund Admin** (inferred from menu + screens) | Family members, spouse/dependants, beneficiaries, family groups, medical cards notes. |
| **Claims Handler** `[GAP]` | Claims Mgt. menu exists; no screen shown. |
| **System Admin** | Company Information, Company Branches, System Users, Secure Passwords Options `[VID 28:40]`. |
| **Management / Regulator** | Production, commissions, daily analysis, management summaries, IRA reports. |
| **Client / Insurer / Sub-Agent / Supplier** (external parties in data) | Clients (individual/corporate), insurers (CIC, APA, Sanlam…), sub-agents/groups introducing business, suppliers (other creditors). No portal shown. `[GAP]` |

## 4. Scope

**In scope (Must unless marked):** everything in §7–§10 — menus, screens, fields, buttons, workflows, calculations, reports demonstrated. **Out of scope:** §2 non-goals; demonstrating/building the never-opened modules beyond placeholders; insurer-side underwriting (the broker is a broker — policies are placed with insurers, premiums are **remitted**, commission is **earned**).

**Broker model (foundational, `[VID]` throughout):** the broker does **not** carry insurance risk. It (a) registers a policy placed with an insurer, (b) debits the client the premium via Debit Note, (c) issues a Risk Note evidencing cover, (d) collects premium (receipt), (e) remits premium to the insurer retaining commission (less withholding tax), (f) reports production/commissions to management and the IRA. Every design decision in `architecture.md` follows from this.

## 5. Confirmed Business Rules (build constraints) `[VID/CALC]`

- **BR-1 Maker–checker everywhere:** Policy Transactions, Receipts and Payments carry `Passed By` / `Approved By`; a transaction shows red `NOT APPROVED` until approved `[VID 22:20]`; `Approvals List` exists in System Utilities `[VID 24:40]`.
- **BR-2 Statutory levies on basic premium:** Training Levy **0.2%**, P.H.C.F. (Policyholders Compensation Fund) **0.25%**, Stamp Duty (fixed, `0.00` in example) `[VID 26:25][CALC §10]`.
- **BR-3 Commission withholding:** commission lists show tax of exactly 5% of commission (`8100 → 405`; `500 → 25`) `[VID 73:25]`, i.e. WHT on commission income; net commission = commission − WHT.
- **BR-4 Client ledger:** per-client running-balance account; row types `BF` (brought forward), `DN` (debit note), `CN` (credit note), `PA` (payment/receipt); narration embeds insurer, product, vehicle reg, M-Pesa ref, insurer receipt no./date `[VID 00:00]`.
- **BR-5 Reference numbering:** `ClientID` = letter-code + seq (`F0011`, `A0013`, `G0029`, `W0006`, `P0050`); `Insurer ID` = `CR-####` (`CR-0022` CIC, `CR-0035` APA); `Proposal No.` = `{ClassCode}/{YYYY}/{??}/{seq}` (`101-MED/2026/05/36`); `Member Code` = `ME##` (`ME32`); `Item Code` = `ITEMS####`; `Receipt No.` = `RE####`; `Payment Mode` codes `PYM1…PYM19`; debit-note refs are insurer-prefixed (`CIC/MPC 3697`, `SANLAMHSMC 3521`).
- **BR-6 KYC completeness %:** client screens display `40% KYC Data Compliant` / `80% KYC Data Compliant` (red) — a computed completeness score over mandatory KYC fields `[VID 00:00, 24:45]`.
- **BR-7 Dates:** `Cover Days = DateTo − DateFrom + 1` (26/11/2026→25/11/2027 = 365); `RenewalDate = DateTo + 1 day` `[VID 15:05][CALC]`.
- **BR-8 Co-insurance:** a policy may be placed with multiple insurers; `Insurance Company / Companies where Co-Insured` + `Co-Insurance Breakdown` button (`%` split) `[VID 15:05]`.
- **BR-9 Every form** has a `Validation Messages` bar (save confirmations like `Policy Details Saved.`), a `Control` button cluster, `Search` lookups, and the footer `Powered By Birthmark Limited. +254 20 0000000 info@example.com (User:<name>)` `[VID all]`.
- **BR-10 Money is KES by default** (`A/C Currency = Kenya Shillings`, `Figures in KSHS`); multi-currency fields exist (`Currency`, `Exch. Rate`) but no FX example shown `[GAP §16★]`.
- **BR-11 Branch is operational, not a company:** `Head Office`, `Thika Branch` appear as grouping/branch values everywhere; single-company books `[VID 54:35, 67:25]`.
- **BR-12 Reports share one viewer:** preview with `Close Preview | Print | PDF (PortableDocFormat) | Export | Find… | n of m | zoom`, letterhead `VIB — YOUR BROKER LTD, Head Office – Demo House, 1st Floor, P.O. Box 1000 - 00100 Nairobi, Tel: 0700 000 000, Email: info@example.com` `[VID 26:25]`.
- **BR-13 Stamp duty is new-business only:** on a NEW cover stamp duty is included automatically (amount `40` per narration `[VID-NARR 29:51–30:08, amt ?]` — presumed KShs 40, confirm ★); on RENEWAL it is eliminated (`0.00` on the golden vector, whose TYPE is RENEWAL).
- **BR-14 Allocation drives outstanding premium:** debiting a cover puts its full premium into outstanding/debit views; only **allocated** receipts reduce it (48,000 debited, 20,000 paid+allocated → 28,000 outstanding; paid-but-unallocated still shows 48,000 and overstates outstanding to management) `[VID-NARR 37:39–39:02]`.
- **BR-15 Insurer receipt evidence is a licence issue:** every client premium narration must capture the **insurer's receipt number and date**; insurers report brokers' outstanding premiums to the IRA regulator, and the insurer receipt is the broker's proof of clearance for licence renewal `[VID-NARR 34:17–35:44]`. Brokers (unlike agents generally) may be extended insurer credit leeway — debiting cover before premium is fully received is a broker privilege, size/negotiation-dependent `[VID-NARR 35:44–36:30]`.
- **BR-16 Department segregation:** Underwriting creates the debit (risk note/debit note); Finance receipts the premium (receipt may follow same day or next morning) `[VID-NARR 31:40–32:23]`.
- **BR-17 Calculator semantics:** *Standard Calculator* = premium already calculated off-system (client quotation/insurer site); user types the known **basic premium** and selects **No Rate** — majority usage, esp. motor commercial/public service `[VID-NARR 23:03–24:31]`. *Detailed Calculator* = pick vehicle/use category (e.g. private comprehensive), preset tariff rate applies to sum insured and computes `[VID-NARR 23:34–24:08]`.
- **BR-18 Renewals skip the Policy Register:** if the policy already exists, renewal is a **Policy Transaction on the existing policy** (previous data carried, only changes e.g. vehicle value edited); Policy Register is only for new business `[VID-NARR 18:18–20:00]`.
- **BR-19 Risk Note goes to the insurer:** it requests the insurer to debit the cover on their system, attaching client payment details; insurer acceptance returns their debit note/policy schedule; cover-note/certificate issuance varies by insurer (CIC does not issue certificates — one-month cover requested instead `[VID-NARR 30:11–31:05]`). The client-facing money document is the **Invoice**, which must carry the broker's bank details so the client pays the broker (configurable extra info on invoice `[VID-NARR 27:03–28:19]`).
- **BR-20 Instalments:** premium may be paid in up to **3 instalments** (majority pay in 1) `[VID-NARR 30:33–31:05]` — the Premium Payment Plan tab's purpose (screen itself `[GAP]`).
- **BR-21 Statutory account separation:** a licensed broker **must** operate a Premium Account and a Main (operations) Account; client premium receipts must land in the Premium Account (e.g. `NCBA - Premiums`), commission receipts in the Main account — premium money must never be co-mingled into operations `[VID-NARR 42:01–42:44]`. Receipt type therefore drives the default/allowed GL bank account (§FR-RCP-01). **As practised** `[VID-NARR-RETRY 50:00–54:11]`: 100% of premium paid sits in the Premium Account; the `NCBA - Commissions` account exists in the chart but is **not used** — retained commission is transferred to the Main/Current account at remittance. Remittance clearing runs on a **weekly schedule** (when premium money has accumulated, e.g. ~KShs 500,000): prepare schedule → transfer premium to insurer → transfer commission to Main → Premium Account cleared to zero; clearing is a manual/scheduled task, not automatic per-transaction.
- **BR-22 Direct-to-insurer payments still allocate:** even when the client pays the insurer directly, the broker must record and allocate the payment so the debtors/outstanding position is correct (Patrick Q&A) `[VID-NARR 43:49–44:33]` — the reason for Payment Type `Direct Payment`.

## 6. Functional Requirements

Priority: **M**ust (v1) · **S**hould · **C**ould. "Shall" = testable obligation. Screen detail behind each FR is in §7; workflows in §8.

### 6.1 Home, navigation & utilities
- **FR-HOME-01 (M)** Landing screen shall show product branding and an `N Assignment(s)` indicator (0 in demo) — maps to Odoo Discuss activities/to-do count.
- **FR-HOME-02 (M)** Top menu shall provide: System Utilities, Underwriting, Claims Mgt., Accounting, Medical Fund Mgt., Reports, WageNet(Payroll), Document Mgt.(DMS), CRM System, Business Dev., System Admin, Resources — visibility gated by user group (§12) `[VID 02:00]`.
- **FR-UTIL-01 (M)** System Utilities shall include: Search Engine, Change Password, SMS System, SMS Templates, Compose And Send Email, Email Templates, Left Messages, Left Messages List, Approvals List, Leave Applications, Log Out `[VID 24:40]`. (SMS/email templates + compose map to Odoo `mail.template`/messaging; Leave maps to HR leave if installed — `[DECISION]` §17.)

### 6.2 Clients, KYC & client account
- **FR-CLI-01 (M)** Client master shall store: ClientID (system code), Name, Abbrev./Number/AccountNo, File No., DateOpened, Postal Address, Town/City, Mobile, Tel (fixed), Email, Other Contacts, Contact Person, Introduced By, Occupation, P.I.N., client type (Individual/Corporate + sub-type dropdowns), Gender, DOB, Passport No., I.D. Number; corporate: Physical Address, Incorporation No. `[VID 24:45]`
- **FR-CLI-02 (M)** Client classification shall store: Branch, Client Segment (`DIRECT CLIENT`/`DIRECT`), Sub Agent/Group (`INDIVIDUAL`/`N/A`), A/C Currency, DMS File No. `[VID 13:45]`
- **FR-CLI-03 (M)** KYC % shall be computed from mandatory-field completeness and displayed on client/policy screens (red text) `[VID 00:00]`. Exact field weights: ★ (§16).
- **FR-CLI-04 (M)** Client account ledger shall list transactions by date range (`Load Transactions`, account-type filter): `REF NO. | DATE | NARRATION | DEBIT | CREDIT | BALANCE | TYPE | Open`, opening `Balance BF`, running balance per row, `Open` drills to source document `[VID 00:00]`.
- **FR-CLI-05 (M)** Master-data lookups shall use the pattern *name field + code box + Search modal* (`Enter Name to Search`, results `Code | Name | Select`) for clients, insurers, classes, agents/groups, modes of payment `[VID 12:15, 36:35]`.

### 6.3 Insurers, sub-agents, policy classes (master data)
- **FR-MD-01 (M)** Insurance Companies master: insurer name + `CR-####` code (e.g. `CIC GENERAL INS. CO. LTD/CR-0022`, `APA INSURANCE CO. LTD/CR-0035`) `[VID 15:05, 63:25]`.
- **FR-MD-02 (M)** Clients Sub Agents/Groups master: sub-agent/group for commission splits; policy carries `INDIVIDUAL/N/A` default `[VID 02:00 menu, 15:05]`.
- **FR-MD-03 (M)** Policy Classes (products) master: name + code (`MEDICAL/101-MED`, `MOTOR PRIVATE - COMP/102/MPC` …), underwriting settings, premium calculators per class `[VID 13:45, 21:20]`.
- **FR-MD-04 (S)** Other Underwriting Settings, Premium Calculators settings screens exist `[VID 02:00 menu]` — contents `[GAP]`.

### 6.4 Insured items & motor vehicles
- **FR-ITM-01 (M)** Insured Item shall store: Client (search), ClientID (readonly), Items Description, Ref. No. (system `ITEMS####`), Type radio (`Motor Vehicle(s)` / `General Description` / `Family`), Sum Insured; list `List of Items/Description`; actions Add/Edit/Save/Delete, Insured Items, Policy Register, Save/Open Attachment, Standard Templates `[VID 04:00]`.
- **FR-VEH-01 (M)** Motor Vehicle master shall store: Reg. Number, Make (dropdown), Vehicle Model, Body Type, Colour, Chasis Number [sic], Engine Number, Fuel, Seat Capacity, CC (Rating), Tonnage/PLL, Year MFD, Value, Windscreen value, Radio/System value; search by Reg. No./ChasisNo./EngineNo./Make/Model/Body/Colour/Fleet + Search String `[VID 21:50]`.
- **FR-VEH-02 (M)** Vehicle lists/mergers: Motor Vehicles, Motor Vehicle Fleets, Motor Vehicle Makes screens/menus; transaction-level `Insured Vehicles List` with `Mark All Vehicles`, columns `REGNO | MAKE | MODEL | BODY | VALUE | W/SCREEN | R/SYSTEM | Open`, `Single Vehicle/Fleet` radio, `Create New Vehicle`, `Select Existing Vehicle`, `Remove Vehicle(s) From This Transaction` `[VID 21:40, 02:00 menu]`.
- **FR-VEH-03 (S)** Motor Certificates Management and Motor Valuations Management sub-menus exist `[VID 45:30]` — screens `[GAP]` (an `Approve Tax.`/`Valuation Register`/`Motor Certificate` button exists on transactions `[VID 25:00]`).

### 6.5 Family & medical members
- **FR-FAM-01 (M)** Principal Member: Member Code (system, e.g. `ME32`), Member Name*, Family Name*, Gender (Male/Female), Date Of Birth* (calendar picker), Contacts (Mobile, Email), Other Details (ID. No., PassPort No.), Family Group (dropdown); listing `CODE | NAME | Type | DOB` with Type=`PRINCIPAL` `[VID 08:55–10:05]`.
- **FR-FAM-02 (M)** Spouse/Dependant(s): same member fields + Relationship radio (`Spouse, Child, Father, Mother, Father In-law, Mother In-law`), attached under a principal `[VID 10:15]`.
- **FR-FAM-03 (M)** Beneficiaries shall be maintainable per principal `[VID 09:00 button]` — screen `[GAP]` (not opened).
- **FR-FAM-04 (M)** Family Members' Groups master (`-Select Family Group-`) `[VID 02:00 menu]`.
- **FR-FAM-05 (S)** Medical Cards Notes action on policy transactions `[VID 19:00]` — screen `[GAP]`.

### 6.6 Policy Register & Policy Terms
- **FR-POL-01 (M)** Policy Register shall store: Client's Name (+Search), Insured's Name(s), Insured Item(s) (+Search, `ITEMS####`), Policy No., Policy Class (+Search, code), Sub Agent/Group (+Search), Client Segment (+Search), Insured's PIN + Occupation (independent of client), ClientID, Proposal No. (auto), Sum Insured, Branch Name (+Search), Policy Status (`CURRENT` +Search), Client's Branch, DMS File No., A/C Currency, Insurance Dates (Date From/To, Cover Days computed, RenewalDate computed), Insurance Company/Companies where Co-Insured (+Search, `CR-####`), Co-Insurance Breakdown `[VID 12:15, 13:45, 15:05]`.
- **FR-POL-02 (M)** Policy actions: Add/Edit/Save/Delete, Insured Items, Policy Terms, Change Insurer, D.M.S., Policy Transactions, Policy History, Policy Summary, Find Policy, `Search (Proposal No.)` `[VID 13:45]`. (`Change Insurer`, History/Summary screens not opened `[GAP]`.)
- **FR-POL-03 (M)** Policy Terms shall maintain clause headings per policy: list `Name | Order No | Code | Select` (Cover Summary, Limits of Cover, Excess Limits, Special Clauses, Exclusions), rich-text body per heading, Layout/Columns (`Single/Double/Tripple` [sic]), `Add or Remove a Specific Heading`, `Create Standard Headings`, `Delete All Headings`, Edit/Save Changes `[VID 15:15–16:50]`.
- **FR-POL-04 (M)** Policy Status shall include at least `CURRENT`; full enum `[GAP]`.

### 6.7 Policy Transactions & premium computation
- **FR-TXN-01 (M)** A transaction (new/renewal/endorsement) shall store: Proposal No., Transaction Date, Transaction Type (dropdown; observed values `NEW`, `RENEWAL` on documents), Endorsement Type (dropdown), Transaction Cover Dates (From/To/Cover Days/Renewal Date), Prefix+Number+Ref. No. (`DFT1261` draft ref → insurer ref e.g. `CIC/MPC 3697`), Insurer Ref. No., Sub Agent/Group, Client Segment, Branch, Passed By, Approved By `[VID 17:50–19:20]`.
- **FR-TXN-02 (M)** Transaction notebook tabs: `Transaction Type`, `Insured Items`, `Premium Computations`, `Premium Payment Plan` `[VID 17:50]`. (`Premium Payment Plan` contents `[GAP]` — presumed instalment schedule `[INFERRED]`.)
- **FR-TXN-03 (M)** Premium computation shall support calculators: `Standard Calculator` (manual basic premium + `No Rate`, BR-17), `Motor Fleet Premium Calculator`, `Detailed Calculator` (vehicle/use-category tariff → computed premium, BR-17), `Last Expense Premium Calculator`; views `Show Premiums` / `Show Commissions`; fields: Sum Insured, Exchange Rate, Premium Rate with `Percent | Per Mille | No Rate`, Basic Premium, Annual Premium, Pro-Rate Premium `[VID 24:20][VID-NARR 23:03–24:31]`.
- **FR-TXN-07 (M)** Renewal transactions shall be creatable directly on an existing policy without re-registering it, prefilling previous insured items/values (editable — value change is the typical renewal change) `[VID-NARR 18:41–21:19, BR-18]`.
- **FR-TXN-04 (M)** Statutory/additional charges: Training Levy, P.H.C.F., Stamp Duty, Other Charges, Policy Charges, Broker Discount; totals `Due Premium`, `Net Premium` (§10) `[VID 25:00]`.
- **FR-TXN-05 (M)** Transaction actions: Add/Edit/Save/Delete, Policy Terms, Invoice Details, Medical Cards Notes, Printing Options, View Drafts, Approve Transaction, Valuation Register, Motor Certificate, Detailed Premium, Premium History, Open D.M.S., Open C.R.M., Allocate Credit Note, Go Back To Policy Register; `Policy Terms Format` dropdown (`Birthmark 7 - Format`); Debit Note/Credit Note radio; `Search (Ref. No.)` `[VID 19:00, 25:00]`. (Several of these screens were not opened `[GAP]`.)
- **FR-TXN-06 (M)** Drafts: `DFT` prefix + `View Drafts` — unapproved transactions remain drafts until approved `[VID 19:20, 25:00]`.

### 6.8 Documents & printing
- **FR-DOC-01 (M)** Printing Options wizard: `Report To Print` (Debit Note / Risk Note / Invoice), Copies (Client's Copy / File Copy, Show Copy Name), Premium Tabulation (Show Premium Breakdown / Basic Premium Breakdown / Net Payable Amount / Premium Rate Used), Insured Items (Show/Hide, Show Sub-Totals, Show Total Sum Insured), Policy Terms (Show on Main Report / Do Not Show); actions Preview, Preview Insured Items Only, Preview Policy Terms Only, **Send Debit Note on Email**, Close `[VID 25:15, 27:20, 32:35]`.
- **FR-DOC-02 (M)** Outputs: **Invoice** (Client's Copy seen `[VID 26:25]`), **Risk Note** (2 pp.: header/insured/vehicle + limits/excesses/clauses/premium/insurer/prepared-by/authorised-by stamp `[VID 28:40, 30:40]`), **Debit Note** (report type exists; layout not previewed `[GAP]`). See §9 catalogue.
- **FR-DOC-03 (M)** Preview viewer shall support Print, PDF export, Export, Find, paging/zoom `[VID 26:25]`.

### 6.9 Receipts (premium collection)
- **FR-RCP-01 (M)** Receipt shall store: Receipt Type radio (`From a Client, Commission, From an Insurer, Excess Receipt, Fund Receipt, Other Receipts`), Branch, Client (+Search), Currency, Date, Narration/Description, Amount, Exch. Rate, Amount In Words, Receipt Number (system `RE####`), Payment Mode (+Search lookup, codes `PYM1–PYM19` §7), Cash/ChqNo./Mpesa/EFT Code, Name of Institution e.g. Bank, GL Account Name (dropdown) + GL Account Ref., Passed By, Approved By; toggles `Show Current Account Balance`, `Show Allocation Breakdown` `[VID 39:30–46:15]`.
- **FR-RCP-02 (M)** Allocation: after saving a receipt, `Allocate` opens the allocation flow — enter/select client → `Load Transactions` (that client's debited/outstanding transactions) → select the relevant transaction(s) → allocate, so outstanding/debtors are correct (BR-14) `[VID-NARR 42:47–43:26]`. Allocation balance must reconcile client ledger (BR-4) `[VID 45:55, 00:00]`. Allocation grid itself not shown filled `[GAP]`. Default GL by receipt type per BR-21 (premium→Premium Account, commission→Main Account) `[VID-NARR 42:01–42:44]`.
- **FR-RCP-03 (M)** Receipt actions: Add/Edit/Save/Delete/Cancel Receipt, Allocate, Preview, Approve Txn., **Send SMS**, **Email Receipt**, **Import Receipts from Ms.Excel**, `Search(Receipt No.)` `[VID 45:55]`.

### 6.10 Payments, remittance & commissions
- **FR-PAY-01 (M)** Payment shall store: Payment Type radio (`Pay Client, Pay Agent, Pay Insurer, Direct Payment, Pay Fund, Pay Supplier, Other Payments`), Branch, Client (+Search), Insurer (+Search), Currency, Date, Schedule No, Narration/Description, Amount, Exch. Rate, Amount In Words, Payment Number, Payment Mode (lookup), Cash/ChqNo./Mpesa/EFT Code, Name of Institution, Payee (Name To Appear on Cheque), GL Account Name/Ref., Passed By, Approved By; option `Show 'Received By' Options on Payment Voucher` `[VID 33:05–39:10]`.
- **FR-PAY-02 (M)** Payment actions: Add/Edit/Save/Delete, Allocate, Preview Voucher, Approve Txn., **Print Cheque**, `Search(Payment No.)` `[VID 37:10]`.
- **FR-PAY-03 (M)** Premium remittance to insurers shall be system-driven (replacing the manual Excel `[VID 58:15]`): premiums paid by clients, less commission retained, less withholding tax = premiums remitted, per insurer/policy (§10). Remittance clearing shall follow BR-21 as practised: a periodic (weekly) **clearing schedule** per insurer — schedule of premiums held → pay premium (net of commission) to insurer → transfer retained commission Premium→Main account → Premium Account balance for that insurer cleared. (Commission received *from* insurers also lands in Main, FR-PAY-04.)
- **FR-PAY-04 (M)** Commission booking: per transaction `Comm. Rate %`, commission, WHT, net commission booked as income (Booked Business Commissions List `[VID 73:25]`); commission receipts from insurers are `Commission` receipts (FR-RCP-01) `[VID 55:35]`.
- **FR-PAY-05 (S)** Premium Finance (Inhouse) and Claim Credit Notes are Accounting sub-menus `[VID 85:25]` — flows `[GAP]`.

### 6.11 Accounting
- **FR-ACC-01 (M)** Chart of Accounts with Main Accounts / Sub Accounts; GL accounts observed: `Banks Control, EQUITY MAIN, NCBA - Commissions, NCBA - Premiums, NCBA - FLOAT, NCBA MAIN, Petty Cash` `[VID 46:15]`. Roles `[VID-NARR 46:31–49:03]`: `Banks Control` = balancing/clearing account created in-system so bank accounts balance; `NCBA MAIN` = main operations account (money used for operations); `NCBA - Premiums` = statutory premium account (BR-21); `NCBA - Commissions` = commission account; `NCBA - FLOAT` = operating float; `EQUITY MAIN`, `Petty Cash` additional bank/cash accounts.
- **FR-ACC-02 (M)** Modes of Payments master (PYM codes §7) `[VID 85:25 menu]`.
- **FR-ACC-03 (M)** Accounting menu shall include: Receipts, Payments, Post Dated Cheques, Premium Collections/Follow Up Notes, Premium Remittance >, Commission Invoice, Fee Notes (General Invoices), Petty Cash, Suppliers (Other Creditors), Suppliers' Transactions, Suppliers' Groups, Journal Voucher Transactions >, Bank Reconciliation, Insurer Statement Reconciliation `[VID 85:25]`.
- **FR-ACC-04 (S)** Suppliers (other creditors) mirror clients as payables; screens `[GAP]`.

### 6.12 Documents (DMS), CRM, communications
- **FR-DMS-01 (M)** Document Mgt.(DMS): `DMS-Files` tab on client, `D.M.S.`/`Open D.M.S.` buttons on policy/transaction, `Save Attachment`/`Open Attachment` on insured items, DMS File No. keys (`EF3831`, `EF1117`) `[VID 13:45, 04:00]`. DMS screen `[GAP]`.
- **FR-CRM-01 (C)** `Open C.R.M.` action exists `[VID 25:00]`; CRM System menu never opened `[GAP]`. Closing discussion `[VID-NARR 87:27–88:11]`: CRM + Business Development are the Birthmark9 improvements most insurers/brokers are adopting and the broker is actively trying to move into that space — placeholder in v1, prioritise discovery if the broker confirms CRM/BD adoption (§17 D-3 revisit).
- **FR-COM-01 (M)** Email: Send Debit Note on Email, Email Receipt, Compose And Send Email, Email Templates `[VID 32:35, 45:55, 24:40]`.
- **FR-COM-02 (M)** SMS: SMS System, SMS Templates, Send SMS (on receipts) `[VID 24:40, 45:55]`. Gateway `[GAP]`.

### 6.13 Claims, Medical Fund & Payroll (narrated, screens `[GAP]`)
- **FR-CLM-01 (C)** Claims Mgt. menu, Claims List/Schedules + Claim Ratios reports exist `[VID 54:35 menu]`; **no claims screen was demonstrated**. Narration adds: claim *information is added by the underwriting person*, and claims processing is used mainly by the technical/underwriting officer (Florence) `[VID-NARR 75:16–75:27, 84:55–85:24]`. v1: placeholder menu + register stub capturing claim info on the policy, full claims workflow pending discovery (§16★). Same for Medical Fund Mgt. beyond §6.5 family administration actually shown.
- **FR-PAYR-01 (C)** WageNet(Payroll) narrated workflow `[VID-NARR 83:27–84:55]`: select payroll schedule → load payroll (adjustments loaded for corrections) → print cheque(s) → review → **approve payroll** → close; resulting figures post to wage expense and the trial balance; run at month-end. No payroll screen was shown — placeholder in v1 (Odoo Payroll app is the natural target if licensed), workflow recorded here for parity.`[GAP screens]`

### 6.14 Reports & regulator reporting
- **FR-RPT-01 (M)** Reports menu shall mirror §9 catalogue: Clients/Insurers/Sub Agents/Suppliers Reports, Policy Classes List, Policies List, Nil Endorsements List, Medical Policies Data Sheet, Marine Declaration Report, Production Reports, Commissions Reports, Claims List/Schedules, Claim Ratios Report, Accounting Reports, Daily Analysis Report, Management Summary Reports, IRA Reports `[VID 54:35, 65:25]`.
- **FR-RPT-02 (M)** Parameterised list reports (Production, Commissions, Payments, Receipts, Insurer Statement, IRA) shall support the search options, name/code lookup, date range and display/grouping options demonstrated (§7.15) `[VID 63:25–83:25]`.
- **FR-RPT-03 (M)** IRA Spread of Business shall aggregate by insurance company: policy count, premiums, commissions (KES), for a date range `[VID 82:55]`.
- **FR-RPT-04 (M)** Reporting cadence shall be supported as practised `[VID-NARR 70:35–74:27]`: **daily** production report to directors/branches (data auto-populates on debiting; export+send is manual — system shall provide scheduled email of the daily production list, replacing the manual export step); **month-end pack** generated manually and bundled: production (by class / by insurer), commissions (expected vs received/outstanding), payments list, receipts list, final accounts (trial balance, P&L, balance sheet — drillable account-ledger breakdown by account+date with export for director review `[VID-NARR 75:33–77:12, 79:02–80:36]`).
- **FR-RPT-05 (M)** IRA filing workflow shall be supported `[VID-NARR 80:37–83:20]`: download the IRA-provided worksheet (Excel), populate it from the system IRA/spread reports; the only manual mapping is consolidating Birthmark's multiple motor sub-classes into the IRA's single motor class (system shall provide the summed motor-class line). Used at annual licence renewal.

### 6.15 System administration & security
- **FR-ADM-01 (M)** System Admin: Company Information, Company Branches, System Users, Secure Passwords Options `[VID 28:40]`.
- **FR-ADM-02 (M)** Password policy shall be configurable ("Secure Passwords Options") `[INFERRED]`; Change Password self-service `[VID 24:40]`.
- **FR-ADM-03 (M)** Every record save/approval shall capture the acting user (footer user, Passed By/Approved By) for audit `[VID all]`.

## 7. Screen-by-Screen Inventory (observed) `[VID]`

Top menu on every Birthmark screen: `System Utilities | Underwriting | Claims Mgt. | Accounting | Medical Fund Mgt. | Reports | WageNet(Payroll) | Document Mgt.(DMS) | CRM System | Business Dev. | System Admin | Resources`. Footer on every screen: `Powered By Birthmark Limited. / +254 20 0000000 info@example.com (User:Jones Musya)`. Red headings mark section titles; grey = readonly/system fields; `Save` often boxed/bold = focused action.

### 7.1 Home `Birthmark9` — `00:02:00, 24:40, 85:25`
Centre: `Birthmark9` / `Structured with Precision`; top-centre `0 Assignment(s)`. Menus:
- **System Utilities:** Search Engine, Change Password, SMS System, SMS Templates, Compose And Send Email, Email Templates, Left Messages, Left Messages List, Approvals List, Leave Applications, Log Out.
- **Underwriting:** Clients Information; Clients Sub Agents / Groups; Insurance Companies; Policy Classes (Insurance Products); Premium Calculators; Insured Items; Policy Register; Policy Transactions; Nil Endorsements; Policy Renewals ▸; Motor Vehicles; Motor Vehicle Fleets; Motor Vehicle Makes; Motor Certificates Management ▸ (also rendered `Motor Vehicle Certificates Management`); Motor Valuations Management ▸; Family Members; Family Members' Groups; Other Underwriting Settings ▸.
- **Accounting:** Chart of Accounts; Main Accounts; Sub Accounts; Modes of Payments; Receipts; Payments; Post Dated Cheques; Premium Collections/Follow Up Notes; Premium Remittance ▸; Commission Invoice; Fee Notes (General Invoices); Claim Credit Notes; Petty Cash; Suppliers (Other Creditors); Suppliers' Transactions; Suppliers' Groups; Journal Voucher Transactions ▸; Premium Finance (Inhouse) ▸; Bank Reconciliation; Insurer Statement Reconciliation.
- **Reports:** Clients Reports ▸; Insurers Reports ▸; Sub Agents Reports ▸ (Sub Agents List, Sub Agents Statement, Sub Agents Balances, Sub Agents Commissions Schedule); Suppliers Reports ▸; Policy Classes List (Products List); Policies List; Nil Endorsements List; Medical Policies Data Sheet; Marine Declaration Report; Production Reports ▸; Commissions Reports ▸; Claims List / Schedules; Claim Ratios Report; Accounting Reports ▸; Daily Analysis Report; Management Summary Reports ▸; IRA Reports ▸.
- **System Admin:** Company Information; Company Branches; System Users; Secure Passwords Options.
- Never opened: Claims Mgt., Medical Fund Mgt., WageNet(Payroll), DMS, CRM System, Business Dev., Resources — contents `[GAP]`.

### 7.2 Clients Details — `00:00` and Client's Account tab `24:45`
Tabs: `Client's Info.` | `Client's Account` | `DMS-Files` | `Insured Items` | `Registered Mails` | `Close Screen`; red `40% KYC Data Compliant` (00:00) / `80% KYC…` (24:45). Account form: `Abbrev. F; Number 0011; AccountNo F0011; File No.; Name; DateOpened 29/03/2021`; Contact Details (Postal Address, Town/City, Mobile, Tel.(Fixed Line), Email); Other Contacts/PIN/Occupation (Other Contacts, Contact Person, Introduced By, Occupation `INSURANCE CONSULTANT`, P.I.N.); `Client Type` Individual/Corporate radios; Gender dropdown `-Select Gender-`; Corporate Type dropdown; Individual Additional (Date of Birth `09/03/1986`, Passport No., I.D. Number `24******`); Corporate Additional (Physical Address, Incorporation No…).
**Client Account Transactions Listing** (`00:00`, client `A0013`): `Date From 01/01/2026; Date To 26/11/2026; [Load Transactions]; View Client's Account: [dropdown]`. Columns: `REF NO. | DATE | NARRATION | DEBIT | CREDIT | BALANCE | TYPE | [Open]`. Rows: `Balance BF 173,209.00 BF`; `SANLAMHSMC 3521 … DN 122,298.00 → 295,507.00`; `… CN −17,077.00 → 278,430.00`; `… CN 5,977.00 → 272,453.00`; `SANLAMHSMC 9422 DN 204,416.00 → 476,869.00`; `PA/642 PREMIUM PAYMENT FOR KDX 119F THROUGH MPESA REF NO. UKHML283A5 PAID ON 17/11/26 … INSURER RCPT NO. 2026113081 DATED 17/11/2026 — CREDIT −50,000.00 → 426,869.00 PA`.

### 7.3 Insured Items — `Insured Item Details` `04:00`
Tabs: `Insured Item Details` | `Search For Insured Items / Load Policies` | `Close Screen`. Section `Details`: `Client's Name + Search`; `ClientID` (grey); `Items Description`; `Ref. No.` (grey); `Insured Items Type` radios Motor Vehicle(s)/General Description/Family; `Sum Insured 0.00`. `List of Items/Description` (empty). Control: Add, Edit, **Save**, Delete, Insured Items, Policy Register, Save Attachment, Open Attachment, Standard Templates, Cancel, Close.

### 7.4 Family Members — `Principal Member Details` `08:55–10:05`
Tabs: `Principal Member Details` | `Search For Insured Member` | `Close Screen`. Fields: `Member Code` (grey → `ME32` after save), `Member Name*`, `Family Name*`, `Gender` Male/Female, `Date Of Birth*` (calendar `November 2026`, `Today: November 26, 2026`); Contacts: Mobile No., Email Address; Other Details: ID. No., PassPort No.; `Family Group: Group Name [-Select Family Group-]`. Right: `Family Members Listing` (`CODE | NAME | Type | DOB`; `ME32 | <client> | PRINCIPAL | 01/01/1986`). Control: Add/Edit/Save/Delete/Cancel/Close, `Search (Code)` + Search; `Spouse/Dependant(s)`, `Beneficiaries`. Validation: `Principal Member Details Saved.`; transient orange `Loading, please wait...`; `Save` shows `Saving.` while posting.

### 7.5 Spouse/Dependants `10:15`
`Spouse/Dependant Member Details`: Member Code (grey), Member Name, Gender, Date Of Birth, ID. No., PassPort No.; **Relationship** radios: Spouse, Child, Father, Mother, Father In-law, Mother In-law. Control Add/Edit/Save/Delete/Cancel/Close + Search(Code); right `Family Members Listing`.

### 7.6 Policy Register `12:15, 13:45, 15:05`
Fields §FR-POL-01. Example saved: Client/Insured `F. W. K.`; Item `medical/ITEMS1875`; Class `MEDICAL/101-MED`; Sub Agent `INDIVIDUAL/N/A`; Segment `DIRECT CLIENT/DIRECT`; PIN `A00588****S`, Occupation `INSURANCE CONSULTANT`; `ClientID F0011; Proposal No. 101-MED/2026/05/36; Sum Insured 0`; Branch `Head Office`; Status `CURRENT`; Client's Branch `HEAD OFFICE`; A/C Currency `Kenya Shillings`; Dates `26/11/2026 → 25/11/2027, Cover Days 365, RenewalDate 26/11/2027`; Insurer `CIC GENERAL INS. CO. LTD/CR-0022`. Client search popup `12:15`: heading `ClientID/Proposal No./Sum Insured`, `Enter Name to Search` + Search/Close. Control: Add, Edit, Save, Delete, Insured Items, Policy Terms, Change Insurer, D.M.S., Policy Transactions, Cancel, Close, Policy History, Policy Summary, Find Policy, `Search (Proposal No.)`. Validation: `Policy Details Saved.`

### 7.7 Policy Terms `15:15–16:50` (title `<Client> - MEDICAL(medical) - Policy Terms`)
Left `Select Heading to view the description/Details`: `Name | Order No | Code | Select` — `COVER SUMMARY 1 3760859`, `LIMITS OF COVER 2 3760861`, `EXCESS LIMITS 3 3760862`, `SPECIAL CLAUSES 4 3760863`, `EXCLUSIONS 5 3760860`. Left Control: Add or Remove a Specific Heading, Create Standard Headings, Delete All Headings. Right: `Layout/Columns` Single/Double/Tripple; `Selected Heading` rich text (e.g. `FAMILY MEDICAL COVER`); Control Edit, Save Changes, Cancel, Close. Validation: `Policy Clauses Details Updated.`

### 7.8 Policy Transactions `17:50, 19:00, 21:20, 22:20, 24:20, 25:00`
Left `Policy Standard Details` (readonly summary) + `Co-Insurance Breakdown` + `Transaction Users (Passed By / Approved By)`. Tabs: **Transaction Type** — Proposal No. (grey), Transaction Date, Transaction Type dropdown `-Select Transaction Type-`, Endorsement Type dropdown, Transaction Cover Dates, `Transaction / Reference Numbers: Prefix DFT; Number 1261; Ref. No. DFT1261; Insurer Ref. No.`, Group/Sub-Agent/Branch/Department (search fields). **Insured Items** — motor: table `REGNO | MAKE | MODEL | BODY | VALUE | CHASSIS NO` (`KDA 514J | TOYOTA | VITZ | STATION WAGON | 680,000.00 | KSP130-2091114`), `Sum Insured 680,000.00`, `Review Insured Items`. **Premium Computations** §FR-TXN-03/04. **Premium Payment Plan** tab exists, never opened `[GAP]`.
Control row 1: Add, Edit, **Save**, Delete, Policy Terms, Invoice Details, Medical Cards Notes, Printing Options, View Drafts, Cancel, Close. Row 2: Approve Transaction, Valuation Register, Motor Certificate, Detailed Premium, Premium History, Open D.M.S., Open C.R.M., Allocate Credit Note, Go Back To Policy Register. `Policy Terms Format [Birthmark 7 - Format]`; `Debit Note ● / Credit Note ○`; `Search (Ref. No.) [CIC/MPC 3697] + Search`. (Insured Items tab shows a reduced Control row: Add/Edit/Save/Delete/Policy/Invoice/Medical/Printing/View/Cancel/Close.)

### 7.9 Insured Vehicles List `21:40` + Motor Vehicle Details `21:50`
Vehicles list: `Single Vehicle/Fleet` radios; Vehicle Reg. No.; `ItemsCode ITEMS414`; `Create New Vehicle`, `Select Existing Vehicle`; table `[☐] | REGNO | MAKE | MODEL | BODY | VALUE | W/SCREEN | R/SYSTEM | [Open]` + `Mark All Vehicles`; row `KDA 514J | TOYOTA | VITZ | STATION WAGON | 680,000.00 | 15,000.00 | 20,000.00`; Control Add, Save, Remove Vehicle(s) From This Transaction, Cancel, Close.
Vehicle Details: buttons Vehicle Details / View Vehicle Policies / Close Screen; fields: Reg. Number `KDA 514J`, Make `TOYOTA`, Vehicle Model `VITZ`, Body Type `STATION WAGON`, Colour `BLACK`, Chasis Number `KSP130-2091114`, Engine Number `1KR-1414231`, Fuel `PETROL`, Seat. Capacity `5`, CC (Rating) `990`, Tonnage/PLL `275`, Year MFD `2013`, Value `680,000.00`, Windscreen `15,000.00` (+ fields below fold). Right `Search Vehicle(s)`: radios Reg. No. (sel)/ChasisNo./Other Details/Make/EngineNo./Model/Body/Colour/Fleet; Search String + Search.

### 7.10 Printing Options `25:15, 27:20, 32:35`
§FR-DOC-01 verbatim. Observed selections differ per use: Invoice+Client's Copy+Show Copy Name+Show Premium Breakdown (`25:15`); Risk Note+Show Basic Premium Breakdown+subtotals/total (`32:35`).

### 7.11 INVOICE preview — CLIENT'S COPY `26:25` (golden vector)
Header block: `ACCOUNT F0011 F. W. K. P.O. BOX ***** - 00100 NAIROBI EMAIL: 07******** [sic — email label holds phone]`; `DATE 25/03/2026; POLICY NO. 01/070/1/001813/2022/03; OUR REF: 102/MPC/2022/03/97; TYPE: RENEWAL; MOBILE: 07********`. `INSURED … OCCUPATION: INSURANCE CONSULTANT; P.I.N. NO. A00588****S; ID NO: 24******`. `RISK COVERED: MOTOR PRIVATE - COMP; POLICY PERIOD: 31/03/2026 TO 30/03/2027`. `VEHICLE(S) INSURED`: `REG NO | MAKE | MODEL | CHASIS NO. | ENGINE NO. | C.C. | YEAR | SEATS | TONS | VALUE` = row above. `PREMIUM COMPUTATION / CLIENT'S COPY`: Basic Premium 48,300.00; Stamp Duty 0.00; Training Levy (0.2%) 97.00; P.H.C.F. (0.25%) 121.00; **Total Premium From Client 48,518.00**; `Premium Figures in KSHS (Kenya Shillings)`. `INSURER: CIC GENERAL INS. CO. LTD`. Sign-off: `PREPARED BY: F. K. / Head Office`; `Authorised By:` + broker stamp; `Accounts Due on Demand.`

### 7.12 RISK NOTE preview `28:40` (p.1) + `30:40` (p.2)
P.1 header as §7.11 (`Risk Note No CIC/MPC 3697`, `DATE 25/03/2026`) + `COVER SUMMARY: Indemnity against loss of or damage to and legal liability to third parties arising out the use of … motor vehicles, owned and or operated by the insured and/or on their behalf.` + `VEHICLE(S)` table (as §7.11). P.2: `LIMITS OF COVER` (Third Party Property Damage; Third Party Bodily Injury; Passenger Liability (a) Any One Passenger (b) Any One Event; Authorised Repair; Medical Expenses; Towing Charges; Windscreen; Radio Cassette); `EXCESS LIMITS` (Own Damage; Theft with tracking device; Theft With Anti-Theft Device; Theft Without Anti Theft Device; Third Party Property Damage; Young and Inexperienced Drivers); `SPECIAL CLAUSES` (`inclusive of excess protector`, `inclusive of PVT`); `PREMIUM COMPUTATION` (Basic 48,300.00; Stamp Duty 0.00; Training Levy (0.2%) 97.00; P.H.C.F. (0.25%) 121.00; **Total Premium Due From Client 48,518.00**); `INSURER: CIC GENERAL INS. CO. LTD`; `PREPARED BY: F. K. / Head Office`; `Authorised By:` (blank); stamp `YOUR BROKER LIMITED / P.O. BOX 1000 - 00100 NAIROBI`; `Regulated by the Insurance Regulatory Authority (I.R.A.)`. Viewer toolbar `Close Preview | Print | PDF (PortableDocFormat) | Export` + `Find… 1 of 1 100%`, tab `Main Report`.

### 7.13 Payments `33:05–39:10`
§FR-PAY-01. Observed: `Pay Client` initially, then `Direct Payment`; Payment Mode lookup selects `MPESA/PYM3` (other modes: `PYM4 AIRTEL MONEY, PYM18 BANKERS CHEQUE, PYM1 CASH, PYM2 CHEQUE, PYM6 EFT, PYM19 IPF, PYM9 MASTER CARD, PYM7 RTGS`; receipts lookup adds `PYM5 ORANGE MONEY`). No payment was actually saved in the demo. Validation bar empty throughout.

### 7.14 Receipts `39:30–54:35`
§FR-RCP-01/02. Lookup + GL dropdown observed (§FR-ACC-01 list); `BANKERS CHEQUE` highlighted in lookup, `NCBA - Premiums` hovered in GL list — no receipt saved in demo. Underwriting menu opened over this form at `45:30` (no navigation).

### 7.15 Report forms & outputs `54:35–83:25`
Common pattern: parameter form → `View…`/`Preview` → Main Report viewer (BR-12). Letterhead on all outputs as §7.12.
- **Insurer Statement** (`63:25`): radios `One Insurer (sel) | All Insurers | Select Insurers`; `Insurer's Name [APA INSURANCE CO. LTD / CR-0035] + Search`; `Balances To Show: Zero Balances | Debit Balances | Credit Balances`; `Date Range 01/11/2026–30/11/2026`; `Statement Format: View Summarized Statement (sel) / View Detailed Statement`; Control `View Statement(s)`, Close. Output not shown.
- **Production List (Debit And Credit Notes List)** (`67:25` form, `69:25/71:25` output): `Search Options: All(sel) | Branch | Client | Insurer | Department | Group/Agent | Policy Class | Policy Category`; `Name [Show All] + Search; Code [ALL]`; dates `23/11/2026–25/11/2026`; `Report Display Options: Just A List(sel) | Group By Transaction type | Clients | Insurers | Sub Agents | Policy Categories | Departments | System Users | Show Risk Notes Emails Report`; `View Production List`. Output columns: `DATE | INSURED | INSURER | INSURED ITEMS | POLICY NO. | TYPE | TRANS NO. | PREMIUM | COMM. | ADMIN. | LEVIES | OTHERS | TOTAL`; group headings (`DIRECTOR SUPPORT - TMD`, branches `Head Office`, `Thika Branch`), `Branch Totals`, `Currency Totals KSHS`; e.g. `THIKA MOTOR DEALERS (K) LTD … NEW 81,000.00 | 8,100.00 | 0.00 | 405.00 | 0.00 | 81,405.00`.
- **Booked Business Commissions List** (`73:25` output, `75:25` form): columns `Date | Insured | Insurer | Policy No. | Business | Type | Trans No. | Basic Premium | Rate % | Comm. | Vt Tax[?] | Net Comm. | Admin Fees | Others | Total Income`; e.g. premium `81,000.00`, rate `10`, comm `8,100.00`, tax `405.00`, net `7,695.00` `[CALC = WHT 5%]`. Form mirrors Production List; action `View Commission List`.
- **Payments List** (`77:25` form, `78:55` output, 3 pp.): `Search Options: All Payments(sel) | Branch | Insurer`; dates `01/11/2026–30/11/2026`; `Report Display Options: Just A List(sel) | Premium Payments Showing Allocation Totals | Premium Payments Showing Earnings`; button shows `Processing...` while running. Output `PAYMENTS LIST / SEARCH BY - ALL PAYMENTS`, section `DIRECT PAYMENTS`, `Figures in KSHS`, columns `DATE | PAID FROM | PAID TO | PAYMENT NUMBER | NARRATION | BRANCH | INS. REF. | REF NO | AMOUNT` (order partly small `[?]`).
- **Receipts List** (`55:35` PDF 7 pp., `61:25` viewer): `RECEIPTS LIST / SEARCH BY - ALL RECEIPTS / 01/11/2026 To 25/11/2026`; sections `CLIENTS' RECEIPTS`, `COMMISSIONS RECEIPTS`; columns `DATE | CLIENT ID | NAME | RCPT NO. | MODE OF PAYMENT | REF. NO. | NARRATION | ACCOUNT | RECEIPT AMOUNT | ACCOUNT BALANCE | PASSED BY`; `SUB TOTAL 798,405.00` on p.6 `[?]`.
- **I.R.A. Report – Premiums And Commissions** (`80:55`): `Date Range 01/01/2026–31/12/2026`; checkbox `Show the Number of Policies Per Class`; `Processing...`. Output = **IRA REPORT – SPREAD OF BUSINESS** (`82:55`): columns `Insurance Company | No. | Premiums | Commissions`, red sub-label `Kenya Shillings`; 20+ insurer rows (CIC 129 policies / 12,082,398.00 / 1,289,401.00; MADISON 246 / 26,362,859.00 / 2,680,581.00; DEFINITE 298 / 3,141,925.00 / 311,833.00 …). Re-run form `83:25`: dates + `Preview`.
- **Premiums Payable to Insurers (Excel, non-Birthmark)** (`58:15`): columns `NO. | CLIENT | PREMIUMS PAID BY CLIENT | COMMISSIONS RETAINED FROM PREMIUMS PAID | PREMIUMS REMITTED TO INSURER | INSURER'S PREMIUM | WITHHOLDING TAX | POLICY NO. / REG NO. | TYPE OF COVER | INSURER`; formula bar glimpse `=(C36-40)*100/100*0.45*…*0.95` `[?]` — evidence remittance is currently manual in Excel → FR-PAY-03.
- `Loading, please wait...` full-screen orange pill appears repeatedly (`83:20, 21:50`) — system busy state.

## 8. Workflows (end-to-end) `[VID]`

- **WF-01 Client onboarding:** Clients Information → create client (type, contacts, PIN/ID, branch, segment, sub-agent) → KYC % computed → AccountNo issued → (later) Policy Register picks client by name search. Client account `Open` from ledger returns to source docs.
- **WF-02 Insured item setup:** Insured Items → search client → description + type (Motor/General/Family) + sum insured → Save (`ITEMS####`) → attach DMS files/templates. Vehicles via Motor Vehicle Details (search-or-create by reg/chassis).
- **WF-03 Family/medical setup:** Family Members → Principal (save → `ME##`) → Spouse/Dependants (relationship) → Beneficiaries → assign Family Group → medical insured item/policy.
- **WF-04 Policy registration:** Policy Register → client search → insured item, class, segment/sub-agent, PIN/occupation override, branch/status, dates (cover days/renewal computed) → insurer(s) + co-insurance % → Save (`Policy Details Saved.`) → Policy Terms headings (standard or custom) → save clauses.
- **WF-05 Policy transaction & premium:** Policy Transactions → Transaction Type tab (type, endorsement type, cover dates, ref prefix/number, segment/branch) → Insured Items tab (review/add vehicles, sum insured) → Premium Computations (calculator, rate basis, basic/annual/pro-rata, levies/charges/discount → Due/Net) → Premium Payment Plan (≤3 instalments, BR-20) → **Approve Transaction** (Passed/Approved) → debit-note ref issued (`CIC/MPC 3697`). **Renewal path (BR-18):** skip Policy Register — open transaction on the existing policy, adjust insured item/value, recompute; new business goes through WF-04 first `[VID-NARR 18:18–20:00]`.
- **WF-06 Documents (three audiences):** Printing Options → choose document + copy + tabulation/items/terms switches → Preview (PDF viewer: print/export) or **Send Debit Note on Email**. Audience rules `[VID-NARR 25:41–31:39]`: **Invoice → client** (after quotation accepted; must show the broker bank details to pay) · **Risk Note → insurer** (request to debit the cover on their system, with client payment details attached; insurer returns their debit note/policy schedule + certificate/cover note per insurer) · **Debit Note →** internal/client debit record (layout `[GAP]`).
- **WF-07 Premium collection:** Underwriting forwards the debit to Finance (BR-16) → Accounting → Receipts → type/source client, date/narration (incl. **insurer receipt no./date**, BR-15), amount (+words), mode + M-Pesa/bank reference, GL bank account → **Allocate** to outstanding debit notes (allocation breakdown, current balance visible; allocation is what reduces outstanding premium, BR-14) → Approve (`Approve Txn.`) → Send SMS / Email Receipt → client ledger updates (PA row, balance recomputed).
- **WF-08 Insurer remittance & commission:** Premiums collected → remittance list per insurer (today: Excel — premiums paid, commission retained, WHT, remitted) → Payments (`Pay Insurer`/`Direct Payment`, cheque/EFT) → Print Cheque → insurer ledger/statement updates. Commission on the placed premium is booked (Booked Business Commissions List) and later received as `Commission` receipts from insurers (EFT, e.g. APA/DEFINITE on Receipts List p.6).
- **WF-09 Accounting close loop:** every receipt/payment posts to a GL bank/control account (NCBA Premiums/Commissions, Equity Main, Banks Control, Petty Cash); Bank Reconciliation + Insurer Statement Reconciliation prove bank/insurer balances; journals, fee notes (general invoices), claim credit notes, post-dated cheques tracked in Accounting menu.
- **WF-10 Statements:** Client statement = account transactions listing (BR-4). Insurer Statement summarized/detailed by balance type + date range. Sub-agent statements/balances/commissions schedules (menu; screens `[GAP]`).
- **WF-11 Renewals & endorsements:** Policy Renewals menu + renewal date on register; `TYPE: RENEWAL` on documents; Nil Endorsements (zero-value endorsements) listed; transaction types NEW/RENEWAL + endorsement types drive debit/credit notes (`Allocate Credit Note` for refunds/adjustments).
- **WF-12 Management & regulator reporting:** Production List (grouped by branch/department/agent/user…) → Booked Business Commissions → Receipts/Payments lists → Daily Analysis / Management Summaries → **IRA Spread of Business** (by insurer: count/premiums/commissions) filed to the regulator.
- **WF-13 Approvals:** preparer saves (Passed By stamped) → approver reviews (`Approvals List`, Approve Transaction/Txn.) → Approved By stamped, `NOT APPROVED` cleared, draft prefix replaced by insurer ref.

## 9. Reports Catalogue

| # | Report | Evidence | Key columns / grouping |
|---|---|---|---|
| R-01 | Risk Note | `28:40, 30:40` | §7.12 (2 pp.) |
| R-02 | Invoice (Client's Copy / File Copy) | `26:25` | §7.11 |
| R-03 | Debit Note | menu/radio only `[GAP layout]` | client debit = premium due |
| R-04 | Receipt (preview) | button only `[GAP]` | receipt copy to payer |
| R-05 | Payment Voucher / Cheque | `Preview Voucher`, `Print Cheque` `[GAP layout]` | payee, amount-in-words |
| R-06 | Client Account Statement/Listing | `00:00` | §7.2 ledger |
| R-07 | Receipts List | `55:35, 61:25` | §7.15 (clients + commissions sections, subtotals) |
| R-08 | Payments List | `78:55` | §7.15 (direct payments section) |
| R-09 | Production List (Debit & Credit Notes) | `71:25` | §7.15 grouped, branch/currency totals |
| R-10 | Booked Business Commissions List | `73:25` | §7.15 (rate %, comm, tax, net, income) |
| R-11 | Insurer Statement (summarized/detailed) | form `63:25` | by insurer, balance types |
| R-12 | IRA Spread of Business | `82:55` | insurer × count/premiums/commissions |
| R-13 | Premiums Payable to Insurers (Excel today) | `58:15` | → FR-PAY-03 remittance list |
| R-14 | Menu-only: Clients/Insurers/Sub Agents/Suppliers reports, Policy Classes List, Policies List, Nil Endorsements List, Medical Policies Data Sheet, Marine Declaration, Claims List/Schedules, Claim Ratios, Accounting Reports, Daily Analysis, Management Summary | `54:35` menu | `[GAP]` layouts |

## 10. Calculation Rules `[CALC]` (golden vectors for build tests)

Worked example — motor comprehensive, `CIC/MPC 3697`, sum insured `680,000.00`:
- Basic Premium `48,300.00` (= Annual Premium; rate basis `No Rate`/0 on screen — this policy used the **Standard Calculator**: premium calculated off-system, basic premium typed in, No Rate selected — BR-17 `[VID-NARR 23:03–24:31]`).
- Training Levy = 0.2% × 48,300 = 96.60 → **97.00**. P.H.C.F. = 0.25% × 48,300 = 120.75 → **121.00**. *(Build-verified rounding rule: statutory levies and commission round to **whole KES**, half-even — 96.60→97, 120.75→121, commission 4,588.50→4,588 — matching the printed figures exactly; KES currency rounding set to 1.00 in Odoo so the tax engine agrees.)* Stamp Duty `0.00` **because TYPE = RENEWAL** (BR-13: new business attracts stamp duty automatically `[VID-NARR 29:51–30:08]`). Other Charges `0.00`, Policy Charges `0.00`, Broker Discount `0.00`.
- **Due Premium = 48,518.00** (= 48,300 + 97 + 121). Printed as `Total Premium From Client` / `Total Premium Due From Client`.
- **Net Premium = 43,930.00** on screen; difference 4,588.00 unexplained visually. `[CALC]` hypothesis: Net = Basic×(1−commission%) + levies with commission 9.5% → 48,300×0.905+218 = 43,929.50 ≈ 43,930. Commission % for this class/insurer must be confirmed (★ §16); other examples show 10% commission (`81,000 → 8,100` `[VID 71:25]`) and varied effective rates in IRA spread.
- Commission list arithmetic: Comm = Premium × Rate%; Tax (WHT) = 5% × Comm; Net Comm = Comm − Tax; Total Income adds Admin Fees/Others (`81,000×10% = 8,100 − 405 = 7,695` `[VID 73:25]`).
- Client ledger running balance: `Balance(n) = Balance(n−1) + Debit − Credit` with sign conventions per type BF/DN/CN/PA `[VID 00:00]`.
- Dates: Cover Days inclusive (BR-7); pro-rata premium exists (`Pro-Rate Premium` field) — formula `[GAP]` (presumed days/365 × annual `[INFERRED]`).
- Receipt allocation: receipt amount distributed over selected debit notes; unallocated remainder stays as client credit balance `[INFERRED from Allocate + ledger PA rows]`.

## 11. State Machines `[VID]`

- **Policy:** (register) → `CURRENT` (+ other statuses `[GAP]`); renewal date drives WF-11.
- **Policy Transaction:** Draft (`DFT####`, `View Drafts`, `NOT APPROVED`) → Approved (Passed/Approved stamped, insurer ref `CIC/MPC ####`) → invoiced (Debit/Credit Note) `[VID 19:20–25:00]`.
- **Receipt / Payment:** Add → Save (Passed By) → Allocate (receipts) → **Approve Txn.** (Approved By) → Send SMS/Email (receipt) / Print Cheque (payment) `[VID 37:10, 45:55]`.
- **Member:** Principal / Spouse / Dependant / Beneficiary under Family Group `[VID 08:55–10:15]`.

## 12. Security, Audit & Non-Functional

- **FR-SEC-01 (M)** Role-based menu visibility per module (Underwriting/Accounting/Claims/…); System Users + Secure Passwords Options administered by System Admin `[VID 28:40]`.
- **FR-SEC-02 (M)** Maker–checker: preparer ≠ approver enforced on transactions/receipts/payments (BR-1); approvals queue (`Approvals List`).
- **FR-SEC-03 (M)** Audit: every form stamps logged user; Passed/Approved By immutable once stamped; validation bar confirms saves.
- **FR-NFR-01 (M)** Busy handling: `Loading, please wait...` / `Processing...` on heavy reports; reports paginate (Receipts List 7 pp.) `[VID 83:20]`.
- **FR-NFR-02 (S)** Multi-branch data scoping (Head Office/Thika) with branch totals in reports; single legal company (BR-11) `[DECISION §17: branch model]`.
- **FR-NFR-03 (S)** Amount-in-words on payment/receipt documents; KES formatting `#,##0.00`; dates `dd/mm/yyyy` `[VID]`.

## 13. Data Migration (post-v1 build input) `[INFERRED]`

Opening `Balance BF` per client, client/insurer/sub-agent masters, vehicle & family masters, in-force policy register + terms, outstanding debit notes, insurer balances, GL opening balances. Source: Birthmark export/DB dump — format `[GAP]`, decide at build kickoff. Golden-vector records in §7/§10 double as migration test fixtures (redacted).

## 14. Acceptance Criteria (extract)

A-1 Replay §7.11 motor example in Odoo → Invoice/Risk Note print identical figures (Due `48,518.00`, levies `97.00/121.00`).
A-2 Client ledger for a seeded client reproduces BF/DN/CN/PA running balance (§7.2 pattern).
A-3 M-Pesa receipt allocates across two debit notes; client balance + allocation breakdown correct; SMS/email actions available post-approval only.
A-4 Insurer remittance list for a month matches manual Excel columns (R-13) for same period.
A-5 IRA Spread of Business totals = sum of approved transactions by insurer for FY range.
A-6 Self-approval blocked with clear message on transaction, receipt, payment.

## 15. Risks

R-1 Half the top menu was never opened (Claims, Medical Fund, Payroll, CRM, Business Dev, Resources) — scope creep if assumed in v1. R-2 Calculator tariff tables (motor rates by CC/value, fleet, last-expense) never shown — premium engine may be the hardest unknown. R-3 `Show Commissions` view + net-premium derivation not demonstrated. R-4 Receipt allocation grid never seen filled. R-5 Live client PII in demo data — handle recordings as confidential.

## 16. Open Questions / Blockers (★ = resolve before build-lock)

★OQ-1 Claims Mgt. workflows/screens (menu only). ★OQ-2 Medical Fund Mgt. beyond family members. ★OQ-3 Premium Payment Plan tab contents. ★OQ-4 Premium calculator tariffs & `Detailed Calculator` inputs; commission % per class/insurer; **Net Premium formula** (§10 hypothesis). ★OQ-5 `Show Commissions` computation view. ★OQ-6 Receipt allocation mechanics (FIFO/manual, partial, excess). ★OQ-7 Co-Insurance Breakdown screen + splitting rules. ★OQ-8 Change Insurer, Policy History/Summary, Invoice Details, Valuation Register, Motor Certificate, Detailed Premium, Premium History screens. ★OQ-9 DMS + CRM screens, SMS gateway provider, email sending setup. ★OQ-10 Transaction/Endorsement type & Policy Status full enums; Debit Note & Receipt & Voucher layouts; pro-rata formula; FX handling. ★OQ-11 WageNet(Payroll)/Business Dev./Resources menus. ★OQ-12 KYC % field weights. ★OQ-13 Birthmark data export format for migration.

## 17. Decisions Required (owner + recommendation)

| ID | Decision | Recommendation |
|---|---|---|
| D-1 | Branch modelling: Odoo multi-company vs single-company branch field | Single company + `broker.branch` + analytic tags (BR-11); multi-company only if the broker confirms separate legal entities |
| D-2 | Policy transaction → accounting: generate real `account.move` debit notes vs parallel brokerage ledger | Native `account.move` (DN) + `account.payment` (receipts/payments) — one ledger, IRAs/statements from it (see `architecture.md` ADR-2) |
| D-3 | Claims/Medical-Fund/Payroll/CRM in v1? | No — placeholders until ★OQ-1/2/11 discovery (NG-2) |
| D-4 | SMS gateway | Odoo SMS (Twilio/custom Kenya gateway) behind `ir.sms` config; templates migrated 1:1 |
| D-5 | Calculator engine depth v1 | Detailed Calculator with configurable rate tables; fleet/last-expense calculators phase 2 if tariffs unavailable |
| D-6 | **APPROVED 14 Dec 2026 — Kenyan-based system** | Kenya jurisdiction throughout: base currency **KES**, company country **KE** with **`l10n_ke`** chart of accounts, IRA (Insurance Regulatory Authority) reporting, Kenyan statutory charges (Training Levy 0.2%, PHCF 0.25%, stamp duty on new business, 5% WHT on commission), `dd/mm/yyyy` dates, `+254` phone formats. No other jurisdiction's taxes/forms in v1 |

## 18. Traceability (video → PRD)

`00:00` ledger/KYC → BR-4/6, FR-CLI-04§7.2 · `02:00` menus/home → FR-HOME/UTIL §7.1 · `04:00` insured items → FR-ITM §7.3 · `08:55–10:15` family → FR-FAM §7.4–7.5 · `12:15–15:05` policy register → FR-POL §7.6 · `15:15–16:50` terms → FR-POL-03 §7.7 · `17:50–25:00` transactions/premium/vehicles → FR-TXN/VEH §7.8–7.9, §10 · `25:15–32:35` printing/invoice/risk note → FR-DOC §7.10–7.12 · `33:05–39:10` payments → FR-PAY §7.13 · `39:30–54:35` receipts → FR-RCP §7.14 · `54:35–83:25` reports/IRA/remittance Excel → FR-RPT/PAY §7.15, §9 · `85:25` accounting menu → FR-ACC §7.1.

*Narration cross-check complete: full transcript (Whisper-small, chunked, 684 segments; archived as `video_transcript.txt`) integrated for 00:00–50:00 and 60:00–88:41 (`[VID-NARR]` tags). Span 50:00–56:11 first returned Spanish hallucination despite normal audio levels; forced-English retry recovered 50:00–54:11 partially (garbled but semantically clear on premium-account clearing — BR-21/FR-PAY-03), spans 54:11–60:00 and 61:26–69:46 remain **unreliable/dropped** (VAD) — visual inventory (§7.15) stands for those segments. §16 items updated where narration resolved them (BR-13…22, FR-PAYR-01, FR-RPT-04/05); remainder still open.*

## 19. Gate Statement

This document is the complete Gate-2 deliverable for the Odoo rebuild. **Approved 14 Dec 2026** (with `architecture.md` + `design.md`, Kenyan-based per D-6): build proceeds per `architecture.md` §15 sequencing. ★ items (§16) remain blockers by design — no screen or calculation marked `[GAP]` shall be built on assumption.
