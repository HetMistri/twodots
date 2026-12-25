"""URL routes for the catalog master-data API.

Mounted under ``api/v1/catalog/`` by ``apps.core.api_urls``. Trailing slashes
are not used, matching the convention in ``apps.accounts.urls``.
"""

from django.urls import path

from apps.catalog.views import CategoryViewSet, SkillViewSet, SubcategoryViewSet

urlpatterns = [
    path(
        "categories",
        CategoryViewSet.as_view({"get": "list", "post": "create"}),
        name="category-list",
    ),
    path(
        "categories/<int:pk>",
        CategoryViewSet.as_view(
            {
                "get": "retrieve",
                "patch": "partial_update",
                "delete": "destroy",
            }
        ),
        name="category-detail",
    ),
    path(
        "subcategories",
        SubcategoryViewSet.as_view({"get": "list", "post": "create"}),
        name="subcategory-list",
    ),
    path(
        "subcategories/<int:pk>",
        SubcategoryViewSet.as_view({"get": "retrieve", "patch": "partial_update"}),
        name="subcategory-detail",
    ),
    path(
        "skills",
        SkillViewSet.as_view({"get": "list", "post": "create"}),
        name="skill-list",
    ),
    path(
        "skills/<int:pk>",
        SkillViewSet.as_view({"get": "retrieve", "patch": "partial_update"}),
        name="skill-detail",
    ),
]
