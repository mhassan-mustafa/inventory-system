"""
Read and check incoming JSON.

Django forms normally do this job. Because this project returns JSON and uses
no forms, we do it by hand and let the models validate the values.
Every problem is raised as Django's own ValidationError.
"""

import json
from decimal import Decimal

from django.core.exceptions import NON_FIELD_ERRORS, ValidationError


def parse_json_object(request):
    """Return the request body as a dict, or raise ValidationError."""
    if request.content_type != "application/json":
        raise ValidationError("Send the data with Content-Type: application/json.")
    try:
        # By default 9.99 becomes a float, which is really 9.9900000000000002...
        # Reading it as a Decimal keeps the exact value the client sent.
        data = json.loads(request.body, parse_float=Decimal)
    except ValueError:
        raise ValidationError("The request body is not valid JSON.")
    if not isinstance(data, dict):
        raise ValidationError("The request body must be a JSON object.")
    return data


def assign_fields(instance, data, allowed_fields):
    """
    Copy values from `data` onto a model instance without saving it.

    `allowed_fields` is an explicit list, so a client can never set fields we
    did not intend to expose (for example "id" or "created_at").
    """
    errors = {}
    for name, value in data.items():
        if name not in allowed_fields:
            errors[name] = ["Unknown or read-only field."]
        elif isinstance(value, (dict, list)):
            errors[name] = ["This must be a single value."]
        elif value is None and not instance._meta.get_field(name).null:
            errors[name] = ["This field cannot be null."]
        else:
            setattr(instance, name, value)
    if errors:
        raise ValidationError(errors)


def is_int(value):
    # In Python, True is also an int, so isinstance() alone is not enough.
    return isinstance(value, int) and not isinstance(value, bool)


def error_messages(error):
    """Turn a ValidationError into a dict of field name -> list of messages."""
    if hasattr(error, "error_dict"):
        errors = error.message_dict
        # Django files errors about the whole object under "__all__".
        if NON_FIELD_ERRORS in errors:
            errors["non_field_errors"] = errors.pop(NON_FIELD_ERRORS)
        return errors
    return {"non_field_errors": error.messages}
