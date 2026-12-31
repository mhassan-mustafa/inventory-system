from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.http import HttpResponse, HttpResponseNotAllowed, JsonResponse
from django.shortcuts import get_object_or_404

from core.validation import assign_fields, error_messages, parse_json_object

from .models import Category, Product
from .serializers import category_to_dict, product_to_dict

CATEGORY_FIELDS = ["name", "slug", "description"]
# "category_id" is the real database column behind the "category" ForeignKey.
PRODUCT_FIELDS = [
    "category_id",
    "name",
    "sku",
    "description",
    "price",
    "stock_quantity",
    "reorder_level",
    "is_active",
]


def category_list(request):
    if request.method == "GET":
        categories = Category.objects.all()
        # A dict rather than a bare list leaves room for extra keys later,
        # such as pagination details.
        return JsonResponse({"results": [category_to_dict(c) for c in categories]})

    if request.method == "POST":
        category = Category()
        try:
            assign_fields(category, parse_json_object(request), CATEGORY_FIELDS)
            # save() does not validate. full_clean() checks field types,
            # clean(), uniqueness and constraints, and must be called by us.
            category.full_clean()
        except ValidationError as error:
            return JsonResponse({"errors": error_messages(error)}, status=400)
        category.save()
        return JsonResponse(category_to_dict(category), status=201)

    return HttpResponseNotAllowed(["GET", "POST"])


def category_detail(request, pk):
    # Returns the object, or raises Http404 if it does not exist.
    category = get_object_or_404(Category, pk=pk)

    if request.method == "GET":
        return JsonResponse(category_to_dict(category))

    if request.method == "PATCH":
        # PATCH changes only the fields that were sent.
        try:
            assign_fields(category, parse_json_object(request), CATEGORY_FIELDS)
            category.full_clean()
        except ValidationError as error:
            return JsonResponse({"errors": error_messages(error)}, status=400)
        category.save()
        return JsonResponse(category_to_dict(category))

    if request.method == "DELETE":
        try:
            category.delete()
        except ProtectedError:
            message = "This category still has products."
            return JsonResponse({"errors": {"non_field_errors": [message]}}, status=409)
        return HttpResponse(status=204)

    return HttpResponseNotAllowed(["GET", "PATCH", "DELETE"])


def product_list(request):
    if request.method == "GET":
        products = Product.objects.all()
        return JsonResponse({"results": [product_to_dict(p) for p in products]})

    if request.method == "POST":
        product = Product()
        try:
            assign_fields(product, parse_json_object(request), PRODUCT_FIELDS)
            product.full_clean()
        except ValidationError as error:
            return JsonResponse({"errors": error_messages(error)}, status=400)
        product.save()
        # Reload, so the response shows the stored value: "3.5" is now "3.50".
        product.refresh_from_db()
        return JsonResponse(product_to_dict(product), status=201)

    return HttpResponseNotAllowed(["GET", "POST"])


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == "GET":
        return JsonResponse(product_to_dict(product))

    if request.method == "PATCH":
        try:
            assign_fields(product, parse_json_object(request), PRODUCT_FIELDS)
            product.full_clean()
        except ValidationError as error:
            return JsonResponse({"errors": error_messages(error)}, status=400)
        product.save()
        product.refresh_from_db()
        return JsonResponse(product_to_dict(product))

    if request.method == "DELETE":
        product.delete()
        return HttpResponse(status=204)

    return HttpResponseNotAllowed(["GET", "PATCH", "DELETE"])
