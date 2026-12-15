from odoo import fields, models


class BrokerPolicyClass(models.Model):
    _name = "broker.policy.class"
    _description = "Insurance Policy Class (Product)"
    _order = "code, name"

    name = fields.Char(required=True, help="e.g. MOTOR PRIVATE - COMP, MEDICAL")
    code = fields.Char(required=True, help="e.g. 102/MPC, 101-MED")
    calculator = fields.Selection(
        [
            ("standard", "Standard Calculator"),
            ("detailed", "Detailed Calculator"),
            ("motor_fleet", "Motor Fleet Premium Calculator"),
            ("last_expense", "Last Expense Premium Calculator"),
        ],
        string="Premium Calculator",
        default="standard",
        required=True,
    )
    dn_suffix = fields.Char(
        string="Debit Note Suffix",
        help="Appended to the insurer's debit-note prefix, e.g. MPC -> CIC/MPC 3697.",
    )
    default_commission_rate = fields.Float(
        string="Default Commission %",
        help="Default commission rate for this class; overridable per insurer/policy.",
    )
    active = fields.Boolean(default=True)
    notes = fields.Text()

    _code_unique = models.Constraint("unique(code)", "Policy class code must be unique.")
