"""Pagination defaults for the DRF API.

Documented contract (docs/ARCHITECTURE.md §11.1): page-number pagination,
default page size 20, maximum page size 50.
"""

from rest_framework.pagination import PageNumberPagination


class TwodotsPagination(PageNumberPagination):
    page_size = 20
    max_page_size = 50
    # Clients may request ?page_size=N (1..50); values above the maximum
    # are clamped to max_page_size.
    page_size_query_param = "page_size"
