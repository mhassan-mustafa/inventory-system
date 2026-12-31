from django.db.models import F, Q

from core.query_params import apply_ordering, get_bool, get_decimal, get_int

PRODUCT_ORDERING = ["name", "price", "stock_quantity", "created_at"]


def filter_products(products, params):
    """
    Apply the query string to a QuerySet of products.

    QuerySets are lazy, so each step only adds to the query. The database is
    reached once, when the results are finally read.
    """
    search = params.get("search", "").strip()
    if search:
        # Keyword arguments are combined with AND. Q objects allow OR.
        # The "i" in icontains means "ignore upper and lower case".
        products = products.filter(
            Q(name__icontains=search)
            | Q(sku__icontains=search)
            | Q(description__icontains=search)
        )

    category = get_int(params, "category")
    if category is not None:
        products = products.filter(category_id=category)

    supplier = get_int(params, "supplier")
    if supplier is not None:
        products = products.filter(suppliers=supplier)

    min_price = get_decimal(params, "min_price")
    if min_price is not None:
        products = products.filter(price__gte=min_price)

    max_price = get_decimal(params, "max_price")
    if max_price is not None:
        products = products.filter(price__lte=max_price)

    is_active = get_bool(params, "is_active")
    if is_active is not None:
        products = products.filter(is_active=is_active)

    low_stock = get_bool(params, "low_stock")
    if low_stock is not None:
        # F() refers to another column of the same row.
        condition = Q(stock_quantity__lte=F("reorder_level"))
        products = products.filter(condition if low_stock else ~condition)  # ~ means NOT

    return apply_ordering(products, params, PRODUCT_ORDERING, default="name")
