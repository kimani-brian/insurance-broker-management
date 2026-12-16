# Documentation index

| File | What it is |
|---|---|
| `SCREENS_FIELDS_REPORTS.md` | **Master spec**: every Birthmark9 menu, screen, field, button, report and rule from the video, mapped to the Odoo implementation, with 65 PRD corrections, a prioritised gap analysis and open questions |
| `video/part_1_0000-1500.md` … `part_6_7500-end.md` | Frame-by-frame evidence per 15-minute window of the recording (timeline, screens, reports, arithmetic, deltas) |
| `ACCOUNTING_DESIGN.md` | How the broker money loop is booked in Odoo accounting (accounts, entries, allocation, WHT, commission modes) |
| `../prd.md`, `../architecture.md`, `../design.md` | Original gate documents (see the update note at the top of the PRD) |
| `../USER_GUIDE.md`, `../UAT_CHECKLIST.md` | Operating guide and acceptance checklist (mapped to the 27 automated tests) |
| `../scripts/seed_demo.py`, `../scripts/rebuild_db.sh` | Golden demo data and the database rebuild script (backs up first) |

Module: `custom_addons/insurance_broker_management` (single module). The source system's Claims, Medical
Fund, Payroll, DMS, CRM and Business Dev. menus were never opened in the session and are **out of scope**;
the spec keeps them as evidence, the build does not implement them.
