"""Move broker sequence counters past the numbers already issued.

The sequence data used to declare ``number_next = 1`` through the ORM, which
restarted the PostgreSQL sequences on every module upgrade, so the next
document reused number 1.  The field is gone from the data; existing
databases get their counters reconciled here.

Odoo's ``standard`` sequences draw from a PostgreSQL sequence next to the
``ir_sequence`` row, so the counter must be written through the ORM (which
runs ``ALTER SEQUENCE ... RESTART WITH``); a plain SQL UPDATE of
``ir_sequence.number_next`` does not move it.
"""
import re

from odoo import SUPERUSER_ID, api
from odoo.tools import sql

# code -> list of (table, column, extra WHERE clause)
SOURCES = {
    "broker.insured.item": [("broker_insured_item", "item_code", "")],
    "broker.policy.proposal": [("broker_policy", "proposal_no", "")],
    "broker.policy.terms": [("broker_policy_terms", "code", "")],
    "broker.transaction.draft": [
        ("broker_transaction", "draft_ref", ""),
        ("broker_transaction", "ref_no", "AND ref_no LIKE 'DFT%'"),
    ],
    "broker.receipt": [("broker_receipt", "name", "")],
    "broker.payment": [("broker_payment", "name", "")],
    "broker.remittance": [("broker_remittance_schedule", "name", "")],
    "broker.family.member": [("broker_family_member", "member_name", "")],
    "broker.dms.file": [("broker_policy", "dms_file_no", "")],
    "broker.insurer.code": [("res_partner", "broker_insurer_code", "")],
    "broker.dn.debit": [
        ("broker_transaction", "ref_no",
         "AND COALESCE(note_type, 'debit') != 'credit'"),
    ],
    "broker.dn.credit": [
        ("broker_transaction", "ref_no", "AND note_type = 'credit'"),
    ],
}

LAST_NUMBER = re.compile(r"(\d+)(?!.*\d)")


def _used_from_table(cr, table, column, where="", prefix=None):
    """Highest number in use, at least the number of filled rows."""
    if not sql.table_exists(cr, table) or not sql.column_exists(cr, table, column):
        return 0
    cr.execute(
        f"SELECT {column} FROM {table} "
        f"WHERE {column} IS NOT NULL AND {column} != '' {where}"
    )
    rows = [row[0] for row in cr.fetchall()]
    if prefix:
        rows = [value for value in rows if str(value).startswith(prefix)]
    best = len(rows)
    for value in rows:
        match = LAST_NUMBER.search(str(value))
        if match:
            best = max(best, int(match.group(1)))
    return best


def _pg_next_value(cr, seq_id):
    """Next value the PostgreSQL sequence will hand out (0 if unknown)."""
    name = "ir_sequence_%03d" % seq_id
    cr.execute(
        "SELECT 1 FROM pg_class WHERE relkind = 'S' AND relname = %s",
        (name,),
    )
    if not cr.fetchone():
        return 0
    cr.execute(f"SELECT last_value, is_called FROM {name}")
    last_value, is_called = cr.fetchone()
    return last_value + (1 if is_called else 0)


def migrate(cr, version):
    if not sql.table_exists(cr, "ir_sequence"):
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    Seq = env["ir.sequence"].sudo()
    cr.execute("SELECT code FROM ir_sequence WHERE code LIKE 'broker.%%'")
    codes = set(SOURCES) | {row[0] for row in cr.fetchall() if row[0]}
    for seq in Seq.search([("code", "in", sorted(codes))]):
        used = 0
        if seq.code in SOURCES:
            for table, column, where in SOURCES[seq.code]:
                used = max(used, _used_from_table(cr, table, column, where))
        elif seq.code.startswith("broker.proposal."):
            class_code = seq.code[len("broker.proposal."):]
            used = _used_from_table(
                cr, "broker_policy", "proposal_no", prefix=class_code + "/")
        pg_next = _pg_next_value(cr, seq.id)
        target = max(used + 1, seq.number_next or 1, pg_next)
        if target != pg_next or target != (seq.number_next or 1):
            seq.write({"number_next": target})
