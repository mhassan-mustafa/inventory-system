from django.urls import path

from . import views
from .models import Order

app_name = "orders"

urlpatterns = [
    path("customers/", views.CustomerListView.as_view(), name="customer-list"),
    path("customers/<int:pk>/", views.CustomerDetailView.as_view(), name="customer-detail"),
    path("orders/", views.OrderListView.as_view(), name="order-list"),
    path("orders/<int:pk>/", views.OrderDetailView.as_view(), name="order-detail"),
    # One view for three URLs. The extra dict is passed to it as arguments.
    path(
        "orders/<int:pk>/ship/",
        views.order_change_status,
        {"new_status": Order.Status.SHIPPED},
        name="order-ship",
    ),
    path(
        "orders/<int:pk>/deliver/",
        views.order_change_status,
        {"new_status": Order.Status.DELIVERED},
        name="order-deliver",
    ),
    path(
        "orders/<int:pk>/cancel/",
        views.order_change_status,
        {"new_status": Order.Status.CANCELLED},
        name="order-cancel",
    ),
    path("reports/sales/", views.sales_report, name="sales-report"),
]
