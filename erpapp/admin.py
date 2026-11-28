
from decimal import Decimal

from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum

from .models import (
    RawMaterial,
    FinishedProduct,
    BillOfMaterial,
    BOMItem,
    ProductionRun,
    ProductionConsumption,
    Purchase,
    Customer,
    SalesOrder,
    Invoice,
    Payment,
)


@admin.action(description="Complete selected production runs")
def complete_production(modeladmin, request, queryset):
    for run in queryset:
        try:
            with transaction.atomic():
                production = ProductionRun.objects.select_for_update().get(
                    pk=run.pk
                )

                if production.is_completed:
                    raise ValidationError("Already completed.")

                consumptions = production.consumptions.all()

                if not consumptions.exists():
                    raise ValidationError("No material consumption recorded.")

                for item in consumptions:
                    material = RawMaterial.objects.select_for_update().get(
                        pk=item.raw_material_id
                    )

                    if material.current_stock < item.quantity_used:
                        raise ValidationError(
                            f"Insufficient stock: {material.name}"
                        )

                    material.current_stock -= item.quantity_used
                    material.save(update_fields=["current_stock"])

                product = FinishedProduct.objects.select_for_update().get(
                    pk=production.bom.product_id
                )

                product.current_stock += production.actual_output
                product.save(update_fields=["current_stock"])

                production.is_completed = True
                production.save(update_fields=["is_completed"])

            modeladmin.message_user(
                request, f"{production} completed. Stock updated.",
                messages.SUCCESS
            )

        except ValidationError as error:
            modeladmin.message_user(
                request, f"{run}: {error}", messages.ERROR
            )


@admin.action(description="Approve selected sales orders")
def approve_orders(modeladmin, request, queryset):
    updated = queryset.filter(status="Pending").update(status="Approved")
    modeladmin.message_user(
        request, f"{updated} order(s) approved.", messages.SUCCESS
    )


@admin.action(description="Reject selected sales orders")
def reject_orders(modeladmin, request, queryset):
    updated = queryset.filter(status="Pending").update(status="Rejected")
    modeladmin.message_user(
        request, f"{updated} order(s) rejected.", messages.SUCCESS
    )


@admin.action(description="Dispatch selected approved orders")
def dispatch_orders(modeladmin, request, queryset):
    for order in queryset:
        try:
            with transaction.atomic():
                sales_order = SalesOrder.objects.select_for_update().get(
                    pk=order.pk
                )

                if sales_order.status != "Approved":
                    raise ValidationError("Order is not approved.")

                if sales_order.is_dispatched:
                    raise ValidationError("Order already dispatched.")

                product = FinishedProduct.objects.select_for_update().get(
                    pk=sales_order.product_id
                )

                if product.current_stock < sales_order.quantity:
                    raise ValidationError("Insufficient finished stock.")

                product.current_stock -= sales_order.quantity
                product.save(update_fields=["current_stock"])

                sales_order.is_dispatched = True
                sales_order.save(update_fields=["is_dispatched"])

            modeladmin.message_user(
                request, f"{sales_order} dispatched successfully.",
                messages.SUCCESS
            )

        except ValidationError as error:
            modeladmin.message_user(
                request, f"{order}: {error}", messages.ERROR
            )


@admin.action(description="Generate GST invoices for dispatched orders")
def generate_invoices(modeladmin, request, queryset):
    for order in queryset:
        try:
            with transaction.atomic():
                sales_order = SalesOrder.objects.select_for_update().get(
                    pk=order.pk
                )

                if not sales_order.is_dispatched:
                    raise ValidationError("Dispatch the order first.")

                if hasattr(sales_order, "invoice"):
                    raise ValidationError("Invoice already exists.")

                taxable = (
                    Decimal(sales_order.quantity) * sales_order.unit_price
                ).quantize(Decimal("0.01"))

                gst_rate = Decimal("0.05")

                if sales_order.customer.state.strip().lower() == "tamil nadu":
                    cgst = (taxable * Decimal("0.025")).quantize(
                        Decimal("0.01")
                    )
                    sgst = cgst
                    igst = Decimal("0.00")
                else:
                    cgst = Decimal("0.00")
                    sgst = Decimal("0.00")
                    igst = (taxable * gst_rate).quantize(
                        Decimal("0.01")
                    )

                total = taxable + cgst + sgst + igst

                Invoice.objects.create(
                    sales_order=sales_order,
                    invoice_number=f"INV-{sales_order.pk:05d}",
                    taxable_amount=taxable,
                    cgst=cgst,
                    sgst=sgst,
                    igst=igst,
                    total_amount=total,
                )

            modeladmin.message_user(
                request,
                f"Invoice generated for {sales_order}. Total: Rs. {total}",
                messages.SUCCESS
            )

        except ValidationError as error:
            modeladmin.message_user(
                request, f"{order}: {error}", messages.ERROR
            )


admin.site.register(RawMaterial)
admin.site.register(FinishedProduct)
admin.site.register(BillOfMaterial)
admin.site.register(BOMItem)
admin.site.register(ProductionConsumption)
admin.site.register(Purchase)
admin.site.register(Customer)
admin.site.register(Payment)


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = (
        "invoice_number",
        "total_amount",
        "total_paid",
        "outstanding",
    )

    def total_paid(self, obj):
        result = obj.payments.aggregate(
            total=Sum("amount")
        )["total"]
        return result or Decimal("0.00")

    total_paid.short_description = "Total Paid"

    def outstanding(self, obj):
        return obj.total_amount - self.total_paid(obj)

    outstanding.short_description = "Outstanding"


@admin.register(ProductionRun)
class ProductionRunAdmin(admin.ModelAdmin):
    list_display = (
        "bom", "planned_output", "actual_output", "is_completed",
    )
    actions = [complete_production]


@admin.register(SalesOrder)
class SalesOrderAdmin(admin.ModelAdmin):
    list_display = (
        "customer",
        "product",
        "quantity",
        "unit_price",
        "status",
        "is_dispatched",
        "order_date",
    )
    list_filter = ("status", "is_dispatched", "customer")
    actions = [
        approve_orders,
        reject_orders,
        dispatch_orders,
        generate_invoices,
    ]
