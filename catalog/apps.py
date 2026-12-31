from django.apps import AppConfig


class CatalogConfig(AppConfig):
    """What the business sells: categories, products and suppliers."""

    name = "catalog"

    def ready(self):
        # Runs once at startup, when all models are loaded. Importing the
        # module is what connects the signal handlers.
        from . import signals  # noqa: F401
