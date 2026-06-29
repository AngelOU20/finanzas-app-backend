from django.apps import AppConfig


class CategoriesConfig(AppConfig):
    name = "categories"

    def ready(self) -> None:
        # Importar el módulo de signals para registrar los receivers.
        # No usamos los símbolos directamente; el import por su side-effect
        # (django suprime el F401 con noqa).
        from . import signals  # noqa: F401
