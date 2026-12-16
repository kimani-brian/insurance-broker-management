def migrate(cr, version):
    """Move broker sequence counters past the numbers already issued.

    The sequence data used to declare ``number_next = 1``, so every module
    upgrade reset the counters and the next document reused number 1. The
    field is gone from the data; existing databases get their counters
    reconciled here.
    """
    from odoo.tools import sql

    if not sql.table_exists(cr, "ir_sequence"):
        return

    # code -> table whose rows consumed that sequence
    counters = {
        "broker.insured.item": "broker_insured_item",
        "broker.policy.proposal": "broker_policy",
        "broker.policy.terms": "broker_policy_terms",
        "broker.transaction.draft": "broker_transaction",
        "broker.receipt": "broker_receipt",
        "broker.payment": "broker_payment",
        "broker.remittance": "broker_remittance_schedule",
        "broker.family.member": "broker_family_member",
        "broker.family.dependant": "broker_family_dependant",
        "broker.dn.debit": "broker_transaction",
        "broker.dn.credit": "broker_transaction",
        "broker.dms.file": "broker_policy",
    }
    for code, table in counters.items():
        if not sql.table_exists(cr, table):
            continue
        cr.execute(f"SELECT count(*) FROM {table}")
        used = cr.fetchone()[0]
        if used:
            cr.execute(
                """
                UPDATE ir_sequence
                   SET number_next = GREATEST(number_next, %s)
                 WHERE code = %s
                """,
                (used + 1, code),
            )
