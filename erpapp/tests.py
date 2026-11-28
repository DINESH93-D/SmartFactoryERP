
from decimal import Decimal

from django.test import TestCase

from .models import (
    RawMaterial,
    FinishedProduct,
    BillOfMaterial,
    BOMItem,
    Purchase,
    Customer,
    SalesOrder,
    Invoice,
    Payment,
)


class SmartFactoryERPTests(TestCase):

    def setUp(self):
        self.flour = RawMaterial.objects.create(
            name="Test Flour",
            unit="kg",
            opening_stock=100,
            current_stock=100,
        )

        self.product = FinishedProduct.objects.create(
            name="Test Murukku",
            unit="packets",
            current_stock=0,
        )

        self.customer = Customer.objects.create(
            name="Test Retailer",
            customer_type="Retailer",
            state="Tamil Nadu",
        )

    def test_purchase_adds_raw_material_stock(self):
        Purchase.objects.create(
            raw_material=self.flour,
            quantity=20,
            unit_price=45,
        )

        self.flour.refresh_from_db()
        self.assertEqual(self.flour.current_stock, Decimal("120"))

    def test_purchase_cannot_be_edited(self):
        purchase = Purchase.objects.create(
            raw_material=self.flour,
            quantity=20,
            unit_price=45,
        )

        purchase.quantity = 30

        with self.assertRaises(ValueError):
            purchase.save()

    def test_sales_order_defaults_to_pending(self):
        order = SalesOrder.objects.create(
            customer=self.customer,
            product=self.product,
            quantity=10,
            unit_price=50,
        )

        self.assertEqual(order.status, "Pending")
        self.assertFalse(order.is_dispatched)

    def test_payment_is_linked_to_invoice(self):
        order = SalesOrder.objects.create(
            customer=self.customer,
            product=self.product,
            quantity=10,
            unit_price=50,
            status="Approved",
            is_dispatched=True,
        )

        invoice = Invoice.objects.create(
            sales_order=order,
            invoice_number="TEST-INV-001",
            taxable_amount=500,
            cgst=12.50,
            sgst=12.50,
            igst=0,
            total_amount=525,
        )

        Payment.objects.create(
            invoice=invoice,
            amount=200,
            payment_method="Cash",
        )

        paid = invoice.payments.first().amount
        outstanding = invoice.total_amount - paid

        self.assertEqual(outstanding, Decimal("325"))

    def test_finished_product_starts_with_zero_stock(self):
        self.assertEqual(
            self.product.current_stock,
            Decimal("0"),
        )
