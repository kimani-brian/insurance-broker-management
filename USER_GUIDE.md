# User Guide — Insurance Broker Management (Odoo 19, Kenya)

System: **http://localhost:8889** · database `insurance` · app tile **Insurance Broker**
(module `insurance_broker_management` only — no other apps are involved).
The top menu: *Dashboard · System Utilities · Underwriting · Accounting · Reports · System Admin*.

Golden example used throughout (from the discovery demo): Motor Comprehensive with CIC, vehicle `KDA 514J`,
basic premium **48,300**, Training Levy **97**, P.H.C.F. **121**, Due Premium **48,518.00**, commission 9.5%
= **4,588**, WHT 5% = **229**, insurer debit note **44,159**. Accounting is explained in `docs/ACCOUNTING_DESIGN.md`;
every Birthmark screen/field/report is catalogued in `docs/SCREENS_FIELDS_REPORTS.md`.

> **Golden rule:** a maker **passes**, a *different* user **approves**. Debit notes, insurer debit notes,
> commission lines, receipts' bank entries and payments are only created on approval.
> (Settings → Insurance Broker → *Enforce maker-checker* can switch the four-eyes rule off; managers may always override.)

---

## 0. One-time set-up

The module does steps 0.1–0.3 for you on install. Verify, then do 0.4–0.6.

1. **Company** (System Admin → Company Information): Your Broker Ltd, country Kenya, currency KES,
   `l10n_ke` chart. The letterhead on every printout is taken from this record.
2. **Accounts and journals** (Accounting → Chart of Accounts / Main Accounts / Bank Journals):
   * Banks: `NCBA - Premiums` (NCBAP), `NCBA MAIN` (NCBAM), `NCBA - Commissions`, `NCBA FLOAT`, `EQUITY MAIN`, `Petty Cash`.
   * Broker accounts: `210700 Premiums Clearing - Insurers`, `400910 Commission Income`, `400920 Policy / Admin Fees Income`,
     `112000 Withholding Tax Advance on Sales`, `120010 Banks Control`.
   * Document journals: BDN (client debit notes), BIB (insurer debit notes), BCI (commission invoices).
   If something is missing: Settings → Insurance Broker → *Run set-up* (idempotent).
3. **Statutory rates** (Settings → Insurance Broker): Training Levy 0.2%, P.H.C.F. 0.25%, Stamp Duty 40 (new business),
   Commission WHT 5%, *Remit WHT with premium* (on). Also the **invoice bank details** printed on invoices.
4. **Users** (System Admin → System Users → Access Rights): Underwriter = *Insurance Broker User*; Finance = *User + Accountant*;
   Approver = *Approver*; Manager = *Manager*. At least two people are needed for maker–checker. Settings administrators are
   automatically managers.
5. **Masters** (Underwriting menu):
   * *Policy Classes* — name, code (`102/MPC`), **debit-note suffix** (`MPC`), calculator, default commission %.
   * *Insurance Companies* — name; **Insurer ID** `CR-####` is generated; **Debit Note Prefix** (`CIC` → refs `CIC/MPC 3697`);
     **Commission Settlement**: *Retained from premium* (net remittance, default) or *Invoiced to insurer* (gross remittance).
   * *Other Underwriting Settings* — Corporate types, Client divisions, **Policy Clauses Headings** (standard terms text),
     Endorsement types (one is flagged *Nil*), **Commission Rates (Insurer × Class)** (overrides the class default), Client segments.
   * *Premium Calculators* — CALC1 etc. Tariff rates are data: enter the rate % on the *Rate* row (seeded at 0).
   * Accounting → *Modes of Payments* (PYM1 … PYM19 seeded).
   * Numbering: Settings → Technical → Sequences → *Debit Notes (global counter)* / *Credit Notes (global counter)* — set the *Next
     Number* to continue the broker's series (e.g. 4473 / 1004).

## 1. Home (the Dashboard)

Clicking the **Insurance Broker** tile opens the Dashboard, and the top menu bar appears above it:

* stat buttons — *To Approve*, *Due Renewal*, *Unallocated*, *KYC Incomplete* (each opens its list);
* *This Month* — premium collected and commission booked so far this month;
* *Premiums* — outstanding premium on open debit notes and unallocated receipt money;
* *Latest Transactions* — the last eight transactions with their status.

Everything else is in the top menu (Dashboard · System Utilities · Underwriting · Accounting · Reports ·
System Admin).

## 2. Clients (Underwriting → Clients Information)
New → name, contacts, **Client Type** (individual/corporate), PIN, ID, DOB, Branch, Segment, Sub Agent. `ClientID` (letter + 4 digits,
e.g. `F0011`) and the DMS file `EF####` are generated. The **KYC Compliance** bar shows how much of the mandatory KYC data is captured. Smart buttons:
**Client's Account** (statement), Policies, Insured Items, Receipts. System Utilities → *Search Engine* searches name / account no. / PIN.

## 3. Insured items and vehicles
*Motor Vehicles* → reg, make, model, body, chassis, engine, fuel, seats, CC, tonnage, year, value, windscreen, radio, accessories, fleet,
logbook. *Insured Items* → client + description + type (Motor / General / Family) + vehicle + sum insured (`ITEMS####`).
*Family Members*: principal `ME##`, spouse/dependants `FM##`, groups.

## 4. Policy Register (new business only)
Underwriting → Policy Register → New: client, class, insurer(s) (co-insurance shares must total 100%), branch, dates
(**Cover Days** and **Renewal Date** compute; Date To defaults to one year), insured items with values.
**Proposal No.** = `class/year/month/seq`, DMS file number generated. Buttons: **Create Standard Headings** (then edit each clause under
*Policy Terms*), **Change Insurer**, **Insured Items**, **Policy Transactions: New**, **Renew Policy**.

## 5. Policy Transactions
*New business*: Policy Register → *Policy Transactions: New*. *Renewal* (no re-registration): open the policy → **Renew Policy**
(copies the last premium, next cover period; **no stamp duty**). *Endorsement / credit note*: Policy Transactions → New →
type *Endorsement*, endorsement type, *Credit Note* (tick *This credit note cancels cover* to cancel the policy).

Tabs: **Transaction Type** (dates, sub-agent/segment/branch) · **Insured Items** · **Premium Computations** · **Invoice Details**
(bank details for the invoice) · **Premium Payment Plan** (instalments).
* *Show Premiums*: type the **Basic Premium** (Standard Calculator, *No Rate*) — or enter Sum Insured + Percent/Per Mille rate, tick
  *Pro-Rate Premium*. **Detailed Premium** opens the calculator (pick CALC1, tick add-ons, *Update Premiums*).
  Training Levy / P.H.C.F. / Stamp Duty compute (whole shillings, half-up) and may be overtyped; **Due Premium** and **Net Premium**
  (= due − commission) are computed. *Charge Stamp Duty* is automatic on new business.
* *Show Commissions*: rate %, commission, WHT, net commission, and the per-insurer lines.

Workflow: **Save & Pass (Maker)** → second user **Approve Txn.** → ref `DFT0001` becomes `CIC/MPC 3697`; posts the client debit note and
the insurer debit note(s). *Send Back* returns a passed transaction to draft. Smart buttons: **Outstanding** (opens the debit note),
**Insurer Debit Notes**. *Printing Options*: Debit Note / Risk Note / Invoice, copy, breakdown, items, terms; **Preview** (PDF),
*Preview Insured Items Only*, *Preview Policy Terms Only*, *Send Debit Note on Email*. The Invoice prints "HOW TO PAY" bank details.

## 6. Money
### 5.1 Receipts (Accounting → Receipts)
Type (*From a Client*, Commission, From an Insurer, Excess, Fund, Other) · client · date · narration · amount · payment mode +
M-Pesa/bank code · **GL Account** (defaults: premium → *NCBA - Premiums*, commission → *NCBA MAIN*; a client premium cannot be
banked in Main unless you are a manager).
**Mark Passed → Allocate** (loads the client's open debit notes oldest first, edit the amounts) **→ Approve Txn.** (a different user).
Only *allocated* money reduces outstanding premium. Unallocated money stays as client credit (see *Debtors report*).
You can allocate before or after approval. Approved receipts: *Send SMS*, *Email Receipt*, *Preview* (PDF with allocation breakdown).
*Import Receipts from Ms.Excel* (columns: date, client code, amount, mode, ref, narration).
### 5.2 Payments (Accounting → Payments)
Types: Pay Client, Pay Agent, Pay Insurer, **Direct Payment** (client paid the insurer: give client + insurer + the **insurer receipt no./date**
— allocate to the client's debit note; the insurer debit note is settled too), Pay Fund, Pay Supplier, Other. Same maker–checker,
*Allocate*, *Print Cheque / Voucher*. Numbers are `PA####`.
### 5.3 Premium Remittance (Accounting → Premium Remittance)
*Remittance Schedules* → New → insurer → **Load Paid Debit Notes** (client-paid premium not yet remitted) → check
*Paid / Commission retained / WHT / Remit* → **Clear Schedule**: pays the insurer from *NCBA - Premiums* (one payment per debit note,
reconciled to the insurer debit note) and moves the retained net commission Premium → Main. *Verify Receipts Allocations* lists receipts
still unallocated; *Insurer Debit Notes (Payable)* lists what is owed.
### 5.4 Commission
Retained-mode insurers: commission is income at approval. Invoiced-mode insurers: *Commission Invoice* (insurer + period) creates the
invoice (commission less WHT) and a **Commission receipt** (type *Commission*) settles it. *Booked Commissions* shows expected / invoiced /
retained lines.

## 7. Reports (Reports menu; each opens a parameter form → **View Report**, PDF)
Clients: Clients Statement (BF + DN/CN/PA/RE rows), Debtors (ageing + unallocated credit), KYC compliance.
Insurers: **Insurer Statement** (summarized/detailed, one/all insurers, ageing). Production List (grouped by branch, credit notes negative,
Branch / Currency totals), Booked Business Commissions (14 Birthmark columns), Expected / Received commissions, Receipts List
(Clients' / Commissions / Miscellaneous), Payments List, **IRA** Premiums And Commissions (tick *Show the Number of Policies Per Class* for `No.`)
and Spread of Business, Daily Analysis.
Accounting Reports use Odoo's own engine: **Trial Balance, Profit & Loss, Balance Sheet, General Ledger (Account Breakdown), Partner Ledger,
Journal Audit, Aged Receivable/Payable, Bank Reconciliation, Customer follow-ups**.

## 8. What is not in the system

Only insurance-broker work is built. The source system also had **Claims Mgt.**, **Medical Fund Mgt.**,
**WageNet (Payroll)**, **Document Mgt. (DMS)**, **CRM System** and **Business Dev.** menus; none of them
was opened in the discovery session, so none is wired to Odoo CRM / Documents / Payroll / HR and there
are no placeholder screens.

Consequences to expect:

* no payroll or employee records — staff are Odoo users only (System Admin → System Users);
* no claims register — a claim is handled outside the system for now;
* the policy still issues a **DMS file number** and the *D.M.S.* button is not present; documents are
  attached to records through the chatter instead;
* motor certificates, motor valuations and renewal notices are not built (menus only in the source system).

Each of these becomes a separate module when its own discovery session and spec exist.

## 9. Troubleshooting
| Symptom | Cause / fix |
|---|---|
| No *Insurance Broker* tile | user lacks a broker group (§0.4) |
| "You cannot approve your own …" | maker ≠ approver (or a manager, or switch the rule off in Settings) |
| "Register at least one insurer…" | add an insurer line on the policy before passing |
| Premium receipt refused | client premium must use the Premium account journal |
| Allocation exceeds open amount | reduce the *Allocate* amount; the wizard shows open vs allocated |
| Letterhead empty | fill Company Information (street, phone, e-mail) |
| Rebuild the demo database | `scripts/rebuild_db.sh [--seed]` (backs up first) |
