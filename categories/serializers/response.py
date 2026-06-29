from rest_framework import serializers

from categories.models import Category


class CategoryResponseSerializer(serializers.ModelSerializer):
    """Serializer de salida para una categoría. No expone el FK al user."""

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "kind",
            "icon",
            "color",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields
