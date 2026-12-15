from datetime import date

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestBrokerFeatures(TransactionCase):
    """Birthmark behaviours around the money loop: renewals, terms, calculator, payments."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company._broker_setup_accounting()
        cls.env.user.write({"group_ids": [(4, cls.env.ref("insurance_broker_management.group_broker_manager").id)]})
        cls.klass = cls.env["broker.policy.class"].create({
            "name": "MEDICAL", "code": "101-MED", "dn_suffix": "MED", "default_commission_rate": 10.0})
        cls.cic = cls.env["res.partner"].create({"name": "CIC", "is_insurer": True, "dn_prefix": "CIC"})
        cls.client = cls.env["res.partner"].create({"name": "Wanjiru Test", "is_broker_client": True})
        cls.item = cls.env["broker.insured.item"].create({
            "client_id": cls.client.id, "description": "Family medical", "item_type": "family"})
        cls.policy = cls.env["broker.policy"].create({
            "client_id": cls.client.id, "policy_class_id": cls.klass.id,
            "date_from": date(2026, 11, 26), "date_to": date(2027, 11, 25),
            "item_ids": [(0, 0, {"item_id": cls.item.id, "insured_value": 0})],
            "insurer_line_ids": [(0, 0, {"insurer_id": cls.cic.id, "share_percent": 100})]})

    def test_insurer_code_and_client_code_sequences(self):
        self.assertRegex(self.cic.broker_insurer_code, r"^CR-\d{4}$")
        self.assertEqual(self.client.broker_client_code, "W0001")
        again = self.env["res.partner"].create({"name": "Wambui", "is_broker_client": True})
        self.assertEqual(again.broker_client_code, "W0002")

    def test_proposal_and_dms_numbers(self):
        self.assertRegex(self.policy.proposal_no, r"^101-MED/2026/11/\d+$")
        self.assertRegex(self.policy.dms_file_no, r"^EF\d{4}$")

    def test_standard_headings_created_once(self):
        self.policy.action_create_standard_terms()
        self.policy.action_create_standard_terms()
        self.assertEqual(
            sorted(self.policy.terms_ids.mapped("name")),
            ["COVER SUMMARY", "EXCESS LIMITS", "EXCLUSIONS", "LIMITS OF COVER", "SPECIAL CLAUSES"])

    def test_renewal_skips_policy_register_and_advances_cover(self):
        txn = self.env["broker.transaction"].create({
            "policy_id": self.policy.id, "trans_type": "new", "basic_premium": 100000})
        txn.action_mark_passed()
        txn.action_approve()   # manager override allows same user
        self.assertEqual(txn.stamp_duty, 40.0)
        renewal = self.policy.action_renew()
        rtxn = self.env["broker.transaction"].browse(renewal["res_id"])
        self.assertEqual(rtxn.trans_type, "renewal")
        self.assertEqual(rtxn.date_from, date(2027, 11, 26))
        self.assertEqual(rtxn.date_to, date(2028, 11, 25))
        self.assertEqual(rtxn.basic_premium, 100000)
        self.assertEqual(rtxn.stamp_duty, 0.0)          # no stamp duty on renewal
        rtxn.action_mark_passed()
        rtxn.action_approve()
        self.assertEqual(self.policy.date_to, date(2028, 11, 25))
        self.assertEqual(self.policy.renewal_date, date(2028, 11, 26))

    def test_stamp_duty_can_be_forced_on_a_renewal(self):
        txn = self.env["broker.transaction"].create({
            "policy_id": self.policy.id, "trans_type": "renewal", "basic_premium": 50000,
            "charge_stamp_duty": True})
        self.assertEqual(txn.stamp_duty, 40.0)

    def test_pass_requires_premium_and_insurer(self):
        txn = self.env["broker.transaction"].create({"policy_id": self.policy.id})
        with self.assertRaises(UserError):
            txn.action_mark_passed()

    def test_maker_checker_can_be_switched_off(self):
        self.company.broker_enforce_maker_checker = True
        self.env.user.write({"group_ids": [(3, self.env.ref("insurance_broker_management.group_broker_manager").id)]})
        txn = self.env["broker.transaction"].create({"policy_id": self.policy.id, "basic_premium": 1000})
        txn.action_mark_passed()
        # remove implied manager rights for this check
        if self.env.user.has_group("insurance_broker_management.group_broker_manager"):
            self.skipTest("admin implied manager")
        with self.assertRaises(UserError):
            txn.action_approve()
        self.company.broker_enforce_maker_checker = False
        txn.action_approve()
        self.assertEqual(txn.state, "approved")

    def test_detailed_calculator_wizard(self):
        calc = self.env.ref("insurance_broker_management.calc_1")
        calc.line_ids.filtered(lambda l: l.kind == "rate").rate = 3.0
        txn = self.env["broker.transaction"].create({
            "policy_id": self.policy.id, "trans_type": "new",
            "item_ids": [(0, 0, {"item_id": self.item.id, "insured_value": 680000})]})
        wiz = self.env["broker.calculator.wizard"].create({
            "transaction_id": txn.id, "calculator_id": calc.id, "sum_insured": 680000,
            "windscreen_value": 15000, "radio_value": 20000})
        wiz._onchange_calculator()
        for l in wiz.line_ids.filtered(lambda l: l.name.startswith("Excess Protector")):
            l.selected = True
        wiz.action_update_premiums()
        # 3% of 680,000 = 20,400 + excess protector 0.25% = 1,700
        self.assertEqual(txn.basic_premium, 22100.0)
        self.assertEqual(txn.training_levy, 44.0)   # 44.2 -> 44
        self.assertEqual(txn.phcf, 55.0)            # 55.25 -> 55

    def test_pay_insurer_and_agent_payments(self):
        pay = self.env["broker.payment"].create({
            "payee_type": "insurer", "partner_id": self.cic.id, "insurer_id": self.cic.id,
            "amount": 5000.0, "narration": "Ad hoc remittance"})
        pay.action_mark_passed()
        pay.action_approve()
        self.assertEqual(pay.state, "approved")
        self.assertEqual(pay.payment_id.journal_id, self.company.broker_premium_journal_id)
        # unallocated payment stays an open debit on the insurer's payable account
        line = pay.payment_id.move_id.line_ids.filtered(
            lambda l: l.account_id.account_type == "liability_payable")
        self.assertEqual(line.amount_residual, 5000.0)

    def test_commission_receipt_goes_to_main_account(self):
        rec = self.env["broker.receipt"].create({
            "receipt_type": "commission", "partner_id": self.cic.id, "amount": 2437.0})
        self.assertEqual(rec.journal_id, self.company.broker_main_journal_id)

    def test_premium_receipt_must_use_premium_account(self):
        self.env.user.write({"group_ids": [(3, self.env.ref("insurance_broker_management.group_broker_manager").id)]})
        if self.env.user.has_group("insurance_broker_management.group_broker_manager"):
            self.skipTest("admin implied manager")
        rec = self.env["broker.receipt"].create({
            "partner_id": self.client.id, "amount": 100.0,
            "journal_id": self.company.broker_main_journal_id.id})
        rec.action_mark_passed()
        self.company.broker_enforce_maker_checker = False
        with self.assertRaises(UserError):
            rec.action_approve()
