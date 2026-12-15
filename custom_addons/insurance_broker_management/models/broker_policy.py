from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class BrokerPolicy(models.Model):
    _name = "broker.policy"
    _description = "Insurance Policy (Policy Register)"
    _order = "id desc"
    _rec_name = "proposal_no"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    proposal_no = fields.Char(
        string="Proposal No.",
        readonly=True,
        copy=False,
        help="Generated as {ClassCode}/{Year}/{Seq}. Middle segment format "
             "to confirm at probe (demo: 101-MED/2026/05/36).",
    )
    policy_no = fields.Char(string="Policy No. (Insurer's)")
    client_id = fields.Many2one(
        "res.partner", string="Client's Name", required=True,
        domain=[("is_broker_client", "=", True)],
    )
    insured_name = fields.Char(string="Insured's Name(s)")
    insured_pin = fields.Char(
        string="Insured's PIN", compute="_compute_client_defaults", store=True, readonly=False,
        help="Defaults to the client's PIN; change where client and insured are different.",
    )
    occupation = fields.Char(compute="_compute_client_defaults", store=True, readonly=False)
    policy_class_id = fields.Many2one(
        "broker.policy.class", string="Policy Class", required=True,
        ondelete="restrict",
    )
    class_code = fields.Char(
        related="policy_class_id.code", string="Class Code", readonly=True
    )
    sub_agent_id = fields.Many2one(
        "res.partner", string="Sub Agent/Group",
        domain=[("is_sub_agent", "=", True)], ondelete="set null",
    )
    client_segment_id = fields.Many2one(
        "broker.segment", string="Client Segment", compute="_compute_client_defaults",
        store=True, readonly=False)
    branch_id = fields.Many2one(
        "broker.branch", string="Branch", ondelete="restrict"
    )
    policy_status = fields.Selection(
        [("current", "CURRENT"), ("renewed", "RENEWED"), ("lapsed", "LAPSED"),
         ("cancelled", "CANCELLED"), ("expired", "EXPIRED")],
        string="Policy Status", default="current", required=True, tracking=True,
    )
    dms_file_no = fields.Char(string="DMS File No.", copy=False)
    insurer_names = fields.Char(compute="_compute_insurer_names", string="Insurer(s)")
    transaction_count = fields.Integer(compute="_compute_transaction_count")
    kyc_percent = fields.Integer(related="client_id.kyc_percent", string="KYC %")
    renewal_status_id = fields.Many2one("broker.renewal.status", string="Renewal Status")
    currency_id = fields.Many2one(
        "res.currency", string="Currency",
        default=lambda self: self.env.company.currency_id, required=True,
    )
    date_from = fields.Date(string="Date From", required=True)
    date_to = fields.Date(string="Date To", required=True)
    cover_days = fields.Integer(
        string="Cover Days", compute="_compute_cover_days", store=True
    )
    renewal_date = fields.Date(
        string="Renewal Date", compute="_compute_cover_days", store=True
    )
    sum_insured = fields.Monetary(
        string="Sum Insured", currency_field="currency_id",
        compute="_compute_sum_insured", store=True,
    )
    item_ids = fields.One2many(
        "broker.policy.item", "policy_id", string="Insured Items"
    )
    insurer_line_ids = fields.One2many(
        "broker.policy.insurer", "policy_id", string="Insurance Company / Companies where Co-Insured"
    )
    terms_ids = fields.One2many(
        "broker.policy.terms", "policy_id", string="Policy Terms"
    )
    transaction_ids = fields.One2many(
        "broker.transaction", "policy_id", string="Policy Transactions"
    )
    attachment_ids = fields.Many2many(
        "ir.attachment", string="D.M.S. Documents",
        relation="broker_policy_attachment_rel",
    )

    @api.depends("client_id")
    def _compute_client_defaults(self):
        for rec in self:
            rec.client_segment_id = rec.client_id.client_segment_id
            rec.insured_pin = rec.client_id.pin_no
            rec.occupation = rec.client_id.occupation

    @api.onchange("date_from")
    def _onchange_date_from(self):
        if self.date_from and not self.date_to:
            self.date_to = self.date_from.replace(year=self.date_from.year + 1) - timedelta(days=1)

    @api.depends("insurer_line_ids.insurer_id")
    def _compute_insurer_names(self):
        for rec in self:
            rec.insurer_names = ", ".join(rec.insurer_line_ids.mapped("insurer_id.name"))

    def _compute_transaction_count(self):
        for rec in self:
            rec.transaction_count = len(rec.transaction_ids)

    @api.constrains("insurer_line_ids", "date_from", "date_to")
    def _check_policy(self):
        for rec in self:
            if rec.date_from and rec.date_to and rec.date_to < rec.date_from:
                raise UserError(_("Date To cannot be before Date From."))
            lines = rec.insurer_line_ids
            if lines and abs(sum(lines.mapped("share_percent")) - 100.0) > 0.01:
                raise UserError(_("Co-insurance shares must total 100%."))

    @api.depends("date_from", "date_to")
    def _compute_cover_days(self):
        for rec in self:
            if rec.date_from and rec.date_to:
                rec.cover_days = (rec.date_to - rec.date_from).days + 1
                from datetime import timedelta

                rec.renewal_date = rec.date_to + timedelta(days=1)
            else:
                rec.cover_days = 0
                rec.renewal_date = False

    @api.depends("item_ids.insured_value")
    def _compute_sum_insured(self):
        for rec in self:
            rec.sum_insured = sum(rec.item_ids.mapped("insured_value"))

    def _next_proposal_seq(self, klass):
        code = "broker.proposal." + (klass.code or "X")
        seq = self.env["ir.sequence"].sudo().search([("code", "=", code)], limit=1)
        if not seq:
            seq = self.env["ir.sequence"].sudo().create({
                "name": f"Proposal {klass.code}", "code": code, "padding": 0,
                "number_next": 1, "number_increment": 1})
        return seq.next_by_id()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("proposal_no"):
                klass = self.env["broker.policy.class"].browse(vals.get("policy_class_id"))
                start = fields.Date.to_date(vals.get("date_from")) or fields.Date.today()
                vals["proposal_no"] = "%s/%s/%02d/%s" % (
                    klass.code, start.year, start.month, self._next_proposal_seq(klass))
            if not vals.get("insured_name") and vals.get("client_id"):
                client = self.env["res.partner"].browse(vals["client_id"])
                vals["insured_name"] = client.name
            if not vals.get("dms_file_no"):
                vals["dms_file_no"] = self.env["ir.sequence"].next_by_code("broker.dms.file")
        return super().create(vals_list)

    # --- Birthmark buttons ------------------------------------------------
    def action_view_transactions(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Policy Transactions"),
                "res_model": "broker.transaction", "view_mode": "list,form",
                "domain": [("policy_id", "=", self.id)],
                "context": {"default_policy_id": self.id}}

    def action_new_transaction(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Policy Transaction"),
                "res_model": "broker.transaction", "view_mode": "form",
                "context": {"default_policy_id": self.id}}

    def action_view_items(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Insured Items"),
                "res_model": "broker.insured.item", "view_mode": "list,form",
                "domain": [("client_id", "=", self.client_id.id)],
                "context": {"default_client_id": self.client_id.id}}

    def action_create_standard_terms(self):
        """`Create Standard Headings`: copy the class/standard clause headings."""
        self.ensure_one()
        templates = self.env["broker.terms.template"].search([
            "|", ("policy_class_id", "=", False), ("policy_class_id", "=", self.policy_class_id.id)])
        existing = set(self.terms_ids.mapped("name"))
        order = max(self.terms_ids.mapped("order_no") or [0])
        for tpl in templates:
            if tpl.name in existing:
                continue
            order += 1
            self.env["broker.policy.terms"].create({
                "policy_id": self.id, "name": tpl.name, "order_no": tpl.order_no or order,
                "body": tpl.body, "layout": tpl.layout})
        return True

    def action_delete_terms(self):
        self.terms_ids.unlink()
        return True

    def action_renew(self):
        """BR-18: renewal is a transaction on the existing policy (no re-registration)."""
        self.ensure_one()
        last = self.transaction_ids.filtered(
            lambda t: t.state == "approved" and t.note_type == "debit" and t.trans_type != "endorsement"
        ).sorted("id", reverse=True)[:1]
        start = self.renewal_date
        end = start.replace(year=start.year + 1) - timedelta(days=1)
        txn = self.env["broker.transaction"].create({
            "policy_id": self.id, "trans_type": "renewal", "date_from": start, "date_to": end,
            "basic_premium": last.basic_premium if last else 0.0,
            "annual_premium": last.basic_premium if last else 0.0,
            "commission_rate": last.commission_rate if last else 0.0,
            "calculator": last.calculator if last else "standard",
        })
        return {"type": "ir.actions.act_window", "res_model": "broker.transaction",
                "res_id": txn.id, "view_mode": "form"}

    def action_change_insurer(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "broker.change.insurer.wizard",
                "view_mode": "form", "target": "new",
                "context": {"default_policy_id": self.id}}


class BrokerChangeInsurerWizard(models.TransientModel):
    _name = "broker.change.insurer.wizard"
    _description = "Change Insurer"

    policy_id = fields.Many2one("broker.policy", required=True, ondelete="cascade")
    insurer_id = fields.Many2one(
        "res.partner", string="New Insurer", required=True,
        domain=[("is_insurer", "=", True)])
    reason = fields.Char()

    def action_apply(self):
        self.ensure_one()
        old = ", ".join(self.policy_id.insurer_line_ids.mapped("insurer_id.name"))
        self.policy_id.insurer_line_ids.unlink()
        self.env["broker.policy.insurer"].create({
            "policy_id": self.policy_id.id, "insurer_id": self.insurer_id.id,
            "share_percent": 100.0})
        self.policy_id.message_post(body=_("Insurer changed from %(old)s to %(new)s. %(r)s") % {
            "old": old or "-", "new": self.insurer_id.name, "r": self.reason or ""})
        return {"type": "ir.actions.act_window_close"}


class BrokerPolicyInsuredItem(models.Model):
    _name = "broker.policy.item"
    _description = "Policy Insured Item Link"

    reg_number = fields.Char(related="item_id.vehicle_id.reg_number", string="REGNO")
    make_name = fields.Char(related="item_id.vehicle_id.make_id.name", string="MAKE")
    model_name = fields.Char(related="item_id.vehicle_id.model", string="MODEL")
    body_type = fields.Char(related="item_id.vehicle_id.body_type", string="BODY")

    policy_id = fields.Many2one("broker.policy", required=True, ondelete="cascade")
    item_id = fields.Many2one(
        "broker.insured.item", string="Insured Item", required=True, ondelete="restrict"
    )
    insured_value = fields.Monetary(
        string="Insured Value", currency_field="currency_id"
    )
    currency_id = fields.Many2one(
        "res.currency", related="policy_id.currency_id", readonly=True
    )


class BrokerPolicyInsurer(models.Model):
    _name = "broker.policy.insurer"
    _description = "Policy Insurer / Co-Insurance Line"

    policy_id = fields.Many2one("broker.policy", required=True, ondelete="cascade")
    insurer_id = fields.Many2one(
        "res.partner", string="Insurance Company", required=True,
        domain=[("is_insurer", "=", True)], ondelete="restrict",
    )
    insurer_code = fields.Char(
        related="insurer_id.broker_insurer_code", string="Insurer ID", readonly=True
    )
    share_percent = fields.Float(string="Share %", default=100.0)


class BrokerPolicyTerms(models.Model):
    _name = "broker.policy.terms"
    _description = "Policy Terms (Clause Heading)"
    _order = "order_no, id"

    policy_id = fields.Many2one("broker.policy", required=True, ondelete="cascade")
    name = fields.Char(string="Heading Name", required=True,
                       help="e.g. COVER SUMMARY, LIMITS OF COVER, EXCESS LIMITS")
    order_no = fields.Integer(string="Order No", default=1)
    code = fields.Char(
        string="Code", readonly=True, copy=False,
        default=lambda self: self.env["ir.sequence"].next_by_code("broker.policy.terms"),
    )
    body = fields.Html(string="Selected Heading")
    layout = fields.Selection(
        [("single", "Single"), ("double", "Double"), ("triple", "Triple")],
        string="Layout/Columns", default="single",
    )
