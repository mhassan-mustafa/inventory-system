from django.core.exceptions import ValidationError
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_GET, require_POST
from django.views.generic.detail import BaseDetailView
from django.views.generic.list import BaseListView

from core.api_views import ApiView, JsonDetailMixin, JsonListMixin
from core.decorators import api_errors, require_fields
from core.query_params import apply_ordering, get_choice, get_int
from core.validation import assign_fields, is_int

from .models import Customer, Order
from .reports import best_sellers, monthly_revenue
from .serializers import customer_to_dict, order_detail_to_dict, order_to_dict
from .services import change_status, place_order

CUSTOMER_FIELDS = ["name", "email", "phone", "city"]


def read_quantities(items):
    """Turn [{"product_id": 3, "quantity": 2}, ...] into {3: 2, ...}."""
    if not isinstance(items, list) or not items:
        raise ValidationError({"items": ["Send a list with at least one item."]})

    quantities = {}
    for item in items:
        if not isinstance(item, dict) or set(item) != {"product_id", "quantity"}:
            raise ValidationError({"items": ["Each item needs a product_id and a quantity."]})
        product_id, quantity = item["product_id"], item["quantity"]
        if not is_int(product_id) or not is_int(quantity) or quantity < 1:
            raise ValidationError(
                {"items": ["product_id and quantity must be whole numbers, and quantity at least 1."]}
            )
        # The same product on two lines becomes one line.
        quantities[product_id] = quantities.get(product_id, 0) + quantity
    return quantities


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
        orders = Order.objects.with_totals().select_related("customer")

        status = get_choice(params, "status", Order.Status.values)
        if status is not None:
            orders = orders.filter(status=status)

        customer = get_int(params, "customer")
        if customer is not None:
            orders = orders.filter(customer_id=customer)

        return apply_ordering(orders, params, ["placed_at", "total_amount"], default="-placed_at")

    def serialize(self, instance):
        return order_to_dict(instance)

    @method_decorator(require_fields("customer_id", "items"))
    def post(self, request):
        unknown = set(request.json) - {"customer_id", "items", "note"}
        if unknown:
            raise ValidationError({name: ["Unknown field."] for name in sorted(unknown)})

        customer_id = request.json["customer_id"]
        customer = Customer.objects.filter(pk=customer_id).first() if is_int(customer_id) else None
        if customer is None:
            raise ValidationError({"customer_id": ["Enter the ID of an existing customer."]})

        note = request.json.get("note", "")
        if not isinstance(note, str):
            raise ValidationError({"note": ["Enter text."]})

        # The view reads the request and builds the response. The service
        # contains the actual work.
        order = place_order(customer, read_quantities(request.json["items"]), note=note)
        order = Order.objects.with_details().get(pk=order.pk)
        return JsonResponse(order_detail_to_dict(order), status=201)


class OrderDetailView(JsonDetailMixin, ApiView, BaseDetailView):
    queryset = Order.objects.with_details()

    def serialize(self, instance):
        return order_detail_to_dict(instance)


# Changing a status is an action with rules and side effects, not a normal
# field update. It gets its own URL, needs no body, and is a POST because it
# changes data.
@require_POST
@api_errors
def order_change_status(request, pk, new_status):
    get_object_or_404(Order, pk=pk)
    change_status(pk, new_status)
    order = Order.objects.with_details().get(pk=pk)
    return JsonResponse(order_detail_to_dict(order))


@require_GET
@api_errors
def sales_report(request):
    limit = get_int(request.GET, "limit")
    if limit is None:
        limit = 5
    if not 1 <= limit <= 50:
        raise ValidationError({"limit": ["Choose a number from 1 to 50."]})
    return JsonResponse(
        {"monthly_revenue": monthly_revenue(), "best_sellers": best_sellers(limit)}
    )
