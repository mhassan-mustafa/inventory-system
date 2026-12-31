"""
Views that belong to no particular business area.

A function-based view is a plain function: it receives an HttpRequest and must
return an HttpResponse. JsonResponse is an HttpResponse that turns a dict into
JSON and sets the Content-Type header.
"""

from django.db import connection
from django.http import JsonResponse


def health(request):
    """Report whether the app is running and can reach its database."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return JsonResponse({"status": "ok", "database": connection.vendor})


def request_info(request, name="nobody"):
    """
    Show what Django puts on the request object.

    `name` comes from the URL path. Values after "?" are in request.GET.
    """
    return JsonResponse(
        {
            "method": request.method,
            "path": request.path,
            "path_argument": name,
            # GET is a QueryDict: one key may hold several values (?tag=a&tag=b).
            "query_parameters": dict(request.GET.lists()),
            "user_agent": request.headers.get("User-Agent"),
            # Set by Django's URL resolver when it matched this view.
            "matched_url_name": request.resolver_match.url_name,
        }
    )
