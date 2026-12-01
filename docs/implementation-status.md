# Implementation Status

**Audit baseline:** repository inspection updated after Phase 5 Step 1, Step 2, Step 3, Step 4, Step 5, and Step 6 backend implementation.  
**Overall maturity:** Phase 5 backend foundation, delivery models, worklog/expense submission models, approval workflows/history, project cost tracking & budget utilization, and billing & payment tracking are implemented (customer, project, assignments, milestones, tasks, progress, overdue detection, hourly rates, worklogs, expenses, approvals, approval logs, cost calculations, budget utilization, invoices, payments, outstanding balances, overdue billing, security, and tests); backend project health/portfolio metrics and reporting data (Step 7) remain planned.

This document separates repository evidence from planned requirements. A feature should only be marked implemented after its code, access controls, and relevant tests have been reviewed.

## Confirmed implementation

| Component | Status | Evidence from repository audit |
|---|---|---|
| Odoo module metadata | Present | `projectops_core/__manifest__.py` |
| Python add-on package | Present | `projectops_core/__init__.py`, `projectops_core/models/__init__.py` |
| ProjectOps root menu | Present | `projectops_core/views/menu_views.xml` |
| Manifest dependencies | `base`, `mail`, `project`, `hr_hourly_cost`, `hr_timesheet`, `hr_expense` | `projectops_core/__manifest__.py` |
| Customer & Project models | Implemented (backend) | `projectops_core/models/res_partner.py`, `projectops_core/models/project_project.py` |
| Project assignments | Implemented (backend) | `projectops_core/models/project_assignment.py` (`projectops.assignment`) |
| Milestones | Implemented (backend) | `projectops_core/models/project_milestone.py` (`projectops.milestone`) |
| Tasks, progress & overdue | Implemented (backend) | `projectops_core/models/project_task.py` (`project.task`), `project_project.py` |
| Hourly rates & Worklogs | Implemented (backend) | `projectops_core/models/res_users.py` (`res.users`, `hr.employee`), `projectops_core/models/account_analytic_line.py` (`account.analytic.line`) |
| Expenses & Receipts | Implemented (backend) | `projectops_core/models/hr_expense.py` (`hr.expense`) |
| Approval workflows & history | Implemented (backend, Step 4) | `projectops_core/models/projectops_approval_log.py` (`projectops.approval.log`), `account_analytic_line.py`, `hr_expense.py` |
| Project cost & budget tracking | Implemented (backend, Step 5) | `project_project.py` (`approved_hours`, `recorded_labour_cost`, `recorded_expense_cost`, `recorded_project_cost`, `remaining_budget`, `budget_utilization`, `is_over_budget`, `estimated_contribution`), `account_analytic_line.py`, `hr_expense.py` (`recorded_cost`) |
| Billing & payment tracking | Implemented (backend, Step 6) | `projectops_core/models/projectops_invoice.py` (`projectops.invoice`), `projectops_core/models/projectops_payment.py` (`projectops.payment`), `project_project.py` (`invoice_ids`, `total_billed_amount`, `total_paid_amount`, `outstanding_billing_balance`, `overdue_invoice_count`, `has_overdue_billing`) |
| Security & access rules | Implemented (Step 1–6) | `projectops_core/security/projectops_security.xml`, `ir.model.access.csv`, field-level `groups=` restrictions |
| Automated tests | Implemented (Step 1–6) | `projectops_core/tests/` (69 test methods / 103 tests passing in `projectops_dev`) |

## Feature status

| Feature area | Status | What is missing |
|---|---|---|
| Customer management | Backend implemented | Custom ProjectOps customer views/actions |
| Project management | Backend implemented | Custom ProjectOps project views/actions; financial/cost fields |
| Tasks and milestones | Backend implemented | Custom ProjectOps task/milestone views/actions |
| Team assignments | Backend implemented | Assignment views/UI integration |
| Worklogs | Backend implemented (Step 3) | Custom ProjectOps worklog views/actions |
| Worklog approvals | Backend implemented (Step 4) | Approval UI buttons / rejection wizard views |
| Expenses | Backend implemented (Step 3) | Custom ProjectOps expense views/actions |
| Expense approvals | Backend implemented (Step 4) | Approval UI buttons / rejection wizard views |
| Cost calculations | Backend implemented (Step 5) | Custom ProjectOps cost fields in project/worklog/expense UI views |
| Budget utilization | Backend implemented (Step 5) | Custom ProjectOps budget utilization & over-budget UI views |
| Billing records | Implemented (backend, Step 6) | — |
| Payment tracking | Implemented (backend, Step 6) | — |
| Dashboards (backend metrics) | Planned | Portfolio/project dashboard aggregation methods |
| Project health | Planned | No health field, thresholds, or display |
| PDF reports | Planned | No QWeb report template or report action |
| Security and permissions | Implemented (Step 1–6) | Rules for Step 7 reporting if needed |
| Automated tests | Implemented (Step 1–6) | Tests for project health and reporting |

## Repository components not found during the audit

The `data/`, `report/`, `wizard/`, `controllers/`, `static/`, and `i18n/` directories are not yet present and will be added as their features are implemented.

The audit also found no repository-defined Docker setup, CI workflow, or Python dependency manifest (local Odoo 19 testing uses `odoo.conf` and `projectops_dev`).

## Important implementation rules for future updates

- Do not mark a feature implemented based only on a requirements or architecture document.
- Confirm both UI behavior and server-side model behavior.
- For sensitive records, verify access rights and record rules; hiding a menu or button is not sufficient.
- Add automated tests for approval authority, financial calculations, and access boundaries.
- Update this table when code and tests materially change.
- Keep planned model names and relationships labeled as proposals until fit-gap decisions are approved.

## Known open decisions

The project documentation still identifies decisions to finalize for Step 7, including project completion confirmation and project-health thresholds (approval authority, resubmission, zero-budget handling, post-approval immutability, currency/rounding rules, and billing/payment rules were resolved in Steps 3–6).

[Back to documentation index](README.md)
