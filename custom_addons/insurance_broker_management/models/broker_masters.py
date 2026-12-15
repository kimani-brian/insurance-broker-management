from odoo import api, fields, models


class BrokerCorporateType(models.Model):
    _name = "broker.corporate.type"
    _description = "Clients' Corporate Types"
    _order = "name"

    name = fields.Char(required=True)
    active = fields.Boolean(default=True)


class BrokerClientDivision(models.Model):
    _name = "broker.client.division"
    _description = "Clients' Divisions / Categories"
    _order = "name"

    name = fields.Char(required=True)
    active = fields.Boolean(default=True)


class BrokerEndorsementType(models.Model):
    _name = "broker.endorsement.type"
    _description = "Endorsement Type"
    _order = "sequence, name"

    name = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    is_nil = fields.Boolean(
        string="Nil Endorsement",
        help="Zero-premium endorsement: approved without debit/credit note.")
    active = fields.Boolean(default=True)


class BrokerVehicleFleet(models.Model):
    _name = "broker.vehicle.fleet"
    _description = "Motor Vehicle Fleet"
    _order = "name"

    name = fields.Char(required=True)
    client_id = fields.Many2one("res.partner", string="Client",
                                domain=[("is_broker_client", "=", True)])
    vehicle_ids = fields.One2many("broker.vehicle", "fleet_id", string="Vehicles")
    active = fields.Boolean(default=True)


class BrokerTermsTemplate(models.Model):
    _name = "broker.terms.template"
    _description = "Policy Clauses Headings (standard)"
    _order = "policy_class_id, order_no, id"

    name = fields.Char(string="Heading", required=True)
    order_no = fields.Integer(default=1)
    policy_class_id = fields.Many2one(
        "broker.policy.class", string="Policy Class",
        help="Empty = standard heading for every class.")
    body = fields.Html()
    layout = fields.Selection(
        [("single", "Single"), ("double", "Double"), ("triple", "Triple")],
        default="single")
    active = fields.Boolean(default=True)


class BrokerRenewalStatus(models.Model):
    _name = "broker.renewal.status"
    _description = "Renewal Status Definition"
    _order = "sequence, name"

    name = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    is_final = fields.Boolean(string="Closes the renewal")
    active = fields.Boolean(default=True)


class BrokerCalculator(models.Model):
    _name = "broker.calculator"
    _description = "Premium Calculator (Detailed Calculator template)"
    _order = "code"

    code = fields.Char(required=True)
    name = fields.Char(required=True)
    line_ids = fields.One2many("broker.calculator.line", "calculator_id", string="Rating Rows")
    active = fields.Boolean(default=True)

    _code_unique = models.Constraint("unique(code)", "Calculator code must be unique.")

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.code} - {rec.name}"


class BrokerCalculatorLine(models.Model):
    _name = "broker.calculator.line"
    _description = "Premium Calculator Row"
    _order = "calculator_id, sequence, id"

    calculator_id = fields.Many2one("broker.calculator", required=True, ondelete="cascade")
    sequence = fields.Integer(default=10)
    name = fields.Char(string="Description", required=True)
    kind = fields.Selection(
        [
            ("rate", "Premium Rate (% of Sum Insured)"),
            ("addon", "Addition to Basic Premium"),
            ("less", "Less from Basic Premium (% of basic)"),
            ("charge", "Add to Total Premium (flat charge)"),
        ],
        required=True, default="addon",
    )
    rate = fields.Float(string="Rate %", digits=(8, 4))
    amount = fields.Float(string="Flat Amount")
    base = fields.Selection(
        [("sum_insured", "Sum Insured"), ("windscreen", "Windscreen Value"),
         ("radio", "Radio/System Value"), ("basic", "Basic Premium"), ("manual", "Manual")],
        default="sum_insured", string="Applied On",
    )
    selected_default = fields.Boolean(string="Selected by default")


class BrokerCalculatorWizard(models.TransientModel):
    _name = "broker.calculator.wizard"
    _description = "Detailed Premium Calculator"

    transaction_id = fields.Many2one("broker.transaction", required=True, ondelete="cascade")
    calculator_id = fields.Many2one("broker.calculator", string="Premium Calculator", required=True)
    sum_insured = fields.Monetary(currency_field="currency_id")
    windscreen_value = fields.Monetary(currency_field="currency_id")
    radio_value = fields.Monetary(currency_field="currency_id")
    currency_id = fields.Many2one("res.currency", related="transaction_id.currency_id")
    line_ids = fields.One2many("broker.calculator.wizard.line", "wizard_id")
    main_premium = fields.Monetary(compute="_compute_totals", currency_field="currency_id")
    additions = fields.Monetary(compute="_compute_totals", currency_field="currency_id")
    deductions = fields.Monetary(compute="_compute_totals", currency_field="currency_id")
    basic_premium = fields.Monetary(
        string="Total Basic Premium", compute="_compute_totals", currency_field="currency_id")
    flat_charges = fields.Monetary(compute="_compute_totals", currency_field="currency_id")

    @api.onchange("calculator_id")
    def _onchange_calculator(self):
        self.line_ids = [(5, 0, 0)] + [(0, 0, {
            "name": l.name, "kind": l.kind, "rate": l.rate, "amount": l.amount,
            "base": l.base, "selected": l.selected_default or l.kind == "rate",
        }) for l in self.calculator_id.line_ids]

    @api.depends("line_ids.selected", "line_ids.rate", "line_ids.amount", "line_ids.base",
                 "line_ids.base_value", "sum_insured", "windscreen_value", "radio_value")
    def _compute_totals(self):
        for w in self:
            main = adds = less = flat = 0.0
            for l in w.line_ids.filtered("selected"):
                if l.kind == "rate":
                    main += w.sum_insured * l.rate / 100.0
            for l in w.line_ids.filtered("selected"):
                if l.kind == "addon":
                    adds += l.amount or l._base_amount(w) * l.rate / 100.0
            for l in w.line_ids.filtered("selected"):
                if l.kind == "less":
                    less += (main + adds) * l.rate / 100.0
                elif l.kind == "charge":
                    flat += l.amount
            w.main_premium = main
            w.additions = adds
            w.deductions = less
            w.basic_premium = main + adds - less
            w.flat_charges = flat

    def action_update_premiums(self):
        self.ensure_one()
        txn = self.transaction_id
        txn.write({
            "calculator": "detailed",
            "sum_insured": self.sum_insured,
            "annual_premium": self.basic_premium,
            "basic_premium": self.basic_premium,
            "rate_basis": "none",
            "policy_charges": self.flat_charges,
        })
        return {"type": "ir.actions.act_window_close"}


class BrokerCalculatorWizardLine(models.TransientModel):
    _name = "broker.calculator.wizard.line"
    _description = "Detailed Calculator Row"

    wizard_id = fields.Many2one("broker.calculator.wizard", ondelete="cascade", required=True)
    name = fields.Char(string="Description")
    kind = fields.Selection(
        [("rate", "Premium Rate"), ("addon", "Addition"), ("less", "Less"), ("charge", "Charge")])
    base = fields.Selection(
        [("sum_insured", "Sum Insured"), ("windscreen", "Windscreen Value"),
         ("radio", "Radio/System Value"), ("basic", "Basic Premium"), ("manual", "Manual")])
    rate = fields.Float(digits=(8, 4), string="Rate %")
    amount = fields.Float(string="Flat Amount")
    selected = fields.Boolean(string="Select")
    base_value = fields.Float(string="Values", compute="_compute_base_value")
    line_premium = fields.Float(string="Premium", compute="_compute_base_value")

    def _base_amount(self, wizard):
        self.ensure_one()
        return {
            "sum_insured": wizard.sum_insured,
            "windscreen": wizard.windscreen_value,
            "radio": wizard.radio_value,
        }.get(self.base, 0.0)

    @api.depends("base", "rate", "amount", "wizard_id.sum_insured",
                 "wizard_id.windscreen_value", "wizard_id.radio_value", "selected")
    def _compute_base_value(self):
        for l in self:
            w = l.wizard_id
            l.base_value = l._base_amount(w) if w else 0.0
            l.line_premium = (l.amount or l.base_value * l.rate / 100.0) if l.selected else 0.0


class BrokerCommissionRate(models.Model):
    _name = "broker.commission.rate"
    _description = "Commission Rate (Insurer x Policy Class)"
    _order = "insurer_id, policy_class_id"

    insurer_id = fields.Many2one("res.partner", required=True, domain=[("is_insurer", "=", True)])
    policy_class_id = fields.Many2one("broker.policy.class", required=True)
    rate = fields.Float(string="Commission %", required=True, digits=(8, 4))
    active = fields.Boolean(default=True)

    _unique_pair = models.Constraint(
        "unique(insurer_id, policy_class_id)", "A rate already exists for this insurer and class.")

    @api.model
    def _rate_for(self, insurer, klass):
        """Insurer x class rate if configured, else the class default."""
        rec = self.search([("insurer_id", "=", insurer.id), ("policy_class_id", "=", klass.id)], limit=1) \
            if insurer and klass else self.browse()
        return rec.rate if rec else (klass.default_commission_rate if klass else 0.0)
