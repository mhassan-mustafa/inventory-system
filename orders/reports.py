"""Sales reports. Cancelled orders never count as sales."""

from django.db.models import Count, F, Sum
from django.db.models.functions import TruncMonth

from .models import Order, OrderItem

LINE_TOTAL = F("quantity") * F("unit_price")


def monthly_revenue():
    """Revenue and number of orders for each month."""
    return list(
        OrderItem.objects.exclude(order__status=Order.Status.CANCELLED)
        # values() followed by annotate() is Django's GROUP BY: one result
        # for each different month.
        .annotate(month=TruncMonth("order__placed_at"))
        .values("month")
        .annotate(
            revenue=Sum(LINE_TOTAL),
            # An order with three items appears three times, so count each
            # order only once.
            orders=Count("order", distinct=True),
        )
        .order_by("month")
    )


def best_sellers(limit):
    """The products that sold the most units."""
    return list(
        OrderItem.objects.exclude(order__status=Order.Status.CANCELLED)
        .values("product_id", name=F("product__name"), sku=F("product__sku"))
        .annotate(units_sold=Sum("quantity"), revenue=Sum(LINE_TOTAL))
        .order_by("-units_sold", "product_id")[:limit]
    )
