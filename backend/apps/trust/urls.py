from django.urls import path

from .views import RateDriverView

app_name = "trust"

urlpatterns = [
    path("rate/", RateDriverView.as_view(), name="rate-driver"),
]
