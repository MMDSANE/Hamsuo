# matching/admin.py

from django.contrib import admin
from .models import PassengerRequest


@admin.register(PassengerRequest)
class PassengerRequestAdmin(admin.ModelAdmin):
    list_display = [
        "id", "passenger", "status", "matched_intent",
        "compatibility_score", "created_at",
    ]
    list_filter = ["status", "created_at"]
    search_fields = ["passenger__phone_number", "id"]
    readonly_fields = ["id", "created_at", "updated_at"]