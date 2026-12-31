from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_GET
from django.views.generic.list import BaseListView

from catalog.models import Product
from core.api_views import ApiView, JsonListMixin
from core.decorators import api_errors, require_fields
from core.query_params import get_choice, get_int
from core.validation import is_int

from .models import StockMovement
from .reports import stock_report
from .serializers import movement_to_dict
from .services import change_stock

# Sales and cancellations are recorded by orders, never by hand.
MANUAL_KINDS = [StockMovement.Kind.RESTOCK, StockMovement.Kind.ADJUSTMENT]
MAX_QUANTITY = 100_000


class StockMovementListView(JsonListMixin, ApiView, BaseListView):
    def get_queryset(self):
        params = self.request.GET
        movements = StockMovement.objects.select_related("product")

        product = get_int(params, "product")
        if product is not None:
            movements = movements.filter(product_id=product)

        kind = get_choice(params, "kind", StockMovement.Kind.values)
        if kind is not None:
            movements = movements.filter(kind=kind)
        return movements

    def serialize(self, instance):
        return movement_to_dict(instance)

    @method_decorator(require_fields("product_id", "kind", "quantity"))
    def post(self, request):
        data = request.json
        errors = {
            name: ["Unknown field."]
            for name in data
            if name not in ("product_id", "kind", "quantity", "note")
        }
        product_id, kind, quantity = data["product_id"], data["kind"], data["quantity"]

        if not is_int(product_id) or not Product.objects.filter(pk=product_id).exists():
            errors["product_id"] = ["Enter the ID of an existing product."]
        if kind not in MANUAL_KINDS:
            errors["kind"] = [f"Choose one of: {', '.join(MANUAL_KINDS)}."]
        if not is_int(quantity) or quantity == 0 or abs(quantity) > MAX_QUANTITY:
            errors["quantity"] = [f"Enter a whole number up to {MAX_QUANTITY}, but not 0."]
        elif kind == StockMovement.Kind.RESTOCK and quantity < 0:
            errors["quantity"] = ["A restock must be positive. Use an adjustment to remove stock."]
        if not isinstance(data.get("note", ""), str):
            errors["note"] = ["Enter text."]
        if errors:
            raise ValidationError(errors)

        movement = change_stock(product_id, quantity, kind, note=data.get("note", ""))
        return JsonResponse(movement_to_dict(movement), status=201)


@require_GET
@api_errors
def stock_report_view(request):
    return JsonResponse(stock_report())
