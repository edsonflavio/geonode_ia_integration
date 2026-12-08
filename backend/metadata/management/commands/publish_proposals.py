from time import sleep

from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections
from django.db.models import Exists, OuterRef

from metadata.models import Proposal
from metadata.services.publication import publish, unresolved_publications


class Command(BaseCommand):
    help = "Processa a fila ou reconcilia uma publicação pelo ID."

    def add_arguments(self, parser):
        individual = parser.add_mutually_exclusive_group()
        individual.add_argument("--reconcile")
        individual.add_argument("--retry-failed")
        individual.add_argument("--watch", action="store_true")
        parser.add_argument("--interval", type=int, default=10)
        parser.add_argument("--limit", type=int, default=20)

    def handle(self, *, reconcile, retry_failed, watch, interval, limit, **options):
        if proposal_id := reconcile or retry_failed:
            try:
                result = publish(proposal_id, reconcile=bool(reconcile), retry_failed=bool(retry_failed))
            except (Proposal.DoesNotExist, ValueError) as exc:
                raise CommandError("Proposta inválida ou inexistente.") from exc
            self.stdout.write(str(result or "sem alteração"))
            return
        if min(limit, interval) < 1:
            raise CommandError("Informe um limite e um intervalo positivos.")
        while True:
            self.process_queue(limit)
            if not watch:
                return
            close_old_connections()
            sleep(interval)

    def process_queue(self, limit):
        unresolved = unresolved_publications().filter(
            dataset_id=OuterRef("dataset_id"), resource_type=OuterRef("resource_type"),
        )
        queued = Proposal.objects.filter(
            publication=Proposal.Publication.QUEUED,
        ).annotate(
            has_unresolved=Exists(unresolved),
        ).filter(has_unresolved=False)
        for pk in list(queued.order_by("created_at").values_list("pk", flat=True)[:limit]):
            result = publish(pk)
            if result:
                self.stdout.write(f"{pk} {result}")
