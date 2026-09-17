from django.urls import path

from .views import (
    DriverIntentCreateView,
    MyActiveIntentView,
    DriverIntentCompleteView,
    DriverIntentCancelView,
    AdminDriverIntentListView,
)

app_name = "intent"

urlpatterns = [
    path("create/", DriverIntentCreateView.as_view(), name="intent-create"),
    path("me/", MyActiveIntentView.as_view(), name="intent-me"),
    path("complete/", DriverIntentCompleteView.as_view(), name="intent-complete"),
    path("admin/list/", AdminDriverIntentListView.as_view(), name="intent-admin-list"),
    path("cancel/", DriverIntentCancelView.as_view(), name="intent-cancel"),
]
