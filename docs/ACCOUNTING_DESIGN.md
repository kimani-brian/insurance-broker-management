# Accounting design — Insurance Broker Management on Odoo 19 (Kenya)

How the broker money loop is booked in native Odoo accounting. Supersedes ADR-2/ADR-5 of
`architecture.md` where they differ (the first build booked premium as broker income and used
sales taxes for levies; that was wrong for a broker and has been replaced).

## 1. Principles

1. **A broker does not own the premium.** Premium, Training Levy, P.H.C.F. and Stamp Duty are
   pass-through money owed to the insurer. Only **commission** and **policy/admin fees** are broker income.
2. **One ledger.** Client debit notes, insurer debit notes, receipts, payments, remittances and
   commission invoices are all native `account.move` / `account.payment`. Statements, ageing,
   Trial Balance, P&L and Balance Sheet (Odoo Accounting reports) come straight from it.
3. **Statutory separation (BR-21).** Client premium is banked in the *Premium* journal
   (`NCBA - Premiums`); retained commission is moved to the *Main* journal (`NCBA MAIN`) at remittance.
4. **Levies are explicit lines, not sales taxes.** Birthmark rounds each levy to whole shillings
   half-up (96.60 -> 97, 120.75 -> 121). Odoo taxes round to cents, so levies are computed by the
   pure `premium_service` and posted as lines. Rates are company settings (Settings -> Insurance Broker).

## 2. Accounts and journals (created idempotently by `res.company._broker_setup_accounting`)

| Purpose | Code | Type | Notes |
|---|---|---|---|
| Premiums Clearing - Insurers | 210700 | liability_current | pass-through control account; nets to zero once insurer debit notes are booked |
| Commission Income | 400910 | income | broker income |
| Policy / Admin Fees Income | 400920 | income | other charges, policy charges, broker discount |
| Withholding Tax Advance on Sales | 112000 (l10n_ke) | asset_current | WHT on commission = tax credit |
| Banks Control | 120010 | asset_current | balancing account (as in Birthmark's chart) |
| Journals | NCBAP, NCBAM, NCBAC, NCBAF, EQ-M, PC | bank/cash | bank GL account renamed to the journal name |
| Journals | BDN / BIB / BCI | sale / purchase / sale | Debit Notes (clients), Insurer Debit Notes, Commission Invoices |

If the company has no chart the Kenyan `l10n_ke` chart is loaded (country forced to KE).

## 3. Postings (golden vector: basic 48,300, RENEWAL, commission 9.5%)

| Step | Document | Entry |
|---|---|---|
| Approve transaction | **Client debit note** (`out_invoice`, journal BDN, ref `CIC/MPC 0001`) | Dr Receivable (client) **48,518** / Cr Clearing 48,300 + 97 + 121, Dr Clearing -4,588 (commission retained), Cr **Commission Income 4,588** |
| Approve transaction | **Insurer debit note** (`in_invoice`, journal BIB, partner = insurer) | Dr Clearing **43,930** (net premium) + Dr WHT Advance **229** / Cr Payable (insurer) **44,159** |
| Receipt (client, M-Pesa) | `account.payment` inbound into NCBA - Premiums | Dr Bank / Cr Receivable; reconciled to the debit note with the **allocated amount** (exact partials) |
| Remittance schedule cleared | `account.payment` outbound to insurer per line + commission transfer | Dr Payable / Cr Premium bank; then Dr Main bank / Cr Premium bank for `paid - remitted` (= net commission 4,359) |

Checks: Clearing nets to 0.00 across the two debit notes; income = 4,588 only; insurer payable
44,159 = 48,518 - (4,588 - 229) which is the Birthmark Excel sheet's `remitted = paid - commission x 0.95`.

* **Co-insurance:** one insurer debit note per insurer share (last share absorbs rounding).
* **Credit notes:** `out_refund` + `in_refund`, commission lines negative.
* **Nil endorsements:** approved without documents.
* **Insurer commission mode** (`res.partner.broker_commission_mode`):
  *retained* (default) as above; *invoiced* = gross remittance, commission shown as `booked` and
  claimed with **Commission Invoice** (`out_invoice` to the insurer: commission, less WHT line to the
  WHT account), settled by a `Commission` receipt.
* **Direct payment (client pays the insurer):** journal entry Dr Payable (insurer) / Cr Receivable
  (client); the client debit note is settled by the allocation and the insurer debit note is
  settled up to the same amount. Any excess stays as the insurer's debit balance = commission due.
* **WHT remittance rule** (`Remit WHT with premium`, default on): insurer withholds 5% tax on the
  commission the broker retains, so the broker remits `net premium + WHT`; the cash left in the Premium
  account is the *net* commission and is transferred to Main.

## 4. Allocation (Birthmark `Allocate`)

Odoo's `reconcile()` always matches `min(residual, residual)`; one receipt split over several debit
notes with chosen amounts needs exact partials, so `broker_accounting.reconcile_exact` creates
`account.partial.reconcile` rows directly. A receipt/payment can be allocated before approval
(applied on approval) or after (applied immediately). Unallocated money remains a native credit on
the partner ledger ("unallocated credit" in the Debtors report).

## 5. Reports derived from the ledger

* **Client Account Transactions Listing:** receivable move lines (BF + DN/CN/PA/JV rows, running balance).
* **Insurer Statement (summarized / detailed):** payable move lines of the insurer in Birthmark's
  layout (Gross, Admin, Nett comm., Nett, balance; ageing 1-30 .. over 120). What we owe is negative.
* **Debtors:** open receivable lines with ageing + unallocated credits.
* Native: Trial Balance, Profit & Loss, Balance Sheet, General Ledger (Account Breakdown), Partner
  Ledger, Aged Receivable/Payable, Journal Audit, Bank Reconciliation, Customer Statement, Follow-ups.

## 6. Security

Broker groups imply native accounting groups (Accountant -> Accountant, Approver -> Billing,
Manager -> Adviser) and system administrators are implied Broker Managers. Money documents are
created with `sudo()` *inside* the guarded methods only, so maker-checker (not Odoo ACL) is the control.
`Enforce maker-checker` is a company setting (the demo system allowed Approved By = Passed By).

## 7. Known design choices / limits

* Receipts post straight to the bank GL account (as Birthmark does), not through Outstanding
  Receipts; use the *Bank Reconciliation* report to compare with statements.
* Foreign currency allocation is not supported (KES only, as in the demo).
* Pro-rata premium = annual x cover days / 365 (formula inferred, `[INFERRED]`).
* Commission rounding: half-even matches the golden vector (4,588.50 -> 4,588); levies and WHT half-up.
