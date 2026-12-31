from django.db import transaction
from django.db.models import F

from catalog.models import Product
from core.exceptions import BusinessRuleError

from .models import StockMovement


@transaction.atomic
def change_stock(product_id, quantity, kind, order=None, note=""):
    """
    Change the stock of a product and record why.

    This is the only place in the project that writes stock_quantity, so the
    stock and its history cannot disagree.
    """
    product = Product.objects.select_for_update().get(pk=product_id)
    stock_after = product.stock_quantity + quantity
    if stock_after < 0:
        raise BusinessRuleError(f"Only {product.stock_quantity} of {product.name} in stock.")

    # F() makes PostgreSQL do the sum: SET stock_quantity = stock_quantity + x.
    # The lock above already makes this safe. F() is a good habit anyway,
    # because it stays correct in code where nobody took a lock.
    Product.objects.filter(pk=product.pk).update(stock_quantity=F("stock_quantity") + quantity)

    movement = StockMovement(
        product=product,
        kind=kind,
        quantity=quantity,
        stock_after=stock_after,
        order=order,
        note=note,
    )
    movement.full_clean()
    movement.save()
    return movement
