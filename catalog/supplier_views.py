"""
Class-based views for suppliers.

Compare this file with views.py, which does the same job for categories using
functions. In a class, each HTTP method gets its own method, and shared
behaviour comes from parent classes instead of from decorators and helpers.
"""

from django.http import HttpResponse, JsonResponse
from django.utils.decorators import method_decorator
from django.views.generic.detail import BaseDetailView
from django.views.generic.list import BaseListView

from core.api_views import ApiView, JsonDetailMixin, JsonListMixin
from core.decorators import require_fields
from core.validation import assign_fields

from .models import Supplier
from .serializers import supplier_to_dict

SUPPLIER_FIELDS = ["name", "email", "phone", "is_active"]


# Python looks for methods from left to right through the parent classes, so
# mixins come first.
class SupplierListView(JsonListMixin, ApiView, BaseListView):
    model = Supplier  # get() comes from BaseListView and uses this

    def serialize(self, instance):
        return supplier_to_dict(instance)

    @method_decorator(require_fields("name"))
    def post(self, request):
        supplier = Supplier()
        assign_fields(supplier, request.json, SUPPLIER_FIELDS)
        supplier.full_clean()
        supplier.save()
        return JsonResponse(supplier_to_dict(supplier), status=201)


class SupplierDetailView(JsonDetailMixin, ApiView, BaseDetailView):
    model = Supplier  # get() comes from BaseDetailView, including the 404

    def serialize(self, instance):
        return supplier_to_dict(instance)

    def patch(self, request, pk):
        supplier = self.get_object()
        assign_fields(supplier, request.json, SUPPLIER_FIELDS)
        supplier.full_clean()
        supplier.save()
        return JsonResponse(supplier_to_dict(supplier))

    def delete(self, request, pk):
        self.get_object().delete()
        return HttpResponse(status=204)
