from odoo import api, fields, models


class ResPartnerBroker(models.Model):
    _inherit = "res.partner"

    is_broker_client = fields.Boolean(string="Is Broker Client")
    is_insurer = fields.Boolean(string="Is Insurance Company")
    is_sub_agent = fields.Boolean(string="Is Sub-Agent/Group")
    is_supplier_broker = fields.Boolean(string="Is Supplier (Other Creditor)")

    broker_client_code = fields.Char(
        string="ClientID", help="e.g. F0011. Allocated on onboarding (sequence phase 2)."
    )
    broker_insurer_code = fields.Char(
        string="Insurer ID", help="e.g. CR-0022 for CIC General."
    )
    dn_prefix = fields.Char(
        string="Debit Note Prefix",
        help="Ref prefix for debit notes with this insurer, e.g. CIC/MPC.",
    )
    broker_commission_mode = fields.Selection(
        [("retained", "Retained from premium (net remittance)"),
         ("invoiced", "Invoiced to insurer (gross remittance)")],
        string="Commission Settlement", default="retained",
        help="Retained: broker keeps commission when remitting premium. "
             "Invoiced: premium is remitted gross and commission is claimed "
             "from the insurer with a Commission Invoice / Commission receipt.",
    )
    broker_client_type = fields.Selection(
        [("individual", "Individual Client"), ("corporate", "Corporate Client")],
        string="Client Type", default="individual")
    broker_gender = fields.Selection(
        [("male", "Male"), ("female", "Female")], string="Gender")
    broker_corporate_type_id = fields.Many2one(
        "broker.corporate.type", string="Corporate Type", ondelete="set null")
    broker_division_id = fields.Many2one(
        "broker.client.division", string="Division / Category", ondelete="set null")
    broker_contact_person = fields.Char(string="Contact Person")
    broker_tel_fixed = fields.Char(string="Tel. (Fixed Line)")
    broker_residential_address = fields.Char(string="Residential Address")
    broker_place_of_work = fields.Char(string="Place of Work")
    broker_dormant = fields.Boolean(string="Dormant Account")
    broker_send_notifications = fields.Boolean(string="Send Notifications (SMS / e-mail)", default=True)
    broker_preferred_insurer_id = fields.Many2one(
        "res.partner", string="Preferred Ins. Co.", domain=[("is_insurer", "=", True)])
    broker_other_contacts = fields.Char(string="Other Contacts")
    broker_physical_address = fields.Char(string="Physical Address")
    broker_incorporation_no = fields.Char(string="Incorporation No.")
    broker_move_ids = fields.One2many(
        "account.move", "partner_id", string="Debit / Credit Notes",
        domain=[("move_type", "in", ("out_invoice", "out_refund")), ("state", "=", "posted")])
    broker_policy_count = fields.Integer(compute="_compute_broker_counts")
    broker_item_count = fields.Integer(compute="_compute_broker_counts")
    broker_receipt_count = fields.Integer(compute="_compute_broker_counts")
    pin_no = fields.Char(string="P.I.N.")
    national_id = fields.Char(string="I.D. Number")
    passport_no = fields.Char(string="Passport No.")
    broker_dob = fields.Date(string="Date of Birth")
    occupation = fields.Char()
    introduced_by_id = fields.Many2one(
        "res.partner", string="Introduced By", ondelete="set null"
    )
    broker_branch_id = fields.Many2one(
        "broker.branch", string="Branch", ondelete="set null"
    )
    client_segment_id = fields.Many2one(
        "broker.segment", string="Client Segment", ondelete="set null"
    )
    sub_agent_id = fields.Many2one(
        "res.partner",
        string="Sub Agent/Group",
        domain=[("is_sub_agent", "=", True)],
        ondelete="set null",
    )
    broker_date_opened = fields.Date(string="Date Opened")
    broker_dms_file_no = fields.Char(string="DMS File No.")
    kyc_percent = fields.Integer(
        string="KYC Data Compliant %",
        compute="_compute_kyc_percent",
        store=True,
        help="Completeness over mandatory KYC fields (PRD FR-CLI-03).",
    )

    def _compute_broker_counts(self):
        for partner in self:
            partner.broker_policy_count = self.env["broker.policy"].search_count(
                [("client_id", "=", partner.id)])
            partner.broker_item_count = self.env["broker.insured.item"].search_count(
                [("client_id", "=", partner.id)])
            partner.broker_receipt_count = self.env["broker.receipt"].search_count(
                [("partner_id", "=", partner.id)])

    def action_broker_policies(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": "Policies",
                "res_model": "broker.policy", "view_mode": "list,form",
                "domain": [("client_id", "=", self.id)],
                "context": {"default_client_id": self.id}}

    def action_broker_items(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": "Insured Items",
                "res_model": "broker.insured.item", "view_mode": "list,form",
                "domain": [("client_id", "=", self.id)],
                "context": {"default_client_id": self.id}}

    def action_broker_receipts(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": "Receipts",
                "res_model": "broker.receipt", "view_mode": "list,form",
                "domain": [("partner_id", "=", self.id)],
                "context": {"default_partner_id": self.id}}

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("is_insurer") and not vals.get("broker_insurer_code"):
                vals["broker_insurer_code"] = self.env["ir.sequence"].next_by_code("broker.insurer.code")
            if vals.get("is_broker_client") and not vals.get("broker_client_code"):
                vals["broker_client_code"] = self._next_client_code(vals.get("name"))
            if vals.get("is_broker_client") and not vals.get("broker_date_opened"):
                vals["broker_date_opened"] = fields.Date.today()
            if vals.get("is_broker_client") and not vals.get("broker_dms_file_no"):
                vals["broker_dms_file_no"] = self.env["ir.sequence"].next_by_code("broker.dms.file")
        return super().create(vals_list)

    def write(self, vals):
        res = super().write(vals)
        if vals.get("is_insurer"):
            for partner in self.filtered(lambda p: not p.broker_insurer_code):
                partner.broker_insurer_code = self.env["ir.sequence"].next_by_code("broker.insurer.code")
        if vals.get("is_broker_client"):
            for partner in self.filtered(lambda p: not p.broker_client_code):
                partner.broker_client_code = self._next_client_code(partner.name)
        return res

    @api.model
    def _next_client_code(self, name):
        """ClientID = letter of the name + 4-digit per-letter number (F0011)."""
        letter = next((c for c in (name or "X").upper() if c.isalpha()), "X")
        self.env.cr.execute(
            "SELECT broker_client_code FROM res_partner "
            "WHERE broker_client_code LIKE %s", (letter + "%",))
        numbers = [int(code[1:]) for (code,) in self.env.cr.fetchall()
                   if code and code[1:].isdigit()]
        return "%s%04d" % (letter, (max(numbers) if numbers else 0) + 1)

    def action_broker_client_statement(self):
        self.ensure_one()
        wizard = self.env["broker.report.wizard"].create({
            "report_type": "client_statement", "partner_id": self.id,
            "date_from": fields.Date.today().replace(month=1, day=1),
        })
        return wizard.action_view_report()

    @api.depends(
        "name",
        "email",
        "phone",
        "national_id",
        "pin_no",
        "broker_dob",
        "passport_no",
        "street",
        "city",
        "broker_branch_id",
    )
    def _compute_kyc_percent(self):
        # MVP weights: equal weight per mandatory field. Corporate clients
        # are scored on the same core set for now (probe PRD OQ-12).
        mandatory = [
            "name",
            "email",
            "phone",
            "national_id",
            "pin_no",
            "broker_dob",
            "street",
            "city",
            "broker_branch_id",
        ]
        for partner in self:
            if partner.company_type == "company":
                fields_list = [f for f in mandatory if f not in ("national_id", "broker_dob")]
            else:
                fields_list = mandatory
            filled = sum(1 for fname in fields_list if partner[fname])
            partner.kyc_percent = int(100 * filled / len(fields_list)) if fields_list else 0
