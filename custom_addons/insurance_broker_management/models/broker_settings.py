from odoo import fields, models


class ResConfigSettingsBroker(models.TransientModel):
    _inherit = "res.config.settings"

    broker_default_branch_id = fields.Many2one(
        "broker.branch", string="Default Branch",
        config_parameter="insurance_broker_management.default_branch_id",
    )
    broker_sms_gateway_url = fields.Char(
        string="SMS Gateway URL",
        config_parameter="insurance_broker_management.sms_gateway_url",
        help="URL of the SMS provider gateway used by Send SMS actions.",
    )
    broker_sms_sender_id = fields.Char(
        string="SMS Sender ID",
        config_parameter="insurance_broker_management.sms_sender_id",
        help="Sender ID presented on outbound SMS, e.g. ACMEINS.",
    )
