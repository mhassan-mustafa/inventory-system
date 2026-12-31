"""
Read typed values from the query string.

Everything in request.GET is a string, so "?in_stock=false" gives "false",
which Python treats as true. These helpers convert values properly and raise
ValidationError (a 400 response) when a value makes no sense.
"""

from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError


def get_int(params, name):
    value = params.get(name)
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        raise ValidationError({name: ["Enter a whole number."]})


def get_decimal(params, name):
    value = params.get(name)
    if not value:
        return None
    try:
        number = Decimal(value)
    except InvalidOperation:
        raise ValidationError({name: ["Enter a number."]})
    if not number.is_finite():  # Decimal accepts "NaN" and "Infinity"
        raise ValidationError({name: ["Enter a number."]})
    return number


def get_bool(params, name):
    value = params.get(name)
    if not value:
        return None
    if value.lower() not in ("true", "false"):
        raise ValidationError({name: ["Use true or false."]})
    return value.lower() == "true"


def get_choice(params, name, choices):
    value = params.get(name)
    if not value:
        return None
    if value not in choices:
        raise ValidationError({name: [f"Choose one of: {', '.join(choices)}."]})
    return value


def apply_ordering(queryset, params, allowed, default):
    """
    Sort by ?ordering=price, or ?ordering=-price for descending.

    Only fields in `allowed` are accepted. Passing user input straight to
    order_by() would let clients sort by any column, including related ones.
    """
    ordering = params.get("ordering") or default
    if ordering.removeprefix("-") not in allowed:
        raise ValidationError({"ordering": [f"Choose one of: {', '.join(allowed)}."]})
    # "pk" breaks ties. Without it, rows with equal values can change places
    # between requests and appear on two pages, or on none.
    return queryset.order_by(ordering, "pk")
