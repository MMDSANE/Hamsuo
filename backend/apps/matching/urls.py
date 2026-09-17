# matching/urls.py

from django.urls import path

from .views import (
    PassengerRequestCreateView,
    PassengerRequestCancelView,
    AdminPassengerRequestListView,
    AdminAcceptedRequestListView,
)

app_name = "matching"

urlpatterns = [
    # Passenger Request
    path(
        "request/",
        PassengerRequestCreateView.as_view(),
        name="request-create",
    ),

    # Cancel Passenger Request
    path(
        "cancel/",
        PassengerRequestCancelView.as_view(),
        name="request-cancel",
    ),

    # Admin - All Passenger Requests
    path(
        "admin/list/",
        AdminPassengerRequestListView.as_view(),
        name="matching-admin-list",
    ),

    # Admin - Accepted Passenger Requests
    path(
        "admin/accepted/",
        AdminAcceptedRequestListView.as_view(),
        name="matching-admin-accepted",
    ),
]