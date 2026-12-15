from odoo import _, fields, models
from odoo.exceptions import UserError


class BrokerCommissionInvoiceWizard(models.TransientModel):
    _name = "broker.commission.invoice.wizard"
    _description = "Commission Invoice (to Insurer)"

    insurer_id = fields.Many2one(
        "res.partner", string="Insurer", required=True,
        domain=[("is_insurer", "=", True)],
    )
    date_from = fields.Date(string="Date From", default=lambda s: fields.Date.today().replace(day=1))
    date_to = fields.Date(string="Date To", default=fields.Date.today)

    def action_create_invoice(self):
        self.ensure_one()
        lines = self.env["broker.commission.line"].search([
            ("insurer_id", "=", self.insurer_id.id),
            ("state", "=", "booked"),
            ("invoice_id", "=", False),
            ("commission_amount", ">", 0),
            ("transaction_id.trans_date", ">=", self.date_from),
            ("transaction_id.trans_date", "<=", self.date_to),
        ], order="id asc")
        if not lines:
            raise UserError(_("No booked commission lines found for this insurer/period."))
        company = self.env.company
        income = company._broker_require("broker_commission_account_id")
        wht_acc = company._broker_require("broker_wht_account_id")
        journal = company._broker_require("broker_commission_journal_id")
        move_lines = []
        for cl in lines:
            txn = cl.transaction_id
            move_lines.append((0, 0, {
                "name": (
                    f"Commission on {txn.ref_no} - {txn.client_id.name} "
                    f"({txn.policy_class_id.name}) @ {cl.rate_percent:g}%"
                ),
                "quantity": 1.0,
                "price_unit": cl.commission_amount,
                "account_id": income.id,
                "tax_ids": [(6, 0, [])],
            }))
        total_wht = sum(lines.mapped("wht_amount"))
        if total_wht:
            move_lines.append((0, 0, {
                "name": "Less: Withholding Tax on commission",
                "quantity": 1.0,
                "price_unit": -total_wht,
                "account_id": wht_acc.id,
                "tax_ids": [(6, 0, [])],
            }))
        move = self.env["account.move"].sudo().create({
            "move_type": "out_invoice",
            "partner_id": self.insurer_id.id,
            "journal_id": journal.id,
            "invoice_date": self.date_to or fields.Date.today(),
            "ref": f"Commission {self.insurer_id.name}",
            "invoice_line_ids": move_lines,
        })
        move.action_post()
        lines.write({"invoice_id": move.id, "state": "invoiced"})
        return {
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "res_id": move.id,
            "view_mode": "form",
            "target": "current",
        }
