from odoo import fields, models


class BrokerInsuredItem(models.Model):
    _name = "broker.insured.item"
    _description = "Insured Item"
    _order = "item_code desc, id desc"
    _rec_name = "display_name"

    display_name = fields.Char(
        compute="_compute_display_name", store=True
    )
    item_code = fields.Char(
        string="Ref. No.",
        readonly=True,
        copy=False,
        default=lambda self: self.env["ir.sequence"].next_by_code(
            "broker.insured.item"
        ),
    )
    client_id = fields.Many2one(
        "res.partner",
        string="Client",
        required=True,
        domain=[("is_broker_client", "=", True)],
    )
    description = fields.Char(string="Items Description", required=True)
    item_type = fields.Selection(
        [
            ("motor", "Motor Vehicle(s)"),
            ("general", "General Description"),
            ("family", "Family"),
        ],
        string="Insured Items Type",
        default="motor",
        required=True,
    )
    vehicle_id = fields.Many2one(
        "broker.vehicle", string="Motor Vehicle", ondelete="set null"
    )
    family_group_id = fields.Many2one(
        "broker.family.group", string="Family Group", ondelete="set null"
    )
    sum_insured = fields.Monetary(
        string="Sum Insured", currency_field="currency_id"
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        default=lambda self: self.env.company.currency_id,
    )
    attachment_ids = fields.Many2many(
        "ir.attachment", string="Attachments", relation="broker_item_attachment_rel"
    )

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = rec.description or rec.item_code or ""
