"""
Report queries. The database does the calculations, and Python only receives
the finished rows.
"""

from django.db.models import Count, F, Q, Sum
from django.db.models.functions import Coalesce

from catalog.models import Category, Product


def stock_report():
    # aggregate() returns one dict for the whole QuerySet.
    totals = Product.objects.aggregate(
        products=Count("pk"),
        units=Coalesce(Sum("stock_quantity"), 0),
        # filter= counts only matching rows, so one query answers everything.
        low_stock=Count("pk", filter=Q(stock_quantity__lte=F("reorder_level"))),
        out_of_stock=Count("pk", filter=Q(stock_quantity=0)),
        value=Sum(F("stock_quantity") * F("price")),
    )

    # annotate() adds a value to every row, here to every category.
    # values() at the end returns dicts instead of model instances.
    by_category = (
        Category.objects.annotate(
            product_count=Count("products"),
            units=Coalesce(Sum("products__stock_quantity"), 0),
            value=Sum(F("products__stock_quantity") * F("products__price")),
        )
        .order_by(F("value").desc(nulls_last=True), "name")
        .values("id", "name", "product_count", "units", "value")
    )
    return {"totals": totals, "by_category": list(by_category)}
