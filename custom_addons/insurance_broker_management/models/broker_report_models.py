from odoo import api, models


class ReportBrokerGeneric(models.AbstractModel):
    _name = "report.insurance_broker_management.report_broker_generic"
    _description = "Broker generic list report"

    @api.model
    def _get_report_values(self, docids, data=None):
        data = data or {}
        values = {k: data.get(k) for k in ("title", "subtitle", "headers", "groups", "totals", "options")}
        values["groups"] = values["groups"] or []
        values["headers"] = values["headers"] or []
        values.update({"doc_ids": docids, "doc_model": "broker.transaction",
                       "docs": self.env["broker.transaction"], "data": data})
        return values


class ReportBrokerDocument(models.AbstractModel):
    _name = "report.insurance_broker_management.report_broker_document"
    _description = "Risk Note / Invoice / Debit Note"

    @api.model
    def _get_report_values(self, docids, data=None):
        data = data or {}
        ids = docids or ([data["transaction_id"]] if data.get("transaction_id") else [])
        docs = self.env["broker.transaction"].browse(ids)
        return {"doc_ids": ids, "doc_model": "broker.transaction", "docs": docs,
                "data": data, "options": data.get("options") or {}}
