from odoo import fields, models


class BrokerSegment(models.Model):
    _name = "broker.segment"
    _description = "Broker Client Segment"
    _order = "name"

    name = fields.Char(required=True)
    code = fields.Char(required=True, help="e.g. DIRECT for DIRECT CLIENT")
    active = fields.Boolean(default=True)

    _code_unique = models.Constraint("unique(code)", "Segment code must be unique.")
