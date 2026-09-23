"""
Settlement URLs (Admin Only)

    path("api/settlement/", include("apps.settlement.urls")),
"""

from django.urls import path

from . import views

app_name = "settlement"

urlpatterns = [
    path("refund-policies/", views.RefundPolicyListCreateView.as_view(), name="refund-policies-list-create"),
    path("refund-policies/update/", views.RefundPolicyUpdateView.as_view(), name="refund-policies-update"),

    path("payments/", views.PaymentListView.as_view(), name="payments-list"),
    path("settlements/", views.SettlementListView.as_view(), name="settlements-list"),

    path("fare-preview/", views.FarePreviewView.as_view(), name="fare-preview"),
]
