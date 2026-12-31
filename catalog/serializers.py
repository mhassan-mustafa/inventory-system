"""
Turn model instances into plain dicts that JsonResponse can convert to JSON.

JsonResponse already knows how to encode dates and Decimals. A Decimal becomes
a string ("9.90"), so no precision is lost on the way to the client.
"""


def category_to_dict(category):
    return {
        "id": category.id,
        "name": category.name,
        "slug": category.slug,
        "description": category.description,
    }


def product_to_dict(product):
    return {
        "id": product.id,
        "name": product.name,
        "sku": product.sku,
        "category": {"id": product.category.id, "name": product.category.name},
        "description": product.description,
        "price": product.price,
        "stock_quantity": product.stock_quantity,
        "reorder_level": product.reorder_level,
        "is_low_stock": product.is_low_stock,
        "is_active": product.is_active,
        "created_at": product.created_at,
        "updated_at": product.updated_at,
    }
