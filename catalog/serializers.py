"""
Turn model instances into plain dicts that JsonResponse can convert to JSON.

JsonResponse already knows how to encode dates and Decimals. A Decimal becomes
a string ("9.90"), so no precision is lost on the way to the client.
"""

from django.templatetags.static import static


def category_to_dict(category):
    return {
        "id": category.id,
        "name": category.name,
        "slug": category.slug,
        "description": category.description,
    }


def supplier_to_dict(supplier):
    return {
        "id": supplier.id,
        "name": supplier.name,
        "email": supplier.email,
        "phone": supplier.phone,
        "is_active": supplier.is_active,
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
        # An uploaded image (media file) or our placeholder (static file).
        "image_url": product.image.url if product.image else static("core/no-image.svg"),
        "created_at": product.created_at,
        "updated_at": product.updated_at,
    }


def product_detail_to_dict(product):
    """Everything in product_to_dict, plus related records."""
    # hasattr is the usual way to ask whether a reverse one-to-one exists.
    if hasattr(product, "specification"):
        specification = {
            "weight_grams": product.specification.weight_grams,
            "dimensions": product.specification.dimensions,
            "warranty_months": product.specification.warranty_months,
        }
    else:
        specification = None

    return {
        **product_to_dict(product),
        "specification": specification,
        # Going through the link table gives us its extra columns.
        # product.suppliers.all() would return only the suppliers.
        "suppliers": [
            {
                "id": link.supplier.id,
                "name": link.supplier.name,
                "cost_price": link.cost_price,
                "lead_time_days": link.lead_time_days,
            }
            for link in product.supplier_links.all()
        ],
    }
