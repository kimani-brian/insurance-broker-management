def migrate(cr, version):
    """Drop action view links created by the old ``view_ids`` evaluation.

    Earlier versions embedded ``(0, 0, ...)`` commands in the action records, so
    every upgrade inserted a duplicate ``ir.act_window.view`` row and failed the
    unique (action, view_mode) constraint. The links are now explicit records.
    """
    from odoo.tools import sql

    if not sql.table_exists(cr, "ir_act_window_view"):
        return

    cr.execute(
        """
        SELECT res_id
          FROM ir_model_data
         WHERE model = 'ir.actions.act_window'
           AND module = 'insurance_broker_management'
           AND name IN ('action_broker_client', 'action_broker_insurer',
                        'action_broker_subagent', 'action_broker_client_kyc_low')
        """
    )
    action_ids = [row[0] for row in cr.fetchall()]
    if action_ids:
        cr.execute(
            "DELETE FROM ir_act_window_view WHERE act_window_id IN %s",
            (tuple(action_ids),),
        )
