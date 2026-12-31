from django.urls import path

from . import supplier_views, views

app_name = "catalog"

urlpatterns = [
    path("categories/", views.category_list, name="category-list"),
    path("categories/<int:pk>/", views.category_detail, name="category-detail"),
    path("products/", views.product_list, name="product-list"),
    path("products/<int:pk>/", views.product_detail, name="product-detail"),
    path("products/<int:pk>/image/", views.product_image, name="product-image"),
    # A URL needs a function, and as_view() turns the class into one.
    path("suppliers/", supplier_views.SupplierListView.as_view(), name="supplier-list"),
    path(
        "suppliers/<int:pk>/", supplier_views.SupplierDetailView.as_view(), name="supplier-detail"
    ),
]
