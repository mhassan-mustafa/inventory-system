"""Base classes for class-based views that speak JSON."""

from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View

from .decorators import api_errors, json_body
from .pagination import paginated_response


# as_view() creates a new instance for every request and calls dispatch(),
# which picks get(), post(), patch() or delete() from the HTTP method. Methods
# we do not define are answered with 405 automatically.
#
# api_errors and json_body expect a plain function, but dispatch() also has
# `self`. method_decorator bridges that difference. The list is applied in the
# same top-to-bottom order as stacked decorators.
@method_decorator([api_errors, json_body], name="dispatch")
class ApiView(View):
    """A View that parses JSON bodies and reports errors as JSON."""


class JsonListMixin:
    """
    Makes Django's BaseListView answer with JSON.

    BaseListView already knows how to fetch a list of objects. It only expects
    another class to provide render_to_response(), normally with a template.
    """

    def serialize(self, instance):
        raise NotImplementedError("Subclasses must define serialize().")

    def render_to_response(self, context):
        # BaseListView can paginate by itself (see its paginate_by attribute).
        # We use our own helper so that every list has the same format.
        return paginated_response(self.request, context["object_list"], self.serialize)


class JsonDetailMixin:
    """The same idea for BaseDetailView, which fetches one object by pk."""

    def serialize(self, instance):
        raise NotImplementedError("Subclasses must define serialize().")

    def render_to_response(self, context):
        return JsonResponse(self.serialize(context["object"]))
