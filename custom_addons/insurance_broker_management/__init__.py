from . import models


def _post_init_hook(env):
    """Chart (Kenya), broker GL accounts, statutory bank journals, links."""
    env["res.company"].search([])._broker_setup_accounting()
