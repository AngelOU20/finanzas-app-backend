from rest_framework import serializers

from accounts.models import Account

from goals.models import Goal, GoalContribution
from goals.services import compute_goal_stats


class _GoalNestedAccountSerializer(serializers.ModelSerializer):
    """Versión chica de la cuenta para mostrar `linked_account` embebido."""

    class Meta:
        model = Account
        fields = ["id", "name", "type", "currency", "icon", "color"]


class GoalContributionResponseSerializer(serializers.ModelSerializer):
    """Aporte: shape simple, sin FKs expandidas (el goal ya se sabe por contexto)."""

    class Meta:
        model = GoalContribution
        fields = ["id", "amount", "date", "note", "created_at", "updated_at"]
        read_only_fields = fields


class GoalResponseSerializer(serializers.ModelSerializer):
    """
    Serializer de salida con los campos calculados (`percent_completed`,
    `remaining`, `months_remaining`, `monthly_pace_needed`, `on_track`,
    `is_completed`) inyectados vía `to_representation`.

    `linked_account` se devuelve como dict embebido (id, name, type, currency,
    icon, color) o `null` si no hay vínculo.
    """

    linked_account = _GoalNestedAccountSerializer(read_only=True, allow_null=True)

    # Stats calculados al vuelo:
    is_completed = serializers.BooleanField(read_only=True)
    remaining = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )
    percent_completed = serializers.DecimalField(
        max_digits=8, decimal_places=2, read_only=True
    )
    months_remaining = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True, allow_null=True
    )
    monthly_pace_needed = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True, allow_null=True
    )
    on_track = serializers.BooleanField(read_only=True, allow_null=True)

    class Meta:
        model = Goal
        fields = [
            "id",
            "name",
            "description",
            "target_amount",
            "currency",
            "current_amount",
            "target_date",
            "icon",
            "color",
            "linked_account",
            "is_archived",
            # Calculados:
            "is_completed",
            "remaining",
            "percent_completed",
            "months_remaining",
            "monthly_pace_needed",
            "on_track",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def to_representation(self, goal: Goal):
        stats = compute_goal_stats(goal)
        goal.is_completed = stats["is_completed"]
        goal.remaining = stats["remaining"]
        goal.percent_completed = stats["percent_completed"]
        goal.months_remaining = stats["months_remaining"]
        goal.monthly_pace_needed = stats["monthly_pace_needed"]
        goal.on_track = stats["on_track"]
        return super().to_representation(goal)
