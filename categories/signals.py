import logging

from django.db.models.signals import post_save
from django.dispatch import receiver

from users.models import User

from .services import create_default_categories

logger = logging.getLogger(__name__)


@receiver(post_save, sender=User)
def seed_default_categories_for_new_user(sender, instance, created, **kwargs):
    """
    Cuando se crea un User, le sembramos las categorías por defecto.

    Si por algún motivo falla la creación (race condition, problema transitorio
    en BD), no queremos romper la registración: logueamos y seguimos. El usuario
    puede crear categorías manualmente o un cron de mantenimiento puede correr
    `create_default_categories` después.
    """
    if not created:
        return
    try:
        create_default_categories(instance)
    except Exception:
        logger.exception(
            "Falló la creación de categorías por defecto para user pk=%s",
            instance.pk,
        )
