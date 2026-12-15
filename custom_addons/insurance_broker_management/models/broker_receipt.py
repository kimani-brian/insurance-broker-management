from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .broker_accounting import check_maker_checker, reconcile_exact


class AccountPaymentBroker(models.Model):
    _inherit = "account.payment"

    broker_receipt_id = fields.Many2one(
        "broker.receipt", string="Broker Receipt", ondelete="set null", index=True
    )
    broker_payment_id = fields.Many2one(
        "broker.payment", string="Broker Payment", ondelete="set null", index=True
    )
    broker_schedule_id = fields.Many2one(
        "broker.remittance.schedule", string="Remittance Schedule",
        ondelete="set null", index=True,
    )


class BrokerReceipt(models.Model):
    _name = "broker.receipt"
    _description = "Premium/Other Receipt"
    _order = "id desc"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(
        string="Receipt Number", readonly=True, copy=False,
        default=lambda self: self.env["ir.sequence"].next_by_code("broker.receipt"),
    )
    receipt_type = fields.Selection(
        [
            ("client", "From a Client"),
            ("commission", "Commission"),
            ("insurer", "From an Insurer"),
            ("excess", "Excess Receipt"),
            ("fund", "Fund Receipt"),
            ("other", "Other Receipts"),
        ],
        string="Receipt Type", default="client", required=True,
    )
    partner_id = fields.Many2one(
        "res.partner", string="Client / Source", required=True
    )
    branch_id = fields.Many2one("broker.branch", string="Branch")
    date = fields.Date(string="Date", default=fields.Date.today, required=True)
    narration = fields.Text(string="Narration/Description")
    amount = fields.Monetary(string="Amount", currency_field="currency_id", required=True)
    exch_rate = fields.Float(string="Exch. Rate", default=1.0)
    amount_words = fields.Char(
        string="Amount In Words", compute="_compute_amount_words", store=True
    )
    payment_mode_id = fields.Many2one(
        "broker.payment.mode", string="Payment Mode", ondelete="restrict"
    )
    mode_ref = fields.Char(string="Cash/ChqNo./Mpesa/EFT Code")
    institution = fields.Char(string="Name of Institution e.g. Bank")
    journal_id = fields.Many2one(
        "account.journal", string="GL/Bank Account (Journal)",
        domain=[("type", "in", ("bank", "cash"))], required=True,
        default=lambda self: self.env.company.broker_premium_journal_id,
    )
    currency_id = fields.Many2one(
        "res.currency", string="Currency",
        default=lambda self: self.env.company.currency_id, required=True,
    )
    state = fields.Selection(
        [("draft", "Draft"), ("passed", "Passed"), ("approved", "Approved"),
         ("cancelled", "Cancelled")],
        string="Status", default="draft", required=True, index=True,
    )
    passed_by = fields.Many2one("res.users", string="Passed By", readonly=True,
                                default=lambda self: self.env.user)
    approved_by = fields.Many2one("res.users", string="Approved By", readonly=True)
    payment_id = fields.Many2one("account.payment", string="Payment", readonly=True,
                                 ondelete="set null")
    allocation_ids = fields.One2many(
        "broker.allocation", "receipt_id", string="Allocations"
    )
    show_balance = fields.Boolean(string="Show Current Account Balance")
    show_allocation = fields.Boolean(string="Show Allocation Breakdown", default=True)
    client_code = fields.Char(related="partner_id.broker_client_code", string="ClientID")
    client_balance = fields.Monetary(
        related="partner_id.credit", string="Current Account Balance",
        currency_field="currency_id")
    allocated_total = fields.Monetary(
        string="Allocated", currency_field="currency_id",
        compute="_compute_allocated", store=True,
    )
    unallocated = fields.Monetary(
        string="Unallocated", currency_field="currency_id",
        compute="_compute_allocated", store=True,
    )

    @api.onchange("receipt_type")
    def _onchange_receipt_type(self):
        company = self.env.company
        premium = self.receipt_type in ("client", "excess")
        self.journal_id = company.broker_premium_journal_id if premium else company.broker_main_journal_id

    @api.depends("amount")
    def _compute_amount_words(self):
        for rec in self:
            try:
                rec.amount_words = rec.currency_id.amount_to_text(rec.amount)
            except Exception:
                rec.amount_words = ""

    @api.depends("allocation_ids.allocated_amount", "amount", "state")
    def _compute_allocated(self):
        for rec in self:
            rec.allocated_total = sum(rec.allocation_ids.mapped("allocated_amount"))
            rec.unallocated = rec.amount - rec.allocated_total

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("journal_id"):
                premium_types = ("client", "excess")
                code = "NCBAP" if vals.get("receipt_type", "client") in premium_types else "NCBAM"
                journal = self.env["account.journal"].search(
                    [("code", "=", code), ("company_id", "=", self.env.company.id)], limit=1
                )
                if journal:
                    vals["journal_id"] = journal.id
                else:
                    vals["journal_id"] = self.env["account.journal"].search(
                        [("type", "in", ("bank", "cash")),
                         ("company_id", "=", self.env.company.id)], limit=1
                    ).id or False
        return super().create(vals_list)

    def _check_maker_checker(self):
        self.ensure_one()
        check_maker_checker(self, _("receipt"))

    def action_mark_passed(self):
        for rec in self:
            if rec.state != "draft":
                raise UserError(_("Only draft receipts can be passed."))
            rec.passed_by = self.env.user
            rec.state = "passed"
        return True

    def _is_payable_side(self):
        """Insurer refunds, and commission paid by an insurer that retains commission
        on remittance, sit on the insurer's payable ledger (they show on its statement)."""
        self.ensure_one()
        return self.receipt_type == "insurer" or (
            self.receipt_type == "commission"
            and self.partner_id.broker_commission_mode != "invoiced")

    def _allocation_account_type(self):
        self.ensure_one()
        return "liability_payable" if self._is_payable_side() else "asset_receivable"

    def _allocation_candidates(self, partner):
        self.ensure_one()
        return self.env["account.move.line"].sudo().search([
            ("partner_id", "=", partner.id),
            ("parent_state", "=", "posted"),
            ("reconciled", "=", False),
            ("account_id.account_type", "=", self._allocation_account_type()),
            ("amount_residual", ">", 0),
        ], order="date asc, id asc")

    def _counterpart_line(self):
        self.ensure_one()
        return self.payment_id.sudo().move_id.line_ids.filtered(
            lambda l: l.account_id.account_type in ("asset_receivable", "liability_payable")
        )[:1]

    def action_allocate(self):
        self.ensure_one()
        if self.state in ("cancelled",):
            raise UserError(_("Cancelled receipts cannot be allocated."))
        done = sum(self.allocation_ids.filtered("reconciled").mapped("allocated_amount"))
        wizard = self.env["broker.allocate.wizard"].create({
            "receipt_id": self.id, "partner_id": self.partner_id.id,
            "amount": self.amount - done,
        })
        return wizard.action_load_transactions()

    def _set_allocations(self, pairs):
        """pairs: [(account.move.line, amount)] - replaces un-reconciled allocations."""
        self.ensure_one()
        self.allocation_ids.filtered(lambda a: not a.reconciled).unlink()
        for line, amount in pairs:
            self.env["broker.allocation"].create({
                "receipt_id": self.id, "line_id": line.id, "allocated_amount": amount,
            })
        if self.state == "approved":
            self._reconcile_allocations()

    def _reconcile_allocations(self):
        self.ensure_one()
        pay_line = self._counterpart_line()
        for alloc in self.allocation_ids.filtered(lambda a: not a.reconciled):
            reconcile_exact(self.sudo().env, pay_line.sudo(), alloc.line_id.sudo(), alloc.allocated_amount)
            alloc.reconciled = True
        return True

    def action_approve(self):
        for rec in self:
            if rec.state == "approved":
                raise UserError(_("Receipt is already approved."))
            if rec.state != "passed":
                raise UserError(_("Pass the receipt first (maker), then approve (checker)."))
            rec._check_maker_checker()
            if rec.amount <= 0:
                raise UserError(_("Receipt amount must be positive."))
            if rec.allocation_ids and rec.currency_id.compare_amounts(
                    rec.allocated_total, rec.amount) > 0:
                raise UserError(_("Allocated total exceeds receipt amount."))
            if rec.receipt_type in ("client", "excess"):
                premium = self.env.company.broker_premium_journal_id
                if premium and rec.journal_id != premium and not self.env.user.has_group(
                        "insurance_broker_management.group_broker_manager"):
                    raise UserError(_(
                        "Client premium must be banked in the Premium account (%s) - "
                        "statutory premium/operations separation.") % premium.name)
            if not rec.payment_id:
                narr = rec.narration or ""
                memo = " ".join(filter(None, [
                    rec.name, narr,
                    f"THROUGH {rec.payment_mode_id.name}" if rec.payment_mode_id else "",
                    f"REF NO. {rec.mode_ref}" if rec.mode_ref else "",
                    f"PAID ON {rec.date.strftime('%d/%m/%Y')}",
                ]))
                payment = self.env["account.payment"].sudo().create({
                    "payment_type": "inbound",
                    "partner_type": "supplier" if rec._is_payable_side() else "customer",
                    "partner_id": rec.partner_id.id,
                    "amount": rec.amount,
                    "currency_id": rec.currency_id.id,
                    "journal_id": rec.journal_id.id,
                    "date": rec.date,
                    "memo": memo,
                    "broker_receipt_id": rec.id,
                })
                rec.payment_id = payment.id
                if payment.state == "draft":
                    payment.action_post()
            rec.approved_by = self.env.user
            rec.state = "approved"
            rec._reconcile_allocations()
            rec.message_post(body=_("Receipt %s approved by %s.") % (rec.name, self.env.user.name))
        return True

    def action_cancel(self):
        for rec in self:
            if rec.state == "approved":
                lines = rec.payment_id.sudo().move_id.line_ids
                lines.remove_move_reconcile()
                rec.payment_id.sudo().action_draft()
                rec.payment_id.sudo().action_cancel()
                rec.allocation_ids.write({"reconciled": False})
            rec.state = "cancelled"
        return True

    def action_preview(self):
        self.ensure_one()
        return self.env.ref("insurance_broker_management.broker_report_receipt").report_action(self)

    def action_send_sms(self):
        self.ensure_one()
        if not self.partner_id.phone:
            raise UserError(_("Partner has no mobile/phone number for SMS."))
        return {
            "type": "ir.actions.act_window",
            "res_model": "sms.composer",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_partner_ids": self.partner_id.ids,
                "default_body": _(
                    "%(company)s: Receipt %(name)s of %(amount)s received. Thank you."
                ) % {"company": self.env.company.name, "name": self.name or "", "amount": self.amount},
            },
        }

    def action_email_receipt(self):
        self.ensure_one()
        template = self.env.ref(
            "insurance_broker_management.broker_mail_template_receipt"
        )
        return {
            "type": "ir.actions.act_window",
            "res_model": "mail.compose.message",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_template_id": template.id,
                "default_res_id": self.id,
                "default_model": "broker.receipt",
                "default_composition_mode": "comment",
            },
        }


