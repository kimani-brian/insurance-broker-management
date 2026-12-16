# Insurance Broker Management for Odoo 19 (Kenya)

An insurance **broker** back-office for Odoo 19: client and KYC records, insured items and vehicles,
policy register, premium transactions (new business, renewal, endorsement, credit note), receipts and
payments with allocation, premium remittance to insurers, commissions with withholding tax, and the
statutory (IRA) reports a Kenyan broker files. Accounting runs on native Odoo — no parallel ledger.

It is a rebuild of the workflow used by Kenyan brokers in the legacy **Birthmark9** system, reconstructed
from a screen-recorded discovery session and re-implemented the Odoo way (native chart of accounts,
journals, reconciliation, aged reports, bank reconciliation).

| | |
|---|---|
| Odoo version | 19.0 (Community; Enterprise recommended for the suite module) |
| Licence | LGPL-3 |
| Localisation | Kenya (`l10n_ke`), currency KES |
| Module | `insurance_broker_management` (one module, no extra apps) |

## Golden example

Every calculation in the module is checked against this vector taken from the recording — Motor
Comprehensive, sum insured 680,000, basic premium 48,300, commission 9.5%:

| Item | Amount (KES) |
|---|---|
| Basic premium | 48,300.00 |
| Training Levy (0.2%) | 97.00 |
| P.H.C.F. (0.25%) | 121.00 |
| **Due premium (client)** | **48,518.00** |
| Commission 9.5% | 4,588.00 |
| Commission WHT 5% | 229.00 |
| Net commission | 4,359.00 |
| Net premium | 43,930.00 |
| **Insurer debit note** | **44,159.00** |

Levies and withholding tax round **half-up to whole shillings** (not to cents, and not half-even —
Odoo's tax engine rounds to the currency, so levies are invoice lines rather than `account.tax` records).

## How the money is booked

Premium is **pass-through**: the client's debit note books premium and levies to a premiums-clearing
liability (`210700 Premiums Clearing - Insurers`), the insurer gets a debit note for its share, and only
commission and fees land in income (`400910` / `400920`). Receipts are allocated to individual debit
notes; the remittance schedule pays insurers out of the premiums bank journal and moves the retained
commission to the main account. Commission WHT is held as a tax asset (`112000`).
Full detail, with the journal entries, is in [`docs/ACCOUNTING_DESIGN.md`](docs/ACCOUNTING_DESIGN.md).

## Install

Requirements: Docker (or an Odoo 19 instance with PostgreSQL 16) and Odoo Enterprise add-ons
(`account_accountant`, `account_reports` are used for the accounting screens and reports).

```bash
cp .env.example .env                     # set POSTGRES_PASSWORD
cp config/odoo.conf.example config/odoo.conf   # set db_password and admin_passwd
docker compose up -d
```

Then in Odoo (*Apps → Update Apps List*):

1. Install **Insurance Broker Management**. The post-install hook creates the Kenyan chart if the
   company has none, the broker accounts, the bank/document journals and the statutory rates.
2. Set the company country to **Kenya** and currency to **KES** before creating transactions.

No other apps are required. The module deliberately carries no CRM, Documents, Payroll or HR menus:
the build covers what the discovery session showed, and nothing else.

A scripted rebuild of a demo database (KE company, module, golden demo data) is included:

```bash
scripts/rebuild_db.sh --seed     # backs the database up first
```

Demo user is the Odoo administrator. The seeded client, policy and debit note mirror the golden example.

## What is included

**Underwriting** — clients (auto `ClientID`, DMS file number, KYC compliance %), sub-agents, insurer
masters (debit-note prefix, `CR-####` code, commission settlement mode), policy classes with debit-note
suffixes and commission rates, premium calculators, insured items, motor vehicles and fleets, family
members, policy register with standard clause headings, policy transactions with the full premium
computation (levies, stamp duty, pro-rata, detailed calculator), approvals.

**Accounting** — receipts (client / commission / insurer / excess / fund), payments (client, agent,
insurer, direct payment, supplier), exact allocation against debit notes, premium remittance schedules,
commission invoices, and Odoo's own Trial Balance, P&L, Balance Sheet, General Ledger, Partner Ledger,
Aged Receivable/Payable and bank reconciliation.

**Reports** — client statement, debtors with ageing, KYC report, insurer statement (summarised/detailed),
production list by branch, booked business commissions, expected/received commissions, receipts and
payments lists, IRA premiums and commissions (per class and per insurer), daily analysis, plus QWeb
invoice / risk note / debit note / receipt / payment voucher PDFs.

**Controls** — maker–checker on every approval (configurable per company; managers may override),
debit notes and insurer bills only created on approval, a single global debit-note counter with a
separate credit-note counter, credit notes carried as negatives through every report.

## Tests

27 automated tests cover the golden vector, the levy and WHT rounding vectors, approvals,
co-insurance splits, exact allocation, direct payments, remittances, both commission modes and the
report arithmetic:

```bash
docker exec insurance_odoo_platform odoo -d <fresh-db> -i insurance_broker_management \
  --test-enable --test-tags /insurance_broker_management --stop-after-init
```

## Documentation

| File | Contents |
|---|---|
| [`docs/SCREENS_FIELDS_REPORTS.md`](docs/SCREENS_FIELDS_REPORTS.md) | Every screen, field, button and report of the source system, mapped to this implementation, plus gap analysis and open questions |
| [`docs/video/`](docs/video) | The frame-by-frame discovery notes the spec is built from |
| [`docs/ACCOUNTING_DESIGN.md`](docs/ACCOUNTING_DESIGN.md) | Accounts, journals, postings, allocation and WHT |
| [`USER_GUIDE.md`](USER_GUIDE.md) | Day-to-day operating guide, menu by menu |
| [`UAT_CHECKLIST.md`](UAT_CHECKLIST.md) | Acceptance checklist mapped to the automated tests |

Personal data in the demo recording (client names, PINs, IDs, phones) is redacted throughout; record
codes and amounts are kept because they are the test vectors.

## Not included

These were only menu names in the source system, never opened or discussed, so they are not built and
are not wired to other Odoo apps:

| Area | Why it is out |
|---|---|
| Claims Mgt. | menu opened once, no screen shown — needs its own discovery |
| Medical Fund Mgt. | menu only; family members/dependants **are** covered under Underwriting |
| WageNet (Payroll) | menu only, outside insurance management |
| Document Mgt. (DMS) | menu only; the policy still generates its DMS file number |
| CRM System, Business Dev. | menu only, outside insurance management |
| Motor certificates / valuations | submenu names only, children never shown |
| Renewal notices | only the renewal list was shown |

Anything here comes back as a separate module once there is a discovery session and a spec.

## Licence

LGPL-3. See [`LICENSE`](LICENSE).
