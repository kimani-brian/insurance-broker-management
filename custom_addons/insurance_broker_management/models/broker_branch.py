from odoo import fields, models


class BrokerBranch(models.Model):
    _name = "broker.branch"
    _description = "Broker Branch"
    _order = "name"

    name = fields.Char(required=True)
    code = fields.Char(required=True, help="Short code, e.g. HO for Head Office")
    active = fields.Boolean(default=True)

    _code_unique = models.Constraint("unique(code)", "Branch code must be unique.")
