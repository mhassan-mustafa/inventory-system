"""Show how many queries the same work needs, with and without optimization."""

from django.core.management.base import BaseCommand
from django.db import connection
from django.test.utils import CaptureQueriesContext

from catalog.models import Product
from catalog.serializers import product_detail_to_dict, product_to_dict
from orders.models import Order
from orders.serializers import order_detail_to_dict


class Command(BaseCommand):
    help = "Compare query counts with and without select_related and prefetch_related."

    def handle(self, *args, **options):
        self.compare(
            "20 products with their category",
            Product.objects.all()[:20],
            Product.objects.select_related("category")[:20],
            product_to_dict,
        )
        self.compare(
            "20 products with all details",
            Product.objects.all()[:20],
            Product.objects.with_details()[:20],
            product_detail_to_dict,
        )
        self.compare(
            "20 orders with their items",
            Order.objects.all()[:20],
            Order.objects.with_details()[:20],
            order_detail_to_dict,
        )

    def compare(self, title, plain, optimized, serialize):
        self.stdout.write(
            f"{title}: {self.count(plain, serialize)} queries, "
            f"optimized {self.count(optimized, serialize)}"
        )

    def count(self, queryset, serialize):
        with CaptureQueriesContext(connection) as queries:
            for instance in queryset:
                serialize(instance)
        return len(queries)
