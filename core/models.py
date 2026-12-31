from django.db import models


class TimeStampedModel(models.Model):
    """Adds created_at and updated_at to every model that inherits from it."""

    created_at = models.DateTimeField(auto_now_add=True)  # set once, on insert
    updated_at = models.DateTimeField(auto_now=True)  # set on every save()

    class Meta:
        # Abstract: no table is created for this class. Its fields are copied
        # into the table of each child model.
        abstract = True
