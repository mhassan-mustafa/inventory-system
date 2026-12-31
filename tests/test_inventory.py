from io import StringIO

from django.core.management import call_command
from django.db.models import Sum
from django.test import TestCase

from catalog.models import Product
from inventory.reports import stock_report
from orders.models import Order

from .factories import make_product


class StockMovementTests(TestCase):
    def setUp(self):
        self.product = make_product(stock_quantity=0)

    def post(self, **data):
        data = {"product_id": self.product.pk, **data}
        return self.client.post("/api/stock-movements/", data, content_type="application/json")

    def test_restock_updates_the_product(self):
        response = self.post(kind="restock", quantity=7)

        self.assertEqual(response.status_code, 201)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 7)

    def test_stock_cannot_become_negative(self):
        self.assertEqual(self.post(kind="adjustment", quantity=-1).status_code, 409)

    def test_invalid_values_return_400(self):
        cases = [
            {"kind": "sale", "quantity": 1},
            {"kind": "restock", "quantity": -1},
            {"kind": "restock", "quantity": 0},
            {"kind": "restock", "quantity": 1.5},
            {"kind": "restock", "quantity": 1, "note": 5},
        ]
        for data in cases:
            with self.subTest(data=data):
                self.assertEqual(self.post(**data).status_code, 400)


class StockReportTests(TestCase):
    def test_totals(self):
        make_product(price=10, stock_quantity=3, reorder_level=5)
        make_product(price=2, stock_quantity=100, reorder_level=5)

        totals = stock_report()["totals"]

        self.assertEqual((totals["units"], totals["value"], totals["low_stock"]), (103, 230, 1))


class SeedDataTests(TestCase):
    def test_seeding_twice_creates_no_duplicates_and_stock_matches_history(self):
        call_command("seed_data", stdout=StringIO())
        counts = Product.objects.count(), Order.objects.count()
        call_command("seed_data", stdout=StringIO())

        self.assertEqual((Product.objects.count(), Order.objects.count()), counts)
        for product in Product.objects.annotate(history=Sum("stock_movements__quantity")):
            self.assertEqual(product.stock_quantity, product.history or 0)
