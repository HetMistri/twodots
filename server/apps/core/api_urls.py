from django.urls import path

from .views import ApiHealthzView, ApiRootView

urlpatterns = [
    path("", ApiRootView.as_view(), name="api-root"),
    path("healthz", ApiHealthzView.as_view(), name="api-healthz"),
]
