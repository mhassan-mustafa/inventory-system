"""
Operations that change several records together.

They live here rather than in a view or a model, because the seed_data command
and the tests need them too, and because no single model owns them.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F

from catalog.models import Product
from core.exceptions import BusinessRuleError

from .models import Order, OrderItem


# Everything inside atomic() is one transaction: if any line raises an
# exception, all changes are rolled back. Without it, a crash halfway could
# reduce the stock without creating an order.
@transaction.atomic
def place_order(customer, quantities, note=""):
    """
    Create an order and take the products out of stock.

    `quantities` maps product IDs to amounts, for example {3: 2, 8: 1}.
    """
    # Two customers may order the last item at the same moment.
    # select_for_update() locks these rows, so the second request waits here
    # until the first one has finished, and then sees the new stock.
    # Always locking in the same order (by pk) prevents deadlocks.
    products = Product.objects.select_for_update().filter(pk__in=quantities).order_by("pk")
    products_by_id = {product.pk: product for product in products}

    missing = [str(pk) for pk in quantities if pk not in products_by_id]
    if missing:
        raise ValidationError({"items": [f"Unknown product IDs: {', '.join(missing)}."]})

    for product in products_by_id.values():
        if not product.is_active:
            raise BusinessRuleError(f"{product.name} is no longer sold.")
        if product.stock_quantity < quantities[product.pk]:
            raise BusinessRuleError(f"Only {product.stock_quantity} of {product.name} in stock.")

    order = Order(customer=customer, note=note)
    order.full_clean()
    order.save()

    for product in products_by_id.values():
        quantity = quantities[product.pk]
        OrderItem.objects.create(
            order=order, product=product, quantity=quantity, unit_price=product.price
        )
        _change_stock(product, -quantity)

    return order


@transaction.atomic
def change_status(order_id, new_status):
    """Move an order to its next status. Cancelling returns the products to stock."""
    # Lock the order, so that two "cancel" requests cannot both return stock.
    order = Order.objects.select_for_update().get(pk=order_id)

    if not order.can_change_to(new_status):
        raise BusinessRuleError(
            f"This order is {order.status} and cannot be changed to {new_status}."
        )

    order.status = new_status
    # update_fields writes only these columns. updated_at must be named too.
    order.save(update_fields=["status", "updated_at"])

    if new_status == Order.Status.CANCELLED:
        for item in order.items.select_related("product").order_by("product_id"):
            _change_stock(item.product, item.quantity)

    return order


def _change_stock(product, difference):
    # F() makes PostgreSQL do the sum: SET stock_quantity = stock_quantity + x.
    # "product.stock_quantity += x; product.save()" would write back a number
    # that was read earlier, and could undo a change made in the meantime.
    Product.objects.filter(pk=product.pk).update(stock_quantity=F("stock_quantity") + difference)
