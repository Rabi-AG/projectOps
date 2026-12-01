# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class ProjectProject(models.Model):
    _inherit = 'project.project'

    project_code = fields.Char(
        string='Project Code',
        required=True,
        copy=False,
        readonly=True,
        default='New',
        index=True,
        tracking=True,
        help='Unique identifier for the project (auto-generated as PRJ-0001, PRJ-0002, ...).',
    )
    customer_id = fields.Many2one(
        'res.partner',
        string='Customer',
        required=True,
        tracking=True,
        domain="['|', ('company_id', '=?', company_id), ('company_id', '=', False)]",
        help='Associated customer for this project.',
    )
    owner_user_id = fields.Many2one(
        'res.users',
        string='Project Owner',
        required=True,
        default=lambda self: self.env.user,
        tracking=True,
        help='Designated owner responsible for project oversight.',
    )
    start_date = fields.Date(
        string='Start Date',
        required=True,
        default=fields.Date.context_today,
        tracking=True,
        help='Project start date.',
    )
    end_date = fields.Date(
        string='Planned End Date',
        tracking=True,
        help='Planned completion date for the project.',
    )
    currency_id = fields.Many2one(
        'res.currency',
        string='Project Currency',
        compute='_compute_currency_id',
        store=True,
        readonly=False,
        default=lambda self: self.env.company.currency_id,
        help='Currency used for all project monetary calculations.',
    )
    contract_value = fields.Monetary(
        string='Contract Value',
        currency_field='currency_id',
        required=True,
        default=0.0,
        tracking=True,
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='Agreed total contract value for the project.',
    )
    cost_budget = fields.Monetary(
        string='Cost Budget',
        currency_field='currency_id',
        required=True,
        default=0.0,
        tracking=True,
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='Approved cost budget for labor and expenses.',
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('in_progress', 'In Progress'),
            ('completed', 'Completed'),
        ],
        string='Project Status',
        default='draft',
        required=True,
        copy=False,
        tracking=True,
        index=True,
        help='Current lifecycle status of the project.',
    )
    assignment_ids = fields.One2many(
        'projectops.assignment',
        'project_id',
        string='Team Assignments',
        help='Team members assigned to this project and their designated roles.',
    )
    assigned_user_ids = fields.Many2many(
        'res.users',
        string='Assigned Team Members',
        compute='_compute_assigned_user_ids',
        store=True,
        help='All active users currently assigned to this project.',
    )
    projectops_milestone_ids = fields.One2many(
        'projectops.milestone',
        'project_id',
        string='ProjectOps Milestones',
        help='Milestones defined for this project.',
    )
    projectops_milestone_count = fields.Integer(
        string='ProjectOps Milestone Count',
        compute='_compute_projectops_milestone_count',
    )
    progress = fields.Float(
        string='Progress (%)',
        compute='_compute_project_progress',
        store=True,
        help='Project delivery progress (%) = (Completed Tasks / Total Tasks) * 100 across active non-cancelled tasks.',
    )
    overdue_task_count = fields.Integer(
        string='Overdue Tasks',
        compute='_compute_overdue_tasks',
        help='Number of non-completed, non-cancelled tasks whose deadline has passed.',
    )
    has_overdue_tasks = fields.Boolean(
        string='Has Overdue Tasks',
        compute='_compute_overdue_tasks',
        search='_search_has_overdue_tasks',
        help='Indicates whether the project has at least one overdue task.',
    )
    worklog_ids = fields.One2many(
        'account.analytic.line',
        'project_id',
        string='Worklogs',
        help='Worklogs (timesheets) submitted for this project.',
    )
    worklog_count = fields.Integer(
        string='Worklog Count',
        compute='_compute_worklog_count',
    )
    expense_ids = fields.One2many(
        'hr.expense',
        'project_id',
        string='Expenses',
        help='Expenses submitted for this project.',
    )
    expense_count = fields.Integer(
        string='Expense Count',
        compute='_compute_expense_count',
    )
    approved_hours = fields.Float(
        string='Approved Hours',
        compute='_compute_project_costs',
        store=True,
        compute_sudo=True,
        digits=(16, 2),
        help='Total hours from approved worklogs on this project.',
    )
    recorded_labour_cost = fields.Monetary(
        string='Recorded Labour Cost',
        currency_field='currency_id',
        compute='_compute_project_costs',
        store=True,
        compute_sudo=True,
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='Total labour cost calculated strictly from approved worklogs.',
    )
    recorded_expense_cost = fields.Monetary(
        string='Recorded Expense Cost',
        currency_field='currency_id',
        compute='_compute_project_costs',
        store=True,
        compute_sudo=True,
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='Total expense cost calculated strictly from approved expenses.',
    )
    recorded_project_cost = fields.Monetary(
        string='Recorded Project Cost',
        currency_field='currency_id',
        compute='_compute_project_costs',
        store=True,
        compute_sudo=True,
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='Total recorded project cost (recorded labour cost + recorded expense cost).',
    )
    remaining_budget = fields.Monetary(
        string='Remaining Cost Budget',
        currency_field='currency_id',
        compute='_compute_budget_metrics',
        store=True,
        compute_sudo=True,
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='Remaining cost budget (cost budget - recorded project cost).',
    )
    budget_utilization = fields.Float(
        string='Budget Utilization (%)',
        compute='_compute_budget_metrics',
        store=True,
        compute_sudo=True,
        digits=(16, 2),
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='Percentage of cost budget utilized: (recorded project cost / cost budget) * 100.',
    )
    is_over_budget = fields.Boolean(
        string='Over Budget',
        compute='_compute_budget_metrics',
        store=True,
        compute_sudo=True,
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='True when cost budget is positive and recorded project cost exceeds cost budget.',
    )
    estimated_contribution = fields.Monetary(
        string='Estimated Project Contribution',
        currency_field='currency_id',
        compute='_compute_budget_metrics',
        store=True,
        compute_sudo=True,
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='Estimated project contribution (contract value - recorded project cost).',
    )
    invoice_ids = fields.One2many(
        'projectops.invoice',
        'project_id',
        string='Invoices',
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='Billing invoices associated with this project.',
    )
    invoice_count = fields.Integer(
        string='Invoice Count',
        compute='_compute_invoice_count',
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
    )
    total_billed_amount = fields.Monetary(
        string='Total Billed Amount',
        currency_field='currency_id',
        compute='_compute_billing_metrics',
        store=True,
        compute_sudo=True,
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='Total amount across issued, partially paid, and paid project invoices.',
    )
    total_paid_amount = fields.Monetary(
        string='Total Paid Amount',
        currency_field='currency_id',
        compute='_compute_billing_metrics',
        store=True,
        compute_sudo=True,
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='Total customer payments received across active project invoices.',
    )
    outstanding_billing_balance = fields.Monetary(
        string='Outstanding Billing Balance',
        currency_field='currency_id',
        compute='_compute_billing_metrics',
        store=True,
        compute_sudo=True,
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='Remaining unpaid billing balance (Total Billed Amount - Total Paid Amount).',
    )
    overdue_invoice_count = fields.Integer(
        string='Overdue Invoices',
        compute='_compute_overdue_invoices',
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='Number of issued or partially paid invoices past their due date.',
    )
    has_overdue_billing = fields.Boolean(
        string='Has Overdue Billing',
        compute='_compute_overdue_invoices',
        search='_search_has_overdue_billing',
        groups='projectops_core.group_projectops_project_manager,projectops_core.group_projectops_finance',
        help='True when the project has at least one overdue invoice.',
    )

    privacy_visibility = fields.Selection(
        default='followers',
    )

    _unique_project_code = models.Constraint(
        'UNIQUE(project_code)',
        'The project code must be unique.',
    )
    _check_project_dates = models.Constraint(
        'CHECK(end_date IS NULL OR start_date IS NULL OR end_date >= start_date)',
        'The planned end date cannot be earlier than the start date.',
    )
    _check_contract_value = models.Constraint(
        'CHECK(contract_value >= 0)',
        'Contract value must be non-negative.',
    )
    _check_cost_budget = models.Constraint(
        'CHECK(cost_budget >= 0)',
        'Cost budget must be non-negative.',
    )

    def _validate_project_vals(self, vals, is_create=True):
        if is_create and not vals.get('customer_id') and not vals.get('partner_id'):
            raise ValidationError("Every project must have a customer.")
        if is_create and not vals.get('owner_user_id') and not vals.get('user_id'):
            raise ValidationError("Every project must have a designated owner.")
        if 'project_code' in vals:
            code = vals.get('project_code')
            if not code or not str(code).strip():
                raise ValidationError("Project code cannot be empty.")
            duplicate = self.search([
                ('project_code', '=', str(code).strip()),
                ('id', 'not in', self.ids),
            ])
            if duplicate:
                raise ValidationError(f"Project code '{code}' already exists. Project codes must be unique.")
        start_date = vals.get('start_date') or (self.start_date if not is_create else None)
        end_date = vals.get('end_date') or (self.end_date if not is_create else None)
        if start_date and end_date and str(end_date) < str(start_date):
            raise ValidationError("The planned end date cannot be earlier than the start date.")
        if 'contract_value' in vals and vals.get('contract_value', 0.0) < 0.0:
            raise ValidationError("Contract value must be non-negative.")
        if 'cost_budget' in vals and vals.get('cost_budget', 0.0) < 0.0:
            raise ValidationError("Cost budget must be non-negative.")

    @api.depends('company_id')
    def _compute_currency_id(self):
        default_currency = self.env.company.currency_id
        for project in self:
            if not project.currency_id:
                project.currency_id = project.company_id.currency_id or default_currency

    @api.depends('assignment_ids.user_id', 'assignment_ids.active')
    def _compute_assigned_user_ids(self):
        for project in self:
            active_assignments = project.assignment_ids.filtered('active')
            project.assigned_user_ids = active_assignments.mapped('user_id')

    @api.depends('projectops_milestone_ids')
    def _compute_projectops_milestone_count(self):
        for project in self:
            project.projectops_milestone_count = len(project.projectops_milestone_ids)

    @api.depends('worklog_ids')
    def _compute_worklog_count(self):
        for project in self:
            project.worklog_count = len(project.worklog_ids)

    @api.depends('expense_ids')
    def _compute_expense_count(self):
        for project in self:
            project.expense_count = len(project.expense_ids)

    @api.depends('invoice_ids')
    def _compute_invoice_count(self):
        for project in self:
            project.invoice_count = len(project.sudo().invoice_ids)

    @api.depends(
        'currency_id',
        'company_id',
        'invoice_ids.status',
        'invoice_ids.amount',
        'invoice_ids.paid_amount',
        'invoice_ids.currency_id',
        'invoice_ids.issue_date',
    )
    def _compute_billing_metrics(self):
        today = fields.Date.context_today(self)
        for project in self:
            project_sudo = project.sudo()
            target_currency = project_sudo.currency_id or project_sudo.company_id.currency_id
            company = project_sudo.company_id or self.env.company
            active_invoices = project_sudo.invoice_ids.filtered(
                lambda inv: inv.status in ('issued', 'partially_paid', 'paid')
            )
            billed = 0.0
            paid = 0.0
            for inv in active_invoices:
                inv_currency = inv.currency_id or target_currency
                inv_amount = inv.amount or 0.0
                inv_paid = inv.paid_amount or 0.0
                if target_currency and inv_currency and inv_currency != target_currency:
                    conv_date = inv.issue_date or today
                    inv_amount = inv_currency._convert(inv_amount, target_currency, company, conv_date)
                    inv_paid = inv_currency._convert(inv_paid, target_currency, company, conv_date)
                billed += inv_amount
                paid += inv_paid

            if target_currency:
                billed = target_currency.round(billed)
                paid = target_currency.round(paid)
                balance = target_currency.round(billed - paid)
            else:
                balance = billed - paid

            project.total_billed_amount = billed
            project.total_paid_amount = paid
            project.outstanding_billing_balance = balance

    @api.depends('invoice_ids.due_date', 'invoice_ids.outstanding_balance', 'invoice_ids.status')
    def _compute_overdue_invoices(self):
        for project in self:
            overdue = project.sudo().invoice_ids.filtered('is_overdue')
            project.overdue_invoice_count = len(overdue)
            project.has_overdue_billing = bool(overdue)

    def _search_has_overdue_billing(self, operator, value):
        if operator not in ('=', '!=') or not isinstance(value, bool):
            raise UserError("Unsupported search operator for has_overdue_billing.")
        want_overdue = (operator == '=' and value) or (operator == '!=' and not value)
        overdue_invoices = self.env['projectops.invoice'].sudo().search([('is_overdue', '=', True)])
        project_ids = overdue_invoices.mapped('project_id').ids
        if want_overdue:
            return [('id', 'in', project_ids)]
        return [('id', 'not in', project_ids)]

    @api.depends(
        'currency_id',
        'company_id',
        'worklog_ids.status',
        'worklog_ids.unit_amount',
        'worklog_ids.hourly_rate_snapshot',
        'worklog_ids.recorded_cost',
        'worklog_ids.currency_id',
        'worklog_ids.date',
        'expense_ids.status',
        'expense_ids.total_amount',
        'expense_ids.total_amount_currency',
        'expense_ids.recorded_cost',
        'expense_ids.currency_id',
        'expense_ids.date',
    )
    def _compute_project_costs(self):
        for project in self:
            project_sudo = project.sudo()
            target_currency = project_sudo.currency_id or project_sudo.company_id.currency_id
            approved_worklogs = project_sudo.worklog_ids.filtered(lambda w: w.status == 'approved')
            approved_expenses = project_sudo.expense_ids.filtered(lambda e: e.status == 'approved')

            approved_hours = sum(approved_worklogs.mapped('unit_amount'))
            labour_cost = sum(w._get_recorded_cost_in_currency(target_currency) for w in approved_worklogs)
            expense_cost = sum(e._get_recorded_cost_in_currency(target_currency) for e in approved_expenses)

            if target_currency:
                labour_cost = target_currency.round(labour_cost)
                expense_cost = target_currency.round(expense_cost)
                total_cost = target_currency.round(labour_cost + expense_cost)
            else:
                total_cost = labour_cost + expense_cost

            project.approved_hours = round(approved_hours, 2)
            project.recorded_labour_cost = labour_cost
            project.recorded_expense_cost = expense_cost
            project.recorded_project_cost = total_cost

    @api.depends('cost_budget', 'contract_value', 'recorded_project_cost', 'currency_id', 'company_id')
    def _compute_budget_metrics(self):
        for project in self:
            project_sudo = project.sudo()
            currency = project_sudo.currency_id or project_sudo.company_id.currency_id
            cost = project_sudo.recorded_project_cost or 0.0
            budget = project_sudo.cost_budget or 0.0
            contract = project_sudo.contract_value or 0.0

            remaining = budget - cost
            contribution = contract - cost
            if currency:
                remaining = currency.round(remaining)
                contribution = currency.round(contribution)

            project.remaining_budget = remaining
            project.estimated_contribution = contribution
            if budget > 0.0:
                project.budget_utilization = round((cost / budget) * 100.0, 2)
                project.is_over_budget = cost > budget
            else:
                project.budget_utilization = 0.0
                project.is_over_budget = False

    @api.depends('task_ids.status', 'task_ids.active')
    def _compute_project_progress(self):
        for project in self:
            active_tasks = project.task_ids.filtered(lambda t: t.active and t.status != 'cancelled')
            if not active_tasks:
                project.progress = 0.0
            else:
                completed_count = len(active_tasks.filtered(lambda t: t.status == 'done'))
                project.progress = round((completed_count / len(active_tasks)) * 100.0, 2)

    @api.depends('task_ids.deadline', 'task_ids.date_deadline', 'task_ids.status', 'task_ids.is_closed', 'task_ids.active')
    def _compute_overdue_tasks(self):
        for project in self:
            overdue = project.task_ids.filtered(lambda t: t.active and t.is_overdue)
            project.overdue_task_count = len(overdue)
            project.has_overdue_tasks = bool(overdue)

    def _search_has_overdue_tasks(self, operator, value):
        if operator not in ('=', '!=') or not isinstance(value, bool):
            raise UserError("Unsupported search operator for has_overdue_tasks.")
        want_overdue = (operator == '=' and value) or (operator == '!=' and not value)
        overdue_tasks = self.env['project.task'].search([('is_overdue', '=', True), ('active', '=', True)])
        project_ids = overdue_tasks.mapped('project_id').ids
        if want_overdue:
            return [('id', 'in', project_ids)]
        return [('id', 'not in', project_ids)]

    # Synchronize ProjectOps fields with native Odoo project.project fields
    @api.onchange('customer_id')
    def _onchange_customer_id(self):
        if self.customer_id:
            self.partner_id = self.customer_id

    @api.onchange('owner_user_id')
    def _onchange_owner_user_id(self):
        if self.owner_user_id:
            self.user_id = self.owner_user_id

    @api.onchange('start_date')
    def _onchange_start_date(self):
        if self.start_date:
            self.date_start = self.start_date

    @api.onchange('end_date')
    def _onchange_end_date(self):
        if self.end_date:
            self.date = self.end_date

    @api.model
    def _get_next_project_code_number(self):
        """Return the next available sequential integer for PRJ-XXXX codes."""
        existing_codes = self.sudo().search([
            ('project_code', '=like', 'PRJ-%'),
        ]).mapped('project_code')
        max_num = 0
        for code in existing_codes:
            suffix = code[4:]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
        return max_num + 1

    @api.model_create_multi
    def create(self, vals_list):
        next_num = None
        for vals in vals_list:
            if not vals.get('project_code') or str(vals.get('project_code')).strip() in ('', 'New'):
                if next_num is None:
                    next_num = self._get_next_project_code_number()
                vals['project_code'] = f'PRJ-{next_num:04d}'
                next_num += 1
            self._validate_project_vals(vals, is_create=True)
            if 'customer_id' in vals and 'partner_id' not in vals:
                vals['partner_id'] = vals['customer_id']
            elif 'partner_id' in vals and 'customer_id' not in vals:
                vals['customer_id'] = vals['partner_id']

            if 'owner_user_id' in vals and 'user_id' not in vals:
                vals['user_id'] = vals['owner_user_id']
            elif 'user_id' in vals and 'owner_user_id' not in vals:
                vals['owner_user_id'] = vals['user_id']

            if 'start_date' in vals and 'date_start' not in vals:
                vals['date_start'] = vals['start_date']
            elif 'date_start' in vals and 'start_date' not in vals:
                vals['start_date'] = vals['date_start']

            if 'end_date' in vals and 'date' not in vals:
                vals['date'] = vals['end_date']
            elif 'date' in vals and 'end_date' not in vals:
                vals['end_date'] = vals['date']

        return super().create(vals_list)

    def write(self, vals):
        self._validate_project_vals(vals, is_create=False)
        if 'customer_id' in vals and 'partner_id' not in vals:
            vals['partner_id'] = vals['customer_id']
        elif 'partner_id' in vals and 'customer_id' not in vals:
            vals['customer_id'] = vals['partner_id']

        if 'owner_user_id' in vals and 'user_id' not in vals:
            vals['user_id'] = vals['owner_user_id']
        elif 'user_id' in vals and 'owner_user_id' not in vals:
            vals['owner_user_id'] = vals['user_id']

        if 'start_date' in vals and 'date_start' not in vals:
            vals['date_start'] = vals['start_date']
        elif 'date_start' in vals and 'start_date' not in vals:
            vals['start_date'] = vals['date_start']

        if 'end_date' in vals and 'date' not in vals:
            vals['date'] = vals['end_date']
        elif 'date' in vals and 'end_date' not in vals:
            vals['end_date'] = vals['date']

        return super().write(vals)

    @api.constrains('project_code')
    def _check_project_code_unique(self):
        for project in self:
            if not project.project_code or not project.project_code.strip():
                raise ValidationError("Project code cannot be empty.")
            duplicate = self.search([
                ('project_code', '=', project.project_code.strip()),
                ('id', '!=', project.id),
            ])
            if duplicate:
                raise ValidationError(f"Project code '{project.project_code}' already exists. Project codes must be unique.")

    @api.constrains('start_date', 'end_date')
    def _check_dates_consistency(self):
        for project in self:
            if project.start_date and project.end_date and project.end_date < project.start_date:
                raise ValidationError("The planned end date cannot be earlier than the start date.")

    @api.constrains('contract_value', 'cost_budget')
    def _check_financial_values(self):
        for project in self:
            if project.contract_value < 0.0:
                raise ValidationError("Contract value must be non-negative.")
            if project.cost_budget < 0.0:
                raise ValidationError("Cost budget must be non-negative.")

    @api.constrains('customer_id')
    def _check_customer_required(self):
        for project in self:
            if not project.customer_id:
                raise ValidationError("Every project must have a customer.")

    @api.constrains('owner_user_id')
    def _check_owner_required(self):
        for project in self:
            if not project.owner_user_id:
                raise ValidationError("Every project must have a designated owner.")

    # Lifecycle workflow methods
    def action_activate(self):
        for project in self:
            if project.state != 'draft':
                raise UserError("Only draft projects can be activated.")
            if not project.customer_id:
                raise UserError("A customer must be assigned before activating the project.")
            if not project.owner_user_id:
                raise UserError("An owner must be designated before activating the project.")
            project.state = 'in_progress'

    def action_complete(self):
        for project in self:
            if project.state != 'in_progress':
                raise UserError("Only in-progress projects can be marked as completed.")
            project.state = 'completed'

    def action_reset_draft(self):
        for project in self:
            if project.state == 'completed' and not self.env.user.has_group('projectops_core.group_projectops_manager'):
                raise UserError("Only an Operations Manager can reopen a completed project.")
            project.state = 'draft'
