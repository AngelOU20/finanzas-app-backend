from dataclasses import dataclass

from .models import Category


@dataclass
class CategoryCreateDTO:
    """DTO para crear una categoría desde la capa de servicios."""

    name: str
    kind: Category.Kind
    icon: str = ""
    color: str = ""
