from odoo import api, fields, models


class BrokerFamilyGroup(models.Model):
    _name = "broker.family.group"
    _description = "Family Members Group"
    _order = "name"

    name = fields.Char(required=True)
    active = fields.Boolean(default=True)
    member_ids = fields.One2many(
        "broker.family.member", "group_id", string="Members"
    )


class BrokerFamilyMember(models.Model):
    _name = "broker.family.member"
    _description = "Family Member (Principal/Spouse/Dependant/Beneficiary)"
    _order = "member_code desc, id desc"
    _rec_name = "member_name"

    member_code = fields.Char(
        string="Member Code",
        readonly=True,
        copy=False,
        default=lambda self: self.env["ir.sequence"].next_by_code(
            "broker.family.member"
        ),
    )
    member_name = fields.Char(string="Member Name", required=True)
    family_name = fields.Char(string="Family Name", required=True)
    gender = fields.Selection(
        [("male", "Male"), ("female", "Female")], string="Gender"
    )
    date_of_birth = fields.Date(string="Date Of Birth")
    mobile = fields.Char(string="Mobile No.")
    email = fields.Char(string="Email Address")
    id_no = fields.Char(string="ID. No.")
    passport_no = fields.Char(string="PassPort No.")
    group_id = fields.Many2one(
        "broker.family.group", string="Family Group", ondelete="set null"
    )
    principal_id = fields.Many2one(
        "broker.family.member",
        string="Principal Member",
        domain=[("member_role", "=", "principal")],
        ondelete="cascade",
    )
    member_role = fields.Selection(
        [
            ("principal", "Principal"),
            ("spouse", "Spouse"),
            ("child", "Child"),
            ("father", "Father"),
            ("mother", "Mother"),
            ("father_in_law", "Father In-law"),
            ("mother_in_law", "Mother In-law"),
            ("beneficiary", "Beneficiary"),
        ],
        string="Member Type / Relationship",
        default="principal",
        required=True,
    )
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("member_role", "principal") != "principal":
                vals["member_code"] = self.env["ir.sequence"].next_by_code("broker.family.dependant")
        return super().create(vals_list)

    dependant_ids = fields.One2many(
        "broker.family.member", "principal_id", string="Spouse/Dependants"
    )
    active = fields.Boolean(default=True)
