from rest_framework import serializers


class MenuLeafItemSerializer(serializers.Serializer):
    """
    Sub-item del menú (un solo nivel de profundidad — no admite `children`).
    Los campos opcionales se omiten en la respuesta cuando están vacíos.
    """

    title = serializers.CharField()
    path = serializers.CharField()
    icon = serializers.CharField(required=False)
    caption = serializers.CharField(required=False)
    info = serializers.CharField(required=False)
    disabled = serializers.BooleanField(required=False)


class MenuItemSerializer(serializers.Serializer):
    """
    Item top-level del menú. `children` es opcional y solo aparece si el item
    tiene sub-items visibles para el usuario actual.
    """

    title = serializers.CharField()
    path = serializers.CharField()
    icon = serializers.CharField(required=False)
    caption = serializers.CharField(required=False)
    info = serializers.CharField(required=False)
    disabled = serializers.BooleanField(required=False)
    children = MenuLeafItemSerializer(many=True, required=False)


class MenuSectionSerializer(serializers.Serializer):
    """Sección del menú: un subheader más sus items visibles."""

    subheader = serializers.CharField()
    items = MenuItemSerializer(many=True)
