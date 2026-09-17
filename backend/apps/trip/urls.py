from django.urls import path

from .views import (
    AdminTripReportView,
    CompleteTripView,
    CurrentTripView,
    StartTripView,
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
        "admin/list/",
        AdminTripReportView.as_view(),
        name="admin-trip-list",
    ),
]
