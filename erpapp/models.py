
from django.db import models


class RawMaterial(models.Model):
    name = models.CharField(max_length=100)
    unit = models.CharField(max_length=20)
    opening_stock = models.DecimalField(max_digits=10, decimal_places=2)
    current_stock = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.name


class FinishedProduct(models.Model):
    name = models.CharField(max_length=100)
    unit = models.CharField(max_length=20)
    current_stock = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.name


class BillOfMaterial(models.Model):
    product = models.ForeignKey(FinishedProduct, on_delete=models.CASCADE)
    batch_output = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.product.name


class BOMItem(models.Model):
    bom = models.ForeignKey(
        BillOfMaterial, on_delete=models.CASCADE, related_name="items"
    )
    raw_material = models.ForeignKey(RawMaterial, on_delete=models.CASCADE)
    quantity_required = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.raw_material.name


class ProductionRun(models.Model):
    bom = models.ForeignKey(BillOfMaterial, on_delete=models.CASCADE)
    planned_output = models.DecimalField(max_digits=10, decimal_places=2)
    actual_output = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    production_date = models.DateField(auto_now_add=True)
    is_completed = models.BooleanField(default=False)

    def __str__(self):
        return self.bom.product.name


class ProductionConsumption(models.Model):
    production_run = models.ForeignKey(
        ProductionRun, on_delete=models.CASCADE, related_name="consumptions"
    )
    raw_material = models.ForeignKey(RawMaterial, on_delete=models.CASCADE)
    quantity_used = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.raw_material.name


class Purchase(models.Model):
    raw_material = models.ForeignKey(RawMaterial, on_delete=models.CASCADE)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    purchase_date = models.DateField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("Existing purchases cannot be edited.")

        super().save(*args, **kwargs)

        material = self.raw_material
        material.current_stock += self.quantity
        material.save(update_fields=["current_stock"])

    def __str__(self):
        return self.raw_material.name


class Customer(models.Model):
    CUSTOMER_TYPES = [
        ("Retailer", "Retailer"),
        ("Distributor", "Distributor"),
    ]

    name = models.CharField(max_length=100)
    customer_type = models.CharField(
        max_length=20,
        choices=CUSTOMER_TYPES
    )
    state = models.CharField(max_length=100)
    gstin = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)

    def __str__(self):
        return self.name


class SalesOrder(models.Model):
    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
    ]

    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    product = models.ForeignKey(FinishedProduct, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    order_date = models.DateField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Pending"
    )
    is_dispatched = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.customer.name} - {self.product.name}"


class Invoice(models.Model):
    sales_order = models.OneToOneField(
        SalesOrder,
        on_delete=models.CASCADE
    )
    invoice_number = models.CharField(max_length=30, unique=True)
    invoice_date = models.DateField(auto_now_add=True)

    taxable_amount = models.DecimalField(
        max_digits=10, decimal_places=2
    )
    cgst = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )
    sgst = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )
    igst = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )
    total_amount = models.DecimalField(
        max_digits=10, decimal_places=2
    )

    def __str__(self):
        return self.invoice_number


class Payment(models.Model):
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name="payments"
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )
    payment_date = models.DateField(auto_now_add=True)
    payment_method = models.CharField(
        max_length=30,
        default="Cash"
    )
    reference = models.CharField(
        max_length=100,
        blank=True
    )

    def __str__(self):
        return f"{self.invoice.invoice_number} - Rs. {self.amount}"
