from django.apps import AppConfig


class CoreConfig(AppConfig):
    """Shared code used by the other apps. It has no database tables."""

    name = "core"
