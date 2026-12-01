# -*- coding: utf-8 -*-

from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase


class TestInvoiceModel(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env['res.partner'].create({
            'name': 'Billing Test Customer',
            'is_projectops_customer': True,
        })
        cls.user_finance = cls.env['res.users'].create({
            'name': 'Billing Finance',
            'login': 'billing_finance_inv',
            'email': 'billing_finance_inv@example.com',
            'group_ids': [(6, 0, [cls.env.ref('projectops_core.group_projectops_finance').id])],
        })
        cls.user_pm = cls.env['res.users'].create({
            'name': 'Billing PM',
            'login': 'billing_pm_inv',
            'email': 'billing_pm_inv@example.com',
            'group_ids': [(6, 0, [cls.env.ref('projectops_core.group_projectops_project_manager').id])],
        })
        cls.project = cls.env['project.project'].with_user(cls.user_pm).create({
            'project_code': 'PRJ-INV-01',
            'name': 'Invoice Test Project',
            'customer_id': cls.customer.id,
            'owner_user_id': cls.user_pm.id,
            'contract_value': 50000.0,
            'cost_budget': 30000.0,
        })

    def test_01_create_invoice_and_uniqueness(self):
        today = fields.Date.context_today(self)
        inv = self.env['projectops.invoice'].with_user(self.user_finance).create({
            'project_id': self.project.id,
            'invoice_number': 'INV-2026-001',
            'amount': 10000.0,
            'issue_date': today,
            'due_date': today + timedelta(days=30),
        })
        self.assertEqual(inv.status, 'draft')
        self.assertEqual(inv.paid_amount, 0.0)
        self.assertEqual(inv.outstanding_balance, 10000.0)
        self.assertEqual(inv.currency_id, self.project.currency_id)
        self.assertEqual(inv.customer_id, self.customer)

        with self.assertRaises(Exception):
            with self.env.cr.savepoint():
                self.env['projectops.invoice'].with_user(self.user_finance).create({
                    'project_id': self.project.id,
                    'invoice_number': 'INV-2026-001',
                    'amount': 5000.0,
                    'issue_date': today,
                    'due_date': today + timedelta(days=15),
                })

    def test_02_invoice_amount_and_date_validations(self):
        today = fields.Date.context_today(self)
        with self.assertRaises(ValidationError):
            self.env['projectops.invoice'].with_user(self.user_finance).create({
                'project_id': self.project.id,
                'invoice_number': 'INV-2026-ZERO',
                'amount': 0.0,
                'issue_date': today,
                'due_date': today + timedelta(days=10),
            })

        with self.assertRaises(ValidationError):
            self.env['projectops.invoice'].with_user(self.user_finance).create({
                'project_id': self.project.id,
                'invoice_number': 'INV-2026-BADDATE',
                'amount': 1000.0,
                'issue_date': today,
                'due_date': today - timedelta(days=1),
            })

    def test_03_lifecycle_and_overdue_detection(self):
        today = fields.Date.context_today(self)
        inv_overdue = self.env['projectops.invoice'].with_user(self.user_finance).create({
            'project_id': self.project.id,
            'invoice_number': 'INV-2026-OVR',
            'amount': 4000.0,
            'issue_date': today - timedelta(days=20),
            'due_date': today - timedelta(days=5),
        })
        # Draft invoices are not overdue
        self.assertFalse(inv_overdue.is_overdue)

        inv_overdue.with_user(self.user_finance).action_issue()
        self.assertEqual(inv_overdue.status, 'issued')
        self.assertTrue(inv_overdue.is_overdue)

        found_overdue = self.env['projectops.invoice'].with_user(self.user_finance).search([
            ('id', '=', inv_overdue.id),
            ('is_overdue', '=', True),
        ])
        self.assertEqual(found_overdue, inv_overdue)

        # Cannot unlink issued invoice
        with self.assertRaises(UserError):
            inv_overdue.with_user(self.user_finance).unlink()

        # Cancel unpaid issued invoice
        inv_overdue.with_user(self.user_finance).action_cancel()
        self.assertEqual(inv_overdue.status, 'cancelled')
        self.assertFalse(inv_overdue.is_overdue)
