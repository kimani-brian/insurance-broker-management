from datetime import timedelta

from odoo import fields, models


class BrokerDashboard(models.TransientModel):
    _name = "broker.dashboard"
    _description = "Dashboard"

    name = fields.Char(default="Dashboard", readonly=True)
    currency_id = fields.Many2one(
        "res.currency", default=lambda self: self.env.company.currency_id
    )

    pending_approvals_count = fields.Integer(compute="_compute_counts")
    renewals_30d_count = fields.Integer(compute="_compute_counts")
    unallocated_receipts_count = fields.Integer(compute="_compute_counts")
    kyc_low_count = fields.Integer(compute="_compute_counts")

    open_debit_total = fields.Monetary(
        string="Outstanding Premiums", compute="_compute_counts",
        currency_field="currency_id",
    )
    unallocated_total = fields.Monetary(
        string="Unallocated Receipts", compute="_compute_counts",
        currency_field="currency_id",
    )
    receipts_month_total = fields.Monetary(
        string="Collected This Month", compute="_compute_counts",
        currency_field="currency_id",
    )
    commissions_month_total = fields.Monetary(
        string="Commissions This Month", compute="_compute_counts",
        currency_field="currency_id",
    )
    latest_txn_ids = fields.Many2many(
        "broker.transaction", string="Latest Transactions",
        compute="_compute_counts", readonly=True,
    )

    def _compute_counts(self):
        Partner = self.env["res.partner"]
        Txn = self.env["broker.transaction"]
        Policy = self.env["broker.policy"]
        Receipt = self.env["broker.receipt"]
        Move = self.env["account.move"]
        Comm = self.env["broker.commission.line"]

        today = fields.Date.today()
        month_start = today.replace(day=1)
        horizon = today + timedelta(days=30)
        live_states = ("passed", "approved")

        for rec in self:
            pending = Txn.search_count([("state", "=", "passed")])
            unallocated = Receipt.search([
                ("state", "in", live_states), ("unallocated", ">", 0),
            ])
            month_receipts = Receipt.search([
                ("state", "in", live_states),
                ("date", ">=", month_start), ("date", "<=", today),
            ])
            open_debits = Move.search([
                ("move_type", "=", "out_invoice"), ("state", "=", "posted"),
                ("payment_state", "in", ("not_paid", "partial")),
            ])
            month_commissions = Comm.search([
                ("trans_date", ">=", month_start), ("trans_date", "<=", today),
            ])

            rec.pending_approvals_count = pending
            rec.unallocated_receipts_count = len(unallocated)
            rec.unallocated_total = sum(unallocated.mapped("unallocated"))
            rec.kyc_low_count = Partner.search_count([
                ("is_broker_client", "=", True), ("kyc_percent", "<", 80),
            ])
            rec.renewals_30d_count = Policy.search_count([
                ("policy_status", "=", "current"),
                ("renewal_date", ">=", today), ("renewal_date", "<=", horizon),
            ])
            rec.open_debit_total = sum(open_debits.mapped("amount_residual"))
            rec.receipts_month_total = sum(month_receipts.mapped("amount"))
            rec.commissions_month_total = sum(
                month_commissions.mapped("total_income")
            )
            rec.latest_txn_ids = Txn.search(
                [("state", "!=", "cancelled")], limit=8,
                order="trans_date desc, id desc",
            )
