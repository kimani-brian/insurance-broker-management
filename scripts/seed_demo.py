"""Seed the golden demo scenario (video: CIC/MPC 3697, client F0011) through the ORM.

Run:  docker exec -i insurance_odoo_platform odoo shell -d <db> --no-http < scripts/seed_demo.py
Safe to re-run: records are looked up by natural keys.
"""
from datetime import date

env = env  # noqa: F821  (provided by odoo shell)
company = env.company
company._broker_setup_accounting()
# Letterhead used on the printed documents in the demo; set your own in Company Information.
company.write({"street": "Demo House, 1st Floor", "street2": "P.O. Box 1000 - 00100",
               "city": "Nairobi", "phone": "0700 000 000", "email": "info@example.com"})
grp = lambda x: env.ref("insurance_broker_management." + x)

# The administrator is an implied Broker Manager (may approve own work); real deployments
# should create separate maker/approver users (see USER_GUIDE section 0.5).
admin = env.ref("base.user_admin")
admin.write({"group_ids": [(4, grp("group_broker_user").id), (4, grp("group_broker_accountant").id)]})

branch = env.ref("insurance_broker_management.branch_head_office")
segment = env.ref("insurance_broker_management.segment_direct")
klass = env["broker.policy.class"].search([("code", "=", "102/MPC")], limit=1) or env["broker.policy.class"].create({
    "name": "MOTOR PRIVATE - COMP.", "code": "102/MPC", "dn_suffix": "MPC",
    "default_commission_rate": 9.5, "calculator": "standard"})
med = env["broker.policy.class"].search([("code", "=", "101-MED")], limit=1) or env["broker.policy.class"].create({
    "name": "MEDICAL", "code": "101-MED", "dn_suffix": "MED", "default_commission_rate": 10.0})
cic = env["res.partner"].search([("name", "=", "CIC GENERAL INS. CO. LTD")], limit=1) or env["res.partner"].create({
    "name": "CIC GENERAL INS. CO. LTD", "is_insurer": True, "dn_prefix": "CIC", "company_type": "company"})
apa = env["res.partner"].search([("name", "=", "APA INSURANCE CO. LTD")], limit=1) or env["res.partner"].create({
    "name": "APA INSURANCE CO. LTD", "is_insurer": True, "dn_prefix": "APA", "company_type": "company",
    "broker_commission_mode": "invoiced"})
client = env["res.partner"].search([("name", "=", "JANE WANJIRU KAMAU")], limit=1) or env["res.partner"].create({
    "name": "JANE WANJIRU KAMAU", "is_broker_client": True, "email": "j.kamau@example.com",
    "phone": "0700000011", "street": "P.O. BOX 1000 - 00100", "city": "NAIROBI",
    "pin_no": "A000000000Z", "national_id": "00000000", "occupation": "INSURANCE CONSULTANT",
    "broker_dob": date(1986, 3, 9), "broker_branch_id": branch.id, "client_segment_id": segment.id})
make = env["broker.vehicle.make"].search([("name", "=", "TOYOTA")], limit=1) or env["broker.vehicle.make"].create({"name": "TOYOTA"})
veh = env["broker.vehicle"].search([("reg_number", "=", "KDA 514J")], limit=1) or env["broker.vehicle"].create({
    "reg_number": "KDA 514J", "make_id": make.id, "model": "VITZ", "body_type": "STATION WAGON",
    "colour": "BLACK", "chassis_number": "KSP130-2091114", "engine_number": "1KR-1414231",
    "fuel": "petrol", "seats": 5, "cc_rating": 990, "tonnage": 275, "year_mfd": 2013,
    "value": 680000, "windscreen_value": 15000, "radio_value": 20000, "owner_client_id": client.id})
item = env["broker.insured.item"].search([("vehicle_id", "=", veh.id)], limit=1) or env["broker.insured.item"].create({
    "client_id": client.id, "description": "KDA 514J", "item_type": "motor",
    "vehicle_id": veh.id, "sum_insured": 680000})

policy = env["broker.policy"].search([("client_id", "=", client.id), ("policy_class_id", "=", klass.id)], limit=1)
if not policy:
    policy = env["broker.policy"].create({
        "client_id": client.id, "policy_class_id": klass.id, "branch_id": branch.id,
        "policy_no": "01/070/1/001813/2022/03", "date_from": date(2026, 3, 31), "date_to": date(2027, 3, 30),
        "item_ids": [(0, 0, {"item_id": item.id, "insured_value": 680000})],
        "insurer_line_ids": [(0, 0, {"insurer_id": cic.id, "share_percent": 100})]})
    policy.action_create_standard_terms()
    policy.terms_ids.filtered(lambda t: t.name == "COVER SUMMARY").body = (
        "<p>Indemnity against loss of or damage to and legal liability to third parties arising out the "
        "use of the motor vehicles, owned and or operated by the insured and/or on their behalf.</p>")
    policy.terms_ids.filtered(lambda t: t.name == "SPECIAL CLAUSES").body = (
        "<ul><li>inclusive of excess protector</li><li>inclusive of PVT</li></ul>")

if not policy.transaction_ids:
    txn = env["broker.transaction"].create({
        "policy_id": policy.id, "trans_type": "renewal", "trans_date": date(2026, 3, 25),
        "basic_premium": 48300, "annual_premium": 48300})
    txn.action_mark_passed()
    txn.action_approve()
    rcp = env["broker.receipt"].create({
        "partner_id": client.id, "amount": 13000, "date": date(2026, 6, 24),
        "payment_mode_id": env.ref("insurance_broker_management.broker_payment_mode_mpesa").id,
        "mode_ref": "UFHGO7RWP0", "narration": "PREMIUM PAYMENT FOR KDA 514J"})
    rcp.action_mark_passed()
    rcp._set_allocations([(txn.move_id.line_ids.filtered(
        lambda l: l.account_id.account_type == "asset_receivable"), 13000)])
    rcp.action_approve()
env.cr.commit()
print("seeded:", client.broker_client_code, policy.proposal_no,
      policy.transaction_ids.mapped("ref_no"), policy.transaction_ids.mapped("amount_outstanding"))
