from django.urls import path

from . import views

# A namespace: these URLs are referred to as "core:health", for example with
# reverse("core:health"). It prevents clashes between apps.
app_name = "core"

urlpatterns = [
    path("health/", views.health, name="health"),
    path("csrf/", views.csrf_token, name="csrf"),
    path("request-info/", views.request_info, name="request-info"),
    # <str:name> captures part of the path and passes it to the view.
    path("request-info/<str:name>/", views.request_info, name="request-info-named"),
]
