"""
Fill the database with sample data.

Any file in <app>/management/commands/ becomes a manage.py command with the
same name: uv run manage.py seed_data
"""

import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from catalog.models import Category, Product, ProductSpecification, ProductSupplier, Supplier
from core import sample_data
from inventory.models import StockMovement
from inventory.services import change_stock
from orders.models import Customer, Order
from orders.services import change_status, place_order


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
        self.create_customers()
        if not Order.objects.exists():
            self.create_orders()

        self.stdout.write(
            self.style.SUCCESS(
                f"Done: {Category.objects.count()} categories, {Product.objects.count()} products, "
                f"{Customer.objects.count()} customers, {Order.objects.count()} orders."
            )
        )

    def delete_everything(self):
        # Children before parents, because the foreign keys use PROTECT.
        Order.objects.all().delete()
        Customer.objects.all().delete()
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
            product, created = Product.objects.get_or_create(
                sku=sku,
                defaults={
                    "category": categories[category],
                    "name": name,
                    "price": price,
                    "reorder_level": reorder_level,
                },
            )
            if created and stock:
                movement = change_stock(product.pk, stock, StockMovement.Kind.OPENING)
                # Date it before the oldest sample order.
                movement.created_at = timezone.now() - timedelta(days=365)
                movement.save()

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

    def create_customers(self):
        for name, email, city in sample_data.CUSTOMERS:
            Customer.objects.get_or_create(email=email, defaults={"name": name, "city": city})

    def create_orders(self):
        # A fixed seed makes "random" choices the same for the whole team.
        rng = random.Random(42)
        customers = list(Customer.objects.order_by("pk"))
        products = list(Product.objects.filter(stock_quantity__gt=20).order_by("pk"))
        now = timezone.now()

        for number in range(sample_data.ORDER_COUNT):
            # Oldest first, spread over about six months.
            age_in_days = (sample_data.ORDER_COUNT - number) * 4
            chosen = rng.sample(products, k=rng.randint(1, 4))
            # Using the service means that stock and orders always match.
            order = place_order(
                customer=rng.choice(customers),
                quantities={product.pk: rng.randint(1, 3) for product in chosen},
            )
            for status in self.pick_statuses(rng, age_in_days):
                change_status(order.pk, status)
            # update() runs one UPDATE without loading or saving any object.
            placed_at = now - timedelta(days=age_in_days)
            Order.objects.filter(pk=order.pk).update(placed_at=placed_at)
            order.stock_movements.update(created_at=placed_at)

    def pick_statuses(self, rng, age_in_days):
        """Return the steps an order went through. Old orders are finished."""
        if rng.random() < 0.1:
            return [Order.Status.CANCELLED]
        if age_in_days > 30:
            return [Order.Status.SHIPPED, Order.Status.DELIVERED]
        if age_in_days > 12:
            return [Order.Status.SHIPPED]
        return []
