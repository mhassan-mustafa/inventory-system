"""
Fill the database with sample data.

Any file in <app>/management/commands/ becomes a manage.py command with the
same name: uv run manage.py seed_data
"""

from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import Category, Product, ProductSpecification, ProductSupplier, Supplier
from core import sample_data


class Command(BaseCommand):
    help = "Create sample data. Safe to run more than once."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete ALL existing business data first.",
        )

    # All or nothing: if any line fails, no partial data is left behind.
    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            self.delete_everything()

        self.create_catalog()

        self.stdout.write(
            self.style.SUCCESS(
                f"Done: {Category.objects.count()} categories, {Product.objects.count()} products."
            )
        )

    def delete_everything(self):
        # Children before parents, because the foreign keys use PROTECT.
        Product.objects.all().delete()
        Category.objects.all().delete()
        Supplier.objects.all().delete()

    def create_catalog(self):
        categories = {}
        for name, description in sample_data.CATEGORIES.items():
            # Looks up by name. `defaults` is used only when creating.
            categories[name], _ = Category.objects.get_or_create(
                name=name, defaults={"description": description}
            )

        suppliers = {}
        for name, email, phone in sample_data.SUPPLIERS:
            suppliers[name], _ = Supplier.objects.get_or_create(
                name=name, defaults={"email": email, "phone": phone}
            )

        for category, name, sku, price, stock, reorder_level in sample_data.PRODUCTS:
            product, _ = Product.objects.get_or_create(
                sku=sku,
                defaults={
                    "category": categories[category],
                    "name": name,
                    "price": price,
                    "stock_quantity": stock,
                    "reorder_level": reorder_level,
                },
            )

            for supplier, cost_share, days in sample_data.SUPPLIERS_BY_CATEGORY[category]:
                ProductSupplier.objects.get_or_create(
                    product=product,
                    supplier=suppliers[supplier],
                    defaults={
                        "cost_price": round(Decimal(price) * Decimal(cost_share), 2),
                        "lead_time_days": days,
                    },
                )

            if sku in sample_data.SPECIFICATIONS:
                weight, dimensions, warranty = sample_data.SPECIFICATIONS[sku]
                ProductSpecification.objects.get_or_create(
                    product=product,
                    defaults={
                        "weight_grams": weight,
                        "dimensions": dimensions,
                        "warranty_months": warranty,
                    },
                )
