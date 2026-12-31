from django.http import HttpResponse, JsonResponse
from django.utils.decorators import method_decorator
from django.views.generic.detail import BaseDetailView
from django.views.generic.list import BaseListView

from core.api_views import ApiView, JsonDetailMixin, JsonListMixin
from core.decorators import require_fields
from core.query_params import apply_ordering, get_choice, get_int
from core.validation import assign_fields

from .models import Customer, Order
from .serializers import customer_to_dict, order_detail_to_dict, order_to_dict

CUSTOMER_FIELDS = ["name", "email", "phone", "city"]


class CustomerListView(JsonListMixin, ApiView, BaseListView):
    def get_queryset(self):
        # Override get_queryset() when `model = ...` is not enough.
        customers = Customer.objects.all()
        search = self.request.GET.get("search", "").strip()
        if search:
            customers = customers.filter(name__icontains=search)
        return customers

    def serialize(self, instance):
        return customer_to_dict(instance)

    @method_decorator(require_fields("name", "email"))
    def post(self, request):
        customer = Customer()
        assign_fields(customer, request.json, CUSTOMER_FIELDS)
        customer.full_clean()
        customer.save()
        return JsonResponse(customer_to_dict(customer), status=201)


class CustomerDetailView(JsonDetailMixin, ApiView, BaseDetailView):
    model = Customer

    def serialize(self, instance):
        return customer_to_dict(instance)

    def patch(self, request, pk):
        customer = self.get_object()
        assign_fields(customer, request.json, CUSTOMER_FIELDS)
        customer.full_clean()
        customer.save()
        return JsonResponse(customer_to_dict(customer))

    def delete(self, request, pk):
        self.get_object().delete()
        return HttpResponse(status=204)


class OrderListView(JsonListMixin, ApiView, BaseListView):
    def get_queryset(self):
        params = self.request.GET
        orders = Order.objects.with_totals()

        status = get_choice(params, "status", Order.Status.values)
        if status is not None:
            orders = orders.filter(status=status)

        customer = get_int(params, "customer")
        if customer is not None:
            orders = orders.filter(customer_id=customer)

        return apply_ordering(orders, params, ["placed_at", "total_amount"], default="-placed_at")

    def serialize(self, instance):
        return order_to_dict(instance)


class OrderDetailView(JsonDetailMixin, ApiView, BaseDetailView):
    model = Order

    def serialize(self, instance):
        return order_detail_to_dict(instance)
