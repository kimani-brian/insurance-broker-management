# Architecture — Insurance Broker Management in Odoo 19 (Birthmark Rebuild)

| Item | Detail |
|---|---|
| Deliverable | `architecture.md` — Gate 3 (Technical Architecture) |
| Status | **APPROVED 14 Dec 2026** (build authorised per `architecture.md` §15 sequencing; Phase-0 probes §12 still gate premium-engine details). **Kenyan-based** localisation confirmed (ADR-11) |
| Date | 14 Dec 2026 |
| Predecessor | `prd.md` (Gate 2; FR/BR/WF IDs normative) |
| Evidence | `[VID]` = observed in Birthmark demo recording (see `prd.md` §18), `[PRD]` = PRD decision/requirement, `[REC]` = architecture recommendation |

Plan read: *context* PRD requirements `[FR-x]`; *decision* (chosen + rejected alternatives); *open* items stay gated on PRD §16 ★OQ — architecture specifies probe points instead of guessing.

---

## 1. Architecture drivers & constraints

D-1 **Broker, not insurer** `[PRD §4]`: the broker places policies with insurers (CIC, APA, Sanlam…), debits clients, remits premiums net of commission, and earns commission income. The system of record for money is therefore accounting (debit notes, receipts, payments, GL), not underwriting risk.
D-2 **One money ledger** `[PRD BR-4]`: client running balance, insurer balances, GL bank/control accounts, production/commissions and IRA aggregates must all derive from the *same* posted documents — no parallel brokerage ledger that can drift.
D-3 **Maker–checker is a hard control** (BR-1): Passed By ≠ Approved By on transactions, receipts, payments; drafts (`DFT`) until approved.
D-4 **Statutory arithmetic is law, not configuration taste** (BR-2/BR-3): Training Levy 0.2%, PHCF 0.25% on basic premium; 5% WHT on commission. Rates must be data (taxes), calculations must be pure/testable (§6, cf. golden vectors `prd.md` §10).
D-5 **Odoo-native first** (reuse `account`/`account_accountant` already installed in the `insurance` stack, enterprise addons mounted): Birthmark chrome (`Add/Edit/Save` buttons, modal search popups, `Validation Messages` bar) is deliberately *not* cloned — see `design.md`.
D-6 **Half the legacy menu was never demonstrated** (Claims, Medical Fund, Payroll, CRM… `[GAP]`): architecture must isolate these behind menu placeholders + stub models so discovery doesn't force rewrites.
D-7 **Regulator output is a filing, not a report nicety**: IRA Spread of Business (insurer × count/premiums/commissions) must reconcile exactly to approved transactions `[PRD FR-RPT-03]`.

## 2. Decisions (ADRs)

| ADR | Decision | Rejected / deferred | Rationale |
|---|---|---|---|
| ADR-1 | **Single company + branch dimension** (`broker.branch` on every broker document; analytic tags mirror branch for accounting) | Odoo multi-company per branch | BR-11: branches are operational (Head Office/Thika), one legal company/books; multi-company would fragment client/insurer masters and the ledger. Revisit if the broker confirms separate entities `[PRD D-1]` |
| ADR-2 | **Native accounting documents**: policy transaction approval → real customer **debit note** (`account.move`, `out_invoice`) / credit note (`out_refund`); receipts/payments → `account.payment`; commission receivable → insurer-side moves/payments | Parallel custom ledger tables duplicating GL | D-2: one ledger drives client statements, insurer statements, GL, production & IRA. Birthmark's own GL accounts (NCBA Premiums…) are just bank/control accounts in the chart |
| ADR-3 | **Broker policy is its own model** (`broker.policy`), *not* `sale.order`/`sale.subscription` clone | Model policy as sales order + subscription | Broker policy lifecycle (insurer, class, co-insurance %, terms headings, insured items, renewal date, DMS no.) doesn't map to selling own products; transactions (endorsements) hang off it (§5) |
| ADR-4 | **Premium computation as pure service** over policy/class/insurer config → priced lines (basic, levies, charges, discount, due, net, commission, WHT) | Compute inline in view onchange / store only totals | D-4: golden-vector testable (`CIC/MPC 3697`); calculator variants (standard/fleet/detailed/last-expense) plug in without touching the transaction model `[PRD §16 ★OQ-4]` |
| ADR-5 | **Levies & WHT as `account.tax`** (Training Levy 0.2%, PHCF 0.25% on premium base; commission WHT 5% on commission income) | Hard-coded % in Python | Statutory rates change; taxes give free reporting/audit; base = basic premium line(s) only (BR-2) |
| ADR-6 | **Maker–checker via approval state fields** (`passed_by`, `approved_by`, state) on transaction/receipt/payment wrappers, enforced in `write`/`action_approve` (approver ≠ passer, system-group bypass audited) | Only Odoo access rights | Birthmark control is *four-eyes on the same record*, which ACLs alone cannot express (BR-1/F R-SEC-02) |
| ADR-7 | **Module name `insurance_broker_management`** (+ settings in `res.config.settings`) | `birthmark_clone`, per-menu modules | Single deep module, internal sections per Birthmark menu; scales to later claims/medical modules without cross-module churn |
| ADR-8 | **Printing Options = transient wizard** feeding QWeb report action with context switches (report type, copy, tabulation/items/terms toggles) | Native print menu only | FR-DOC-01 options (Client/File copy, breakdowns, terms-only preview, email debit note) need a parameter step Birthmark users already know |
| ADR-9 | **DMS = `ir.attachment` with generated DMS file numbers** scoped to client/policy/transaction | External DMS integration v1 | Birthmark shows file-no. keys + attachments only (`EF3831`…); Odoo attachments + numbering replicate the behaviour without a new system `[PRD ★OQ-9]` |
| ADR-10 | **Receipt allocation via payment allocation wizard onto open debit notes** (reconcile `account.move` lines, partial allowed) | Custom allocation table | Odoo payment↔invoice reconciliation already implements FIFO/manual allocation + remaining credit; Birthmark `Allocate` grid maps onto it (`design.md`) `[PRD ★OQ-6 probe]` |
| ADR-11 | **Kenyan localisation (approved 14 Dec 2026, PRD D-6):** company country=KE, currency=KES, install `l10n_ke` chart before broker configuration; broker statutory taxes (Training Levy/PHCF/WHT) layered on the Kenyan chart | Multi-jurisdiction templates | the broker is a Nairobi broker under IRA supervision; KES/KE chart is the legally correct base (BR-10/21). Setup order in §11 makes localisation step zero of deployment |

## 3. Module structure (proposed)

`depends: ['account', 'account_accountant', 'mail', 'contacts', 'sms']` (enterprise stack already installed in this workspace; `sms` for FR-COM-02, gateway per PRD D-4). No dependency on `hr_payroll`, `industry_fsm` etc. until their `[GAP]` discovery lands.

```
insurance_broker_management/
  __manifest__.py            # ADR-7 name, depends, data, assets(none v1)
  __init__.py                # post_init: seeds branches/GL defaults? NO — config empty until setup (§14)
  models/
    res_partner.py           # broker roles on partner: client/insurer/sub-agent/supplier,
                             #   client_code, CR code, PIN, ID no., segment, KYC fields (§5.1)
    broker_branch.py         # branch master + defaults (Head Office, Thika…)
    broker_kyc.py            # KYC completeness compute (service, §6.3) — pure fn over field set
    insurance_class.py       # Policy Classes/products: name, code (101-MED, 102/MPC),
                             #   calculator type, default commission %, levy applicability
    insured_item.py          # generic insured item (ITEMS####, type motor/general/family,
                             #   sum insured, client link, attachments)
    broker_vehicle.py        # motor vehicle master (reg, make/model/body, VIN, engine,
                             #   CC, year, seats, tonnage, fuel, colour, value, windscreen/radio)
    broker_family.py         # family group, principal/spouse/dependant/beneficiary members
    broker_policy.py         # Policy Register (§5.3) + co-insurance lines + status
    broker_policy_terms.py   # clause headings + rich-text lines, layout, standard templates
    broker_transaction.py    # policy transaction/endorsement (§5.4): tabs data, approval,
                             #   ref numbering (DFT→insurer ref), move generation
    premium_service.py       # PURE premium/commission/levy computation (§6) — no ORM writes
    broker_receipt.py        # receipt wrapper over account.payment (type, allocation, GL, SMS/email)
    broker_payment.py        # payment wrapper over account.payment (payee type, cheque…)
    broker_commission.py     # commission booking lines (rate, comm, WHT, net) per transaction
    res_config_settings.py   # broker settings mirrors + banners (§11)
  wizard/
    printing_options.py      # FR-DOC-01 wizard → report action context
    allocate_receipt.py      # ADR-10 allocation onto open debit notes
    report_params.py         # shared report parameter base (search options/date/grouping, §9)
  report/
    report_risk_note.xml + .py   # 2-part QWeb (header/vehicle + terms/limits/premium) §9
    report_invoice_broker.xml    # Client/File copy variants (copy name, tabulation toggles)
    report_debit_note.xml        # [GAP layout — probe §12]
    report_receipt.xml / report_payment_voucher.xml  # incl. amount-in-words, Received By option
    report_client_statement.xml  # ledger listing BR-4 (BF/DN/CN/PA + running balance)
    report_lists.py              # Receipts/Payments/Production/Commissions lists (SQL-backed)
    report_ira_spread.py         # IRA Spread of Business aggregation (§9)
    report_insurer_statement.py  # summarized/detailed by balance type
  data/
    ir_sequence.xml          # client/insurer/member/item/receipt/DFT numbering (BR-5)
    mail_templates.xml        # debit note email, receipt email/SMS templates (FR-COM)
    demo/golden data only in tests, never auto-loaded (§14)
  security/
    broker_groups.xml        # Underwriter, Accountant, Approver, Medical Admin, Broker Manager, Auditor(read)
    ir.model.access.csv + ir.rules (branch scoping S, company auto)
  views/                     # per `design.md`; menus mirror Birthmark top bar (FR-HOME-02)
  tests/                     # golden premium vectors, ledger balance, allocation, IRA totals (§13)
  controllers/ (none v1 — no webhooks; M-Pesa refs are manual per NG-3)
```

Layering rule (testability): `premium_service`/`broker_kyc` are pure (no `env` writes) → unit/golden-testable. Models stay thin (fields/computes/actions delegating to services). Report data builders are read-only queries over posted documents. **IRA filing (FR-RPT-05):** builders also emit an XLSX-variant shaped to the IRA-provided worksheet (downloaded template, populated from spread/premiums-commissions builders, with Birthmark motor sub-classes summed into the IRA's single motor-class line) — the *only* manual step left is downloading/uploading the regulator's template file `[VID-NARR 80:37–83:20]`.

## 4. Runtime architecture

```mermaid
flowchart LR
  UW[Underwriter] -->|Register| POL[broker.policy]
  UW -->|Transact+Approve| TXN[broker.transaction]
  TXN -->|approve| MOVE[(account.move<br/>debit/credit note)]
  TXN -->|price| PREM[premium_service<br/>levies/WHT]
  TXN -->|print| WIZ[Printing Options wizard]
  WIZ --> RPT[QWeb: Risk Note/Invoice/Debit Note]
  CLI[Client pays] --> RCP[receipt → account.payment]
  RCP -->|allocate| MOVE
  MOVE --> LED[Client ledger / insurer statement]
  ACC[Accountant] --> PAY[payment to insurer]
  PAY --> COMM[commission booking + WHT]
  MOVE --> GL[(GL: NCBA/Equity…<br/>analytic branch)]
  TXN --> IRA[IRA Spread report]
  MOVE --> PROD[Production / Commissions lists]
  RCP -->|SMS/Email| COMMS[mail/sms templates]
  POL --> DMS[ir.attachment DMS]
```

Sync/async split: transaction approval **sync-generates** the debit note (numbered, insurer-ref prefix from policy/class config); receipt allocation **sync-reconciles**; heavy lists/IRA are **report-time queries** (no stored aggregates to drift). No cron in v1 except renewal/follow-up reminders (§11, `S`).

## 5. Data model (fields; all `broker_*`/`l10n`-style prefixes omitted for brevity — final names in build)

### 5.1 Partners & masters
**`res.partner` (extended):** `broker_role` Selection (Client/Insurer/Sub-Agent/Supplier, multi via flags) · `client_code` (BR-5) · `insurer_code CR-####` · `pin_no`, `id_no`, `passport_no`, `occupation` · `broker_branch_id`, `client_segment` (→ `broker.segment` master, `DIRECT CLIENT/DIRECT`), `sub_agent_id` M2o · `introduced_by` · `kyc_percent` computed (§6.3), red-flag if < threshold (config) · bank/GL defaults for remittance.
**`broker.branch`:** name, code (`HO`…), active. **`insurance.class`:** name, `class_code` (unique, e.g. `101-MED`), calculator Selection, `default_commission_rate`, levy flags, standard terms template link. **`broker.vehicle`:** §PRD FR-VEH-01 fields + `fleet_id` optional; reg/VIN/engine indexed for search (§7). **`broker.family.group` + `broker.family.member`:** member_role (principal/spouse/child/father/mother/in-laws/beneficiary), DOB (age computed), contacts, ID/passport, group link, principal link.

### 5.2 Insured items
**`broker.insured.item`:** client_id, `item_code ITEMS####` (sequence), description, `item_type` (motor/general/family), `sum_insured`, vehicle_id (motor), family_group_id (family), DMS attachments (o2m `ir.attachment`).

### 5.3 Policy (register)
**`broker.policy`:** client_id, insured_name (defaults client, overridable), item_ids (o2m), `policy_no` (insurer's), `proposal_no` (sequence `{class_code}/{year}/{seq}` per BR-5 — pending ★OQ-10 format probe), class_id, sub_agent_id, segment_id, `insured_pin`, `occupation` (where insured ≠ client), branch_id, `policy_status` (`current` + enum ★), `dms_file_no` (sequence `EF####`), currency_id, `date_from/date_to` → computed `cover_days`, `renewal_date` (BR-7), `sum_insured` (computed from items), insurer lines o2m **`broker.policy.insurer`** (`partner_id CR-####`, `share_percent`, sequence) with default single-insurer = 100%. Co-insurance % validation: Σ = 100.

### 5.4 Terms, transactions, premium lines
**`broker.policy.terms`** (o2m on policy): heading name, `order_no`, `code` (sequence), body Text(html), `layout` (single/double/triple). Standard-headings template per class (`Create Standard Headings`).
**`broker.transaction`:** policy_id, `trans_date`, `trans_type` (new/renewal/endorsement… ★ enum), `endorsement_type`, cover dates (+computed days/renewal), `prefix`/`number`/`ref_no` (draft `DFT####` → on approval insurer-prefixed e.g. `CIC/MPC 3697` from class/insurer sequence config ★), `insurer_ref_no`, segment/sub-agent/branch (defaulted from policy, overridable), `passed_by`, `approved_by`, `state` (draft/passed/approved — §8 of PRD), `note_type` (debit/credit), `terms_format` (selection, default `Birthmark 7 - Format` legacy label → renamed at build), `move_id` M2o (generated debit/credit note), premium line o2m, payment-plan o2m `[GAP ★OQ-3]`.
**`broker.transaction.premium`** (priced lines, written by service only): line_type (basic/levy_training/levy_phcf/stamp/other/policy_charge/discount/commission/wht), `calculator`, `rate_basis` (percent/per_mille/none), `rate`, `base_amount`, `amount`, `tax_id` (for levy/WHT lines, ADR-5), insurer share link (co-insurance split `[INFERRED]`).
**`broker.transaction.insured.item`** (link rows): item/vehicle, value, windscreen/radio values, sum-insured contribution.
**`broker.commission.line`:** per insurer share: premium base, `rate_percent`, commission, `wht_tax_id`, wht amount, net, admin fees, others, total income (mirrors Booked Business Commissions columns).

### 5.5 Receipts & payments
Thin wrappers keep Birthmark fields Odoo payments don't have, delegating money to `account.payment`:
**`broker.receipt`:** `payment_id` (1:1, `inbound`), `receipt_type` (client/commission/insurer/excess/fund/other), branch, `gl_account_id` (bank/control — *the* deposit account; GL Account Name/Ref. pair collapses to bank journal + account), mode + `mode_ref` (Cash/Chq/Mpesa/EFT code — the field that held `UKHML283A5`), institution, schedule no. (payments), `amount_words` computed, `passed_by/approved_by`, `allocation_state`. Allocation itself = Odoo reconciliation (ADR-10) via wizard; `Show Current Balance / Allocation Breakdown` toggles are wizard display options.
**`broker.payment`:** symmetric (`outbound`), `payee_type` (client/agent/insurer/direct/fund/supplier/other), payee-on-cheque text, `show_received_by` flag. Cheque print = QWeb on payment.

### 5.6 Accounting configuration
Chart seeding (setup wizard/task, not auto-data): bank/control accounts `Banks Control`, `EQUITY MAIN`, `NCBA - Premiums/- Commissions/MAIN/FLOAT`, `Petty Cash` as journals/accounts; levy taxes (Training Levy 0.2%, PHCF 0.25%, Stamp Duty fixed-amount tax); commission WHT 5% tax on income; Modes of Payments master → `broker.payment.mode` (`PYM1..PYM19` seed data §7.13 of PRD) used by receipt/payment `mode_id`.

## 6. Computation services (pure, golden-tested)

### 6.1 Premium engine
`premium_service.price(policy, transaction_draft, calculator) -> [lines] + totals` — pure function of (class config, insurer commission %, items/sums, rate basis, dates). Steps: base premium per calculator → statutory charges (tax engine over levy taxes on basic base: `round(base×0.2%)`, `round(base×0.25%)` — rounding mode = tax `round_per_line` config, probe vs `97.00/121.00` vector) → stamp duty **only when transaction is new business** (renewals = 0, PRD BR-13; amount `40` presumed KShs — confirm at probe P-2) → other/policy charges − broker discount → **Due Premium** → commission per insurer share → WHT 5% → **Net Premium** (formula pending ★OQ-4 probe: PRD §10 hypothesis 9.5% on demo policy vs 10% elsewhere — engine takes rate as data, never hard-coded). Pro-rata variant: `annual × cover_days/365` `[INFERRED, ★ probe]`. Calculator plug-ins (PRD BR-17): `standard` = manual basic-premium input with `No Rate` (majority path, motor commercial), `detailed` = vehicle/use-category tariff × sum insured, `motor_fleet`, `last_expense` (interfaces only until ★OQ-4 tariffs supplied).

### 6.2 Numbering
Sequences (§5): client/insurer/member/item/policy-proposal/DMS/receipt/transaction-draft; insurer-ref debit-note numbers per (insurer, class) prefix. Allocated on **approval/posting**, never on draft save (drafts show `DFT####`).

### 6.3 KYC %
Pure completeness over a configurable mandatory-field set per client type → percent stored computed; displayed with warning styling under threshold (Birthmark red text) `[PRD ★OQ-12 weights]`.

## 7. Integration points (exact hooks)

| Hook | File/method | Behaviour |
|---|---|---|
| Transaction approval | `broker.transaction.action_approve()` | Maker–checker guard (approver ≠ passer); price (service) → create/post debit note (`account.move`) → allocate ref number → stamp approved_by/state; guard `move_id` already exists |
| Generate documents | `broker.transaction` → `account.move` (DN) / `out_refund` (CN) | Lines from premium service (basic + each levy/charge as tax lines), partner=client, analytic=branch, insurer ref in `payment_reference`/narration (ledger BR-4 text) |
| Receipt allocation | wizard → `account.payment` reconcile | Allocate onto open DN moves (partial OK); excess stays partner credit; allocation breakdown = reconciled set |
| Payments/remittance | `broker.payment` → `account.payment` outbound | Pay insurer net amounts from commission lines (FR-PAY-03); cheque print QWeb |
| Printing Options | `wizard.printing_options.action_preview()` | Sets report_name + context toggles (copy, tabulation, items, terms) → QWeb (ADR-8); `Send Debit Note on Email` posts move via mail template |
| Policy terms print | report data builder | Heading lines in order, layout columns via CSS multi-col on the terms section |
| Search lookups | native `many2one` (domain by role/branch) | Replaces Birthmark Search modals incl. code+name dual fields (`_rec_name` + code fields, quick-create off) |
| Renewals/follow-ups | `ir.cron` ×2 (`S`) | Renewal-date alerts (30/14d), premium-collection follow-up notes (Accounting menu item) → activities |
| SMS/email | mail templates on receipt/approval | `Send SMS`/`Email Receipt` actions post template messages; gateway = Odoo `sms` config (D-4) |

Native untouched: Odoo numbering of `account.move` beyond broker ref fields, tax engine, bank reconciliation, HR/payroll (placeholder menus only).

## 8. Maker–checker & state design

`broker.transaction.state`: `draft → passed → approved` (`rejected` by approver with reason → back to draft, audited in chatter). Receipts/payments mirror (`draft → passed → approved → posted`). Rules: `passed_by` stamped on Save of a complete record; `action_approve` raises `UserError` if approver == passer (unless `broker.group.manager` override flag + chatter audit note — default deny, PRD FR-ACT). `NOT APPROVED` red flag = computed banner when state ≠ approved and move exists `[VID 22:20]`. Approvals List = saved search `state=passed` per group.

## 9. Reporting architecture

All list reports share `wizard.report_params` base (Search Options radio enum {All, Branch, Client, Insurer, Department, Group/Agent, Policy Class, Class Category}, Name/Code lookup, Date Range, display/grouping options per PRD §7.15) → read-only SQL/Python builders over **posted** documents only → QWeb with the broker letterhead (BR-12) + XLSX export. Specific builders: client statement (running balance in Python over ordered moves — small data, exact BR-4 order), production list (grouping enums §7.15), commissions list (from `broker.commission.line`), receipts/payments lists (sections by type like `CLIENTS' RECEIPTS`/`COMMISSIONS RECEIPTS`/`DIRECT PAYMENTS`, subtotals), insurer statement (summarized = balances by type; detailed = lines), **IRA Spread** (`GROUP BY insurer` count/sum premium/sum commission for approved transactions in range — reconciliation test = sum equals production totals). Report viewer = Odoo native preview/print/PDF (no custom viewer needed `[design.md]`).

## 10. Security

Groups: `Broker User` (underwriting create), `Broker Accountant` (receipts/payments/GL), `Broker Approver` (approve actions), `Broker Medical Admin` (family), `Broker Manager` (admin/settings, override), `Broker Auditor` (read-only). Branch scoping via `ir.rule` domain on `branch_id` when user has branch restriction (S); company auto-rules on new models. Credential fields: partner bank/institution refs are operational data (not secrets); Odoo credentials themselves untouched. Every approval stamps user + datetime (audit via chatter + `write_uid`).

## 11. Configuration & onboarding

`res.config.settings` Broker section: default branch, client/insurer/member/item/DMS/receipt sequence prefixes, levy/WHT tax defaults, KYC mandatory-field set + threshold, terms-format default, SMS/email sender defaults. Setup checklist (runbook): chart/bank accounts (§5.6), modes of payments seed, classes + commission % per insurer/class, calculator choice per class, standard terms headings, branches/users/groups, opening balances import (§14). Incomplete config blocks approval with plain-language message (never half-posted moves) — KE-style `_can_commit` caution: move creation + approval in one transaction, roll back together.

## 12. Open probes (pre-build-lock, sandbox-style)

P-1 Net Premium formula (9.5% hypothesis vs commission-config data) — needs one `Show Commissions` view from Birthmark (★OQ-4/5). P-2 Detailed Calculator tariffs (motor by CC/value; fleet; last-expense) — sample policies per class. P-3 Premium Payment Plan tab behaviour. P-4 Receipt allocation edge cases (partial, excess, CN allocation) ★OQ-6. P-5 Debit Note / Receipt / Voucher printed layouts (preview in Birthmark). P-6 Enums: transaction/endorsement types, policy statuses, client corporate types, premium calculators settings (★OQ-10). P-7 Co-insurance split mechanics ★OQ-7. Exit: probe report appended; §6 formulas frozen; only then Gate-4 build locks.

## 13. Testing architecture

Pure-layer goldens (no HTTP): premium vectors — `CIC/MPC 3697` (basic 48,300 → levies 97/121 → due 48,518), commission/WHT (81,000@10% → 8,100/405/7,695), ledger running balance (BF/DN/CN/PA pattern §7.2 of PRD), KYC %, cover-days/renewal dates. Flow tests (TransactionCase + fake mail/sms): register→terms→transaction→approve→debit note→risk note totals; receipt allocate (partial + excess)→client balance; remittance payment→insurer balance; maker–checker blocks (self-approve, unapproved print/email); co-insurance split sums. Report tests: IRA spread totals tie to production list; receipts list sections/subtotals; insurer statement summarized vs detailed. Concurrency: two approvers on one transaction (state guard), numbering races on sequences.

## 14. Deployment, migration & rollout

Install: verify enterprise modules present (this stack: `account_accountant`, `spreadsheet*`, `stock_accountant`… already installed at workspace build) → install module (no broker data seeding beyond sequences/modes masters) → configure company (§11) → load opening balances/masters (PRD §13, format ★OQ-13) → UAT replay PRD §14 criteria (S-1..S-6) → train → go-live. Upgrade: new fields additive; enum additions data-only. Rollback: uninstalling leaves `account.move` documents intact (broker wrappers inert) — never auto-delete accounting data.

## 15. Implementation sequencing on approval (Gate 4 outline — not executed here)

Phase 0 (probe gate): P-1…P-7 (§12) → freeze formulas/enums/layouts. Phase 1: masters (partners/branch/classes/insurers/modes), insured items/vehicles, family members, KYC. Phase 2: policy register + terms, transaction + premium service + approval + debit-note generation. Phase 3: printing options + Risk Note/Invoice/Debit Note QWeb, receipt allocation + SMS/email, payments/remittance + commissions. Phase 4: statements + list reports + IRA spread, dashboards, DMS attachments. Phase 5: placeholder modules (Claims/Medical Fund/Payroll/CRM menus per D-3), migration, UAT, training, go-live. Each phase exits on PRD §14 test tier; no phase jumps the probe gate.

## 16. Risks tied to architecture

Calculator tariffs unknown → service plug-ins + P-2 (residual: classes ship with manual premium entry until tariffs confirmed). Debit-note `account.move` semantics vs Birthmark narration refs → ref fields + statement builder (residual: insurer-portal formats differ). Maker–checker friction → manager override audited. Co-insurance splits multiply commission lines → modelled per-insurer from day one. `[GAP]` modules may demand incompatible models (claims) → placeholders isolated (D-6).

## 17. Traceability

PRD FR-CLI→§5.1 · FR-MD→§5.1/5.6 · FR-ITM/VEH→§5.2 · FR-FAM→§5.1 · FR-POL→§5.3/5.4(terms) · FR-TXN→§5.4/§6.1/§8 · FR-DOC→§7 printing + §9 · FR-RCP→§7 allocation/ADR-10 · FR-PAY→§5.5/§7 · FR-ACC→§5.6/ADR-2 · FR-DMS→ADR-9 · FR-COM→§7 · FR-RPT→§9 · FR-ADM/SEC→§10/§11. ADR→PRD §17 D-1…D-5 deltas.

## 18. Gate Statement

This document is the complete Gate-3 architecture deliverable. **Approved 14 Dec 2026:** Gate 4 implementation proceeds per §15 — Phase-0 probe gate (§12) for premium-engine/layout details, Phase-1 masters buildable immediately. Outstanding ★ items (`prd.md` §16) remain blockers by design; architecture narrows them to probe-answerable questions with isolated blast radius (one premium service, one numbering config, two enum sets, three print layouts).
