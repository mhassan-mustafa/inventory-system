import uuid
from pathlib import Path

from django.db import models
from django.utils.text import slugify

from core.models import TimeStampedModel

from .querysets import ProductQuerySet


def product_image_path(product, filename):
    """
    Decide where an uploaded image is stored, relative to MEDIA_ROOT.

    The client chose the original filename, so it is not trusted. A random
    name also prevents two uploads called "photo.jpg" from clashing.
    """
    extension = Path(filename).suffix.lower()
    return f"products/{uuid.uuid4().hex}{extension}"


class Category(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True)
    # blank=True affects validation only: callers may leave the slug out,
    # because we generate it from the name.
    slug = models.SlugField(max_length=120, unique=True, blank=True, allow_unicode=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def _fill_slug(self):
        # Only when empty: renaming a category must not break existing links.
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)

    def clean(self):
        # Runs as part of full_clean(), before uniqueness is checked. That way
        # a duplicate slug is a validation error, not a database error.
        self._fill_slug()

    def save(self, *args, **kwargs):
        # save() does not call full_clean(), so Category.objects.create()
        # needs the slug filled in here too.
        self._fill_slug()
        super().save(*args, **kwargs)


class Supplier(TimeStampedModel):
    name = models.CharField(max_length=150, unique=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(TimeStampedModel):
    # ForeignKey = many products to one category. PROTECT refuses to delete a
    # category that still has products; CASCADE would delete them with it.
    # related_name gives the reverse side: category.products.all()
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    # Many-to-many: a product has several suppliers, and a supplier delivers
    # several products. `through` names our own table for the link, because the
    # link itself carries data (cost price, delivery time).
    suppliers = models.ManyToManyField(
        Supplier, through="ProductSupplier", related_name="products", blank=True
    )
    name = models.CharField(max_length=200)
    sku = models.CharField("SKU", max_length=40, unique=True)
    description = models.TextField(blank=True)
    # Never store money in a FloatField: floats cannot hold 0.10 exactly.
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock_quantity = models.PositiveIntegerField(default=0)
    reorder_level = models.PositiveIntegerField(
        default=10, help_text="Stock at or below this number counts as low."
    )
    is_active = models.BooleanField(default=True)
    # The database stores only the path. The file itself is on disk.
    image = models.ImageField(upload_to=product_image_path, blank=True)

    # Replaces the default manager, so our methods work on Product.objects and
    # on reverse relations such as category.products.
    objects = ProductQuerySet.as_manager()

    class Meta:
        ordering = ["name"]
        # Enforced by PostgreSQL itself, so no code path can bypass it.
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__gte=0),
                name="product_price_not_negative",
                violation_error_message="Price cannot be negative.",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.sku})"

    @property
    def is_low_stock(self):
        """A model property: business logic that lives next to the data."""
        return self.stock_quantity <= self.reorder_level


class ProductSpecification(models.Model):
    """
    Physical details of a product.

    OneToOneField is a ForeignKey that is also unique: at most one
    specification per product. The reverse side, product.specification, is a
    single object and raises DoesNotExist when there is none.
    """

    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name="specification")
    weight_grams = models.PositiveIntegerField(null=True, blank=True)
    dimensions = models.CharField(max_length=60, blank=True, help_text="For example 30 x 20 x 2 cm")
    warranty_months = models.PositiveSmallIntegerField(default=12)

    def __str__(self):
        return f"Specification of {self.product}"


class ProductSupplier(models.Model):
    """The link between a product and one of its suppliers."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="supplier_links")
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="product_links")
    cost_price = models.DecimalField(max_digits=10, decimal_places=2)
    lead_time_days = models.PositiveSmallIntegerField(default=7)

    class Meta:
        ordering = ["cost_price"]
        constraints = [
            # The same supplier can be linked to a product only once.
            models.UniqueConstraint(fields=["product", "supplier"], name="unique_product_supplier"),
        ]

    def __str__(self):
        return f"{self.supplier} supplies {self.product}"
