from datetime import timedelta

from odoo import fields, models


class BrokerDashboard(models.TransientModel):
    _name = "broker.dashboard"
    _description = "Insurance Broker Dashboard"

    name = fields.Char(default="Dashboard", readonly=True)
    kyc_low_count = fields.Integer(compute="_compute_counts")
    pending_approvals_count = fields.Integer(compute="_compute_counts")
    renewals_30d_count = fields.Integer(compute="_compute_counts")
    unallocated_receipts_count = fields.Integer(compute="_compute_counts")
    open_debit_total = fields.Monetary(compute="_compute_counts",
                                       currency_field="currency_id")
    commissions_booked_total = fields.Monetary(compute="_compute_counts",
                                               currency_field="currency_id")
    currency_id = fields.Many2one(
        "res.currency", default=lambda self: self.env.company.currency_id
    )

    def _compute_counts(self):
        Partner = self.env["res.partner"]
        Txn = self.env["broker.transaction"]
        Policy = self.env["broker.policy"]
        Receipt = self.env["broker.receipt"]
        Move = self.env["account.move"]
        Comm = self.env["broker.commission.line"]
        today = fields.Date.today()
        horizon = today + timedelta(days=30)
        for rec in self:
            rec.kyc_low_count = Partner.search_count([
                ("is_broker_client", "=", True), ("kyc_percent", "<", 80),
            ])
            rec.pending_approvals_count = Txn.search_count([("state", "=", "passed")])
            rec.renewals_30d_count = Policy.search_count([
                ("policy_status", "=", "current"),
                ("renewal_date", ">=", today), ("renewal_date", "<=", horizon),
            ])
            rec.unallocated_receipts_count = Receipt.search_count([
                ("state", "=", "passed"), ("unallocated", ">", 0),
            ])
            rec.open_debit_total = sum(Move.search([
                ("move_type", "=", "out_invoice"), ("state", "=", "posted"),
                ("payment_state", "in", ("not_paid", "partial")),
            ]).mapped("amount_residual"))
            rec.commissions_booked_total = sum(Comm.search([]).mapped("total_income"))


class BrokerComingSoon(models.TransientModel):
    _name = "broker.coming.soon"
    _description = "Module Placeholder (discovery pending)"

    message = fields.Text(
        default="This Birthmark module was not demonstrated in the review "
                "recording. It becomes a real screen only after discovery "
                "(PRD §16 open questions)."
    )
