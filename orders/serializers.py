def customer_to_dict(customer):
    return {
        "id": customer.id,
        "name": customer.name,
        "email": customer.email,
        "phone": customer.phone,
        "city": customer.city,
    }


def order_to_dict(order):
    # Lists use with_totals(). For a single order we ask the model method.
    total = order.total_amount if hasattr(order, "total_amount") else order.total()
    return {
        "id": order.id,
        "customer": {"id": order.customer.id, "name": order.customer.name},
        "status": order.status,
        # Django adds get_<field>_display() to every field that has choices.
        "status_label": order.get_status_display(),
        "placed_at": order.placed_at,
        "note": order.note,
        "total": total,
    }


def order_detail_to_dict(order):
    return {
        **order_to_dict(order),
        "items": [
            {
                "product_id": item.product.id,
                "product_name": item.product.name,
                "sku": item.product.sku,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "line_total": item.line_total(),
            }
            for item in order.items.all()
        ],
    }
