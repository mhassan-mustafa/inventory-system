"""
Middleware wraps the whole project. Each one receives every request before
the view and every response after it, like the layers of an onion.

Django supports two styles, and this file shows one of each. In both, the
outer part runs once when the server starts, and the inner part runs for
every request.
"""

import logging
import time
import uuid

from django.db import connection

logger = logging.getLogger("inventory.requests")


def request_id_middleware(get_response):
    """
    Function style: give every request a unique ID.

    The ID is in the response headers and in the log, so a frontend developer
    can report "request 3f2a... failed" and we can find that exact line.
    """

    def middleware(request):
        request.id = uuid.uuid4().hex
        # Everything before this line happens on the way in.
        response = get_response(request)  # the next middleware, or the view
        # Everything after it happens on the way out.
        response["X-Request-ID"] = request.id
        return response

    return middleware


class RequestLogMiddleware:
    """Class style: log each request with its duration and number of queries."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        counter = QueryCounter()
        started_at = time.perf_counter()

        # Django calls our counter for every query made inside this block.
        with connection.execute_wrapper(counter):
            response = self.get_response(request)

        duration_ms = (time.perf_counter() - started_at) * 1000
        response["X-Query-Count"] = str(counter.count)
        # Passing the values as arguments (instead of an f-string) means the
        # text is only built if the message is really logged.
        logger.info(
            "%s %s %s %.1fms %d queries id=%s",
            request.method,
            request.path,
            response.status_code,
            duration_ms,
            counter.count,
            request.id,
        )
        return response


class QueryCounter:
    def __init__(self):
        self.count = 0

    def __call__(self, execute, sql, params, many, context):
        self.count += 1
        return execute(sql, params, many, context)
