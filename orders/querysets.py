from decimal import Decimal

from django.db import models
from django.db.models import DecimalField, F, Sum
from django.db.models.functions import Coalesce


class OrderQuerySet(models.QuerySet):
    def not_cancelled(self):
        return self.exclude(status=self.model.Status.CANCELLED)

    def with_details(self):
        """Load everything order_detail_to_dict() needs, up front."""
        return self.select_related("customer").prefetch_related("items__product")

    def with_totals(self):
        """
        Add a total_amount attribute to every order, calculated by PostgreSQL.

        Order.total() needs the items of each order in Python. This needs one
        query for the whole list, and the result can be used for sorting.
        """
        return self.annotate(
            total_amount=Coalesce(  # SUM of nothing is NULL, so fall back to 0
                Sum(F("items__quantity") * F("items__unit_price")),
                Decimal("0.00"),
                output_field=DecimalField(max_digits=14, decimal_places=2),
            )
        )
