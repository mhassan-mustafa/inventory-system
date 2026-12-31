from django.db import models
from django.utils import timezone

from catalog.models import Product
from orders.models import Order


class StockMovement(models.Model):
    """
    One change to the stock of one product. Rows are added, never edited.

    Product.stock_quantity says how much there is now. This table says why.
    """

    class Kind(models.TextChoices):
        OPENING = "opening", "Opening stock"
        RESTOCK = "restock", "Restock"
        ADJUSTMENT = "adjustment", "Adjustment"
        SALE = "sale", "Sale"
        CANCELLATION = "cancellation", "Order cancelled"

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="stock_movements")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    quantity = models.IntegerField(
        help_text="Positive when stock comes in, negative when it goes out."
    )
    stock_after = models.PositiveIntegerField()
    # Filled in for sales and cancellations only.
    order = models.ForeignKey(
        Order, on_delete=models.SET_NULL, null=True, blank=True, related_name="stock_movements"
    )
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [
            # The history of one product, newest first
            models.Index(fields=["product", "-created_at"], name="movement_product_created_idx"),
        ]

    def __str__(self):
        return f"{self.quantity:+} {self.product}"
