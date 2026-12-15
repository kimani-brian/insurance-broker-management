{
    "name": "Insurance Broker Suite (CRM, DMS, Payroll bridge)",
    "version": "19.0.1.0.0",
    "author": "Mobipine",
    "category": "Insurance/Broker",
    "license": "LGPL-3",
    "summary": "Wires the Birthmark9 CRM System, Business Dev., Document Mgt. (DMS) and "
               "WageNet (Payroll) menus to native Odoo CRM, Documents and Payroll "
               "(payslips post to the GL through hr_payroll_account).",
    "depends": [
        "insurance_broker_management",
        "crm",
        "documents",
        "hr_payroll_account",
        "l10n_ke_hr_payroll",
    ],
    "data": ["views/suite_menus.xml"],
    "installable": True,
    "application": False,
}
