import re
from datetime import timedelta
from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .broker_accounting import check_maker_checker
from .premium_service import _whole, _whole_up, price_premium


class BrokerTransaction(models.Model):
    _name = "broker.transaction"
    _description = "Policy Transaction"
    _order = "id desc"
    _rec_name = "ref_no"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    policy_id = fields.Many2one(
        "broker.policy", string="Policy", required=True, ondelete="restrict"
    )
    proposal_no = fields.Char(related="policy_id.proposal_no", readonly=True)
    client_id = fields.Many2one(
        "res.partner", related="policy_id.client_id", readonly=True
    )
    policy_class_id = fields.Many2one(
        "broker.policy.class", related="policy_id.policy_class_id", readonly=True
    )
    trans_date = fields.Date(string="Transaction Date", default=fields.Date.today, required=True)
    trans_type = fields.Selection(
        [("new", "NEW BUSINESS"), ("renewal", "RENEWAL BUSINESS"), ("endorsement", "ENDORSEMENT")],
        string="Transaction Type", default="new", required=True, tracking=True,
    )
    endorsement_type_id = fields.Many2one(
        "broker.endorsement.type", string="Endorsement Type", ondelete="restrict")
    is_nil = fields.Boolean(related="endorsement_type_id.is_nil", string="Nil Endorsement", store=True)
    add_to_expected_endorsements = fields.Boolean(string="Add To Expected Endorsements Tasks")
    cancels_cover = fields.Boolean(string="This Credit Note Cancels Cover")
    date_from = fields.Date(string="Date From")
    date_to = fields.Date(string="Date To")
    cover_days = fields.Integer(compute="_compute_cover_days", store=True)
    renewal_date = fields.Date(compute="_compute_cover_days", store=True)
    ref_no = fields.Char(string="Ref. No.", readonly=True, copy=False)
    insurer_ref_no = fields.Char(string="Insurer Ref. No.")
    branch_id = fields.Many2one("broker.branch", string="Branch")
    sub_agent_id = fields.Many2one("res.partner", string="Sub Agent/Group",
                                   domain=[("is_sub_agent", "=", True)])
    client_segment_id = fields.Many2one("broker.segment", string="Client Segment")
    note_type = fields.Selection(
        [("debit", "Debit Note"), ("credit", "Credit Note")],
        string="Note Type", default="debit", required=True,
    )
    calculator = fields.Selection(
        [
            ("standard", "Standard Calculator"),
            ("detailed", "Detailed Calculator"),
            ("motor_fleet", "Motor Fleet Premium Calculator"),
            ("last_expense", "Last Expense Premium Calculator"),
        ],
        string="Premium Calculator", default="standard", required=True,
    )
    invoice_notes = fields.Text(
        string="Invoice Details (bank details etc.)",
        default=lambda self: self.env.company.broker_invoice_notes,
        help="Printed on the Invoice: where the client should pay (bank details).")
    terms_format = fields.Selection(
        [("standard", "Standard Format"), ("compact", "Compact Format")],
        string="Policy Terms Format", default="standard")
    currency_id = fields.Many2one(
        "res.currency", related="policy_id.currency_id", readonly=True
    )

    # --- premium inputs (Birthmark Premium Computations boxes) ---
    charge_stamp_duty = fields.Boolean(
        string="Charge Stamp Duty", compute="_compute_charge_stamp", store=True,
        readonly=False, help="Automatic on new business; may be switched on for a renewal.")
    sum_insured = fields.Monetary(
        string="Sum Insured", currency_field="currency_id",
        compute="_compute_sum_insured", store=True, readonly=False)
    exchange_rate = fields.Float(string="Exchange Rate", default=1.0)
    rate_basis = fields.Selection(
        [("percent", "Percent"), ("permille", "Per Mille"), ("none", "No Rate")],
        string="Rate Basis", default="none", required=True)
    premium_rate = fields.Float(string="Premium Rate", digits=(10, 4))
    pro_rate = fields.Boolean(string="Pro-Rate Premium")
    annual_premium = fields.Monetary(string="Annual Premium", currency_field="currency_id")
    basic_premium = fields.Monetary(string="Basic Premium", currency_field="currency_id", default=0.0)
    other_charges = fields.Monetary(string="Other Charges", currency_field="currency_id", default=0.0)
    policy_charges = fields.Monetary(string="Policy Charges", currency_field="currency_id", default=0.0)
    broker_discount = fields.Monetary(string="Broker Discount", currency_field="currency_id", default=0.0)
    commission_rate = fields.Float(string="Commission Rate %", default=0.0)

    # --- computed totals (premium_service) ---
    training_levy = fields.Monetary(string="Training Levy", currency_field="currency_id",
                                    compute="_compute_levies", store=True, readonly=False)
    phcf = fields.Monetary(string="P.H.C.F.", currency_field="currency_id",
                           compute="_compute_levies", store=True, readonly=False)
    stamp_duty = fields.Monetary(string="Stamp Duty", currency_field="currency_id",
                                 compute="_compute_levies", store=True, readonly=False)
    due_premium = fields.Monetary(string="Due Premium", currency_field="currency_id",
                                  compute="_compute_premium_totals", store=True)
    commission_amount = fields.Monetary(string="Commission", currency_field="currency_id",
                                        compute="_compute_premium_totals", store=True)
    commission_wht = fields.Monetary(string="Commission WHT (5%)", currency_field="currency_id",
                                     compute="_compute_premium_totals", store=True)
    net_commission = fields.Monetary(string="Net Commission", currency_field="currency_id",
                                     compute="_compute_premium_totals", store=True)
    net_premium = fields.Monetary(string="Net Premium", currency_field="currency_id",
                                  compute="_compute_premium_totals", store=True)

    item_ids = fields.One2many("broker.transaction.item", "transaction_id", string="Insured Items")
    payment_plan_ids = fields.One2many(
        "broker.payment.plan", "transaction_id", string="Premium Payment Plan"
    )
    state = fields.Selection(
        [("draft", "Draft"), ("passed", "Passed"), ("approved", "Approved"), ("cancelled", "Cancelled")],
        string="Status", default="draft", required=True, index=True,
    )
    passed_by = fields.Many2one("res.users", string="Passed By", readonly=True,
                                default=lambda self: self.env.user)
    approved_by = fields.Many2one("res.users", string="Approved By", readonly=True)
    move_id = fields.Many2one("account.move", string="Debit/Credit Note", readonly=True,
                              ondelete="set null", copy=False)
    bill_ids = fields.One2many(
        "account.move", "broker_transaction_id", string="Insurer Debit Notes",
        domain=[("move_type", "in", ("in_invoice", "in_refund"))],
    )
    draft_ref = fields.Char(string="Draft Ref.", readonly=True, copy=False)
    insurer_id = fields.Many2one(
        "res.partner", string="Insurer", compute="_compute_insurer", store=True)
    payment_state = fields.Selection(
        related="move_id.payment_state", string="Payment Status")
    amount_paid = fields.Monetary(
        string="Paid by Client", currency_field="currency_id",
        compute="_compute_paid")
    amount_outstanding = fields.Monetary(
        string="Outstanding", currency_field="currency_id",
        compute="_compute_paid")
    commission_line_ids = fields.One2many(
        "broker.commission.line", "transaction_id", string="Commission Lines"
    )

    @api.depends("item_ids.insured_value")
    def _compute_sum_insured(self):
        for rec in self:
            rec.sum_insured = sum(rec.item_ids.mapped("insured_value"))

    @api.onchange("rate_basis", "premium_rate", "sum_insured", "annual_premium",
                  "pro_rate", "date_from", "date_to")
    def _onchange_premium_inputs(self):
        if self.rate_basis == "percent":
            self.annual_premium = round(self.sum_insured * self.premium_rate / 100.0, 2)
        elif self.rate_basis == "permille":
            self.annual_premium = round(self.sum_insured * self.premium_rate / 1000.0, 2)
        if self.rate_basis != "none" or self.annual_premium:
            if self.pro_rate and self.cover_days and self.annual_premium:
                self.basic_premium = round(self.annual_premium * self.cover_days / 365.0, 2)
            elif self.rate_basis != "none" or self.annual_premium:
                self.basic_premium = self.annual_premium

    def action_detailed_calculator(self):
        self.ensure_one()
        calculator = self.env["broker.calculator"].search([], limit=1)
        veh = self.item_ids[:1].item_id.vehicle_id
        wiz = self.env["broker.calculator.wizard"].create({
            "transaction_id": self.id, "calculator_id": calculator.id,
            "sum_insured": self.sum_insured,
            "windscreen_value": veh.windscreen_value, "radio_value": veh.radio_value,
        })
        wiz._onchange_calculator()
        return {"type": "ir.actions.act_window", "res_model": "broker.calculator.wizard",
                "res_id": wiz.id, "view_mode": "form", "target": "new"}

    @api.depends("policy_id.insurer_line_ids.insurer_id")
    def _compute_insurer(self):
        for rec in self:
            rec.insurer_id = rec.policy_id.insurer_line_ids[:1].insurer_id

    @api.depends("move_id.amount_total", "move_id.amount_residual", "move_id.state")
    def _compute_paid(self):
        for rec in self:
            move = rec.move_id
            if move and move.state == "posted":
                rec.amount_outstanding = move.amount_residual
                rec.amount_paid = move.amount_total - move.amount_residual
            else:
                rec.amount_outstanding = rec.amount_paid = 0.0

    @api.depends("date_from", "date_to")
    def _compute_cover_days(self):
        for rec in self:
            if rec.date_from and rec.date_to:
                rec.cover_days = (rec.date_to - rec.date_from).days + 1
                rec.renewal_date = rec.date_to + timedelta(days=1)
            else:
                rec.cover_days = 0
                rec.renewal_date = False

    @api.depends("trans_type")
    def _compute_charge_stamp(self):
        for rec in self:
            rec.charge_stamp_duty = rec.trans_type == "new"

    @api.depends("basic_premium", "charge_stamp_duty")
    def _compute_levies(self):
        """Statutory charges follow the basic premium but may be keyed over (audited by chatter)."""
        for rec in self:
            vals = price_premium(
                rec.basic_premium, charge_stamp_duty=rec.charge_stamp_duty,
                **rec.env.company._broker_rates())
            rec.training_levy = float(vals["training_levy"])
            rec.phcf = float(vals["phcf"])
            rec.stamp_duty = float(vals["stamp_duty"])

    @api.depends("basic_premium", "training_levy", "phcf", "stamp_duty", "other_charges",
                 "policy_charges", "broker_discount", "commission_rate")
    def _compute_premium_totals(self):
        for rec in self:
            vals = price_premium(
                rec.basic_premium, commission_rate=rec.commission_rate,
                **rec.env.company._broker_rates())
            due = (rec.basic_premium + rec.training_levy + rec.phcf + rec.stamp_duty
                   + rec.other_charges + rec.policy_charges - rec.broker_discount)
            rec.due_premium = round(due, 2)
            rec.commission_amount = float(vals["commission_amount"])
            rec.commission_wht = float(vals["commission_wht"])
            rec.net_commission = float(vals["net_commission"])
            rec.net_premium = round(due - float(vals["commission_amount"]), 2)

    @api.onchange("policy_id")
    def _onchange_policy(self):
        policy = self.policy_id
        if not policy:
            return
        self.date_from = policy.date_from
        self.date_to = policy.date_to
        self.branch_id = policy.branch_id
        self.sub_agent_id = policy.sub_agent_id
        self.client_segment_id = policy.client_segment_id
        self.commission_rate = self.env["broker.commission.rate"]._rate_for(
            policy.insurer_line_ids[:1].insurer_id, policy.policy_class_id)
        self.calculator = policy.policy_class_id.calculator or "standard"
        self.item_ids = [(5, 0, 0)] + [
            (0, 0, {"item_id": l.item_id.id, "insured_value": l.insured_value})
            for l in policy.item_ids]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            policy = self.env["broker.policy"].browse(vals.get("policy_id"))
            if policy:
                for fname, value in (
                    ("date_from", policy.date_from), ("date_to", policy.date_to),
                    ("branch_id", policy.branch_id.id or False),
                    ("sub_agent_id", policy.sub_agent_id.id or False),
                    ("client_segment_id", policy.client_segment_id.id or False),
                ):
                    if not vals.get(fname):
                        vals[fname] = value
                if not vals.get("commission_rate"):
                    vals["commission_rate"] = self.env["broker.commission.rate"]._rate_for(
                        policy.insurer_line_ids[:1].insurer_id, policy.policy_class_id)
                if not vals.get("calculator"):
                    vals["calculator"] = policy.policy_class_id.calculator or "standard"
            if not vals.get("ref_no"):
                vals["ref_no"] = self.env["ir.sequence"].next_by_code("broker.transaction.draft")
            if vals.get("basic_premium") and not vals.get("annual_premium"):
                vals["annual_premium"] = vals["basic_premium"]
        records = super().create(vals_list)
        for rec in records:
            if not rec.item_ids and rec.policy_id.item_ids:
                rec.item_ids = [
                    (0, 0, {"item_id": line.item_id.id, "insured_value": line.insured_value})
                    for line in rec.policy_id.item_ids
                ]
        return records

    def action_printing_options(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "broker.printing.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_transaction_id": self.id},
        }

    # --- maker-checker (architecture.md §8) ---
    def action_mark_passed(self):
        for rec in self:
            if rec.state != "draft":
                raise UserError(_("Only draft transactions can be passed."))
            if not rec.policy_id.insurer_line_ids:
                raise UserError(_("Register at least one insurer on the policy before passing."))
            if not rec.date_from or not rec.date_to:
                raise UserError(_("Transaction cover dates are required."))
            if not rec.is_nil and not rec.basic_premium:
                raise UserError(_("Enter the basic premium (Premium Computations) before passing."))
            rec.passed_by = self.env.user
            rec.state = "passed"
        return True

    def _next_note_number(self):
        """One global counter for debit notes and one for credit notes (as in Birthmark)."""
        code = "broker.dn.credit" if self.note_type == "credit" else "broker.dn.debit"
        return self.env["ir.sequence"].sudo().next_by_code(code)

    def _dn_prefix(self):
        self.ensure_one()
        insurer = self.policy_id.insurer_line_ids[:1].insurer_id
        base = (insurer.dn_prefix or "DN").strip()
        suffix = self.policy_class_id.dn_suffix
        if suffix and "/" not in base:
            base = f"{base}/{suffix}"
        return base

    @api.constrains("policy_id")
    def _check_policy_shares(self):
        for rec in self:
            lines = rec.policy_id.insurer_line_ids
            if lines and abs(sum(lines.mapped("share_percent")) - 100.0) > 0.01:
                raise UserError(_(
                    "Co-insurance shares on policy %s must total 100%% (now %s%%)."
                ) % (rec.policy_id.proposal_no, sum(lines.mapped("share_percent"))))

    @api.constrains("payment_plan_ids", "basic_premium")
    def _check_payment_plan(self):
        for rec in self:
            total = sum(rec.payment_plan_ids.mapped("amount"))
            if rec.payment_plan_ids and rec.currency_id.compare_amounts(total, rec.due_premium) > 0:
                raise UserError(_(
                    "The premium payment plan (%(plan)s) exceeds the due premium (%(due)s).") % {
                    "plan": total, "due": rec.due_premium})

    def action_reject(self):
        for rec in self:
            if rec.state != "passed":
                raise UserError(_("Only passed transactions can be sent back to draft."))
            rec.state = "draft"
            rec.message_post(body=_("Sent back to draft by %s.") % self.env.user.name)
        return True

    def action_cancel(self):
        for rec in self:
            if rec.state == "approved":
                raise UserError(_(
                    "An approved transaction cannot be cancelled. Raise a credit note "
                    "transaction to reverse it."))
            rec.state = "cancelled"
        return True

    def action_reset_draft(self):
        for rec in self:
            if rec.state != "cancelled":
                raise UserError(_("Only cancelled transactions can be reset to draft."))
            rec.state = "draft"
        return True

    def action_approve(self):
        for rec in self:
            if rec.state == "approved":
                raise UserError(_("Transaction is already approved."))
            if rec.state != "passed":
                raise UserError(_("Pass the transaction first (maker), then approve (checker)."))
            check_maker_checker(rec, _("transaction"))
            if not rec.policy_id.insurer_line_ids:
                raise UserError(_("Register at least one insurer on the policy first."))
            if abs(sum(rec.policy_id.insurer_line_ids.mapped("share_percent")) - 100.0) > 0.01:
                raise UserError(_("Co-insurance shares must total 100%."))
            if rec.is_nil or (rec.trans_type == "endorsement" and not rec.due_premium
                              and rec.endorsement_type_id.is_nil):
                rec.draft_ref = rec.ref_no
                rec.ref_no = f"{rec._dn_prefix()}/NIL {rec._next_note_number()}"
                rec.approved_by = self.env.user
                rec.state = "approved"
                rec.message_post(body=_("Nil endorsement approved by %s.") % self.env.user.name)
                continue
            if not rec.basic_premium:
                raise UserError(_("Basic premium is zero: enter the basic premium first."))
            if not rec.move_id:
                rec.draft_ref = rec.ref_no
                rec.sudo()._create_documents()
            for move in (rec.move_id | rec.bill_ids).sudo():
                if move.state == "draft":
                    move.action_post()
            rec.approved_by = self.env.user
            rec.state = "approved"
            rec._apply_to_policy()
            rec.message_post(body=_("Approved by %s. Debit note %s posted.") % (
                self.env.user.name, rec.ref_no))
        return True

    # ------------------------------------------------------------------
    # accounting documents
    # ------------------------------------------------------------------
    def _insurer_shares(self):
        """[(insurer, share_fraction)], last share absorbs rounding."""
        self.ensure_one()
        lines = self.policy_id.insurer_line_ids
        return [(l.insurer_id, (l.share_percent or 100.0) / 100.0) for l in lines]

    def _share_amounts(self, amount):
        """Split `amount` over the insurer shares (2dp, remainder on the last)."""
        shares = self._insurer_shares()
        out, running = [], 0.0
        for i, (insurer, frac) in enumerate(shares):
            if i == len(shares) - 1:
                part = round(amount - running, 2)
            else:
                part = round(amount * frac, 2)
            running += part
            out.append((insurer, part))
        return out

    def _create_commission_lines(self):
        """Book commission per insurer share (Booked Business Commissions)."""
        self.ensure_one()
        sign = -1.0 if self.note_type == "credit" else 1.0
        rates = self.env.company._broker_rates()
        for (insurer, base), (_i, frac) in zip(
                self._share_amounts(self.basic_premium), self._insurer_shares()):
            commission = float(_whole(base * self.commission_rate / 100.0))
            wht = float(_whole_up(commission * rates["wht_rate"] / 100.0))
            retained = insurer.broker_commission_mode != "invoiced"
            self.env["broker.commission.line"].create({
                "transaction_id": self.id,
                "insurer_id": insurer.id,
                "premium_base": sign * base,
                "rate_percent": self.commission_rate,
                "commission_amount": sign * commission,
                "wht_amount": sign * wht,
                "net_commission": sign * (commission - wht),
                "state": "retained" if retained else "booked",
            })

    def _line(self, name, price, account, **extra):
        vals = {"name": name, "quantity": 1.0, "price_unit": price,
                "account_id": account.id, "tax_ids": [(6, 0, [])]}
        vals.update(extra)
        return (0, 0, vals)

    def _create_documents(self):
        """Debit/credit note to the client + one insurer debit note per insurer.

        Broker accounting: premium and levies are pass-through (clearing
        account), only commission and fees are broker income.
        """
        self.ensure_one()
        company = self.env.company
        clearing = company._broker_require("broker_clearing_account_id")
        commission_acc = company._broker_require("broker_commission_account_id")
        admin_acc = company._broker_require("broker_admin_fee_account_id")
        wht_acc = company._broker_require("broker_wht_account_id")
        dn_journal = company._broker_require("broker_dn_journal_id")
        bill_journal = company._broker_require("broker_insurer_bill_journal_id")

        self.ref_no = f"{self._dn_prefix()} {self._next_note_number()}"

        credit = self.note_type == "credit"
        sign = -1.0 if credit else 1.0
        narr = " ".join(filter(None, [
            self.policy_id.insurer_line_ids[:1].insurer_id.name or "",
            self.policy_class_id.name or "",
            ", ".join(self.item_ids.mapped("item_id.description")),
        ])).strip()
        label = f"{self.ref_no} {narr}".strip()

        basic_share = dict((i.id, a) for i, a in self._share_amounts(self.basic_premium))
        levy_share = dict((i.id, a) for i, a in self._share_amounts(self.training_levy + self.phcf))
        stamp_share = dict((i.id, a) for i, a in self._share_amounts(self.stamp_duty))
        rates = company._broker_rates()

        lines = [
            self._line(f"Basic Premium - {self.policy_class_id.name} ({self.policy_id.proposal_no})",
                       self.basic_premium, clearing),
            self._line("Training Levy", self.training_levy, clearing),
            self._line("P.H.C.F.", self.phcf, clearing),
        ]
        if self.stamp_duty:
            lines.append(self._line("Stamp Duty", self.stamp_duty, clearing))
        if self.other_charges:
            lines.append(self._line("Other Charges", self.other_charges, admin_acc))
        if self.policy_charges:
            lines.append(self._line("Policy Charges", self.policy_charges, admin_acc))
        if self.broker_discount:
            lines.append(self._line("Broker Discount", -self.broker_discount, admin_acc))

        bills = []
        retained_comm_total = 0.0
        for (insurer, base), (_i, frac) in zip(
                self._share_amounts(self.basic_premium), self._insurer_shares()):
            commission = float(_whole(base * self.commission_rate / 100.0))
            wht = float(_whole_up(commission * rates["wht_rate"] / 100.0))
            gross = base + levy_share[insurer.id] + stamp_share[insurer.id]
            blines = []
            if insurer.broker_commission_mode != "invoiced":
                retained_comm_total += commission
                net = gross - commission
                blines.append(self._line(f"Premium net of commission - {label}", net, clearing))
                if company.broker_wht_remit and wht:
                    blines.append(self._line(
                        f"Withholding tax on commission - {label}", wht, wht_acc))
            else:
                blines.append(self._line(f"Premium - {label}", gross, clearing))
            bills.append((insurer, blines))

        if retained_comm_total:
            lines.append(self._line("Less: commission retained", -retained_comm_total, clearing))
            lines.append(self._line("Commission earned", retained_comm_total, commission_acc))

        move = self.env["account.move"].create({
            "move_type": "out_refund" if credit else "out_invoice",
            "partner_id": self.client_id.id,
            "journal_id": dn_journal.id,
            "invoice_date": self.trans_date,
            "date": self.trans_date,
            "ref": self.ref_no,
            "payment_reference": self.ref_no,
            "narration": narr,
            "broker_transaction_id": self.id,
            "invoice_line_ids": lines,
        })
        self.move_id = move.id
        for insurer, blines in bills:
            self.env["account.move"].create({
                "move_type": "in_refund" if credit else "in_invoice",
                "partner_id": insurer.id,
                "journal_id": bill_journal.id,
                "invoice_date": self.trans_date,
                "date": self.trans_date,
                "ref": self.insurer_ref_no or self.ref_no,
                "broker_transaction_id": self.id,
                "invoice_line_ids": blines,
            })
        self._create_commission_lines()
        return move

    def _apply_to_policy(self):
        """Renewal advances the policy cover; a credit note that cancels cover lapses it."""
        self.ensure_one()
        policy = self.policy_id
        if self.trans_type == "renewal" and self.note_type == "debit" and self.date_from and self.date_to:
            policy.write({"date_from": self.date_from, "date_to": self.date_to,
                          "policy_status": "current"})
        elif self.cancels_cover and self.note_type == "credit":
            policy.policy_status = "cancelled"

    def action_open_policy(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "broker.policy",
                "res_id": self.policy_id.id, "view_mode": "form"}

    def action_premium_history(self):
        self.ensure_one()
        return self.policy_id.action_view_transactions()

    def action_view_debit_note(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "account.move",
                "res_id": self.move_id.id, "view_mode": "form"}

    def action_view_insurer_bills(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "account.move",
                "domain": [("id", "in", self.bill_ids.ids)],
                "view_mode": "list,form", "name": _("Insurer Debit Notes")}


class BrokerTransactionItem(models.Model):
    _name = "broker.transaction.item"
    _description = "Transaction Insured Item"
    _order = "id"

    vehicle_id = fields.Many2one(related="item_id.vehicle_id", string="Vehicle")
    reg_number = fields.Char(related="item_id.vehicle_id.reg_number", string="REGNO")
    make_name = fields.Char(related="item_id.vehicle_id.make_id.name", string="MAKE")
    model_name = fields.Char(related="item_id.vehicle_id.model", string="MODEL")
    body_type = fields.Char(related="item_id.vehicle_id.body_type", string="BODY")
    chassis_number = fields.Char(related="item_id.vehicle_id.chassis_number", string="CHASSIS NO")
    windscreen_value = fields.Monetary(
        related="item_id.vehicle_id.windscreen_value", string="W/SCREEN", currency_field="currency_id")
    radio_value = fields.Monetary(
        related="item_id.vehicle_id.radio_value", string="R/SYSTEM", currency_field="currency_id")

    transaction_id = fields.Many2one("broker.transaction", required=True, ondelete="cascade")
    item_id = fields.Many2one("broker.insured.item", required=True, ondelete="restrict")
    insured_value = fields.Monetary(currency_field="currency_id")
    currency_id = fields.Many2one(
        "res.currency", related="transaction_id.currency_id", readonly=True
    )


class BrokerPaymentPlanLine(models.Model):
    _name = "broker.payment.plan"
    _description = "Premium Payment Plan Instalment"

    transaction_id = fields.Many2one("broker.transaction", required=True, ondelete="cascade")
    date = fields.Date(string="Due Date", required=True)
    amount = fields.Monetary(currency_field="currency_id", required=True)
    currency_id = fields.Many2one(
        "res.currency", related="transaction_id.currency_id", readonly=True
    )
    paid = fields.Boolean(string="Paid")


class AccountMoveBroker(models.Model):
    _inherit = "account.move"

    broker_transaction_id = fields.Many2one(
        "broker.transaction", string="Broker Transaction",
        ondelete="set null", index=True,
    )
