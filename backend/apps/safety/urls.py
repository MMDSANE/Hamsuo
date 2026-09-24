from django.urls import path

from .views import (
    ActivateSOSView,
    AdminResolveSOSView,
    AdminSOSListView,
)

urlpatterns = [
    path("sos/", ActivateSOSView.as_view(), name="activate-sos"),

    path(
        "admin/sos/list/",
        AdminSOSListView.as_view(),
        name="admin-sos-list",
    ),

    path(
        "admin/sos/resolve/",
        AdminResolveSOSView.as_view(),
        name="admin-resolve-sos",
    ),
]