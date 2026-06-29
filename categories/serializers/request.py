import re

from rest_framework import serializers

from categories.models import Category

COLOR_HEX_PATTERN = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _validate_color(value: str) -> str:
    """Validador compartido: color hex en formato #RRGGBB, o cadena vacía."""
    if value == "":
        return value
    if not COLOR_HEX_PATTERN.match(value):
        raise serializers.ValidationError(
            "Color inválido. Debe ser hex en formato #RRGGBB (ej. '#FF6B6B')."
        )
    return value


def _check_unique_for_user(
    *, user, name: str, kind: str, exclude_pk: int | None = None
) -> None:
    """
    Chequea la unicidad de (user, name, kind) a nivel de aplicación para
    devolver 400 en vez de 500 al chocar con el constraint de BD.
    """
    qs = Category.objects.filter(user=user, name=name, kind=kind)
    if exclude_pk is not None:
        qs = qs.exclude(pk=exclude_pk)
    if qs.exists():
        raise serializers.ValidationError(
            {"name": "Ya tenés una categoría con ese nombre y tipo."}
        )


class CategoryCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear una categoría. `name` y `kind` son obligatorios."""

    class Meta:
        model = Category
        fields = ["name", "kind", "icon", "color"]
        extra_kwargs = {
            "icon": {"required": False, "allow_blank": True},
            "color": {"required": False, "allow_blank": True},
        }

    def validate_color(self, value):
        return _validate_color(value)

    def validate(self, attrs):
        user = self.context["request"].user
        _check_unique_for_user(
            user=user, name=attrs["name"], kind=attrs["kind"]
        )
        return attrs


class CategoryUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer para PATCH. Todos los campos son opcionales y `kind` se acepta
    si el user quiere reclasificar la categoría. La unicidad se chequea contra
    el estado final (mezclando datos del request con los del instance).
    """

    class Meta:
        model = Category
        fields = ["name", "kind", "icon", "color"]
        extra_kwargs = {
            "name": {"required": False},
            "kind": {"required": False},
            "icon": {"required": False, "allow_blank": True},
            "color": {"required": False, "allow_blank": True},
        }

    def validate_color(self, value):
        return _validate_color(value)

    def validate(self, attrs):
        # Si se está cambiando name o kind, revalidamos unicidad contra el estado final
        user = self.context["request"].user
        instance = self.instance
        name = attrs.get("name", instance.name)
        kind = attrs.get("kind", instance.kind)
        if name != instance.name or kind != instance.kind:
            _check_unique_for_user(
                user=user, name=name, kind=kind, exclude_pk=instance.pk
            )
        return attrs
