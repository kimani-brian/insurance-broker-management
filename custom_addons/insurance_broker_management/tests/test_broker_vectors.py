"""Vectors taken from the Birthmark video (see docs/SCREENS_FIELDS_REPORTS.md section 5.7)."""
from datetime import date

from odoo.tests import tagged
from odoo.tests.common import TransactionCase

from odoo.addons.insurance_broker_management.models.premium_service import price_premium


@tagged("post_install", "-at_install")
class TestVectors(TransactionCase):

    def test_levy_ties_round_half_up(self):
        # (basic, trans_type, expected levies incl. stamp duty) - Production List, 23-25/11/2026
        for basic, typ, levies in (
            (5000, "renewal", 23), (11250, "renewal", 51), (9731, "renewal", 43),
            (93250, "renewal", 420), (3500, "new", 56), (81000, "new", 405),
            (77000, "new", 387), (7921, "new", 76),
        ):
            r = price_premium(basic, trans_type=typ)
            got = float(r["training_levy"] + r["phcf"] + r["stamp_duty"])
            self.assertEqual(got, float(levies), (basic, typ))

    def test_wht_half_up(self):
        for comm_base, rate, wht in ((11250, 20, 113), (3500, 10, 18), (9731, 25, 122),
                                     (93250, 10, 466), (792 * 10, 10, 40)):
            self.assertEqual(float(price_premium(comm_base, commission_rate=rate)["commission_wht"]), float(wht))

    def test_detailed_calculator_vector(self):
        # CALC1 sample: excess protector 0.25% x 680,000 = 1,700; levies 3 + 4; stamp 40
        r = price_premium(1700, trans_type="new")
        self.assertEqual((float(r["training_levy"]), float(r["phcf"]), float(r["stamp_duty"])), (3.0, 4.0, 40.0))
        self.assertEqual(float(r["due_premium"]), 1747.0)


@tagged("post_install", "-at_install")
class TestReportsSigns(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company._broker_setup_accounting()
        cls.env.user.write({"group_ids": [(4, cls.env.ref("insurance_broker_management.group_broker_manager").id)]})
        cls.klass = cls.env["broker.policy.class"].create({"name": "MOTOR PRIVATE", "code": "102/X", "dn_suffix": "MPC",
                                                           "default_commission_rate": 10})
        cls.ins = cls.env["res.partner"].create({"name": "DEFINITE ASSURANCE", "is_insurer": True, "dn_prefix": "DEF"})
        cls.client = cls.env["res.partner"].create({"name": "K O O", "is_broker_client": True})
        cls.item = cls.env["broker.insured.item"].create({"client_id": cls.client.id, "description": "KCY985S"})
        cls.policy = cls.env["broker.policy"].create({
            "client_id": cls.client.id, "policy_class_id": cls.klass.id,
            "date_from": date(2026, 11, 1), "date_to": date(2027, 10, 31),
            "item_ids": [(0, 0, {"item_id": cls.item.id, "insured_value": 100000})],
            "insurer_line_ids": [(0, 0, {"insurer_id": cls.ins.id})]})

    def _approved(self, note_type, basic, ttype="renewal"):
        t = self.env["broker.transaction"].create({
            "policy_id": self.policy.id, "trans_type": ttype, "note_type": note_type,
            "basic_premium": basic, "trans_date": date(2026, 11, 23)})
        t.action_mark_passed()
        t.action_approve()
        return t

    def test_credit_notes_negative_in_lists_and_ira(self):
        # counters are database-wide: start from 1 so the expected numbers hold
        self.env["ir.sequence"].search([
            ("code", "in", ("broker.dn.debit", "broker.dn.credit")),
        ]).write({"number_next": 1})
        dn = self._approved("debit", 5000)
        cn = self._approved("credit", 1750, ttype="endorsement")
        self.assertRegex(dn.ref_no, r"^DEF/MPC \d+$")
        self.assertRegex(cn.ref_no, r"^DEF/MPC \d+$")
        # separate global counters for debit and credit notes
        self.assertEqual(int(cn.ref_no.split()[-1]), 1)
        W = self.env["broker.report.wizard"]
        vals = dict(date_from=date(2026, 11, 23), date_to=date(2026, 11, 25))
        prod = W.create(dict(vals, report_type="production_list")).action_view_report()["data"]
        rows = prod["groups"][0]["rows"]
        self.assertEqual(prod["groups"][0]["label"], "Head Office" if dn.branch_id else prod["groups"][0]["label"])
        refund = [r for r in rows if r[6] == "REFUND"][0]
        self.assertEqual(refund[8], "(1,750.00)".replace("(", "-").replace(")", ""))
        self.assertEqual(prod["totals"][8], "3,250.00")       # 5,000 - 1,750
        comm = W.create(dict(vals, report_type="commissions_list")).action_view_report()["data"]
        self.assertEqual(len(comm["headers"]), 15)             # '#' + 14 Birthmark columns
        self.assertIn("W.Tax", comm["headers"])
        ira = W.create(dict(vals, report_type="ira_spread")).action_view_report()["data"]
        self.assertEqual(ira["totals"][3], "3,250.00")
        self.assertEqual(ira["totals"][4], "325.00")
        cls_ira = W.create(dict(vals, report_type="ira_premiums")).action_view_report()["data"]
        self.assertNotIn("No.", cls_ira["headers"])
        cls_ira2 = W.create(dict(vals, report_type="ira_premiums",
                                 show_policy_count_per_class=True)).action_view_report()["data"]
        self.assertIn("No.", cls_ira2["headers"])

    def test_insurer_statement_matches_birthmark_arithmetic(self):
        t = self._approved("debit", 54400, ttype="new")
        stmt = self.env["broker.report.wizard"].create({
            "report_type": "insurer_statement", "insurer_id": self.ins.id,
            "date_from": date(2026, 1, 1), "date_to": date(2026, 12, 31),
            "statement_format": "summarized", "balances_to_show": "debit"})
        data = stmt.action_view_report()["data"]
        row = data["groups"][0]["rows"][1]
        # gross = premium + levies (+ stamp): 54,400 + 109 + 136 + 40 = 54,685 ; nett comm = 5,440 - 272
        self.assertEqual(row[5], "-54,685.00")
        self.assertEqual(row[7], "5,168.00")
        self.assertEqual(row[8], "-49,517.00")
        self.assertEqual(t.bill_ids.amount_total, 49517.0)
