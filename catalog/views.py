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
from core.pagination import paginated_response
from core.validation import assign_fields

from .filters import filter_products
from .images import validate_image
from .models import Category, Product
from .serializers import category_to_dict, product_detail_to_dict, product_to_dict

CATEGORY_FIELDS = ["name", "slug", "description"]
# stock_quantity is missing on purpose. Stock changes only through
# /api/stock-movements/ and orders, so that every change is recorded.
# "category_id" is the real database column behind the "category" ForeignKey.
PRODUCT_FIELDS = [
    "category_id",
    "name",
    "sku",
    "description",
    "price",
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

    return paginated_response(request, Category.objects.all(), category_to_dict)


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

    products = filter_products(Product.objects.select_related("category"), request.GET)
    return paginated_response(request, products, product_to_dict)


@require_http_methods(["GET", "PATCH", "DELETE"])
@api_errors
@json_body
def product_detail(request, pk):
    # Also accepts a QuerySet, not only a model class.
    product = get_object_or_404(Product.objects.with_details(), pk=pk)

    if request.method == "DELETE":
        product.delete()
        return HttpResponse(status=204)

    if request.method == "PATCH":
        assign_fields(product, request.json, PRODUCT_FIELDS)
        product.full_clean()
        # Write only the columns that were sent. A plain save() writes all of
        # them, including the stock_quantity we read a moment ago, and would
        # undo a sale that happened in the meantime.
        product.save(update_fields=[*request.json, "updated_at"])
        product.refresh_from_db()

    return JsonResponse(product_detail_to_dict(product))


# No json_body here: files are sent as multipart/form-data, not as JSON.
# Django parses that format for us and puts the files in request.FILES. It does
# so for POST only, which is why replacing an image is also a POST.
@require_http_methods(["POST", "DELETE"])
@api_errors
def product_image(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == "DELETE":
        product.image.delete(save=False)  # deletes the file on disk
        product.save(update_fields=["image", "updated_at"])
        return HttpResponse(status=204)

    upload = request.FILES.get("image")
    validate_image(upload)
    # The old file stays on disk when an image is replaced. Step 18 fixes that.
    product.image = upload
    # Writes the file to MEDIA_ROOT, then its path to the database.
    product.save(update_fields=["image", "updated_at"])
    return JsonResponse(product_detail_to_dict(product))
