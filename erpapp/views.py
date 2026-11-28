import csv
from collections import defaultdict
from decimal import Decimal
from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render, redirect

from .models import (
    Invoice, RawMaterial, FinishedProduct, SalesOrder,
    ProductionRun, Purchase, Customer, Payment,
    BillOfMaterial, BOMItem, ProductionConsumption,
)


@login_required
def dashboard(request):
    raw_material_count = RawMaterial.objects.count()
    finished_product_count = FinishedProduct.objects.count()
    total_stock_items = raw_material_count + finished_product_count
    sales_order_count = SalesOrder.objects.count()
    pending_orders = SalesOrder.objects.filter(status="Pending").count()
    total_invoice = Invoice.objects.aggregate(total=Sum("total_amount"))["total"] or Decimal("0.00")
    paid_amount = Invoice.objects.aggregate(total=Sum("payments__amount"))["total"] or Decimal("0.00")
    total_outstanding = total_invoice - paid_amount
    context = {
        "raw_material_count": raw_material_count,
        "finished_product_count": finished_product_count,
        "total_stock_items": total_stock_items,
        "sales_order_count": sales_order_count,
        "pending_orders": pending_orders,
        "total_outstanding": total_outstanding,
    }
    return render(request, "erpapp/dashboard.html", context)


@login_required
def raw_material_list(request):
    materials = RawMaterial.objects.all().order_by("name")
    return render(request, "erpapp/raw_material_list.html", {"materials": materials})


@login_required
def raw_material_add(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        unit = request.POST.get("unit", "").strip()
        opening_stock = request.POST.get("opening_stock", "0")
        if not name or not unit:
            messages.error(request, "Name and unit are required.")
            return render(request, "erpapp/raw_material_form.html")
        try:
            opening_stock = Decimal(opening_stock)
            if opening_stock < 0:
                raise ValueError
        except Exception:
            messages.error(request, "Opening stock must be a positive number.")
            return render(request, "erpapp/raw_material_form.html")
        RawMaterial.objects.create(name=name, unit=unit, opening_stock=opening_stock, current_stock=opening_stock)
        messages.success(request, f"Raw material '{name}' added successfully.")
        return redirect("raw_material_list")
    return render(request, "erpapp/raw_material_form.html")


@login_required
def finished_product_list(request):
    products = FinishedProduct.objects.all().order_by("name")
    return render(request, "erpapp/finished_product_list.html", {"products": products})


@login_required
def finished_product_add(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        unit = request.POST.get("unit", "").strip()
        current_stock = request.POST.get("current_stock", "0")
        if not name or not unit:
            messages.error(request, "Name and unit are required.")
            return render(request, "erpapp/finished_product_form.html")
        try:
            current_stock = Decimal(current_stock)
            if current_stock < 0:
                raise ValueError
        except Exception:
            messages.error(request, "Stock must be a positive number.")
            return render(request, "erpapp/finished_product_form.html")
        FinishedProduct.objects.create(name=name, unit=unit, current_stock=current_stock)
        messages.success(request, f"Finished product '{name}' added successfully.")
        return redirect("finished_product_list")
    return render(request, "erpapp/finished_product_form.html")


@login_required
def purchase_list(request):
    purchases = Purchase.objects.select_related("raw_material").order_by("-purchase_date")
    return render(request, "erpapp/purchase_list.html", {"purchases": purchases})


@login_required
def purchase_add(request):
    materials = RawMaterial.objects.all().order_by("name")
    if request.method == "POST":
        material_id = request.POST.get("raw_material")
        quantity = request.POST.get("quantity", "0")
        unit_price = request.POST.get("unit_price", "0")
        try:
            material = RawMaterial.objects.get(pk=material_id)
            quantity = Decimal(quantity)
            unit_price = Decimal(unit_price)
            if quantity <= 0 or unit_price <= 0:
                raise ValueError
        except Exception:
            messages.error(request, "Please enter valid quantity and price.")
            return render(request, "erpapp/purchase_form.html", {"materials": materials})
        Purchase.objects.create(raw_material=material, quantity=quantity, unit_price=unit_price)
        messages.success(request, f"Purchase recorded. Stock updated for '{material.name}'.")
        return redirect("purchase_list")
    return render(request, "erpapp/purchase_form.html", {"materials": materials})


@login_required
def customer_list(request):
    customers = Customer.objects.all().order_by("name")
    return render(request, "erpapp/customer_list.html", {"customers": customers})


@login_required
def customer_add(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        customer_type = request.POST.get("customer_type", "").strip()
        state = request.POST.get("state", "").strip()
        gstin = request.POST.get("gstin", "").strip()
        address = request.POST.get("address", "").strip()
        if not name or not state:
            messages.error(request, "Name and state are required.")
            return render(request, "erpapp/customer_form.html")
        Customer.objects.create(name=name, customer_type=customer_type, state=state, gstin=gstin, address=address)
        messages.success(request, f"Customer '{name}' added successfully.")
        return redirect("customer_list")
    return render(request, "erpapp/customer_form.html")


@login_required
def sales_order_list(request):
    orders = SalesOrder.objects.select_related("customer", "product").order_by("-order_date")
    return render(request, "erpapp/sales_order_list.html", {"orders": orders})


@login_required
def sales_order_add(request):
    customers = Customer.objects.all().order_by("name")
    products = FinishedProduct.objects.all().order_by("name")
    if request.method == "POST":
        customer_id = request.POST.get("customer")
        product_id = request.POST.get("product")
        quantity = request.POST.get("quantity", "0")
        unit_price = request.POST.get("unit_price", "0")
        try:
            customer = Customer.objects.get(pk=customer_id)
            product = FinishedProduct.objects.get(pk=product_id)
            quantity = int(quantity)
            unit_price = Decimal(unit_price)
            if quantity <= 0 or unit_price <= 0:
                raise ValueError
        except Exception:
            messages.error(request, "Please fill all fields with valid values.")
            return render(request, "erpapp/sales_order_form.html", {"customers": customers, "products": products})
        SalesOrder.objects.create(customer=customer, product=product, quantity=quantity, unit_price=unit_price)
        messages.success(request, "Sales order created successfully.")
        return redirect("sales_order_list")
    return render(request, "erpapp/sales_order_form.html", {"customers": customers, "products": products})


@login_required
def sales_order_approve(request, order_id):
    order = get_object_or_404(SalesOrder, pk=order_id)
    if order.status == "Pending":
        order.status = "Approved"
        order.save()
        messages.success(request, f"Order #{order_id} approved.")
    else:
        messages.error(request, "Only pending orders can be approved.")
    return redirect("sales_order_list")


@login_required
def sales_order_reject(request, order_id):
    order = get_object_or_404(SalesOrder, pk=order_id)
    if order.status == "Pending":
        order.status = "Rejected"
        order.save()
        messages.success(request, f"Order #{order_id} rejected.")
    else:
        messages.error(request, "Only pending orders can be rejected.")
    return redirect("sales_order_list")


@login_required
def invoice_list(request):
    invoices = Invoice.objects.select_related("sales_order__customer", "sales_order__product").order_by("-invoice_date")
    return render(request, "erpapp/invoice_list.html", {"invoices": invoices})


@login_required
def invoice_create(request, order_id):
    order = get_object_or_404(SalesOrder, pk=order_id)
    if hasattr(order, "invoice"):
        messages.error(request, "Invoice already exists for this order.")
        return redirect("invoice_list")
    if order.status != "Approved":
        messages.error(request, "Only approved orders can be invoiced.")
        return redirect("sales_order_list")
    taxable = order.quantity * order.unit_price
    seller_state = "Tamil Nadu"
    buyer_state = order.customer.state
    if seller_state.lower() == buyer_state.lower():
        cgst = (taxable * Decimal("0.09")).quantize(Decimal("0.01"))
        sgst = (taxable * Decimal("0.09")).quantize(Decimal("0.01"))
        igst = Decimal("0.00")
    else:
        cgst = Decimal("0.00")
        sgst = Decimal("0.00")
        igst = (taxable * Decimal("0.18")).quantize(Decimal("0.01"))
    total = taxable + cgst + sgst + igst
    import datetime
    inv_num = f"INV-{datetime.date.today().strftime('%Y%m%d')}-{order.pk}"
    Invoice.objects.create(
        sales_order=order,
        invoice_number=inv_num,
        taxable_amount=taxable,
        cgst=cgst,
        sgst=sgst,
        igst=igst,
        total_amount=total,
    )
    messages.success(request, f"Invoice {inv_num} created successfully.")
    return redirect("invoice_list")


@login_required
def invoice_pdf(request, invoice_id):
    invoice = get_object_or_404(Invoice, pk=invoice_id)
    order = invoice.sales_order
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(50, 800, "SMARTFACTORY ERP")
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, 755, "TAX INVOICE")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, 715, f"Invoice Number: {invoice.invoice_number}")
    pdf.drawString(50, 695, f"Invoice Date: {invoice.invoice_date}")
    pdf.drawString(50, 665, f"Customer: {order.customer.name}")
    pdf.drawString(50, 645, f"State: {order.customer.state}")
    pdf.line(50, 620, 545, 620)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(50, 590, "Product")
    pdf.drawString(300, 590, "Quantity")
    pdf.drawString(420, 590, "Unit Price")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, 560, order.product.name)
    pdf.drawString(300, 560, str(order.quantity))
    pdf.drawString(420, 560, f"Rs. {order.unit_price}")
    pdf.line(50, 535, 545, 535)
    pdf.drawString(350, 505, f"Taxable Amount: Rs. {invoice.taxable_amount}")
    pdf.drawString(350, 480, f"CGST: Rs. {invoice.cgst}")
    pdf.drawString(350, 455, f"SGST: Rs. {invoice.sgst}")
    pdf.drawString(350, 430, f"IGST: Rs. {invoice.igst}")
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(350, 390, f"TOTAL: Rs. {invoice.total_amount}")
    pdf.setFont("Helvetica", 9)
    pdf.drawString(50, 100, "Demo invoice - verify seller GST details before official use.")
    pdf.save()
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{invoice.invoice_number}.pdf"'
    return response


@login_required
def payment_list(request):
    invoices = Invoice.objects.select_related("sales_order__customer").prefetch_related("payments").order_by("-invoice_date")
    data = []
    for inv in invoices:
        total_paid = inv.payments.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        outstanding = inv.total_amount - total_paid
        data.append({"invoice": inv, "total_paid": total_paid, "outstanding": outstanding})
    return render(request, "erpapp/payment_list.html", {"data": data})


@login_required
def payment_add(request, invoice_id):
    invoice = get_object_or_404(Invoice, pk=invoice_id)
    total_paid = invoice.payments.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    outstanding = invoice.total_amount - total_paid
    if request.method == "POST":
        amount = request.POST.get("amount", "0")
        method = request.POST.get("payment_method", "Cash")
        reference = request.POST.get("reference", "")
        try:
            amount = Decimal(amount)
            if amount <= 0:
                raise ValueError
            if amount > outstanding:
                messages.error(request, f"Amount exceeds outstanding balance of Rs. {outstanding}.")
                return render(request, "erpapp/payment_form.html", {"invoice": invoice, "outstanding": outstanding})
        except Exception:
            messages.error(request, "Enter a valid payment amount.")
            return render(request, "erpapp/payment_form.html", {"invoice": invoice, "outstanding": outstanding})
        Payment.objects.create(invoice=invoice, amount=amount, payment_method=method, reference=reference)
        messages.success(request, f"Payment of Rs. {amount} recorded.")
        return redirect("payment_list")
    return render(request, "erpapp/payment_form.html", {"invoice": invoice, "outstanding": outstanding})


@login_required
def production_run_list(request):
    runs = ProductionRun.objects.select_related("bom__product").order_by("-production_date")
    return render(request, "erpapp/production_run_list.html", {"runs": runs})


@login_required
def production_run_add(request):
    boms = BillOfMaterial.objects.select_related("product").all()
    if request.method == "POST":
        bom_id = request.POST.get("bom")
        planned_output = request.POST.get("planned_output", "0")
        try:
            bom = BillOfMaterial.objects.get(pk=bom_id)
            planned_output = Decimal(planned_output)
            if planned_output <= 0:
                raise ValueError
        except Exception:
            messages.error(request, "Select a valid BOM and enter planned output.")
            return render(request, "erpapp/production_run_form.html", {"boms": boms})
        ProductionRun.objects.create(bom=bom, planned_output=planned_output)
        messages.success(request, "Production run created.")
        return redirect("production_run_list")
    return render(request, "erpapp/production_run_form.html", {"boms": boms})


@login_required
def bom_list(request):
    boms = BillOfMaterial.objects.select_related("product").prefetch_related("items__raw_material").all()
    return render(request, "erpapp/bom_list.html", {"boms": boms})


@login_required
def production_variance_report(request):
    production_runs = ProductionRun.objects.select_related("bom__product").prefetch_related("bom__items__raw_material", "consumptions__raw_material").all().order_by("-production_date")
    report_data = []
    for run in production_runs:
        expected_usage = defaultdict(Decimal)
        actual_usage = defaultdict(Decimal)
        materials = {}
        batch_output = run.bom.batch_output
        if batch_output > 0:
            for item in run.bom.items.all():
                material_id = item.raw_material_id
                expected = item.quantity_required * run.planned_output / batch_output
                expected_usage[material_id] += expected
                materials[material_id] = item.raw_material
        for consumption in run.consumptions.all():
            material_id = consumption.raw_material_id
            actual_usage[material_id] += consumption.quantity_used
            materials[material_id] = consumption.raw_material
        material_variances = []
        for material_id in set(expected_usage.keys()) | set(actual_usage.keys()):
            expected = expected_usage[material_id]
            actual = actual_usage[material_id]
            material_variances.append({"material": materials[material_id], "expected": expected, "actual": actual, "variance": actual - expected})
        report_data.append({"run": run, "product": run.bom.product.name, "planned_output": run.planned_output, "actual_output": run.actual_output, "output_variance": run.actual_output - run.planned_output, "material_variances": material_variances})
    return render(request, "erpapp/production_variance.html", {"report_data": report_data})


@login_required
def raw_material_stock_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="raw_material_stock.csv"'
    writer = csv.writer(response)
    writer.writerow(["Raw Material", "Unit", "Opening Stock", "Current Stock"])
    for item in RawMaterial.objects.all():
        writer.writerow([item.name, item.unit, item.opening_stock, item.current_stock])
    return response


@login_required
def finished_goods_stock_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="finished_goods_stock.csv"'
    writer = csv.writer(response)
    writer.writerow(["Product", "Unit", "Current Stock"])
    for item in FinishedProduct.objects.all():
        writer.writerow([item.name, item.unit, item.current_stock])
    return response


@login_required
def sales_register_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="sales_register.csv"'
    writer = csv.writer(response)
    writer.writerow(["Invoice Number", "Invoice Date", "Customer", "State", "Product", "Quantity", "Taxable Amount", "CGST", "SGST", "IGST", "Total Amount"])
    for invoice in Invoice.objects.select_related("sales_order__customer", "sales_order__product"):
        order = invoice.sales_order
        writer.writerow([invoice.invoice_number, invoice.invoice_date, order.customer.name, order.customer.state, order.product.name, order.quantity, invoice.taxable_amount, invoice.cgst, invoice.sgst, invoice.igst, invoice.total_amount])
    return response


@login_required
def payment_outstanding_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="payment_outstanding.csv"'
    writer = csv.writer(response)
    writer.writerow(["Invoice Number", "Customer", "Invoice Total", "Total Paid", "Outstanding"])
    for invoice in Invoice.objects.select_related("sales_order__customer").prefetch_related("payments"):
        total_paid = invoice.payments.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        outstanding = invoice.total_amount - total_paid
        writer.writerow([invoice.invoice_number, invoice.sales_order.customer.name, invoice.total_amount, total_paid, outstanding])
    return response
