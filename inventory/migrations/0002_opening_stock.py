from django.db import migrations


def create_opening_movements(apps, schema_editor):
    """Give products that already have stock a first line in their history."""
    # Migrations must use apps.get_model(), not a normal import. It returns the
    # model as it was at this point in history, so this file keeps working
    # even when the real model changes later.
    Product = apps.get_model("catalog", "Product")
    StockMovement = apps.get_model("inventory", "StockMovement")

    StockMovement.objects.bulk_create(
        StockMovement(
            product=product,
            kind="opening",
            quantity=product.stock_quantity,
            stock_after=product.stock_quantity,
        )
        for product in Product.objects.filter(stock_quantity__gt=0)
    )


class Migration(migrations.Migration):
    """A data migration: it changes rows, not tables."""

    dependencies = [
        ("inventory", "0001_initial"),
    ]

    operations = [
        # The second function runs when the migration is undone. Migration
        # 0001 then removes the table, so there is nothing to clean up.
        migrations.RunPython(create_opening_movements, migrations.RunPython.noop),
    ]
