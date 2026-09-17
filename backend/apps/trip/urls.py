from django.urls import path

from .views import (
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
]
