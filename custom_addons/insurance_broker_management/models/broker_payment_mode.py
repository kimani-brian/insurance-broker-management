from odoo import fields, models


class BrokerPaymentMode(models.Model):
    _name = "broker.payment.mode"
    _description = "Mode of Payment (Birthmark PYM codes)"
    _order = "code"

    name = fields.Char(required=True, help="e.g. MPESA")
    code = fields.Char(required=True, help="e.g. PYM3")

    _code_unique = models.Constraint("unique(code)", "Payment mode code must be unique.")
