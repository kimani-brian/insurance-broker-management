"""Shared accounting helpers: exact-amount allocation of money to open items.

Odoo's ``reconcile()`` always matches ``min(residual, residual)``, which is
wrong when one receipt is split over several debit notes with chosen amounts
(Birthmark ``Allocate``).  Partials are therefore created explicitly.
"""
from odoo import _, api, fields, models
from odoo.exceptions import UserError


def reconcile_exact(env, line_a, line_b, amount):
    """Reconcile exactly ``amount`` between two opposite-sign open lines."""
    if line_a.company_id != line_b.company_id:
        raise UserError(_("Cannot allocate across companies."))
    if line_a.balance * line_b.balance >= 0:
        raise UserError(_("Allocation needs one debit and one credit item."))
    debit, credit = (line_a, line_b) if line_a.balance > 0 else (line_b, line_a)
    currency = debit.company_currency_id
    if currency.compare_amounts(amount, abs(debit.amount_residual)) > 0 or \
            currency.compare_amounts(amount, abs(credit.amount_residual)) > 0:
        raise UserError(_(
            "Allocation %(amt)s exceeds the open amount of %(a)s (%(ra)s) or %(b)s (%(rb)s)."
        ) % {"amt": amount, "a": debit.move_id.name, "ra": abs(debit.amount_residual),
             "b": credit.move_id.name, "rb": abs(credit.amount_residual)})
    partial = env["account.partial.reconcile"].create({
        "debit_move_id": debit.id,
        "credit_move_id": credit.id,
        "amount": amount,
        "debit_amount_currency": amount,
        "credit_amount_currency": amount,
        "company_id": debit.company_id.id,
    })
    (debit | credit).invalidate_recordset()
    return partial


def check_maker_checker(record, what):
    """Four-eyes control (BR-1); managers may override, company may switch it off."""
    env = record.env
    if (record.passed_by == env.user
            and env.company.broker_enforce_maker_checker
            and not env.user.has_group("insurance_broker_management.group_broker_manager")):
        raise UserError(_(
            "You cannot approve your own %s. A second user (approver) must approve it.") % what)


class BrokerAllocation(models.Model):
    _name = "broker.allocation"
    _description = "Receipt / Payment Allocation Line"
    _order = "id"

    receipt_id = fields.Many2one("broker.receipt", ondelete="cascade", index=True)
    payment_id = fields.Many2one("broker.payment", ondelete="cascade", index=True)
    line_id = fields.Many2one(
        "account.move.line", string="Open Item", required=True, ondelete="restrict")
    move_id = fields.Many2one(related="line_id.move_id", string="Document", store=True)
    ref_no = fields.Char(related="line_id.move_id.ref", string="Ref. No.")
    move_date = fields.Date(related="line_id.move_id.date", string="Date")
    allocated_amount = fields.Monetary(currency_field="currency_id", required=True)
    reconciled = fields.Boolean(readonly=True, copy=False)
    currency_id = fields.Many2one(
        "res.currency", default=lambda s: s.env.company.currency_id, required=True)


class BrokerAllocateWizard(models.TransientModel):
    _name = "broker.allocate.wizard"
    _description = "Allocate Receipt/Payment to Transactions"

    receipt_id = fields.Many2one("broker.receipt", ondelete="cascade")
    payment_id = fields.Many2one("broker.payment", ondelete="cascade")
    partner_id = fields.Many2one("res.partner", string="Client / Insurer")
    amount = fields.Monetary(currency_field="currency_id", readonly=True)
    total_allocated = fields.Monetary(
        currency_field="currency_id", compute="_compute_totals", string="Total Allocated")
    remaining = fields.Monetary(
        currency_field="currency_id", compute="_compute_totals", string="Unallocated")
    currency_id = fields.Many2one("res.currency", default=lambda s: s.env.company.currency_id)
    line_ids = fields.One2many("broker.allocate.line", "wizard_id", string="Transactions")

    @api.depends("line_ids.allocate_amount", "amount")
    def _compute_totals(self):
        for w in self:
            w.total_allocated = sum(w.line_ids.mapped("allocate_amount"))
            w.remaining = w.amount - w.total_allocated

    def _source(self):
        return self.receipt_id or self.payment_id

    def action_load_transactions(self):
        """Birthmark `Load Transaction`: list the partner's open items (oldest first)."""
        self.ensure_one()
        src = self._source()
        self.line_ids.unlink()
        lines = src._allocation_candidates(self.partner_id)
        remaining = self.amount
        vals = []
        for line in lines:
            open_amt = abs(line.amount_residual)
            fill = min(open_amt, remaining) if remaining > 0 else 0.0
            vals.append((0, 0, {"line_id": line.id, "allocate_amount": fill}))
            remaining -= fill
        self.line_ids = vals
        return {
            "type": "ir.actions.act_window", "res_model": self._name,
            "res_id": self.id, "view_mode": "form", "target": "new",
        }

    def action_apply(self):
        self.ensure_one()
        src = self._source()
        lines = self.line_ids.filtered(lambda l: l.allocate_amount > 0)
        total = sum(lines.mapped("allocate_amount"))
        if src.currency_id.compare_amounts(total, self.amount) > 0:
            raise UserError(_("Allocated total (%s) exceeds the amount (%s).") % (total, self.amount))
        for l in lines:
            if src.currency_id.compare_amounts(l.allocate_amount, l.open_amount) > 0:
                raise UserError(_("%s: allocation exceeds the open amount %s.") % (
                    l.line_id.move_id.ref or l.line_id.move_id.name, l.open_amount))
        src._set_allocations([(l.line_id, l.allocate_amount) for l in lines])
        return {"type": "ir.actions.act_window_close"}


class BrokerAllocateLine(models.TransientModel):
    _name = "broker.allocate.line"
    _description = "Allocate Line"

    wizard_id = fields.Many2one("broker.allocate.wizard", required=True, ondelete="cascade")
    line_id = fields.Many2one("account.move.line", string="Open Item", required=True)
    move_id = fields.Many2one(related="line_id.move_id", string="Transaction")
    ref_no = fields.Char(related="line_id.move_id.ref", string="Ref. No.")
    move_date = fields.Date(related="line_id.move_id.date", string="Date")
    open_amount = fields.Monetary(
        compute="_compute_open", string="Amount Due", currency_field="currency_id")
    allocate_amount = fields.Monetary(string="Allocate", currency_field="currency_id")
    currency_id = fields.Many2one("res.currency", related="wizard_id.currency_id")

    @api.depends("line_id.amount_residual")
    def _compute_open(self):
        for rec in self:
            rec.open_amount = abs(rec.line_id.amount_residual)
