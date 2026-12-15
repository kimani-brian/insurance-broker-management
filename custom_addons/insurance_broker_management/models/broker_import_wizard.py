import base64
import csv
import io
from datetime import datetime

from odoo import _, fields, models
from odoo.exceptions import UserError


class BrokerReceiptImportWizard(models.TransientModel):
    _name = "broker.receipt.import.wizard"
    _description = "Import Receipts from Ms.Excel/CSV"

    file = fields.Binary(string="Excel/CSV File", required=True)
    filename = fields.Char(string="Filename")
    receipt_type = fields.Selection(
        [
            ("client", "From a Client"),
            ("commission", "Commission"),
            ("insurer", "From an Insurer"),
            ("excess", "Excess Receipt"),
            ("fund", "Fund Receipt"),
            ("other", "Other Receipts"),
        ],
        string="Default Receipt Type", default="client", required=True,
    )
    result_text = fields.Text(string="Import Result", readonly=True)

    def _rows(self):
        raw = base64.b64decode(self.file or b"")
        fname = (self.filename or "").lower()
        if fname.endswith(".csv"):
            text = raw.decode("utf-8-sig")
            return list(csv.DictReader(io.StringIO(text)))
        try:
            import openpyxl
        except ImportError as exc:
            raise UserError(_("openpyxl is required to import Excel files.")) from exc
        wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=True, read_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []
        headers = [str(h).strip().lower() if h else "" for h in rows[0]]
        out = []
        for values in rows[1:]:
            if all(v is None for v in values):
                continue
            out.append({headers[i]: values[i] for i in range(min(len(headers), len(values))) if headers[i]})
        return out

    @staticmethod
    def _pick(row, *names):
        for name in names:
            if name in row and row[name] not in (None, ""):
                return row[name]
        return None

    def _parse_date(self, value):
        if not value:
            return fields.Date.today()
        if hasattr(value, "strftime") and not isinstance(value, str):
            return value.date() if hasattr(value, "date") else value
        text = str(value).strip()[:10]
        for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y"):
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                continue
        raise UserError(_("Unrecognised date: %s") % value)

    def action_import(self):
        self.ensure_one()
        Partner = self.env["res.partner"]
        Mode = self.env["broker.payment.mode"]
        created, errors = [], []
        for idx, row in enumerate(self._rows(), start=2):
            try:
                code = self._pick(row, "client code", "clientid", "client id", "code")
                name = self._pick(row, "client", "client name", "name", "partner")
                partner = None
                if code:
                    partner = Partner.search([("broker_client_code", "=", str(code).strip())], limit=1)
                if not partner and name:
                    partner = Partner.search([("name", "ilike", str(name).strip())], limit=1)
                if not partner:
                    raise UserError(_("Client not found: %s") % (code or name))
                amount_raw = self._pick(row, "amount", "receipt amount", "amount paid")
                amount = float(str(amount_raw).replace(",", ""))
                mode_val = self._pick(row, "payment mode", "mode", "mode code", "payment method")
                mode = False
                if mode_val:
                    mode = (
                        Mode.search([("code", "=", str(mode_val).strip().upper())], limit=1)
                        or Mode.search([("name", "ilike", str(mode_val).strip())], limit=1)
                    )
                vals = {
                    "receipt_type": self._pick(row, "type", "receipt type") or self.receipt_type,
                    "partner_id": partner.id,
                    "date": self._parse_date(self._pick(row, "date")),
                    "narration": self._pick(row, "narration", "description") or "",
                    "amount": amount,
                    "payment_mode_id": mode.id if mode else False,
                    "mode_ref": self._pick(row, "ref", "mode ref", "reference", "code ref") or "",
                    "institution": self._pick(row, "institution", "bank") or "",
                }
                legitimates = dict(self.env["broker.receipt"]._fields["receipt_type"].selection)
                if vals["receipt_type"] not in legitimates:
                    vals["receipt_type"] = self.receipt_type
                created.append(self.env["broker.receipt"].create(vals))
            except Exception as exc:  # keep importing other rows
                errors.append(f"Row {idx}: {exc}")
        self.result_text = _(
            "Created %(count)s receipt(s).\n%(errors)s"
        ) % {"count": len(created), "errors": "\n".join(errors) or "No errors."}
        if not created and errors:
            raise UserError("\n".join(errors))
        return {
            "type": "ir.actions.act_window",
            "res_model": "broker.receipt",
            "view_mode": "list,form",
            "domain": [("id", "in", [r.id for r in created])],
            "name": _("Imported Receipts"),
        }
