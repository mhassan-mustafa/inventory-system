from django.http import JsonResponse
from django.shortcuts import get_object_or_404

from .models import Category, Product
from .serializers import category_to_dict, product_to_dict


def category_list(request):
    categories = Category.objects.all()
    # A dict rather than a bare list leaves room for extra keys later,
    # such as pagination details.
    return JsonResponse({"results": [category_to_dict(c) for c in categories]})


def category_detail(request, pk):
    # Returns the object, or raises Http404 if it does not exist.
    category = get_object_or_404(Category, pk=pk)
    return JsonResponse(category_to_dict(category))


def product_list(request):
    products = Product.objects.all()
    return JsonResponse({"results": [product_to_dict(p) for p in products]})


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return JsonResponse(product_to_dict(product))
