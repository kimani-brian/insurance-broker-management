from odoo import fields, models


class BrokerVehicleMake(models.Model):
    _name = "broker.vehicle.make"
    _description = "Motor Vehicle Make"
    _order = "name"

    name = fields.Char(required=True)

    _name_unique = models.Constraint("unique(name)", "Vehicle make must be unique.")


class BrokerVehicle(models.Model):
    _name = "broker.vehicle"
    _description = "Motor Vehicle (Insured Item)"
    _order = "reg_number"
    _rec_name = "reg_number"

    reg_number = fields.Char(string="Reg. Number", required=True, index=True)
    make_id = fields.Many2one("broker.vehicle.make", string="Make")
    model = fields.Char(string="Vehicle Model")
    body_type = fields.Char(string="Body Type")
    colour = fields.Char()
    chassis_number = fields.Char(string="Chassis Number", index=True)
    engine_number = fields.Char(index=True)
    fuel = fields.Selection(
        [
            ("petrol", "Petrol"),
            ("diesel", "Diesel"),
            ("hybrid", "Hybrid"),
            ("electric", "Electric"),
            ("other", "Other"),
        ],
        default="petrol",
    )
    seats = fields.Integer(string="Seat Capacity")
    cc_rating = fields.Integer(string="CC (Rating)")
    tonnage = fields.Float(string="Tonnage/PLL")
    year_mfd = fields.Integer(string="Year MFD")
    value = fields.Monetary(string="Value", currency_field="currency_id")
    windscreen_value = fields.Monetary(
        string="Windscreen Value", currency_field="currency_id"
    )
    radio_value = fields.Monetary(
        string="Radio/System Value", currency_field="currency_id"
    )
    accessories_value = fields.Monetary(string="Accessories", currency_field="currency_id")
    fleet_id = fields.Many2one("broker.vehicle.fleet", string="Fleet Name")
    other_details = fields.Char(string="Other Details")
    logbook_file = fields.Binary(string="Attach Logbook", attachment=True)
    logbook_filename = fields.Char()
    logbook_ref = fields.Char(string="Log Book Ref.")
    logbook_name = fields.Char(string="Log Book Name")
    owner_client_id = fields.Many2one(
        "res.partner", string="Owner (Client)", domain=[("is_broker_client", "=", True)]
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        default=lambda self: self.env.company.currency_id,
    )
    active = fields.Boolean(default=True)
