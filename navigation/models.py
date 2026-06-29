from django.core.exceptions import ValidationError
from django.db import models

from users.models import User


def _default_visible_roles() -> list[str]:
    """Default: visible para todos los roles (ADMIN y USER)."""
    return [User.Role.ADMIN.value, User.Role.USER.value]


class MenuSection(models.Model):
    """
    Sección de navegación (subheader del sidebar). Agrupa items relacionados.
    El orden lo controla `order` (ASC).
    """

    subheader = models.CharField(
        max_length=64,
        help_text="Texto del encabezado de la sección (ej. 'General', 'Finanzas').",
    )
    order = models.PositiveIntegerField(
        default=0,
        help_text="Orden de aparición de la sección (menor = primero).",
    )

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Sección de menú"
        verbose_name_plural = "Secciones de menú"

    def __str__(self) -> str:
        return self.subheader


class MenuItem(models.Model):
    """
    Item de navegación dentro de una sección. Puede tener hasta un nivel de hijos
    vía `parent` (un sub-item no puede a su vez ser padre).

    `visible_to_roles` es la lista de roles que pueden ver el item; el filtrado
    se hace server-side en `services.build_menu_for(user)`.
    """

    section = models.ForeignKey(
        MenuSection,
        on_delete=models.CASCADE,
        related_name="items",
    )
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="children",
        help_text="Item padre. Solo se permite un nivel de profundidad.",
    )
    title = models.CharField(max_length=64)
    path = models.CharField(
        max_length=128,
        help_text="Ruta de React Router (ej. '/cuentas'). Strings opacas para el backend.",
    )
    icon = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text="Key lógica del icono (ej. 'wallet'). El front la resuelve vía ICON_REGISTRY.",
    )
    caption = models.CharField(max_length=128, blank=True, default="")
    info = models.CharField(
        max_length=32,
        blank=True,
        default="",
        help_text="Badge corto opcional (ej. '+12').",
    )
    disabled = models.BooleanField(default=False)
    order = models.PositiveIntegerField(
        default=0,
        help_text="Orden dentro de la sección o del padre (menor = primero).",
    )
    visible_to_roles = models.JSONField(
        default=_default_visible_roles,
        help_text="Lista de roles que pueden ver este item (ej. ['ADMIN', 'USER']).",
    )

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Item de menú"
        verbose_name_plural = "Items de menú"

    def __str__(self) -> str:
        return f"{self.section.subheader} → {self.title}"

    def clean(self) -> None:
        """
        Reglas de integridad:
        - Solo un nivel de profundidad: si tiene `parent`, ese padre no puede a su vez tener padre.
        - Un item con hijos no puede convertirse en hijo (rompe la profundidad).
        - `visible_to_roles` solo puede contener valores definidos en `User.Role`.
        - El padre debe pertenecer a la misma sección (consistencia visual).
        """
        valid_roles = {choice.value for choice in User.Role}
        invalid_roles = set(self.visible_to_roles or []) - valid_roles
        if invalid_roles:
            raise ValidationError(
                {
                    "visible_to_roles": (
                        f"Roles inválidos: {sorted(invalid_roles)}. "
                        f"Válidos: {sorted(valid_roles)}."
                    )
                }
            )

        if self.parent_id:
            if self.parent.parent_id is not None:
                raise ValidationError(
                    {
                        "parent": (
                            "Solo se permite un nivel de profundidad: el padre seleccionado "
                            "ya es un sub-item."
                        )
                    }
                )
            if self.parent.section_id != self.section_id:
                raise ValidationError(
                    {"parent": "El item padre debe pertenecer a la misma sección."}
                )
            # Si este item ya tiene hijos, no puede convertirse en hijo
            if self.pk and self.children.exists():
                raise ValidationError(
                    {
                        "parent": (
                            "Este item ya tiene hijos; no puede convertirse en sub-item."
                        )
                    }
                )

    def is_visible_to(self, user) -> bool:
        """Determina si el item es visible para el usuario dado, según su rol."""
        return user.role in (self.visible_to_roles or [])
