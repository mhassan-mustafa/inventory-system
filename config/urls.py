"""
The root URL configuration.

Django compares the requested path with each entry in urlpatterns, in order,
and calls the view of the first match. Apps are plugged in here with include().
"""

from django.urls import include, path

urlpatterns = [
    path("api/", include("core.urls")),
    path("api/", include("catalog.urls")),
]
