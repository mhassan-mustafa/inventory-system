"""
Function-based views for categories and products.

Decorators run from top to bottom, so their order matters:
1. require_http_methods answers 405 before any other work is done.
2. api_errors wraps everything below it, so it catches their exceptions.
3. json_body parses the body.
4. require_fields reads the result of json_body.
"""

from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_http_methods

from core.decorators import api_errors, json_body, require_fields
from core.validation import assign_fields

from .models import Category, Product
from .serializers import category_to_dict, product_detail_to_dict, product_to_dict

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


@require_http_methods(["GET", "POST"])
@api_errors
@json_body
@require_fields("name")
def category_list(request):
    if request.method == "POST":
        category = Category()
        assign_fields(category, request.json, CATEGORY_FIELDS)
        # save() does not validate. full_clean() checks field types, clean(),
        # uniqueness and constraints, and must be called by us.
        category.full_clean()
        category.save()
        return JsonResponse(category_to_dict(category), status=201)

    categories = Category.objects.all()
    # A dict rather than a bare list leaves room for extra keys later, such as
    # pagination details.
    return JsonResponse({"results": [category_to_dict(c) for c in categories]})


@require_http_methods(["GET", "PATCH", "DELETE"])
@api_errors
@json_body
def category_detail(request, pk):
    # Returns the object, or raises Http404 if it does not exist.
    category = get_object_or_404(Category, pk=pk)

    if request.method == "DELETE":
        category.delete()
        return HttpResponse(status=204)

    if request.method == "PATCH":
        # PATCH changes only the fields that were sent.
        assign_fields(category, request.json, CATEGORY_FIELDS)
        category.full_clean()
        category.save()

    return JsonResponse(category_to_dict(category))


@require_http_methods(["GET", "POST"])
@api_errors
@json_body
@require_fields("category_id", "name", "sku", "price")
def product_list(request):
    if request.method == "POST":
        product = Product()
        assign_fields(product, request.json, PRODUCT_FIELDS)
        product.full_clean()
        product.save()
        # Reload, so the response shows the stored value: "3.5" is now "3.50".
        product.refresh_from_db()
        return JsonResponse(product_detail_to_dict(product), status=201)

    products = Product.objects.all()
    return JsonResponse({"results": [product_to_dict(p) for p in products]})


@require_http_methods(["GET", "PATCH", "DELETE"])
@api_errors
@json_body
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == "DELETE":
        product.delete()
        return HttpResponse(status=204)

    if request.method == "PATCH":
        assign_fields(product, request.json, PRODUCT_FIELDS)
        product.full_clean()
        product.save()
        product.refresh_from_db()

    return JsonResponse(product_detail_to_dict(product))
