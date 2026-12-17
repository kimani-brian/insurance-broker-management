def migrate(cr, version):
    """`display_name` was declared as a stored field on insured items.

    It shadowed Odoo's own computed display_name, and the stored column was
    never filled (NULL), so insured items could not be found in pickers.
    The field now uses Odoo's display_name; drop the leftover column.
    """
    from odoo.tools import sql

    if sql.table_exists(cr, "broker_insured_item") and sql.column_exists(
        cr, "broker_insured_item", "display_name"
    ):
        cr.execute("ALTER TABLE broker_insured_item DROP COLUMN display_name")
