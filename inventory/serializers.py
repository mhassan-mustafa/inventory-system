def movement_to_dict(movement):
    return {
        "id": movement.id,
        "product": {
            "id": movement.product.id,
            "name": movement.product.name,
            "sku": movement.product.sku,
        },
        "kind": movement.kind,
        "quantity": movement.quantity,
        "stock_after": movement.stock_after,
        "order_id": movement.order_id,
        "note": movement.note,
        "created_at": movement.created_at,
    }
