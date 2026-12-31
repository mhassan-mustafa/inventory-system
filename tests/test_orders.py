from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal

from django.db import connection
from django.test import TestCase, TransactionTestCase

from catalog.models import Product
from core.exceptions import BusinessRuleError
from inventory.models import StockMovement
from orders.models import Order
from orders.reports import best_sellers, monthly_revenue
from orders.services import change_status, place_order

from .factories import make_customer, make_product


class PlaceOrderTests(TestCase):
    def setUp(self):
        self.customer = make_customer()
        self.product = make_product(price="20.00", stock_quantity=5)

    def post_order(self, items):
        return self.client.post(
            "/api/orders/",
            {"customer_id": self.customer.pk, "items": items},
            content_type="application/json",
        )

    def stock(self):
        self.product.refresh_from_db()
        return self.product.stock_quantity

    def test_order_reduces_stock_and_records_a_sale(self):
        response = self.post_order([{"product_id": self.product.pk, "quantity": 2}])

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["total"], "40.00")
        self.assertEqual(self.stock(), 3)
        movement = StockMovement.objects.get()
        self.assertEqual((movement.kind, movement.quantity, movement.stock_after), ("sale", -2, 3))

    def test_repeated_product_becomes_one_line(self):
        item = {"product_id": self.product.pk, "quantity": 2}

        response = self.post_order([item, item])

        self.assertEqual([line["quantity"] for line in response.json()["items"]], [4])

    def test_nothing_is_saved_when_one_product_is_short(self):
        other = make_product(stock_quantity=0)

        response = self.post_order(
            [
                {"product_id": self.product.pk, "quantity": 1},
                {"product_id": other.pk, "quantity": 1},
            ]
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.stock(), 5)
        self.assertFalse(Order.objects.exists())

    def test_invalid_items_return_400(self):
        product_id = self.product.pk
        cases = [
            [],
            "text",
            [1],
            [{"product_id": product_id}],
            [{"product_id": product_id, "quantity": 0}],
            [{"product_id": product_id, "quantity": True}],
            [{"product_id": 999999, "quantity": 1}],
        ]
        for items in cases:
            with self.subTest(items=items):
                self.assertEqual(self.post_order(items).status_code, 400)

    def test_later_price_change_does_not_change_the_order(self):
        order = place_order(self.customer, {self.product.pk: 1})
        Product.objects.update(price=99)

        self.assertEqual(order.total(), Decimal("20.00"))


class OrderStatusTests(TestCase):
    def setUp(self):
        self.product = make_product(stock_quantity=5)
        self.order = place_order(make_customer(), {self.product.pk: 2})

    def test_cancelling_twice_returns_stock_once(self):
        url = f"/api/orders/{self.order.pk}/cancel/"

        self.assertEqual(self.client.post(url).status_code, 200)
        self.assertEqual(self.client.post(url).status_code, 409)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 5)

    def test_shipped_order_can_be_delivered_but_not_cancelled(self):
        change_status(self.order.pk, Order.Status.SHIPPED)

        with self.assertRaises(BusinessRuleError):
            change_status(self.order.pk, Order.Status.CANCELLED)
        change_status(self.order.pk, Order.Status.DELIVERED)

        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "delivered")


class OrderQueryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.product = make_product(price=10, stock_quantity=100)
        cls.small = place_order(make_customer(), {cls.product.pk: 1})
        cls.large = place_order(make_customer(), {cls.product.pk: 5})
        cls.cancelled = place_order(make_customer(), {cls.product.pk: 50})
        change_status(cls.cancelled.pk, Order.Status.CANCELLED)
        Order.objects.update(placed_at=datetime(2026, 3, 15, tzinfo=timezone.utc))

    def test_total_is_the_same_in_python_and_in_sql(self):
        for order in Order.objects.with_totals():
            self.assertEqual(order.total_amount, order.total())

    def test_list_can_be_filtered_and_sorted_by_total(self):
        url = "/api/orders/?status=pending&ordering=-total_amount"

        ids = [order["id"] for order in self.client.get(url).json()["results"]]

        self.assertEqual(ids, [self.large.pk, self.small.pk])

    def test_reports_ignore_cancelled_orders(self):
        month = monthly_revenue()[0]

        self.assertEqual((month["revenue"], month["orders"]), (Decimal("60.00"), 2))
        self.assertEqual(best_sellers(limit=5)[0]["units_sold"], 6)


class ConcurrentOrderTests(TransactionTestCase):
    """
    TransactionTestCase really commits its data. Each thread has its own
    database connection, and could not see data inside a TestCase transaction.
    """

    def test_simultaneous_orders_never_oversell(self):
        product = make_product(stock_quantity=3)
        customer = make_customer()

        def try_to_buy(_):
            try:
                place_order(customer, {product.pk: 1})
                return True
            except BusinessRuleError:
                return False
            finally:
                connection.close()  # Django closes only the main thread's connection

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(try_to_buy, range(8)))

        product.refresh_from_db()
        self.assertEqual(results.count(True), 3)
        self.assertEqual(product.stock_quantity, 0)
