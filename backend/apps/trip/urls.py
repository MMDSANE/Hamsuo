from django.urls import path

from .views import (
    AdminTripReportView,
    CompleteTripView,
    CurrentTripView,
    LastTripView,
    PickupPassengerView,
    StartTripView,
    CancelTripView,
    NavigationView,
    AdminTripExportView,
)

urlpatterns = [
    path(
        "current/",
        CurrentTripView.as_view(),
        name="current-trip",
    ),
    path(
        "start/",
        StartTripView.as_view(),
        name="start-trip",
    ),
    path(
        "complete/",
        CompleteTripView.as_view(),
        name="complete-trip",
    ),

    path(
        "pickup/",
        PickupPassengerView.as_view(),
        name="pickup-passenger",
    ),

    path(
        "last/",
        LastTripView.as_view(),
        name="last-trip",
    ),

    path(
        "cancel/",
        CancelTripView.as_view(),
        name="cancel-trip",
    ),

    path(
        "admin/list/",
        AdminTripReportView.as_view(),
        name="admin-trip-list",
    ),

    path(
        "admin/export/",
        AdminTripExportView.as_view(),
        name="admin-trip-export",
    ),

    path("navigation/",
         NavigationView.as_view(),
         name="navigation"
    ),
]
