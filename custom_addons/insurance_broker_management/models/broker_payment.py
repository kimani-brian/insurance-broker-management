from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .broker_accounting import check_maker_checker, reconcile_exact
from .premium_service import _whole as _whole_dec


def _whole(value):
    return float(_whole_dec(value))


class BrokerPayment(models.Model):
    _name = "broker.payment"
    _description = "Broker Payment / Voucher"
    _order = "id desc"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(
        string="Payment Number", readonly=True, copy=False,
        default=lambda self: self.env["ir.sequence"].next_by_code("broker.payment"),
    )
    payee_type = fields.Selection(
        [
            ("client", "Pay Client"),
            ("agent", "Pay Agent"),
            ("insurer", "Pay Insurer"),
            ("direct", "Direct Payment"),
            ("fund", "Pay Fund"),
            ("supplier", "Pay Supplier"),
            ("other", "Other Payments"),
        ],
        string="Payment Type", default="insurer", required=True,
    )
    partner_id = fields.Many2one(
        "res.partner", string="Client / Payee", required=True,
        help="Pay Client/Direct: the client. Pay Insurer: the insurer. Otherwise the payee.")
    client_code = fields.Char(related="partner_id.broker_client_code", string="ClientID")
    insurer_id = fields.Many2one(
        "res.partner", string="Insurer",
        domain=[("is_insurer", "=", True)], ondelete="set null",
    )
    branch_id = fields.Many2one("broker.branch", string="Branch")
    date = fields.Date(string="Date", default=fields.Date.today, required=True)
    schedule_id = fields.Many2one("broker.remittance.schedule", string="Schedule No",
                                  readonly=True, ondelete="set null")
    narration = fields.Text(string="Narration/Description")
    insurer_receipt_no = fields.Char(string="Insurer Receipt No.")
    insurer_receipt_date = fields.Date(string="Insurer Receipt Date")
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
    payee_name = fields.Char(string="Payee (Name To Appear on Cheque)")
    journal_id = fields.Many2one(
        "account.journal", string="GL/Bank Account (Journal)",
        domain=[("type", "in", ("bank", "cash"))],
        default=lambda self: self.env.company.broker_premium_journal_id,
    )
    show_received_by = fields.Boolean(
        string="Show 'Received By' Options on Payment Voucher"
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
                                 ondelete="set null", copy=False)
    move_id = fields.Many2one("account.move", string="Direct Payment Entry", readonly=True,
                              ondelete="set null", copy=False)
    allocation_ids = fields.One2many("broker.allocation", "payment_id", string="Allocations")
    allocated_total = fields.Monetary(
        currency_field="currency_id", compute="_compute_allocated", store=True,
        string="Allocated")
    unallocated = fields.Monetary(
        currency_field="currency_id", compute="_compute_allocated", store=True,
        string="Unallocated")

    @api.depends("amount")
    def _compute_amount_words(self):
        for rec in self:
            try:
                rec.amount_words = rec.currency_id.amount_to_text(rec.amount)
            except Exception:
                rec.amount_words = ""

    @api.depends("allocation_ids.allocated_amount", "amount")
    def _compute_allocated(self):
        for rec in self:
            rec.allocated_total = sum(rec.allocation_ids.mapped("allocated_amount"))
            rec.unallocated = rec.amount - rec.allocated_total

    @api.onchange("payee_type")
    def _onchange_payee_type(self):
        company = self.env.company
        if self.payee_type == "direct":
            self.journal_id = False
        elif self.payee_type in ("insurer", "client"):
            self.journal_id = company.broker_premium_journal_id
        else:
            self.journal_id = company.broker_main_journal_id

    @api.onchange("payee_type", "partner_id")
    def _onchange_payee(self):
        if self.partner_id and not self.payee_name:
            self.payee_name = self.partner_id.name
        if self.payee_type == "insurer" and self.partner_id.is_insurer:
            self.insurer_id = self.partner_id

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("payee_name") and vals.get("partner_id"):
                vals["payee_name"] = self.env["res.partner"].browse(
                    vals["partner_id"]
                ).name
            if not vals.get("journal_id") and vals.get("payee_type") != "direct":
                company = self.env.company
                journal = (company.broker_premium_journal_id
                           if vals.get("payee_type") in ("insurer", "client")
                           else company.broker_main_journal_id)
                if journal:
                    vals["journal_id"] = journal.id
        return super().create(vals_list)

    @api.constrains("payee_type", "insurer_id", "journal_id")
    def _check_type_requirements(self):
        for rec in self:
            if rec.payee_type == "direct" and not rec.insurer_id:
                raise UserError(_("A direct payment needs the insurer that received the money."))
            if rec.payee_type != "direct" and not rec.journal_id:
                raise UserError(_("Select the bank/cash GL account the money is paid from."))

    def action_mark_passed(self):
        for rec in self:
            if rec.state != "draft":
                raise UserError(_("Only draft payments can be passed."))
            rec.passed_by = self.env.user
            rec.state = "passed"
        return True

    # --- allocation -----------------------------------------------------
    def _allocation_candidates(self, partner):
        self.ensure_one()
        domain = [
            ("partner_id", "=", partner.id),
            ("parent_state", "=", "posted"),
            ("reconciled", "=", False),
        ]
        if self.payee_type == "direct":
            domain += [("account_id.account_type", "=", "asset_receivable"),
                       ("amount_residual", ">", 0)]
        elif self.payee_type == "client":
            domain += [("account_id.account_type", "=", "asset_receivable"),
                       ("amount_residual", "<", 0)]
        else:
            domain += [("account_id.account_type", "=", "liability_payable"),
                       ("amount_residual", "<", 0)]
        return self.env["account.move.line"].sudo().search(domain, order="date asc, id asc")

    def action_allocate(self):
        self.ensure_one()
        if self.state == "cancelled":
            raise UserError(_("Cancelled payments cannot be allocated."))
        done = sum(self.allocation_ids.filtered("reconciled").mapped("allocated_amount"))
        wizard = self.env["broker.allocate.wizard"].create({
            "payment_id": self.id, "partner_id": self.partner_id.id,
            "amount": self.amount - done,
        })
        return wizard.action_load_transactions()

    def _set_allocations(self, pairs):
        self.ensure_one()
        self.allocation_ids.filtered(lambda a: not a.reconciled).unlink()
        for line, amount in pairs:
            self.env["broker.allocation"].create({
                "payment_id": self.id, "line_id": line.id, "allocated_amount": amount,
            })
        if self.state == "approved":
            self._reconcile_allocations()

    def _counterpart_line(self):
        self.ensure_one()
        move = (self.move_id if self.payee_type == "direct" else self.payment_id).sudo()
        move = move if self.payee_type == "direct" else move.move_id
        wanted = "asset_receivable" if self.payee_type in ("direct", "client") else "liability_payable"
        return move.line_ids.filtered(lambda l: l.account_id.account_type == wanted)[:1]

    def _reconcile_allocations(self):
        self.ensure_one()
        pay_line = self._counterpart_line()
        for alloc in self.allocation_ids.filtered(lambda a: not a.reconciled):
            reconcile_exact(self.sudo().env, pay_line.sudo(), alloc.line_id.sudo(), alloc.allocated_amount)
            alloc.reconciled = True
            if self.payee_type == "direct":
                self._reconcile_insurer_side(alloc)
        return True

    def _reconcile_insurer_side(self, alloc):
        """Client paid the insurer directly: settle the insurer debit note too."""
        txn = alloc.line_id.move_id.broker_transaction_id
        if not txn:
            return
        entry_line = self.move_id.sudo().line_ids.filtered(
            lambda l: l.account_id.account_type == "liability_payable")[:1]
        remaining = alloc.allocated_amount
        for bill in txn.sudo().bill_ids.filtered(
                lambda b: b.partner_id == self.insurer_id and b.state == "posted"):
            bill_line = bill.line_ids.filtered(
                lambda l: l.account_id.account_type == "liability_payable" and not l.reconciled)
            if not bill_line or remaining <= 0:
                continue
            take = min(remaining, abs(bill_line.amount_residual), abs(entry_line.amount_residual))
            if take > 0:
                reconcile_exact(self.sudo().env, entry_line.sudo(), bill_line.sudo(), take)
                remaining -= take

    # --- approval ---------------------------------------------------------
    def _direct_entry_vals(self):
        self.ensure_one()
        company = self.env.company
        journal = self.env["account.journal"].search(
            [("type", "=", "general"), ("company_id", "=", company.id)], limit=1)
        insurer = self.insurer_id.with_company(company)
        client = self.partner_id.with_company(company)
        ref = " ".join(filter(None, [
            self.name, "DIRECT PAYMENT TO", insurer.name, self.narration or "",
            f"INSURER RCPT NO. {self.insurer_receipt_no}" if self.insurer_receipt_no else "",
            f"DATED {self.insurer_receipt_date.strftime('%d/%m/%Y')}" if self.insurer_receipt_date else "",
        ]))
        return {
            "move_type": "entry", "journal_id": journal.id, "date": self.date, "ref": ref,
            "line_ids": [
                (0, 0, {"name": ref, "partner_id": insurer.id,
                        "account_id": insurer.property_account_payable_id.id,
                        "debit": self.amount, "credit": 0.0}),
                (0, 0, {"name": ref, "partner_id": client.id,
                        "account_id": client.property_account_receivable_id.id,
                        "debit": 0.0, "credit": self.amount}),
            ],
        }

    def action_approve(self):
        for rec in self:
            if rec.state == "approved":
                raise UserError(_("Payment is already approved."))
            if rec.state != "passed":
                raise UserError(_("Pass the payment first (maker), then approve (checker)."))
            check_maker_checker(rec, _("payment"))
            if rec.amount <= 0:
                raise UserError(_("Payment amount must be positive."))
            if rec.payee_type == "direct":
                if not rec.move_id:
                    move = self.env["account.move"].sudo().create(rec.sudo()._direct_entry_vals())
                    move.action_post()
                    rec.move_id = move.id
            elif not rec.payment_id:
                memo = " ".join(filter(None, [
                    rec.name, rec.narration or "",
                    f"THROUGH {rec.payment_mode_id.name}" if rec.payment_mode_id else "",
                    f"REF {rec.mode_ref}" if rec.mode_ref else "",
                ]))
                payment = self.env["account.payment"].sudo().create({
                    "payment_type": "outbound",
                    "partner_type": "customer" if rec.payee_type == "client" else "supplier",
                    "partner_id": rec.partner_id.id,
                    "amount": rec.amount,
                    "currency_id": rec.currency_id.id,
                    "journal_id": rec.journal_id.id,
                    "date": rec.date,
                    "memo": memo,
                    "broker_payment_id": rec.id,
                })
                rec.payment_id = payment.id
                if payment.state == "draft":
                    payment.action_post()
            rec.approved_by = self.env.user
            rec.state = "approved"
            rec._reconcile_allocations()
            rec.message_post(body=_("Payment %s approved by %s.") % (rec.name, self.env.user.name))
        return True

    def action_cancel(self):
        for rec in self:
            if rec.state == "approved":
                if rec.move_id:
                    rec.move_id.sudo().line_ids.remove_move_reconcile()
                    rec.move_id.sudo().button_draft()
                    rec.move_id.sudo().button_cancel()
                if rec.payment_id:
                    rec.payment_id.sudo().move_id.line_ids.remove_move_reconcile()
                    rec.payment_id.sudo().action_draft()
                    rec.payment_id.sudo().action_cancel()
                rec.allocation_ids.write({"reconciled": False})
            rec.state = "cancelled"
        return True

    def action_print_voucher(self):
        self.ensure_one()
        return self.env.ref(
            "insurance_broker_management.broker_report_payment_voucher"
        ).report_action(self)


class BrokerCommissionLine(models.Model):
    _name = "broker.commission.line"
    _description = "Booked Business Commission"
    _order = "id desc"
    _rec_name = "transaction_id"

    transaction_id = fields.Many2one(
        "broker.transaction", string="Transaction", required=True, ondelete="cascade"
    )
    policy_id = fields.Many2one(related="transaction_id.policy_id", readonly=True)
    insurer_id = fields.Many2one("res.partner", string="Insurer", readonly=True)
    premium_base = fields.Monetary(string="Basic Premium (Share)",
                                   currency_field="currency_id")
    rate_percent = fields.Float(string="Rate %")
    commission_amount = fields.Monetary(string="Commission", currency_field="currency_id")
    wht_amount = fields.Monetary(string="Withholding Tax (5%)", currency_field="currency_id")
    net_commission = fields.Monetary(string="Net Commission", currency_field="currency_id")
    admin_fees = fields.Monetary(string="Admin Fees", currency_field="currency_id")
    others = fields.Monetary(string="Others", currency_field="currency_id")
    total_income = fields.Monetary(
        string="Total Income", currency_field="currency_id",
        compute="_compute_total_income", store=True,
    )
    currency_id = fields.Many2one(
        "res.currency", related="transaction_id.currency_id", readonly=True
    )
    state = fields.Selection(
        [("booked", "Booked (to invoice)"), ("invoiced", "Invoiced"),
         ("retained", "Retained from premium"), ("received", "Received")],
        default="booked", required=True,
    )
    invoice_id = fields.Many2one(
        "account.move", string="Commission Invoice", readonly=True, ondelete="set null"
    )
    invoice_payment_state = fields.Selection(
        related="invoice_id.payment_state", string="Invoice Payment")
    insurer_commission_mode = fields.Selection(
        related="insurer_id.broker_commission_mode", string="Settlement")
    trans_date = fields.Date(related="transaction_id.trans_date", store=True)
    branch_id = fields.Many2one(related="transaction_id.branch_id", store=True)

    @api.depends("net_commission", "admin_fees", "others")
    def _compute_total_income(self):
        for rec in self:
            rec.total_income = rec.net_commission + rec.admin_fees + rec.others


class BrokerRemittanceSchedule(models.Model):
    _name = "broker.remittance.schedule"
    _description = "Premium Remittance Clearing Schedule"
    _order = "id desc"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(
        string="Schedule No", readonly=True, copy=False,
        default=lambda self: self.env["ir.sequence"].next_by_code("broker.remittance"),
    )
    insurer_id = fields.Many2one(
        "res.partner", string="Insurer", required=True,
        domain=[("is_insurer", "=", True)], ondelete="restrict",
    )
    date = fields.Date(string="Date", default=fields.Date.today, required=True)
    state = fields.Selection(
        [("draft", "Draft"), ("cleared", "Cleared")],
        string="Status", default="draft", required=True, index=True,
    )
    line_ids = fields.One2many("broker.remittance.line", "schedule_id", string="Lines")
    total_paid = fields.Monetary(compute="_compute_totals", store=True,
                                 currency_field="currency_id", string="Premiums Paid by Clients")
    total_commission = fields.Monetary(compute="_compute_totals", store=True,
                                       currency_field="currency_id", string="Commission Retained")
    total_wht = fields.Monetary(compute="_compute_totals", store=True,
                                currency_field="currency_id", string="Withholding Tax (remitted)")
    total_remit = fields.Monetary(compute="_compute_totals", store=True,
                                  currency_field="currency_id", string="Remit to Insurer")
    payment_ids = fields.One2many("account.payment", "broker_schedule_id",
                                  string="Remittance Payments", readonly=True)
    transfer_move_id = fields.Many2one(
        "account.move", string="Commission Transfer Entry", readonly=True)
    currency_id = fields.Many2one(
        "res.currency", string="Currency",
        default=lambda self: self.env.company.currency_id, required=True,
    )

    @api.depends("line_ids.paid_amount", "line_ids.commission_amount",
                 "line_ids.wht_amount", "line_ids.remit_amount")
    def _compute_totals(self):
        for rec in self:
            rec.total_paid = sum(rec.line_ids.mapped("paid_amount"))
            rec.total_commission = sum(rec.line_ids.mapped("commission_amount"))
            rec.total_wht = sum(rec.line_ids.mapped("wht_amount"))
            rec.total_remit = sum(rec.line_ids.mapped("remit_amount"))

    def action_load_lines(self):
        """Premiums the client has paid, not yet remitted, per insurer debit note."""
        self.ensure_one()
        if self.state != "draft":
            raise UserError(_("Lines can only be loaded on a draft schedule."))
        self.line_ids.unlink()
        bills = self.env["account.move"].sudo().search([
            ("move_type", "=", "in_invoice"),
            ("state", "=", "posted"),
            ("partner_id", "=", self.insurer_id.id),
            ("broker_transaction_id", "!=", False),
            ("amount_residual", ">", 0),
        ], order="date asc, id asc")
        vals = []
        for bill in bills:
            dn = bill.broker_transaction_id.move_id
            if not dn or dn.state != "posted" or not dn.amount_total:
                continue
            paid_fraction = (dn.amount_total - dn.amount_residual) / dn.amount_total
            due_now = bill.currency_id.round(bill.amount_total * paid_fraction) \
                - (bill.amount_total - bill.amount_residual)
            due_now = min(due_now, bill.amount_residual)
            if due_now > 0:
                vals.append((0, 0, {"bill_id": bill.id, "remit_amount": due_now}))
        self.line_ids = vals
        return True

    def action_clear(self):
        self.ensure_one()
        if self.state == "cleared":
            raise UserError(_("Schedule is already cleared."))
        if not self.line_ids:
            raise UserError(_("Load lines before clearing."))
        company = self.env.company
        premium_journal = company._broker_require("broker_premium_journal_id")
        main_journal = company._broker_require("broker_main_journal_id")
        Payment = self.env["account.payment"].sudo()
        for line in self.line_ids.sudo().filtered(lambda l: l.remit_amount > 0):
            payment = Payment.create({
                "payment_type": "outbound",
                "partner_type": "supplier",
                "partner_id": self.insurer_id.id,
                "amount": line.remit_amount,
                "journal_id": premium_journal.id,
                "date": self.date,
                "memo": f"{self.name} {line.bill_id.ref or ''} {line.client_id.name or ''}".strip(),
                "broker_schedule_id": self.id,
            })
            payment.action_post()
            pay_line = payment.move_id.line_ids.filtered(
                lambda l: l.account_id.account_type == "liability_payable")[:1]
            bill_line = line.bill_id.line_ids.filtered(
                lambda l: l.account_id.account_type == "liability_payable")[:1]
            reconcile_exact(self.sudo().env, pay_line, bill_line, line.remit_amount)
        retained = self.total_paid - self.total_remit
        if retained > 0:
            misc = self.env["account.journal"].sudo().search(
                [("type", "=", "general"), ("company_id", "=", company.id)], limit=1)
            label = f"{self.name} commission transfer Premium to Main"
            transfer = self.env["account.move"].sudo().create({
                "move_type": "entry", "journal_id": misc.id, "date": self.date,
                "ref": label,
                "line_ids": [
                    (0, 0, {"name": label, "debit": retained, "credit": 0.0,
                            "account_id": main_journal.default_account_id.id}),
                    (0, 0, {"name": label, "debit": 0.0, "credit": retained,
                            "account_id": premium_journal.default_account_id.id}),
                ],
            })
            transfer.action_post()
            self.transfer_move_id = transfer.id
        self.state = "cleared"
        self.message_post(body=_("Schedule cleared: remitted %(remit)s, commission moved to Main %(comm)s.") % {
            "remit": self.total_remit, "comm": retained})
        return True


class BrokerRemittanceLine(models.Model):
    _name = "broker.remittance.line"
    _description = "Remittance Schedule Line"

    schedule_id = fields.Many2one(
        "broker.remittance.schedule", required=True, ondelete="cascade"
    )
    bill_id = fields.Many2one(
        "account.move", string="Insurer Debit Note", required=True, ondelete="restrict"
    )
    txn_id = fields.Many2one(related="bill_id.broker_transaction_id", string="Transaction")
    dn_id = fields.Many2one(related="bill_id.broker_transaction_id.move_id", string="Client Debit Note")
    client_id = fields.Many2one(related="bill_id.broker_transaction_id.client_id", string="Client")
    remit_amount = fields.Monetary(string="Premium Remitted to Insurer",
                                   currency_field="currency_id")
    paid_amount = fields.Monetary(string="Premiums Paid by Client",
                                  currency_field="currency_id",
                                  compute="_compute_amounts", store=True)
    wht_amount = fields.Monetary(string="Withholding Tax",
                                 currency_field="currency_id",
                                 compute="_compute_amounts", store=True)
    commission_amount = fields.Monetary(string="Commission Retained",
                                        currency_field="currency_id",
                                        compute="_compute_amounts", store=True)
    currency_id = fields.Many2one(
        "res.currency", related="schedule_id.currency_id", readonly=True
    )

    @api.depends("remit_amount", "bill_id.amount_total", "bill_id.broker_transaction_id.move_id.amount_total",
                 "bill_id.broker_transaction_id.commission_wht")
    def _compute_amounts(self):
        for rec in self:
            bill = rec.bill_id
            dn = bill.broker_transaction_id.move_id
            frac = (rec.remit_amount / bill.amount_total) if bill.amount_total else 0.0
            paid = (dn.amount_total or 0.0) * frac
            rec.paid_amount = dn.currency_id.round(paid) if dn else 0.0
            wht_total = bill.line_ids.filtered(
                lambda l: l.account_id == bill.company_id.broker_wht_account_id)
            wht = sum(wht_total.mapped("price_total")) * frac
            rec.wht_amount = bill.currency_id.round(wht)
            rec.commission_amount = rec.paid_amount - rec.remit_amount
