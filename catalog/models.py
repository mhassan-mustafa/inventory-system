from django.db import models
from django.utils.text import slugify

from core.models import TimeStampedModel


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


class Product(TimeStampedModel):
    # ForeignKey = many products to one category. PROTECT refuses to delete a
    # category that still has products; CASCADE would delete them with it.
    # related_name gives the reverse side: category.products.all()
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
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
