from django.urls import path

from . import views

app_name = "inventory"

urlpatterns = [
    path("stock-movements/", views.StockMovementListView.as_view(), name="stock-movement-list"),
    path("reports/stock/", views.stock_report_view, name="stock-report"),
]
