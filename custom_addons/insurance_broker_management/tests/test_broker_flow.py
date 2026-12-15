from datetime import date

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

from odoo.addons.insurance_broker_management.models.premium_service import price_premium


@tagged("post_install", "-at_install")
class TestBrokerFlow(TransactionCase):
    """End-to-end: policy -> transaction -> DN/insurer bill -> receipts ->
    allocation -> remittance -> commission, checked against the video golden
    vector (CIC/MPC 3697: basic 48,300 -> due 48,518, net 43,930)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company._broker_setup_accounting()
        grp = lambda x: cls.env.ref("insurance_broker_management." + x)
        base_user = cls.env.ref("base.group_user")
        cls.maker = cls.env["res.users"].create({
            "name": "Maker", "login": "maker@test",
            "group_ids": [(6, 0, [base_user.id, grp("group_broker_user").id,
                                  grp("group_broker_accountant").id])],
        })
        cls.checker = cls.env["res.users"].create({
            "name": "Checker", "login": "checker@test",
            "group_ids": [(6, 0, [base_user.id, grp("group_broker_user").id,
                                  grp("group_broker_approver").id,
                                  grp("group_broker_accountant").id])],
        })
        cls.branch = cls.env.ref("insurance_broker_management.branch_head_office")
        cls.klass = cls.env["broker.policy.class"].create({
            "name": "MOTOR PRIVATE - COMP", "code": "102/MPC", "dn_suffix": "MPC",
            "default_commission_rate": 9.5})
        cls.cic = cls.env["res.partner"].create({
            "name": "CIC GENERAL INS. CO. LTD", "is_insurer": True,
            "broker_insurer_code": "CR-0022", "dn_prefix": "CIC"})
        cls.client = cls.env["res.partner"].create({
            "name": "Florence Test", "is_broker_client": True, "email": "f@x.com"})
        cls.vehicle = cls.env["broker.vehicle"].create({
            "reg_number": "KDA 514J", "model": "VITZ", "value": 680000})
        cls.item = cls.env["broker.insured.item"].create({
            "client_id": cls.client.id, "description": "KDA 514J Toyota Vitz",
            "vehicle_id": cls.vehicle.id, "sum_insured": 680000})
        cls.policy = cls._policy(cls, cls.client, cls.cic, cls.item)

    def _policy(self, client, insurer, item, share=100.0):
        return self.env["broker.policy"].create({
            "client_id": client.id, "policy_class_id": self.klass.id,
            "branch_id": self.branch.id,
            "date_from": date(2026, 11, 26), "date_to": date(2027, 11, 25),
            "item_ids": [(0, 0, {"item_id": item.id, "insured_value": 680000})],
            "insurer_line_ids": [(0, 0, {"insurer_id": insurer.id, "share_percent": share})],
        })

    def _txn(self, policy=None, basic=48300.0, trans_type="renewal"):
        policy = policy or self.policy
        txn = self.env["broker.transaction"].with_user(self.maker).create({
            "policy_id": policy.id, "trans_type": trans_type, "basic_premium": basic})
        txn.with_user(self.maker).action_mark_passed()
        return txn

    def _approve(self, txn):
        txn.with_user(self.checker).action_approve()
        return txn

    def _receipt(self, client, amount, journal=None, **kw):
        rec = self.env["broker.receipt"].with_user(self.maker).create(dict({
            "partner_id": client.id, "amount": amount,
            "payment_mode_id": self.env.ref("insurance_broker_management.broker_payment_mode_mpesa").id,
            "mode_ref": "UKHML283A5", "narration": "PREMIUM PAYMENT KDA 514J",
        }, **kw))
        rec.with_user(self.maker).action_mark_passed()
        return rec

    # -- pure engine ----------------------------------------------------
    def test_01_golden_vector(self):
        r = price_premium(48300, trans_type="renewal", commission_rate=9.5)
        self.assertEqual(float(r["training_levy"]), 97.0)
        self.assertEqual(float(r["phcf"]), 121.0)
        self.assertEqual(float(r["stamp_duty"]), 0.0)
        self.assertEqual(float(r["due_premium"]), 48518.0)
        self.assertEqual(float(r["commission_amount"]), 4588.0)
        self.assertEqual(float(r["net_premium"]), 43930.0)
        self.assertEqual(float(r["commission_wht"]), 229.0)
        new = price_premium(48300, trans_type="new", commission_rate=9.5)
        self.assertEqual(float(new["stamp_duty"]), 40.0)
        self.assertEqual(float(new["due_premium"]), 48558.0)
        com = price_premium(81000, trans_type="renewal", commission_rate=10)
        self.assertEqual(float(com["commission_amount"]), 8100.0)
        self.assertEqual(float(com["commission_wht"]), 405.0)
        self.assertEqual(float(com["net_commission"]), 7695.0)

    def test_02_policy_dates_and_codes(self):
        self.assertEqual(self.policy.cover_days, 365)
        self.assertEqual(self.policy.renewal_date, date(2027, 11, 26))
        self.assertTrue(self.policy.proposal_no.startswith("102/MPC/2026/"))
        self.assertEqual(self.client.broker_client_code, "F0001")

    # -- maker / checker --------------------------------------------------
    def test_03_maker_checker_and_documents(self):
        txn = self._txn()
        self.assertTrue(txn.ref_no.startswith("DFT"))
        self.assertEqual(txn.due_premium, 48518.0)
        self.assertEqual(txn.net_premium, 43930.0)
        with self.assertRaises(UserError):
            txn.with_user(self.maker).action_approve()   # cannot self-approve
        self._approve(txn)
        self.assertEqual(txn.state, "approved")
        self.assertRegex(txn.ref_no, r"^CIC/MPC \d+$")
        dn = txn.move_id
        self.assertEqual(dn.state, "posted")
        self.assertEqual(dn.move_type, "out_invoice")
        self.assertEqual(dn.amount_total, 48518.0)
        self.assertEqual(dn.partner_id, self.client)
        bill = txn.bill_ids
        self.assertEqual(len(bill), 1)
        self.assertEqual(bill.partner_id, self.cic)
        self.assertEqual(bill.state, "posted")
        # insurer debit note = net premium 43,930 + WHT 229 on retained commission
        self.assertEqual(bill.amount_total, 44159.0)
        # premium is pass-through: clearing nets to zero, commission is the only income
        clearing = self.company.broker_clearing_account_id
        lines = (dn | bill).line_ids.filtered(lambda l: l.account_id == clearing)
        self.assertAlmostEqual(sum(lines.mapped("balance")), 0.0, places=2)
        income = (dn.line_ids.filtered(
            lambda l: l.account_id == self.company.broker_commission_account_id))
        self.assertEqual(-sum(income.mapped("balance")), 4588.0)
        cl = txn.commission_line_ids
        self.assertEqual((cl.commission_amount, cl.wht_amount, cl.net_commission),
                         (4588.0, 229.0, 4359.0))
        self.assertEqual(cl.state, "retained")
        # double approval blocked
        with self.assertRaises(UserError):
            txn.with_user(self.checker).action_approve()

    def test_04_new_business_has_stamp_duty(self):
        txn = self._approve(self._txn(trans_type="new"))
        self.assertEqual(txn.stamp_duty, 40.0)
        self.assertEqual(txn.move_id.amount_total, 48558.0)

    # -- money loop -----------------------------------------------------
    def test_05_receipt_allocation_and_remittance(self):
        txn = self._approve(self._txn())
        dn = txn.move_id
        r1 = self._receipt(self.client, 20000.0)
        r1.with_user(self.maker)._set_allocations([(dn.line_ids.filtered(
            lambda l: l.account_id.account_type == "asset_receivable"), 20000.0)])
        self.assertEqual(r1.allocated_total, 20000.0)
        # allocation does not reduce outstanding until approved (BR-14)
        self.assertEqual(dn.amount_residual, 48518.0)
        with self.assertRaises(UserError):
            r1.with_user(self.maker).action_approve()    # maker cannot approve
        r1.with_user(self.checker).action_approve()
        self.assertEqual(r1.payment_id.journal_id, self.company.broker_premium_journal_id)
        self.assertEqual(dn.amount_residual, 28518.0)
        self.assertEqual(dn.payment_state, "partial")
        self.assertEqual(txn.amount_paid, 20000.0)
        # second receipt allocated on a later step (post-approval allocation)
        r2 = self._receipt(self.client, 30000.0)
        r2.with_user(self.checker).action_approve()
        self.assertEqual(r2.unallocated, 30000.0)
        r2.with_user(self.checker)._set_allocations([(dn.line_ids.filtered(
            lambda l: l.account_id.account_type == "asset_receivable" and not l.reconciled),
            28518.0)])
        self.assertEqual(dn.payment_state, "paid")
        self.assertEqual(dn.amount_residual, 0.0)
        # 1,482 of the second receipt stays as client credit
        self.assertAlmostEqual(self.client.with_company(self.company).credit, -1482.0, places=2)

        # remittance: client paid in full -> pay insurer net+WHT, move commission to Main
        sched = self.env["broker.remittance.schedule"].create({"insurer_id": self.cic.id})
        sched.action_load_lines()
        self.assertEqual(len(sched.line_ids), 1)
        self.assertEqual(sched.total_remit, 44159.0)
        self.assertEqual(sched.total_paid, 48518.0)
        self.assertEqual(sched.total_commission, 4359.0)
        sched.action_clear()
        self.assertEqual(txn.bill_ids.payment_state in ("paid", "in_payment"), True)
        self.assertEqual(txn.bill_ids.amount_residual, 0.0)
        main = self.company.broker_main_journal_id.default_account_id
        main_bal = sum(self.env["account.move.line"].search([
            ("account_id", "=", main.id), ("parent_state", "=", "posted")]).mapped("balance"))
        self.assertEqual(main_bal, 4359.0)

    def test_06_split_allocation_is_exact(self):
        t1 = self._approve(self._txn())
        t2 = self._approve(self._txn(basic=10000.0))
        rcv = lambda t: t.move_id.line_ids.filtered(
            lambda l: l.account_id.account_type == "asset_receivable")
        r = self._receipt(self.client, 20000.0)
        r._set_allocations([(rcv(t1), 12000.0), (rcv(t2), 8000.0)])
        r.with_user(self.checker).action_approve()
        self.assertEqual(t1.move_id.amount_residual, 48518.0 - 12000.0)
        self.assertEqual(t2.move_id.amount_residual, t2.move_id.amount_total - 8000.0)

    def test_07_over_allocation_blocked(self):
        t1 = self._approve(self._txn())
        r = self._receipt(self.client, 1000.0)
        wiz = self.env["broker.allocate.wizard"].create({
            "receipt_id": r.id, "partner_id": self.client.id, "amount": 1000.0})
        wiz.action_load_transactions()
        wiz.line_ids[0].allocate_amount = 2000.0
        with self.assertRaises(UserError):
            wiz.action_apply()

    def test_08_direct_payment_settles_client_and_insurer(self):
        txn = self._approve(self._txn())
        dn = txn.move_id
        pay = self.env["broker.payment"].with_user(self.maker).create({
            "payee_type": "direct", "partner_id": self.client.id,
            "insurer_id": self.cic.id, "amount": 48518.0,
            "insurer_receipt_no": "2026113081", "insurer_receipt_date": date(2026, 11, 17),
            "narration": "PREMIUM PAYMENT KDA 514J"})
        pay.action_mark_passed()
        pay._set_allocations([(dn.line_ids.filtered(
            lambda l: l.account_id.account_type == "asset_receivable"), 48518.0)])
        pay.with_user(self.checker).action_approve()
        self.assertEqual(dn.payment_state, "paid")
        # insurer debit note settled; insurer now owes the retained commission (net of WHT)
        self.assertEqual(txn.bill_ids.amount_residual, 0.0)
        payable = self.env["account.move.line"].search([
            ("partner_id", "=", self.cic.id), ("account_id.account_type", "=", "liability_payable"),
            ("parent_state", "=", "posted"), ("reconciled", "=", False)])
        self.assertEqual(sum(payable.mapped("amount_residual")), 4359.0)

    def test_09_co_insurance_split(self):
        apa = self.env["res.partner"].create({
            "name": "APA INSURANCE CO. LTD", "is_insurer": True,
            "broker_insurer_code": "CR-0035", "dn_prefix": "APA"})
        policy = self.env["broker.policy"].create({
            "client_id": self.client.id, "policy_class_id": self.klass.id,
            "date_from": date(2026, 11, 26), "date_to": date(2027, 11, 25),
            "item_ids": [(0, 0, {"item_id": self.item.id, "insured_value": 680000})],
            "insurer_line_ids": [(0, 0, {"insurer_id": self.cic.id, "share_percent": 60}),
                                 (0, 0, {"insurer_id": apa.id, "share_percent": 40})],
        })
        txn = self._approve(self._txn(policy))
        self.assertEqual(len(txn.bill_ids), 2)
        total = sum(b.amount_total for b in txn.bill_ids)
        # whole-shilling commission per share: 60%/40% of 48,300
        self.assertEqual(len(txn.commission_line_ids), 2)
        clearing = self.company.broker_clearing_account_id
        lines = (txn.move_id | txn.bill_ids).line_ids.filtered(
            lambda l: l.account_id == clearing)
        self.assertAlmostEqual(sum(lines.mapped("balance")), 0.0, places=2)
        self.assertGreater(total, 0)

    def test_10_invoiced_commission_mode(self):
        self.cic.broker_commission_mode = "invoiced"
        txn = self._approve(self._txn())
        # gross remittance: bill is full premium, commission claimed from insurer
        self.assertEqual(txn.bill_ids.amount_total, 48518.0)
        self.assertEqual(txn.commission_line_ids.state, "booked")
        wiz = self.env["broker.commission.invoice.wizard"].create({
            "insurer_id": self.cic.id,
            "date_from": date(2026, 1, 1), "date_to": date(2027, 12, 31)})
        res = wiz.action_create_invoice()
        inv = self.env["account.move"].browse(res["res_id"])
        self.assertEqual(inv.amount_total, 4359.0)          # 4,588 less 229 WHT
        self.assertEqual(txn.commission_line_ids.state, "invoiced")

    # -- reports -------------------------------------------------------
    def test_11_reports_build(self):
        txn = self._approve(self._txn())
        r = self._receipt(self.client, 20000.0)
        r.with_user(self.checker).action_approve()
        today = fields.Date.today()
        for rtype in ("client_statement", "insurer_statement", "receipts_list",
                      "payments_list", "production_list", "commissions_list",
                      "ira_spread", "daily_analysis"):
            wiz = self.env["broker.report.wizard"].create({
                "report_type": rtype, "partner_id": self.client.id,
                "insurer_id": self.cic.id,
                "date_from": date(2026, 1, 1), "date_to": date(2027, 12, 31)})
            action = wiz.action_view_report()
            self.assertEqual(action["type"], "ir.actions.report", rtype)
        wiz = self.env["broker.report.wizard"].create({
            "report_type": "ira_spread", "date_from": date(2026, 1, 1),
            "date_to": date(2027, 12, 31)})
        data = wiz.action_view_report()["data"]
        self.assertEqual(data["totals"][4], "4,588.00")
        stmt = self.env["broker.report.wizard"].create({
            "report_type": "client_statement", "partner_id": self.client.id,
            "date_from": date(2026, 1, 1), "date_to": date(2027, 12, 31)})
        rows = stmt.action_view_report()["data"]["groups"][0]["rows"]
        self.assertEqual(rows[-1][5], "28,518.00")
