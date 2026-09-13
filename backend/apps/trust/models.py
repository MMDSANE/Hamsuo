import uuid
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.trip.models import Trip


class TrustScore(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="trust_score",
    )

    score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=100.00,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ],
    )

    history = models.JSONField(
        default=list,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "trust_score"

    def __str__(self):
        return f"TrustScore({self.user_id}) = {self.score}"


class DriverRating(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    trip = models.ForeignKey(
        Trip,
        on_delete=models.CASCADE,
        related_name="driver_ratings",
    )

    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ratings_received",
        limit_choices_to={"role": "driver"},
    )

    passenger = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="ratings_given",
        null=True,
        blank=True,
        limit_choices_to={"role": "passenger"},
    )

    rating = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5),
        ]
    )

    comment = models.TextField(
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        db_table = "trust_driver_rating"

        constraints = [
            models.UniqueConstraint(
                fields=["trip", "passenger"],
                name="unique_rating_per_trip_passenger",
            )
        ]

    def __str__(self):
        return f"Rating({self.driver_id}) = {self.rating}"
