"""Small helpers that create valid objects, so tests state only what matters."""

from itertools import count

from catalog.models import Category, Product
from orders.models import Customer

_numbers = count(1)


def make_category(**fields):
    fields.setdefault("name", f"Category {next(_numbers)}")
    return Category.objects.create(**fields)


def make_product(**fields):
    number = next(_numbers)
    fields.setdefault("name", f"Product {number}")
    fields.setdefault("sku", f"SKU-{number}")
    fields.setdefault("price", "10.00")
    if "category" not in fields:
        fields["category"] = make_category()
    return Product.objects.create(**fields)


def make_customer(**fields):
    number = next(_numbers)
    fields.setdefault("name", f"Customer {number}")
    fields.setdefault("email", f"customer{number}@test.example")
    return Customer.objects.create(**fields)
