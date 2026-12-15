from odoo import _, api, fields, models
from odoo.exceptions import UserError


class BrokerPrintingWizard(models.TransientModel):
    _name = "broker.printing.wizard"
    _description = "Printing Options (Birthmark Printing Options)"

    transaction_id = fields.Many2one(
        "broker.transaction", string="Policy Transaction", required=True,
        ondelete="cascade",
    )
    report_type = fields.Selection(
        [
            ("debit_note", "Debit Note"),
            ("risk_note", "Risk Note"),
            ("invoice", "Invoice"),
        ],
        string="Report To Print", default="risk_note", required=True,
    )
    copy_type = fields.Selection(
        [("client", "Client's Copy"), ("file", "File Copy")],
        string="Copies", default="client",
    )
    show_copy_name = fields.Boolean(string="Show Copy Name", default=True)

    show_premium_breakdown = fields.Boolean(string="Show Premium Breakdown", default=True)
    show_basic_breakdown = fields.Boolean(string="Show Basic Premium Breakdown", default=True)
    show_net_payable = fields.Boolean(string="Show Net Payable Amount")
    show_rate_used = fields.Boolean(string="Show Premium Rate Used")

    insured_items_display = fields.Selection(
        [("show", "Show Insured Items"), ("hide", "Hide Insured Items")],
        string="Insured Items", default="show",
    )
    show_item_subtotals = fields.Boolean(
        string="Show Sub-Totals for the Insured Items", default=True
    )
    show_total_sum_insured = fields.Boolean(
        string="Show Total Sum Insured for the Insured Items", default=True
    )

    show_terms = fields.Selection(
        [
            ("show", "Show Policy Terms on Main Report"),
            ("hide", "Do Not Show Policy Terms"),
        ],
        string="Policy Terms (Limits, Clauses Etc.)", default="show",
    )

    @api.onchange("report_type")
    def _onchange_report_type(self):
        if self.report_type == "invoice":
            self.show_terms = "hide"
            self.show_copy_name = True
            self.show_net_payable = False
        elif self.report_type == "risk_note":
            self.show_premium_breakdown = True
        else:
            self.show_copy_name = False

    def _options(self):
        self.ensure_one()
        return {
            "report_type": self.report_type,
            "copy_type": self.copy_type,
            "show_copy_name": self.show_copy_name,
            "show_premium_breakdown": self.show_premium_breakdown,
            "show_basic_breakdown": self.show_basic_breakdown,
            "show_net_payable": self.show_net_payable,
            "show_rate_used": self.show_rate_used,
            "insured_items_display": self.insured_items_display,
            "show_item_subtotals": self.show_item_subtotals,
            "show_total_sum_insured": self.show_total_sum_insured,
            "show_terms": self.show_terms,
        }

    def _report_action(self, **extra):
        self.ensure_one()
        options = self._options()
        options.update(extra)
        return {
            "type": "ir.actions.report",
            "report_name": "insurance_broker_management.report_broker_document",
            "report_type": "qweb-pdf",
            "data": {"options": options, "transaction_id": self.transaction_id.id},
            "context": {
                "active_model": "broker.transaction",
                "active_ids": [self.transaction_id.id],
            },
        }

    def action_preview(self):
        return self._report_action()

    def action_preview_items_only(self):
        return self._report_action(items_only=True)

    def action_preview_terms_only(self):
        return self._report_action(terms_only=True)

    def action_send_debit_note_email(self):
        self.ensure_one()
        move = self.transaction_id.move_id
        if not move:
            raise UserError(_("Approve the transaction first to generate the debit note."))
        template = self.env.ref(
            "insurance_broker_management.broker_mail_template_debit_note"
        )
        return {
            "type": "ir.actions.act_window",
            "res_model": "mail.compose.message",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_template_id": template.id,
                "default_res_id": move.id,
                "default_model": "account.move",
                "default_composition_mode": "comment",
            },
        }
