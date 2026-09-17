from django.urls import path

from .views import (
    AuctionAcceptView,
    AuctionRejectView,
    ActiveAuctionListView,
    AdminAuctionListView,
)


urlpatterns = [

    # -------------------------------------------------------------------------
    # Passenger → قبول Auction
    # -------------------------------------------------------------------------
    # Passenger همان تخفیفی را که Driver تعیین کرده قبول می‌کند.
    path(
        "accept/",
        AuctionAcceptView.as_view(),
        name="auction-accept",
    ),

    # -------------------------------------------------------------------------
    # Passenger → رد Auction
    # -------------------------------------------------------------------------
    # Reject کردن Auction آن را برای سایر Passengerها باز نگه می‌دارد.
    path(
        "reject/",
        AuctionRejectView.as_view(),
        name="auction-reject",
    ),

    # -------------------------------------------------------------------------
    # Passenger → مشاهده Auctionهای فعال
    # -------------------------------------------------------------------------
    path(
        "active/",
        ActiveAuctionListView.as_view(),
        name="auction-active",
    ),

    # -------------------------------------------------------------------------
    # Admin → لیست Auctionها
    # -------------------------------------------------------------------------
    path(
        "admin/list/",
        AdminAuctionListView.as_view(),
        name="auction-admin-list",
    ),
]