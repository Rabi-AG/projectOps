# -*- coding: utf-8 -*-

from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase


class TestStep6Security(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env['res.partner'].create({
            'name': 'Step 6 Security Customer',
            'is_projectops_customer': True,
        })
        cls.user_ops = cls.env['res.users'].create({
            'name': 'Step6 Ops',
            'login': 'step6_ops',
            'email': 'step6_ops@example.com',
            'group_ids': [(6, 0, [cls.env.ref('projectops_core.group_projectops_manager').id])],
        })
        cls.user_finance = cls.env['res.users'].create({
            'name': 'Step6 Finance',
            'login': 'step6_finance',
            'email': 'step6_finance@example.com',
            'group_ids': [(6, 0, [cls.env.ref('projectops_core.group_projectops_finance').id])],
        })
        cls.user_pm = cls.env['res.users'].create({
            'name': 'Step6 PM',
            'login': 'step6_pm',
            'email': 'step6_pm@example.com',
            'group_ids': [(6, 0, [cls.env.ref('projectops_core.group_projectops_project_manager').id])],
        })
        cls.user_member = cls.env['res.users'].create({
            'name': 'Step6 Member',
            'login': 'step6_member',
            'email': 'step6_member@example.com',
            'group_ids': [(6, 0, [cls.env.ref('projectops_core.group_projectops_team_member').id])],
        })
        cls.project = cls.env['project.project'].with_user(cls.user_pm).create({
            'project_code': 'PRJ-SEC6-01',
            'name': 'Step 6 Security Project',
            'customer_id': cls.customer.id,
            'owner_user_id': cls.user_pm.id,
            'contract_value': 40000.0,
            'cost_budget': 20000.0,
        })
        cls.env['projectops.assignment'].with_user(cls.user_pm).create({
            'project_id': cls.project.id,
            'user_id': cls.user_member.id,
            'project_role': 'member',
        })
        today = fields.Date.context_today(cls)
        cls.invoice = cls.env['projectops.invoice'].with_user(cls.user_finance).create({
            'project_id': cls.project.id,
            'invoice_number': 'INV-SEC6-001',
            'amount': 12000.0,
            'issue_date': today,
            'due_date': today + timedelta(days=15),
        })
        cls.invoice.with_user(cls.user_finance).action_issue()
        cls.payment = cls.invoice.with_user(cls.user_finance).action_register_payment(amount=3000.0)

    def test_01_team_member_denied_billing_and_payment_access(self):
        with self.assertRaises(AccessError):
            self.env['projectops.invoice'].with_user(self.user_member).search([])

        with self.assertRaises(AccessError):
            self.invoice.with_user(self.user_member).read(['amount'])

        with self.assertRaises(AccessError):
            self.env['projectops.payment'].with_user(self.user_member).search([])

        with self.assertRaises(AccessError):
            self.payment.with_user(self.user_member).read(['amount'])

        project_member = self.project.with_user(self.user_member)
        for field_name in (
            'invoice_ids',
            'invoice_count',
            'total_billed_amount',
            'total_paid_amount',
            'outstanding_billing_balance',
            'overdue_invoice_count',
            'has_overdue_billing',
        ):
            with self.assertRaises(AccessError):
                project_member.read([field_name])

    def test_02_project_manager_read_only_on_billing_and_payments(self):
        inv_pm = self.invoice.with_user(self.user_pm)
        self.assertEqual(inv_pm.amount, 12000.0)
        self.assertEqual(inv_pm.outstanding_balance, 9000.0)
        self.assertEqual(self.payment.with_user(self.user_pm).amount, 3000.0)
        self.assertEqual(self.project.with_user(self.user_pm).outstanding_billing_balance, 9000.0)

        with self.assertRaises(AccessError):
            self.env['projectops.invoice'].with_user(self.user_pm).create({
                'project_id': self.project.id,
                'invoice_number': 'INV-PM-FAIL',
                'amount': 1000.0,
                'due_date': fields.Date.context_today(self),
            })

        with self.assertRaises(AccessError):
            inv_pm.write({'notes': 'Not allowed'})

        with self.assertRaises(AccessError):
            inv_pm.action_register_payment(amount=1000.0)

    def test_03_finance_and_ops_manager_can_manage_billing(self):
        today = fields.Date.context_today(self)
        inv_ops = self.env['projectops.invoice'].with_user(self.user_ops).create({
            'project_id': self.project.id,
            'invoice_number': 'INV-OPS-001',
            'amount': 5000.0,
            'issue_date': today,
            'due_date': today + timedelta(days=10),
        })
        inv_ops.with_user(self.user_ops).action_issue()
        pay_ops = inv_ops.with_user(self.user_ops).action_register_payment(amount=5000.0)
        self.assertEqual(inv_ops.status, 'paid')
        self.assertEqual(pay_ops.amount, 5000.0)
