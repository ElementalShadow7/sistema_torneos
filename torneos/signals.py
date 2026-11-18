from django.db import transaction
from django.db.models.signals import (
    post_save,
    post_delete,
)
from django.dispatch import receiver

from .models import Resultado, Partida
from .services import (
    procesar_resultado,
    revertir_resultado,
)


@receiver(post_save, sender=Resultado)
def resultado_guardado(
    sender,
    instance,
    **kwargs
):
    with transaction.atomic():
        procesar_resultado(instance)


@receiver(post_delete, sender=Resultado)
def resultado_eliminado(
    sender,
    instance,
    **kwargs
):
    try:
        partida = Partida.objects.get(
            pk=instance.partida_id
        )

    except Partida.DoesNotExist:
        return

    with transaction.atomic():
        revertir_resultado(partida)