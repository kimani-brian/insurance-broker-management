from odoo import _, api, fields, models
from odoo.exceptions import UserError

# (xml-less) account blueprint: key -> (code, name, account_type)
BROKER_ACCOUNTS = {
    "clearing": ("210700", "Premiums Clearing - Insurers", "liability_current"),
    "commission": ("400910", "Commission Income", "income"),
    "admin_fee": ("400920", "Policy / Admin Fees Income", "income"),
    "wht": ("112000", "Withholding Tax Advance on Sales", "asset_current"),
    "banks_control": ("120010", "Banks Control", "asset_current"),
}

# (name, type, code)
BROKER_BANK_JOURNALS = [
    ("NCBA - Premiums", "bank", "NCBAP"),
    ("NCBA MAIN", "bank", "NCBAM"),
    ("NCBA - Commissions", "bank", "NCBAC"),
    ("EQUITY MAIN", "bank", "EQ-M"),
    ("NCBA FLOAT", "bank", "NCBAF"),
    ("Petty Cash", "cash", "PC"),
]


class ResCompany(models.Model):
    _inherit = "res.company"

    broker_clearing_account_id = fields.Many2one(
        "account.account", string="Premiums Clearing Account",
        help="Holds client premium until it is remitted to the insurer.",
    )
    broker_commission_account_id = fields.Many2one(
        "account.account", string="Commission Income Account",
    )
    broker_admin_fee_account_id = fields.Many2one(
        "account.account", string="Policy / Admin Fees Income Account",
    )
    broker_wht_account_id = fields.Many2one(
        "account.account", string="Commission WHT Recoverable Account",
    )
    broker_dn_journal_id = fields.Many2one(
        "account.journal", string="Debit Notes Journal",
    )
    broker_insurer_bill_journal_id = fields.Many2one(
        "account.journal", string="Insurer Debit Notes Journal",
    )
    broker_commission_journal_id = fields.Many2one(
        "account.journal", string="Commission Invoices Journal",
    )
    broker_premium_journal_id = fields.Many2one(
        "account.journal", string="Premium Bank Journal",
        help="Client premium is held here until remitted to the insurer.",
    )
    broker_main_journal_id = fields.Many2one(
        "account.journal", string="Main (Operations) Bank Journal",
        help="Receives commission and operations postings.",
    )
    broker_training_levy_rate = fields.Float(string="Training Levy %", default=0.2, digits=(6, 4))
    broker_phcf_rate = fields.Float(string="P.H.C.F. %", default=0.25, digits=(6, 4))
    broker_stamp_duty = fields.Float(string="Stamp Duty (new business)", default=40.0)
    broker_wht_rate = fields.Float(string="Commission WHT %", default=5.0, digits=(6, 4))
    broker_enforce_maker_checker = fields.Boolean(
        string="Enforce maker-checker", default=True,
        help="Require different users for passing and approving.",
    )
    broker_invoice_notes = fields.Text(
        string="Invoice bank details",
        help="Printed on invoices.")
    broker_wht_remit = fields.Boolean(
        string="Remit WHT with premium",
        default=True,
        help="Remit the withheld tax together with the premium.",
    )

    # ------------------------------------------------------------------
    def _broker_rates(self):
        self.ensure_one()
        return {
            "training_levy_rate": self.broker_training_levy_rate,
            "phcf_rate": self.broker_phcf_rate,
            "stamp_duty": self.broker_stamp_duty,
            "wht_rate": self.broker_wht_rate,
        }

    def _broker_require(self, fname):
        self.ensure_one()
        rec = self[fname]
        if not rec:
            self._broker_setup_accounting()
            rec = self[fname]
        if not rec:
            raise UserError(_("Broker accounting is not configured (%s).") % fname)
        return rec

    def _broker_setup_accounting(self):
        """Idempotent: chart (Kenya), broker accounts, journals, company links."""
        Account = self.env["account.account"]
        Journal = self.env["account.journal"]
        for company in self:
            company = company.with_company(company)
            if not company.chart_template:
                if not company.country_id:
                    company.country_id = self.env.ref("base.ke")
                if company.country_id.code == "KE":
                    self.env["account.chart.template"].with_company(company).try_loading(
                        "ke", company, install_demo=False
                    )
            # --- accounts -------------------------------------------------
            acc = {}
            for key, (code, name, atype) in BROKER_ACCOUNTS.items():
                account = Account.with_company(company).search(
                    [("code", "=", code), ("company_ids", "in", company.id)], limit=1
                )
                if not account:
                    account = Account.with_company(company).create({
                        "code": code, "name": name, "account_type": atype,
                        "company_ids": [(6, 0, [company.id])],
                    })
                acc[key] = account
            # --- bank journals -------------------------------------------
            bank_journals = {}
            for name, jtype, code in BROKER_BANK_JOURNALS:
                journal = Journal.search(
                    [("code", "=", code), ("company_id", "=", company.id)], limit=1
                )
                if not journal:
                    journal = Journal.create({
                        "name": name, "type": jtype, "code": code,
                        "company_id": company.id,
                    })
                if journal.default_account_id:
                    if journal.default_account_id.name != name:
                        journal.default_account_id.name = name
                    for line in journal.inbound_payment_method_line_ids | journal.outbound_payment_method_line_ids:
                        if not line.payment_account_id:
                            line.payment_account_id = journal.default_account_id
                bank_journals[code] = journal
            # --- document journals --------------------------------------
            def _journal(code, name, jtype, account):
                journal = Journal.search(
                    [("code", "=", code), ("company_id", "=", company.id)], limit=1
                )
                if not journal:
                    journal = Journal.create({
                        "name": name, "type": jtype, "code": code,
                        "company_id": company.id,
                        "default_account_id": account.id,
                    })
                return journal

            dn = _journal("BDN", "Debit Notes (Clients)", "sale", acc["clearing"])
            bill = _journal("BIB", "Insurer Debit Notes", "purchase", acc["clearing"])
            com = _journal("BCI", "Commission Invoices", "sale", acc["commission"])
            company.write({
                "broker_clearing_account_id": acc["clearing"].id,
                "broker_commission_account_id": acc["commission"].id,
                "broker_admin_fee_account_id": acc["admin_fee"].id,
                "broker_wht_account_id": acc["wht"].id,
                "broker_dn_journal_id": dn.id,
                "broker_insurer_bill_journal_id": bill.id,
                "broker_commission_journal_id": com.id,
                "broker_premium_journal_id": bank_journals["NCBAP"].id,
                "broker_main_journal_id": bank_journals["NCBAM"].id,
            })
        return True


class ResConfigSettingsBrokerAccounting(models.TransientModel):
    _inherit = "res.config.settings"

    broker_training_levy_rate = fields.Float(
        related="company_id.broker_training_levy_rate", readonly=False)
    broker_phcf_rate = fields.Float(
        related="company_id.broker_phcf_rate", readonly=False)
    broker_stamp_duty = fields.Float(
        related="company_id.broker_stamp_duty", readonly=False)
    broker_wht_rate = fields.Float(
        related="company_id.broker_wht_rate", readonly=False)
    broker_wht_remit = fields.Boolean(
        related="company_id.broker_wht_remit", readonly=False)
    broker_enforce_maker_checker = fields.Boolean(
        related="company_id.broker_enforce_maker_checker", readonly=False)
    broker_invoice_notes = fields.Text(
        related="company_id.broker_invoice_notes", readonly=False)
    broker_premium_journal_id = fields.Many2one(
        related="company_id.broker_premium_journal_id", readonly=False)
    broker_main_journal_id = fields.Many2one(
        related="company_id.broker_main_journal_id", readonly=False)
    broker_clearing_account_id = fields.Many2one(
        related="company_id.broker_clearing_account_id", readonly=False)
    broker_commission_account_id = fields.Many2one(
        related="company_id.broker_commission_account_id", readonly=False)

    def action_broker_setup_accounting(self):
        self.env.company._broker_setup_accounting()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "message": _("Broker accounting set-up is complete."),
                "type": "success",
                "next": {"type": "ir.actions.act_window_close"},
            },
        }
