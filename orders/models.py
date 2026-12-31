from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from catalog.models import Product
from core.models import TimeStampedModel

from .querysets import OrderQuerySet


class Customer(TimeStampedModel):
    name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=30, blank=True)
    city = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Order(TimeStampedModel):
    class Status(models.TextChoices):
        # NAME = value stored in the database, label shown to people
        PENDING = "pending", "Pending"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    # Which status may follow which. Keeping the rule here means that every
    # part of the project uses the same one.
    ALLOWED_TRANSITIONS = {
        Status.PENDING: [Status.SHIPPED, Status.CANCELLED],
        Status.SHIPPED: [Status.DELIVERED],
        Status.DELIVERED: [],
        Status.CANCELLED: [],
    }

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="orders")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    # Pass the function itself, without (). With timezone.now(), every order
    # would get the moment the server started.
    placed_at = models.DateTimeField(default=timezone.now)
    note = models.CharField(max_length=255, blank=True)

    objects = OrderQuerySet.as_manager()

    class Meta:
        ordering = ["-placed_at", "-pk"]
        # An index is a sorted lookup table. It makes reading faster and every
        # write a little slower, so add one for real queries, not just in case.
        indexes = [
            # /api/orders/ : newest first
            models.Index(fields=["-placed_at"], name="order_placed_at_idx"),
            # /api/orders/?status=pending : filter by status, then sort by date
            models.Index(fields=["status", "-placed_at"], name="order_status_placed_idx"),
        ]

    def __str__(self):
        return f"Order {self.pk} for {self.customer}"

    # Model methods hold rules about ONE object, so views, commands and the
    # shell all get the same answer.

    def total(self):
        """The value of the whole order."""
        # The start value makes an order without items return Decimal("0.00").
        return sum((item.line_total() for item in self.items.all()), Decimal("0.00"))

    def can_change_to(self, new_status):
        return new_status in self.ALLOWED_TRANSITIONS[self.status]


class OrderItem(models.Model):
    # Items are part of the order, so they are deleted with it (CASCADE).
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    # A product that was ever sold cannot be deleted (PROTECT). Set its
    # is_active to False instead, and the order history stays complete.
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    # A copy of the price at the time of the order. Later price changes must
    # not change old orders.
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["order", "product"], name="unique_order_product"),
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1), name="order_item_quantity_at_least_1"
            ),
        ]

    def __str__(self):
        return f"{self.quantity} x {self.product}"

    def line_total(self):
        return self.quantity * self.unit_price
