from django.db import models

from users.models import User


class Category(models.Model):
    """
    Categoría de movimiento financiero (ingreso o gasto), por usuario.

    El mismo `name` puede coexistir como `INCOME` y como `EXPENSE` para un mismo
    user (ej. 'Préstamo' = ingreso cuando lo reciben, gasto cuando lo pagan),
    por eso la unicidad es sobre la tupla `(user, name, kind)`.
    """

    class Kind(models.TextChoices):
        INCOME = "INCOME", "Ingreso"
        EXPENSE = "EXPENSE", "Gasto"

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="categories",
    )
    name = models.CharField(max_length=64)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    icon = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text="Key lógica del icono (ej. 'cart'). El frontend la resuelve vía ICON_REGISTRY.",
    )
    color = models.CharField(
        max_length=7,
        blank=True,
        default="",
        help_text="Color hex con #, ej. '#FF6B6B'. Vacío = el frontend usa el color default por kind.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["kind", "name"]
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "name", "kind"],
                name="categories_unique_user_name_kind",
            )
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_kind_display()})"
