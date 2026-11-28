from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),

    path("raw-materials/", views.raw_material_list, name="raw_material_list"),
    path("raw-materials/add/", views.raw_material_add, name="raw_material_add"),

    path("finished-products/", views.finished_product_list, name="finished_product_list"),
    path("finished-products/add/", views.finished_product_add, name="finished_product_add"),

    path("purchases/", views.purchase_list, name="purchase_list"),
    path("purchases/add/", views.purchase_add, name="purchase_add"),

    path("customers/", views.customer_list, name="customer_list"),
    path("customers/add/", views.customer_add, name="customer_add"),

    path("sales-orders/", views.sales_order_list, name="sales_order_list"),
    path("sales-orders/add/", views.sales_order_add, name="sales_order_add"),
    path("sales-orders/<int:order_id>/approve/", views.sales_order_approve, name="sales_order_approve"),
    path("sales-orders/<int:order_id>/reject/", views.sales_order_reject, name="sales_order_reject"),

    path("invoices/", views.invoice_list, name="invoice_list"),
    path("invoices/create/<int:order_id>/", views.invoice_create, name="invoice_create"),
    path("invoices/<int:invoice_id>/pdf/", views.invoice_pdf, name="invoice_pdf"),

    path("payments/", views.payment_list, name="payment_list"),
    path("payments/add/<int:invoice_id>/", views.payment_add, name="payment_add"),

    path("production/", views.production_run_list, name="production_run_list"),
    path("production/add/", views.production_run_add, name="production_run_add"),

    path("bom/", views.bom_list, name="bom_list"),

    path("reports/raw-materials/", views.raw_material_stock_csv, name="raw_material_stock_csv"),
    path("reports/finished-goods/", views.finished_goods_stock_csv, name="finished_goods_stock_csv"),
    path("reports/sales-register/", views.sales_register_csv, name="sales_register_csv"),
    path("reports/payments/", views.payment_outstanding_csv, name="payment_outstanding_csv"),
    path("reports/production-variance/", views.production_variance_report, name="production_variance_report"),
]
