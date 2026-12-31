"""
Signals: run code when something happens to a model.

When to use one: for a side effect that must follow from EVERY way of saving
or deleting, and that the main code should not have to remember. Deleting an
image file that no row refers to any more is a good example.

When not to: for business rules. The stock change of an order is an explicit
function call in orders/services.py, because hidden code that moves stock
would be hard to find and hard to test.

Limits to remember: QuerySet.update() and bulk_create() send no signals.
QuerySet.delete() does send pre_delete and post_delete for each object.
"""

from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .models import Product


@receiver(pre_save, sender=Product)
def remember_old_image(sender, instance, **kwargs):
    """Before saving, look up which image file the database refers to now."""
    old_name = Product.objects.filter(pk=instance.pk).values_list("image", flat=True).first()
    instance._old_image_name = old_name


@receiver(post_save, sender=Product)
def delete_replaced_image(sender, instance, **kwargs):
    # During save() Django has already stored the new file under a new name.
    old_name = instance._old_image_name
    if old_name and old_name != instance.image.name:
        delete_file_after_commit(instance.image.storage, old_name)


@receiver(post_delete, sender=Product)
def delete_image_of_deleted_product(sender, instance, **kwargs):
    if instance.image:
        delete_file_after_commit(instance.image.storage, instance.image.name)


def delete_file_after_commit(storage, name):
    """
    A database change can be rolled back, but a deleted file cannot come back.
    on_commit() waits until the transaction has really succeeded. Outside a
    transaction it runs immediately.
    """
    transaction.on_commit(lambda: storage.delete(name))
