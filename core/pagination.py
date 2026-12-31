from django.core.exceptions import ValidationError
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.http import JsonResponse

from .query_params import get_int

DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 100


def paginated_response(request, queryset, serialize):
    """
    Return one page of a QuerySet as JSON.

    The Paginator runs two queries: a COUNT for the total, and a SELECT with
    LIMIT and OFFSET that loads only the rows of this page.
    """
    page_size = get_int(request.GET, "page_size")
    if page_size is None:
        page_size = DEFAULT_PAGE_SIZE
    if not 1 <= page_size <= MAX_PAGE_SIZE:
        raise ValidationError({"page_size": [f"Choose a number from 1 to {MAX_PAGE_SIZE}."]})

    paginator = Paginator(queryset, page_size)
    try:
        page = paginator.page(request.GET.get("page") or 1)
    except (PageNotAnInteger, EmptyPage) as error:
        raise ValidationError({"page": [str(error)]})

    return JsonResponse(
        {
            "count": paginator.count,
            "page": page.number,
            "page_size": page_size,
            "total_pages": paginator.num_pages,
            "has_next": page.has_next(),
            "has_previous": page.has_previous(),
            "results": [serialize(obj) for obj in page],
        }
    )
