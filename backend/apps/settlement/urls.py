"""
Settlement URLs (Admin Only)

    path("api/settlement/", include("apps.settlement.urls")),
"""

from django.urls import path

from .views import *

app_name = "settlement"

urlpatterns = [
    path("refund-policies/", RefundPolicyListCreateView.as_view(), name="refund-policies-list-create"),
    path("refund-policies/update/", RefundPolicyUpdateView.as_view(), name="refund-policies-update"),

    path("payments/", PaymentListView.as_view(), name="payments-list"),
    path("settlements/", SettlementListView.as_view(), name="settlements-list"),

    path("fare-preview/", FarePreviewView.as_view(), name="fare-preview"),

    path(
        "trips/<uuid:trip_id>/payment/",
        CreateZarinPalPaymentView.as_view(),
        name="create-payment",
    ),
    path(
        "payment/callback/",
        ZarinPalCallbackView.as_view(),
        name="payment-callback",
    ),
]
