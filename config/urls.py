"""
The root URL configuration.

Django compares the requested path with each entry in urlpatterns, in order,
and calls the view of the first match. Apps are plugged in here with include().
"""

from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

urlpatterns = [
    path("api/", include("core.urls")),
    path("api/", include("catalog.urls")),
    path("api/", include("orders.urls")),
    path("api/", include("inventory.urls")),
]

# Lets runserver deliver uploaded files. static() returns an empty list when
# DEBUG is False, because a real web server should do this job in production.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Django looks for these exact names in the root URL configuration.
handler404 = "core.views.not_found"
handler500 = "core.views.server_error"
