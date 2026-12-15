from datetime import date

from odoo import _, api, fields, models
from odoo.exceptions import UserError


def _fmt(value):
    return f"{float(value or 0.0):,.2f}"


def _fmt_date(value):
    return value.strftime("%d/%m/%Y") if value else ""


class BrokerReportWizard(models.TransientModel):
    _name = "broker.report.wizard"
    _description = "Broker Reports (parameterised list reports)"

    report_type = fields.Selection(
        [
            ("client_statement", "Client Statement"),
            ("insurer_statement", "Insurer Statement"),
            ("receipts_list", "Receipts List"),
            ("payments_list", "Payments List"),
            ("production_list", "Production List"),
            ("commissions_list", "Booked Business Commissions List"),
            ("ira_spread", "IRA Report - Spread of Business"),
            ("ira_premiums", "IRA Report - Premiums And Commissions"),
            ("daily_analysis", "Daily Analysis Report"),
            ("debtors", "Debtors Report (Outstanding Premiums)"),
            ("kyc", "Clients KYC Compliance Report"),
        ],
        string="Report", required=True, default="production_list",
    )
    search_by = fields.Selection(
        [
            ("all", "All"),
            ("branch", "Branch"),
            ("client", "Client"),
            ("insurer", "Insurer"),
            ("department", "Department"),
            ("group_agent", "Group/Agent"),
            ("policy_class", "Policy Class"),
            ("policy_category", "Policy Category"),
        ],
        string="Search Options", default="all",
    )
    partner_id = fields.Many2one("res.partner", string="Client / Insurer (Name)")
    insurer_id = fields.Many2one(
        "res.partner", string="Insurer", domain=[("is_insurer", "=", True)]
    )
    branch_id = fields.Many2one("broker.branch", string="Branch")
    policy_class_id = fields.Many2one("broker.policy.class", string="Policy Class")
    date_from = fields.Date(string="Date From", default=lambda s: fields.Date.today().replace(day=1))
    date_to = fields.Date(string="Date To", default=fields.Date.today)
    display_option = fields.Selection(
        [
            ("just_list", "Just A List"),
            ("group_type", "Group By Transaction Type"),
            ("group_client", "Group By Clients"),
            ("group_insurer", "Group By Insurers"),
            ("group_sub_agent", "Group By Sub Agents"),
            ("group_class", "Group By Policy Categories"),
            ("group_department", "Group By Departments"),
            ("group_user", "Group By System Users"),
            ("group_branch", "Group By Branch"),
        ],
        string="Report Display Options", default="just_list",
    )
    balances_to_show = fields.Selection(
        [("zero", "Zero Balances"), ("debit", "Debit Balances"), ("credit", "Credit Balances")],
        string="Balances To Show", default="debit",
    )
    statement_format = fields.Selection(
        [("summarized", "View Summarized Statement"), ("detailed", "View Detailed Statement")],
        string="Statement Format", default="summarized",
    )
    insurer_scope = fields.Selection(
        [("one", "One Insurer"), ("all", "All Insurers")], string="Insurers", default="one")
    show_policy_count_per_class = fields.Boolean(
        string="Show the Number of Policies Per Class"
    )

    @api.onchange("report_type")
    def _onchange_report_type(self):
        today = fields.Date.today()
        if self.report_type in ("ira_spread", "ira_premiums"):
            self.date_from = today.replace(month=1, day=1)
            self.date_to = today.replace(month=12, day=31)
        else:
            self.date_from = today.replace(day=1)
            self.date_to = today

    # ------------------------------------------------------------------ util
    def _txns(self):
        dom = [("state", "=", "approved")]
        if self.date_from:
            dom.append(("trans_date", ">=", self.date_from))
        if self.date_to:
            dom.append(("trans_date", "<=", self.date_to))
        txns = self.env["broker.transaction"].search(dom, order="trans_date asc, id asc")
        if self.search_by == "branch" and self.branch_id:
            txns = txns.filtered(lambda t: t.branch_id == self.branch_id)
        elif self.search_by == "client" and self.partner_id:
            txns = txns.filtered(lambda t: t.client_id == self.partner_id)
        elif self.search_by == "insurer" and self.insurer_id:
            txns = txns.filtered(
                lambda t: self.insurer_id in t.policy_id.insurer_line_ids.mapped("insurer_id")
            )
        elif self.search_by == "group_agent" and self.partner_id:
            txns = txns.filtered(lambda t: t.sub_agent_id == self.partner_id)
        elif self.search_by == "policy_class" and self.policy_class_id:
            txns = txns.filtered(lambda t: t.policy_class_id == self.policy_class_id)
        elif self.search_by == "policy_category" and self.partner_id:
            txns = txns.filtered(lambda t: t.client_id == self.partner_id)
        return txns

    def _date_subtitle(self, extra=""):
        return f"{_fmt_date(self.date_from)} To {_fmt_date(self.date_to)} {extra}".strip()

    def _group_key(self, txn, mode):
        if mode == "group_type":
            return dict(txn._fields["trans_type"].selection).get(txn.trans_type, txn.trans_type)
        if mode == "group_client":
            return txn.client_id.name
        if mode == "group_insurer":
            return ", ".join(txn.policy_id.insurer_line_ids.mapped("insurer_id.name"))
        if mode == "group_sub_agent":
            return txn.sub_agent_id.name or "DIRECT"
        if mode == "group_class":
            return txn.policy_class_id.name
        if mode == "group_department":
            return txn.branch_id.name or "Head Office"
        if mode == "group_branch":
            return txn.branch_id.name or "Head Office"
        if mode == "group_user":
            return txn.passed_by.name or ""
        return "All"

    # ------------------------------------------------------------- builders
    def _client_statement(self):
        """Client account transactions listing straight from the receivable ledger."""
        if not self.partner_id:
            raise UserError(_("Select a client for the Client Statement."))
        Aml = self.env["account.move.line"].sudo()
        base = [
            ("partner_id", "=", self.partner_id.id),
            ("account_id.account_type", "=", "asset_receivable"),
            ("parent_state", "=", "posted"),
        ]
        opening = 0.0
        if self.date_from:
            opening = sum(Aml.search(base + [("date", "<", self.date_from)]).mapped("balance"))
        lines = Aml.search(
            base + [("date", ">=", self.date_from), ("date", "<=", self.date_to)],
            order="date asc, id asc")
        rows = [["", "", "Balance BF", _fmt(0.0), _fmt(0.0), _fmt(opening), "BF"]]
        balance = opening
        type_map = {"out_invoice": "DN", "out_refund": "CN"}
        for l in lines:
            move = l.move_id
            typ = type_map.get(move.move_type) or ("RE" if move.origin_payment_id else "JV")
            pay = move.origin_payment_id
            if pay and pay.broker_receipt_id:
                ref = pay.broker_receipt_id.name
                narr = (pay.memo or "").upper()
                typ = "PA" if pay.payment_type == "outbound" else "RE"
            elif pay and pay.broker_payment_id:
                ref = pay.broker_payment_id.name
                narr = (pay.memo or "").upper()
                typ = "PA"
            elif not pay and (move.ref or "").startswith("PA"):
                ref = (move.ref or "").split(" ")[0]
                narr = (move.ref or "").upper()
                typ = "PA"
            elif pay:
                ref = pay.name or move.name
                narr = (pay.memo or "").upper()
                typ = "RE"
            elif move.move_type in type_map:
                txn = move.broker_transaction_id
                ref = move.ref or move.name
                narr = " ".join(filter(None, [
                    txn.policy_id.insurer_line_ids[:1].insurer_id.name if txn else "",
                    txn.policy_class_id.name if txn else "",
                    ", ".join(txn.item_ids.mapped("item_id.description")) if txn else "",
                ])) or (l.name or "")
            else:
                ref = move.name
                narr = (move.ref or l.name or "").upper()
            balance += l.balance
            rows.append([
                ref, _fmt_date(l.date), narr,
                _fmt(l.debit) if l.debit else "", _fmt(-l.credit) if l.credit else "",
                _fmt(balance), typ,
            ])
        return {
            "title": "CLIENT ACCOUNT TRANSACTIONS LISTING",
            "subtitle": f"{self.partner_id.broker_client_code or ''} - {self.partner_id.name} | {self._date_subtitle()}",
            "headers": ["REF NO.", "DATE", "NARRATION", "DEBIT", "CREDIT", "BALANCE", "TYPE"],
            "groups": [{"label": "", "rows": rows}],
            "totals": [],
        }

    def _insurer_doc_figures(self, line, insurer):
        """Per payable line: (kind, ref, client, descr, policy_no, parts dict) - Birthmark layout.

        Convention (as in the video): what we owe the insurer is NEGATIVE.
        """
        move = line.move_id
        txn = move.broker_transaction_id
        nett = line.balance
        parts = dict(premium=0.0, sduty=0.0, comm=0.0, wtax=0.0, admin=0.0,
                     tlevy=0.0, phcf=0.0, dpay=0.0, pymnts=0.0, others=0.0)
        if txn and move.move_type in ("in_invoice", "in_refund"):
            sign = -1.0 if move.move_type == "in_invoice" else 1.0
            share = 1.0
            ln = txn.policy_id.insurer_line_ids.filtered(lambda l: l.insurer_id == insurer)
            if ln:
                share = (ln[0].share_percent or 100.0) / 100.0
            cl = txn.commission_line_ids.filtered(lambda c: c.insurer_id == insurer)
            retained = cl and cl[0].state == "retained"
            comm = abs(sum(cl.mapped("commission_amount"))) if retained else 0.0
            wht = abs(sum(cl.mapped("wht_amount"))) if retained else 0.0
            parts.update(
                premium=sign * txn.basic_premium * share, sduty=sign * txn.stamp_duty * share,
                comm=-sign * comm, wtax=sign * wht,
                tlevy=sign * txn.training_levy * share, phcf=sign * txn.phcf * share)
            kind = "DN" if sign < 0 else "CN"
            descr = ("" if sign < 0 else "CREDIT NOTE Endorsement - ") + " ".join(filter(None, [
                txn.policy_class_id.name, ", ".join(txn.item_ids.mapped("item_id.description"))]))
            nett_comm = -sign * (comm - wht)
            return kind, txn.ref_no, txn.client_id.name or "", descr, txn.policy_id.policy_no or "", \
                parts, nett, nett_comm, nett - nett_comm
        pay = move.origin_payment_id
        if pay:
            if pay.payment_type == "outbound":
                parts["pymnts"] = nett
                kind = "PAY"
            else:
                parts["others"] = nett
                kind = "RE"
            return kind, pay.name, pay.journal_id.name or "", (pay.memo or "").upper()[:70], "", parts, nett, 0.0, nett
        if "DIRECT PAYMENT" in (move.ref or "").upper():
            parts["dpay"] = nett
            return "DP", move.name, "", (move.ref or "").upper()[:70], "", parts, nett, 0.0, nett
        return "JV", move.name, "", (move.ref or line.name or "")[:70], "", parts, nett, 0.0, nett

    def _insurer_statement(self):
        """Insurer statement straight from the payable ledger, Birthmark layout."""
        if self.insurer_scope == "one" and not self.insurer_id:
            raise UserError(_("Select an insurer for the Insurer Statement."))
        insurers = self.insurer_id if self.insurer_scope == "one" else self.env["res.partner"].search(
            [("is_insurer", "=", True)])
        Aml = self.env["account.move.line"].sudo()
        today = self.date_to or fields.Date.today()
        detailed = self.statement_format == "detailed"
        groups, grand = [], [0.0] * 4
        for ins in insurers:
            base = [("partner_id", "=", ins.id), ("parent_state", "=", "posted"),
                    ("account_id.account_type", "=", "liability_payable")]
            opening = sum(Aml.search(base + [("date", "<", self.date_from)]).mapped("balance")) \
                if self.date_from else 0.0
            period = Aml.search(base + [("date", ">=", self.date_from), ("date", "<=", self.date_to)],
                                order="date asc, id asc")
            closing = opening + sum(period.mapped("balance"))
            show = (self.balances_to_show == "debit" and closing < -0.005) \
                or (self.balances_to_show == "credit" and closing > 0.005) \
                or (self.balances_to_show == "zero" and abs(closing) <= 0.005)
            if self.insurer_scope == "all" and not (show or period):
                continue
            rows, run = [], opening
            tot = dict(gross=0.0, comm=0.0, nett=0.0)
            if detailed:
                rows.append([_fmt_date(self.date_from), "BF0", "", "Balance Brought Forward", "BF", ""] + [""] * 10 + [_fmt(opening)])
            else:
                rows.append([_fmt_date(self.date_from), "BF0", "", "Balance Brought Forward", "",
                             _fmt(opening), "", "", _fmt(opening), _fmt(opening)])
            for l in period:
                kind, ref, name, descr, polno, parts, nett, nett_comm, _n = self._insurer_doc_figures(l, ins)
                run += nett
                gross = nett - nett_comm
                tot["gross"] += gross
                tot["comm"] += nett_comm
                tot["nett"] += nett
                if detailed:
                    rows.append([_fmt_date(l.date), ref, name, descr, kind, polno] + [
                        _fmt(parts[k]) if parts[k] else "" for k in (
                            "premium", "sduty", "comm", "wtax", "admin", "tlevy", "phcf",
                            "dpay", "pymnts", "others")] + [_fmt(nett)])
                else:
                    rows.append([_fmt_date(l.date), ref, name, descr, polno,
                                 _fmt(gross), "", _fmt(nett_comm) if nett_comm else "",
                                 _fmt(nett), _fmt(run)])
            buckets = [0.0] * 5
            for l in Aml.search(base + [("reconciled", "=", False), ("date", "<=", self.date_to),
                                        ("amount_residual", "<", 0)]):
                age = (today - l.date).days
                buckets[0 if age <= 30 else 1 if age <= 60 else 2 if age <= 90 else 3 if age <= 120 else 4] += l.amount_residual
            for i, v in enumerate((opening, tot["gross"], tot["nett"], closing)):
                grand[i] += v
            subtotal = (["", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", ""] if detailed else
                        ["", "", "", "TOTALS", "", _fmt(tot["gross"] + opening), "0.00", _fmt(tot["comm"]),
                         _fmt(tot["nett"] + opening), _fmt(closing)])
            ageing = ["AGEING"] + [_fmt(b) for b in buckets] + [_fmt(sum(buckets))]
            groups.append({
                "label": f"A/C NO. {ins.broker_insurer_code or ''}  {ins.name}  |  From "
                        f"{_fmt_date(self.date_from)} To {_fmt_date(self.date_to)}  |  Kenya Shillings",
                "rows": rows, "subtotal": subtotal if not detailed else None,
                "footer": ["", "1-30 Days", "31-60 Days", "61-90 Days", "91-120 Days", "Over120 Days",
                           "AMOUNT DUE"], "footer2": ["", ] + [_fmt(b) for b in buckets] + [_fmt(sum(buckets))],
            })
        headers = (["DATE", "REFRENCE", "NAME", "DESCRIPTION", "TYPE", "POLICY NO.", "PREMIUM", "S.DUTY", "COMM.",
                    "W/TAX", "ADMIN.", "T/LEVY", "PHCF", "D.PAY.", "PYMNTS.", "OTHERS", "NETT"] if detailed else
                   ["DATE", "REFRENCE", "NAME", "DESCRIPTION", "POLICY NO.", "GROSS AMOUNT", "ADMIN. FEES",
                    "NETT. COMM.", "NETT AMOUNT", "BALANCE"])
        return {
            "title": "INSURER STATEMENT",
            "subtitle": ("ALL INSURERS" if self.insurer_scope == "all" else self.insurer_id.name) +
                        " | " + self._date_subtitle(),
            "headers": headers, "groups": groups, "totals": [],
        }

    # ---------------------------------------------------------------- helpers
    @staticmethod
    def _sign(txn):
        return -1.0 if txn.note_type == "credit" else 1.0

    @staticmethod
    def _business(txn):
        if txn.note_type == "credit":
            return "REFUND"
        return {"new": "NEW", "renewal": "RENEWAL", "endorsement": "ADDITIONAL"}.get(txn.trans_type, "")

    @staticmethod
    def _ins_short(partner):
        return (partner.dn_prefix or partner.name or "").split("/")[0]

    def _unit(self, txn):
        return txn.branch_id.name or "Head Office"

    # ---------------------------------------------------------------- lists
    def _receipts_list(self):
        dom = [("state", "=", "approved"),
               ("date", ">=", self.date_from), ("date", "<=", self.date_to)]
        if self.search_by == "client" and self.partner_id:
            dom.append(("partner_id", "=", self.partner_id.id))
        if self.search_by == "branch" and self.branch_id:
            dom.append(("branch_id", "=", self.branch_id.id))
        if self.search_by == "insurer" and self.insurer_id:
            dom.append(("partner_id", "=", self.insurer_id.id))
        receipts = self.env["broker.receipt"].search(dom, order="date asc, id asc")
        Aml = self.env["account.move.line"].sudo()
        balances = {}

        def balance(partner):
            if partner.id not in balances:
                balances[partner.id] = sum(Aml.search([
                    ("partner_id", "=", partner.id), ("parent_state", "=", "posted"),
                    ("account_id.account_type", "=", "asset_receivable"),
                    ("date", "<=", self.date_to)]).mapped("balance"))
            return balances[partner.id]

        headers = ["#", "DATE", "CLIENT ID", "NAME", "RCPT NO.", "MODE OF PAYMENT",
                   "REF. NO.", "NARRATION", "ACCOUNT", "RECEIPT AMOUNT",
                   "ACCOUNT BALANCE", "PASSED BY"]
        groups, n = [], 0
        for label, types in (("CLIENTS' RECEIPTS", ("client", "excess")),
                             ("COMMISSIONS RECEIPTS", ("commission", "insurer")),
                             ("MISCELLANEOUS RECEIPTS", ("other", "fund"))):
            rows, subtotal = [], 0.0
            for r in receipts.filtered(lambda x: x.receipt_type in types):
                n += 1
                subtotal += r.amount
                is_client = r.receipt_type in ("client", "excess")
                rows.append([
                    str(n), _fmt_date(r.date),
                    r.partner_id.broker_client_code or "" if is_client else "",
                    r.partner_id.name, r.name, r.payment_mode_id.name or "", r.mode_ref or "",
                    (r.narration or "").upper(), r.journal_id.name,
                    _fmt(r.amount), _fmt(balance(r.partner_id)) if is_client else "",
                    r.passed_by.name or "",
                ])
            if rows:
                groups.append({"label": label, "rows": rows,
                               "subtotal": ["", "", "", "", "", "", "", "", "SUB TOTAL", _fmt(subtotal), "", ""]})
        return {
            "title": "RECEIPTS LIST",
            "subtitle": f"SEARCH BY - {'ALL RECEIPTS' if self.search_by == 'all' else self.search_by.upper()} | "
                        f"{self._date_subtitle()} | Figures in KSHS (Kenya Shillings)",
            "headers": headers, "groups": groups, "totals": [],
        }

    def _payments_list(self):
        dom = [("state", "=", "approved"),
               ("date", ">=", self.date_from), ("date", "<=", self.date_to)]
        if self.search_by == "insurer" and self.insurer_id:
            dom.append(("insurer_id", "=", self.insurer_id.id))
        if self.search_by == "branch" and self.branch_id:
            dom.append(("branch_id", "=", self.branch_id.id))
        pays = self.env["broker.payment"].search(dom, order="date asc, id asc")
        headers = ["#", "DATE", "PAID FROM", "PAID TO", "PAYMENT NUMBER", "NARRATION",
                   "BRANCH", "INS. REF.", "REF NO", "AMOUNT"]
        sections, n = {}, 0
        for p in pays:
            n += 1
            label = "DIRECT PAYMENTS" if p.payee_type == "direct" else \
                dict(p._fields["payee_type"].selection).get(p.payee_type, p.payee_type).upper() + "S"
            narr = " ".join(filter(None, [
                (p.narration or "").upper(),
                f"INSURER RCPT NO. {p.insurer_receipt_no}" if p.insurer_receipt_no else "",
                f"DATED {_fmt_date(p.insurer_receipt_date)}" if p.insurer_receipt_date else ""]))
            if p.payee_type == "direct":
                paid_from, paid_to = p.partner_id.name, self._ins_short(p.insurer_id)
            else:
                paid_from, paid_to = p.journal_id.name or "", p.partner_id.name
            sections.setdefault(label, []).append((p.amount, [
                str(n), _fmt_date(p.date), paid_from, paid_to, p.name, narr,
                p.branch_id.name or "Head Office", "", p.mode_ref or "", _fmt(p.amount)]))
        groups = []
        for label, items in sections.items():
            groups.append({"label": label + "   Figures in KSHS (Kenya Shillings)",
                           "rows": [r for _a, r in items],
                           "subtotal": ["", "", "", "", "", "", "", "", "SUB TOTAL",
                                        _fmt(sum(a for a, _r in items))]})
        return {
            "title": "PAYMENTS LIST",
            "subtitle": f"SEARCH BY - {'ALL PAYMENTS' if self.search_by == 'all' else self.search_by.upper()} | "
                        f"{self._date_subtitle()}",
            "headers": headers, "groups": groups, "totals": [],
        }

    def _production_row(self, n, txn):
        sg = self._sign(txn)
        levies = txn.training_levy + txn.phcf + txn.stamp_duty
        others = txn.other_charges - txn.broker_discount
        items = ", ".join(txn.item_ids.mapped("item_id.description"))
        figures = [txn.basic_premium, txn.commission_amount, txn.policy_charges, levies, others, txn.due_premium]
        return [str(n), _fmt_date(txn.trans_date), txn.client_id.name,
                self._ins_short(txn.policy_id.insurer_line_ids[:1].insurer_id), items,
                txn.policy_id.policy_no or "", self._business(txn), txn.ref_no] + \
            [_fmt(sg * v) for v in figures], [sg * v for v in figures]

    def _production(self, title="PRODUCTION LIST"):
        txns = self._txns()
        mode = self.display_option
        grouped = {}
        for t in txns:
            key = self._unit(t) if mode in ("just_list", "group_branch", "group_department") else self._group_key(t, mode)
            grouped.setdefault(key, []).append(t)
        headers = ["#", "DATE", "INSURED", "INSURER", "INSURED ITEMS", "POLICY NO.",
                   "TYPE", "TRANS NO.", "PREMIUM", "COMM.", "ADMIN.", "LEVIES",
                   "OTHERS", "TOTAL"]
        groups, grand, n = [], [0.0] * 6, 0
        for label in sorted(grouped):
            rows, sums = [], [0.0] * 6
            for t in grouped[label]:
                n += 1
                row, vals = self._production_row(n, t)
                rows.append(row)
                sums = [a + b for a, b in zip(sums, vals)]
            grand = [a + b for a, b in zip(grand, sums)]
            groups.append({"label": label, "rows": rows,
                           "subtotal": ["", "", "", "", "", "", "", "Branch Totals"] + [_fmt(v) for v in sums]})
        totals = ["", "", "", "", "", "", "", "Currency Totals KSHS"] + [_fmt(v) for v in grand] if txns else []
        return {"title": title, "subtitle": self._date_subtitle(),
                "headers": headers, "groups": groups, "totals": totals}

    def _commissions(self):
        txns = self._txns()
        headers = ["#", "Date", "Insured", "Insurer", "Policy No.", "Business", "Trans No.",
                   "Basic Premium", "Rate %", "Comm.", "W.Tax", "Net Comm.", "Admin Fees",
                   "Others", "Total Income"]
        grouped = {}
        for t in txns:
            grouped.setdefault(self._unit(t), []).append(t)
        groups, grand, n = [], [0.0] * 6, 0
        for label in sorted(grouped):
            rows, sums = [], [0.0] * 6
            for t in grouped[label]:
                lines = t.commission_line_ids or []
                for cl in lines:
                    n += 1
                    vals = [cl.premium_base, cl.commission_amount, cl.wht_amount, cl.net_commission,
                            cl.admin_fees, cl.others]
                    rows.append([
                        str(n), _fmt_date(t.trans_date), t.client_id.name, self._ins_short(cl.insurer_id),
                        t.policy_id.policy_no or "", self._business(t), t.ref_no,
                        _fmt(cl.premium_base), f"{cl.rate_percent:g}", _fmt(cl.commission_amount),
                        _fmt(cl.wht_amount), _fmt(cl.net_commission), _fmt(cl.admin_fees),
                        _fmt(cl.others), _fmt(cl.total_income)])
                    sums = [a + b for a, b in zip(sums, vals)]
            sums_total = sums[3] + sums[4] + sums[5]
            grand = [a + b for a, b in zip(grand, sums)]
            groups.append({"label": label + "   KSHS", "rows": rows, "subtotal": [
                "", "", "", "", "", "", "Totals KSHS", _fmt(sums[0]), "", _fmt(sums[1]), _fmt(sums[2]),
                _fmt(sums[3]), _fmt(sums[4]), _fmt(sums[5]), _fmt(sums_total)]})
        gt = grand[3] + grand[4] + grand[5]
        totals = ["", "", "", "", "", "", "Grand Totals KSHS", _fmt(grand[0]), "", _fmt(grand[1]),
                  _fmt(grand[2]), _fmt(grand[3]), _fmt(grand[4]), _fmt(grand[5]), _fmt(gt)] if txns else []
        return {"title": "Booked Business Commissions List", "subtitle": self._date_subtitle(),
                "headers": headers, "groups": groups, "totals": totals}

    def _ira_spread(self):
        """IRA Spread of Business: by insurer (credit notes negative, co-insurance shared)."""
        agg = {}
        for t in self._txns():
            sg = self._sign(t)
            for line in t.policy_id.insurer_line_ids:
                share = (line.share_percent or 100.0) / 100.0
                a = agg.setdefault(line.insurer_id.id, {
                    "name": line.insurer_id.name, "policies": set(), "premiums": 0.0, "commissions": 0.0})
                a["policies"].add(t.policy_id.id)
                a["premiums"] += sg * t.basic_premium * share
                a["commissions"] += sg * t.commission_amount * share
        rows = [[str(i), v["name"], str(len(v["policies"])), _fmt(v["premiums"]), _fmt(v["commissions"])]
                for i, v in enumerate(sorted(agg.values(), key=lambda v: v["name"]), start=1)]
        return {
            "title": "IRA REPORT - SPREAD OF BUSINESS",
            "subtitle": f"{self._date_subtitle()} | Kenya Shillings",
            "headers": ["#", "Insurance Company", "No.", "Premiums", "Commissions"],
            "groups": [{"label": "", "rows": rows}],
            "totals": ["", "Totals", str(sum(len(v["policies"]) for v in agg.values())),
                       _fmt(sum(v["premiums"] for v in agg.values())),
                       _fmt(sum(v["commissions"] for v in agg.values()))] if agg else [],
        }

    def _ira_premiums(self):
        """IRA Premiums And Commissions: by policy class; `No.` column is optional."""
        agg = {}
        for t in self._txns():
            sg = self._sign(t)
            a = agg.setdefault(t.policy_class_id.id, {
                "name": t.policy_class_id.name, "policies": set(), "premiums": 0.0, "commissions": 0.0})
            a["policies"].add(t.policy_id.id)
            a["premiums"] += sg * t.basic_premium
            a["commissions"] += sg * t.commission_amount
        with_no = self.show_policy_count_per_class
        rows = []
        for i, v in enumerate(sorted(agg.values(), key=lambda v: v["name"]), start=1):
            row = [str(i), v["name"]]
            if with_no:
                row.append(str(len(v["policies"])))
            rows.append(row + [_fmt(v["premiums"]), _fmt(v["commissions"])])
        totals = ["", "Totals"] + ([str(sum(len(v["policies"]) for v in agg.values()))] if with_no else []) + [
            _fmt(sum(v["premiums"] for v in agg.values())), _fmt(sum(v["commissions"] for v in agg.values()))]
        return {
            "title": "IRA Report - Premiums And Commissions",
            "subtitle": f"{self._date_subtitle()} | Kenya Shillings",
            "headers": ["#", "Policy Class"] + (["No."] if with_no else []) + ["Premiums", "Commissions"],
            "groups": [{"label": "", "rows": rows}],
            "totals": totals if agg else [],
        }

    def _debtors(self):
        """Outstanding premiums per client with ageing (what Birthmark's debtors report shows)."""
        Aml = self.env["account.move.line"].sudo()
        today = self.date_to or fields.Date.today()
        dom = [("parent_state", "=", "posted"), ("reconciled", "=", False),
               ("account_id.account_type", "=", "asset_receivable"), ("date", "<=", today)]
        if self.search_by == "client" and self.partner_id:
            dom.append(("partner_id", "=", self.partner_id.id))
        per = {}
        for l in Aml.search(dom, order="date asc"):
            p = per.setdefault(l.partner_id.id, {"name": l.partner_id.name,
                                                  "code": l.partner_id.broker_client_code or "",
                                                  "b": [0.0] * 4, "unalloc": 0.0})
            amt = l.amount_residual
            if amt < 0:
                p["unalloc"] += -amt
                continue
            age = (today - l.date).days
            p["b"][0 if age <= 30 else 1 if age <= 60 else 2 if age <= 90 else 3] += amt
        rows, tot = [], [0.0] * 6
        for v in sorted(per.values(), key=lambda v: v["name"] or ""):
            outstanding = sum(v["b"])
            if not outstanding and not v["unalloc"]:
                continue
            vals = v["b"] + [outstanding, v["unalloc"]]
            for i, x in enumerate(vals):
                tot[i] += x
            rows.append([v["code"], v["name"]] + [_fmt(x) for x in vals])
        return {
            "title": "DEBTORS REPORT - OUTSTANDING PREMIUMS",
            "subtitle": f"As at {_fmt_date(today)} | Figures in KSHS",
            "headers": ["CLIENT ID", "NAME", "0-30", "31-60", "61-90", "OVER 90", "OUTSTANDING", "UNALLOCATED CREDIT"],
            "groups": [{"label": "", "rows": rows}],
            "totals": ["", "TOTAL"] + [_fmt(x) for x in tot] if rows else [],
        }

    def _kyc(self):
        clients = self.env["res.partner"].search([("is_broker_client", "=", True)], order="kyc_percent, name")
        rows = [[c.broker_client_code or "", c.name, f"{c.kyc_percent}%",
                 "COMPLIANT" if c.kyc_percent >= 80 else "NON-COMPLIANT"] for c in clients]
        return {
            "title": "CLIENTS KYC COMPLIANCE REPORT",
            "subtitle": f"{len(clients.filtered(lambda c: c.kyc_percent < 80))} client(s) below 80%",
            "headers": ["CLIENT ID", "NAME", "KYC DATA COMPLIANT", "STATUS"],
            "groups": [{"label": "", "rows": rows}], "totals": [],
        }

    # ------------------------------------------------------------------ act
    def action_view_report(self):
        self.ensure_one()
        builders = {
            "client_statement": self._client_statement,
            "insurer_statement": self._insurer_statement,
            "receipts_list": self._receipts_list,
            "payments_list": self._payments_list,
            "production_list": self._production,
            "commissions_list": self._commissions,
            "ira_spread": self._ira_spread,
            "ira_premiums": self._ira_premiums,
            "debtors": self._debtors,
            "kyc": self._kyc,
            "daily_analysis": lambda: self._production(title="DAILY ANALYSIS REPORT"),
        }
        data = builders[self.report_type]()
        data["options"] = {"report_type": self.report_type}
        return {
            "type": "ir.actions.report",
            "report_name": "insurance_broker_management.report_broker_generic",
            "data": data,
            "context": {"active_model": self._name},
        }
