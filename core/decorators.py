"""
Decorators that remove repeated code from views.

A decorator is a function that takes a function and returns a new one. These
two lines mean the same:

    @api_errors                      product_list = api_errors(product_list)
    def product_list(request): ...

@wraps copies the name and docstring of the original view onto the wrapper,
which keeps error messages and debugging tools readable.
"""

from functools import wraps

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import ProtectedError
from django.http import Http404, JsonResponse

from .exceptions import BusinessRuleError
from .validation import error_messages, parse_json_object


def api_errors(view):
    """Turn the exceptions a view may raise into JSON error responses."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        try:
            return view(request, *args, **kwargs)
        except Http404 as error:
            return _error(str(error) or "Not found.", status=404)
        except ValidationError as error:
            return JsonResponse({"errors": error_messages(error)}, status=400)
        except BusinessRuleError as error:
            return _error(str(error), status=409)
        except ProtectedError:
            return _error("Other records still use this one, so it cannot be deleted.", status=409)
        except IntegrityError:
            # Two requests can pass validation at the same moment and then
            # collide in the database. The database constraint has the last word.
            return _error("This conflicts with an existing record.", status=409)

    return wrapper


def json_body(view):
    """Parse the body of POST and PATCH requests into request.json."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.method in ("POST", "PATCH"):
            request.json = parse_json_object(request)
        return view(request, *args, **kwargs)

    return wrapper


def require_fields(*names):
    """
    Reject a POST that leaves out any of the given fields.

    This decorator takes arguments, so it needs one more level: calling
    require_fields("name") returns the actual decorator.
    """

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.method == "POST":
                missing = [name for name in names if name not in request.json]
                if missing:
                    raise ValidationError({name: ["This field is required."] for name in missing})
            return view(request, *args, **kwargs)

        return wrapper

    return decorator


def _error(message, status):
    return JsonResponse({"errors": {"non_field_errors": [message]}}, status=status)
