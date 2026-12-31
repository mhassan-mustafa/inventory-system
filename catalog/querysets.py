from django.db import models
from django.db.models import F


class ProductQuerySet(models.QuerySet):
    """
    Named queries for products.

    Model methods answer questions about one object. QuerySet methods answer
    questions about many, and can be chained like filter():

        Product.objects.active().low_stock().order_by("name")
    """

    def active(self):
        return self.filter(is_active=True)

    def low_stock(self):
        # The same rule as Product.is_low_stock, but evaluated by PostgreSQL.
        return self.filter(stock_quantity__lte=F("reorder_level"))

    def with_details(self):
        """
        Load everything product_detail_to_dict() needs, up front.

        select_related: a JOIN in the same query. For relations that lead to
        ONE object (ForeignKey, OneToOneField).
        prefetch_related: one extra query, matched up in Python. For relations
        that lead to MANY objects (reverse ForeignKey, ManyToManyField).
        """
        return self.select_related("category", "specification").prefetch_related(
            "supplier_links__supplier"
        )

    def well_stocked(self):
        return self.filter(stock_quantity__gt=F("reorder_level"))
