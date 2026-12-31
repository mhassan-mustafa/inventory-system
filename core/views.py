"""
Views that belong to no particular business area.

A function-based view is a plain function: it receives an HttpRequest and must
return an HttpResponse. JsonResponse is an HttpResponse that turns a dict into
JSON and sets the Content-Type header.
"""

from django.db import connection
from django.http import JsonResponse
from django.middleware.csrf import get_token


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


def csrf_token(request):
    """
    Give the client a CSRF token.

    CSRF = another website making the user's browser send a request to ours.
    Django blocks it by requiring two matching values on every unsafe request
    (POST, PATCH, DELETE): the "csrftoken" cookie, which the browser sends by
    itself, and the X-CSRFToken header, which only our own client can add.

    get_token() also makes CsrfViewMiddleware set the cookie on the response.
    """
    return JsonResponse({"csrf_token": get_token(request)})


def csrf_failure(request, reason=""):
    """Replaces Django's HTML error page. See CSRF_FAILURE_VIEW in settings."""
    return JsonResponse(
        {"errors": {"csrf": [f"{reason} Get a token from /api/csrf/ first."]}}, status=403
    )


# Django calls these for errors raised outside our views, such as an unknown
# URL. They are used only when DEBUG is False. With DEBUG on, you get Django's
# detailed HTML error page instead.


def not_found(request, exception):
    return JsonResponse({"errors": {"non_field_errors": ["Not found."]}}, status=404)


def server_error(request):
    return JsonResponse({"errors": {"non_field_errors": ["Internal server error."]}}, status=500)
