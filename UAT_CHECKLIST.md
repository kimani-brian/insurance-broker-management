# UAT Checklist — Insurance Broker Management (Odoo 19, Kenya)

System: http://localhost:8889 · DB `insurance` · module `insurance_broker_management`
Golden data: Motor Comprehensive `CIC/MPC`, vehicle `KDA 514J` (Toyota Vitz), sum insured 680,000, basic premium **48,300**
Training Levy **97** · PHCF **121** · Due **48,518** · Commission 9.5% **4,588** · WHT **229** · Net commission **4,359**
· Net premium **43,930** · Insurer debit note **44,159**.

Automated coverage: `docker exec insurance_odoo_platform odoo -d <fresh db> -u insurance_broker_management --test-enable --test-tags /insurance_broker_management --stop-after-init`
(27 tests: `tests/test_broker_flow.py`, `test_broker_features.py`, `test_broker_vectors.py`). The column *Auto* names the test that already proves a line.
Tick the manual boxes in the UI with the maker and approver users.

## A. Master data & onboarding
- [ ] Branch Head Office/HO and Thika, Segment DIRECT CLIENT exist (seeded). *(auto: seed)*
- [ ] Policy class `102/MPC` with debit-note suffix `MPC`; insurer CIC with prefix `CIC` gets `CR-####` automatically *(test_insurer_code_and_client_code_sequences)*
- [ ] Client created: `ClientID` = letter + 4 digits (`F0001`, next `F0002`), DMS file `EF####`; KYC banner turns green at ≥80%
- [ ] Vehicle KDA 514J with windscreen 15,000 / radio 20,000; insured item `ITEMS####`
- [ ] Family: principal `ME##`, dependant `FM##`

## B. Policy and transaction (maker–checker)
- [ ] Policy Register: Proposal No. `102/MPC/<year>/<month>/<n>`, Cover Days 365, Renewal Date = Date To + 1 *(test_policy_dates_and_codes, test_proposal_and_dms_numbers)*
- [ ] Create Standard Headings yields the 5 headings once *(test_standard_headings_created_once)*
- [ ] Transaction RENEWAL basic 48,300 → Due 48,518 / Net 43,930 live on screen *(test_golden_vector)*
- [ ] NEW shows Stamp Duty 40; RENEWAL 0; the *Charge Stamp Duty* switch overrides *(test_new_business_has_stamp_duty, test_stamp_duty_can_be_forced_on_a_renewal)*
- [ ] Save & Pass needs insurer, dates and premium *(test_pass_requires_premium_and_insurer)*
- [ ] Approve as the same user is **blocked**; as the second user → ref `CIC/MPC n`, debit note 48,518 + insurer debit note 44,159 posted *(test_maker_checker_and_documents)*
- [ ] Commission line 4,588 / 229 / 4,359, state *Retained* *(same)*
- [ ] Credit-note counter is separate from the debit-note counter *(test_credit_notes_negative_in_lists_and_ira)*
- [ ] Renew Policy creates a renewal without re-registering, no stamp duty; approval advances the policy cover *(test_renewal_skips_policy_register_and_advances_cover)*
- [ ] Detailed Calculator (CALC1): 3% + excess protector 0.25% → basic 22,100, levies 44/55 *(test_detailed_calculator_wizard)*
- [ ] Co-insurance 60/40 creates two insurer debit notes; clearing account nets to 0 *(test_co_insurance_split)*

## C. Documents
- [ ] Printing Options: Invoice / Risk Note / Debit Note PDFs show Basic 48,300.00, Training Levy (0.2%) 97.00, P.H.C.F. (0.25%) 121.00, Total 48,518.00 and the company letterhead *(UI-verified with Playwright)*
- [ ] Invoice shows *HOW TO PAY* when Invoice Details has bank details; Risk Note hides copy options
- [ ] Preview Insured Items Only / Policy Terms Only work; Send Debit Note on Email opens the composer

## D. Money loop
- [ ] Receipt RE#### 20,000 MPESA defaults to *NCBA - Premiums*; premium receipt in Main is refused for non-managers *(test_premium_receipt_must_use_premium_account)*
- [ ] Allocate wizard fills the oldest debit notes; approve as second user → residual 28,518, status *partial* *(test_receipt_allocation_and_remittance)*
- [ ] One receipt split 12,000 / 8,000 over two debit notes is exact *(test_split_allocation_is_exact)*; over-allocation refused *(test_over_allocation_blocked)*
- [ ] Surplus stays as client credit; allocation after approval works *(test_receipt_allocation_and_remittance)*
- [ ] Direct payment (client → insurer) settles the client and insurer debit notes; insurer is left owing the net commission 4,359 *(test_direct_payment_settles_client_and_insurer)*
- [ ] Pay Insurer payment from the Premium account; commission receipt defaults to Main *(test_pay_insurer_and_agent_payments, test_commission_receipt_goes_to_main_account)*
- [ ] Remittance schedule: Load → paid 48,518, retained 4,359, remit 44,159 → Clear → insurer debit note paid, Main bank +4,359, Premium account 0 *(test_receipt_allocation_and_remittance)*
- [ ] Invoiced-mode insurer: gross bill 48,518, commission line *booked*, Commission Invoice total 4,359 *(test_invoiced_commission_mode)*
- [ ] Excel import: columns date | client code | amount | mode | ref | narration; bad rows reported, import continues

## E. Reports
- [ ] Client statement: BF + DN/CN/PA/RE rows, running balance (video: 48,518 → 35,518 after 13,000) *(test_reports_build; seed data)*
- [ ] Insurer statement summarized/detailed: gross = premium + levies (+stamp), nett comm = comm − WHT, nett = bill; ageing 1-30 … over 120 *(test_insurer_statement_matches_birthmark_arithmetic)*
- [ ] Production List grouped by branch, credit notes **negative**, Branch Totals / Currency Totals KSHS *(test_credit_notes_negative_in_lists_and_ira)*
- [ ] Booked Business Commissions: 14 Birthmark columns incl. W.Tax; Receipts List three sections with ledger balance; Payments List per Birthmark columns
- [ ] IRA Premiums And Commissions (`No.` only with the checkbox) and Spread of Business agree on totals *(same test)*
- [ ] Levy/WHT half-up vectors *(test_levy_ties_round_half_up, test_wht_half_up)*
- [ ] Trial Balance, Profit & Loss, Balance Sheet, General Ledger open from Reports ▸ Accounting Reports and show NCBA - Premiums, Commission Income, Premiums Clearing (nets to 0)

## F. Controls, settings, scope
- [ ] Settings → Insurance Broker: levy rates, accounts, invoice bank details, maker-checker switch *(test_maker_checker_can_be_switched_off)*
- [ ] Groups: Broker User / Accountant / Approver / Manager; Settings administrators are managers
- [ ] The top menu is exactly Dashboard · System Utilities · Underwriting · Accounting · Reports · System Admin
- [ ] No Claims, Medical Fund, Payroll, DMS, CRM or Business Dev. menu exists, and the app switcher shows no CRM / Documents / Employees / Payroll apps

## G. Sign-off probes still open (docs/SCREENS_FIELDS_REPORTS.md section 8)
- [ ] Commission rounding of .5 ties (OQ-9); stamp-duty rule on renewals per insurer (OQ-5)
- [ ] Debit Note / Receipt / Voucher / cheque printed layouts; Premium Payment Plan behaviour; renewal notices flow
- [ ] Claims, Medical Fund, Payroll processes (discovery sessions); the broker chart of accounts pages 2-3
- [ ] Birthmark export format for migration (opening BF balances, masters); opening document numbers (debit 4473, credit 1004)

Sign-off: the broker (name/date) ______________________ · Mobipine (name/date) ______________________
