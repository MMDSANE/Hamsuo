# matching/urls.py

from django.urls import path

from .views import (
    PassengerRequestCreateView,
    PassengerRequestAcceptView,
    PassengerRequestRejectView,
    PassengerRequestCancelView,
    AdminPassengerRequestListView,
    AdminAcceptedRequestListView,
)

app_name = "matching"

urlpatterns = [
    path("request/", PassengerRequestCreateView.as_view(), name="request-create"),
    path("accept/", PassengerRequestAcceptView.as_view(), name="request-accept"),
    path("reject/", PassengerRequestRejectView.as_view(), name="request-reject"),
    path("cancel/", PassengerRequestCancelView.as_view(), name="request-cancel"),
    path("admin/list/", AdminPassengerRequestListView.as_view(), name="matching-admin-list"),
    path("admin/accepted/", AdminAcceptedRequestListView.as_view(), name="matching-admin-accepted"),
]