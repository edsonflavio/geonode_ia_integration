from django.core.management.base import BaseCommand, CommandError

from metadata.models import Proposal
from metadata.services.publication import publish, unresolved_publications


class Command(BaseCommand):
    help = "Processa a fila ou reconcilia uma publicação pelo ID."

    def add_arguments(self, parser):
        individual = parser.add_mutually_exclusive_group()
        individual.add_argument("--reconcile")
        individual.add_argument("--retry-failed")
        parser.add_argument("--limit", type=int, default=20)

    def handle(self, *, reconcile, retry_failed, limit, **options):
        if proposal_id := reconcile or retry_failed:
            try:
                result = publish(proposal_id, reconcile=bool(reconcile), retry_failed=bool(retry_failed))
            except (Proposal.DoesNotExist, ValueError) as exc:
                raise CommandError("Proposta inválida ou inexistente.") from exc
            self.stdout.write(str(result or "sem alteração"))
            return
        if limit < 1:
            raise CommandError("Informe um limite positivo.")
        queued = Proposal.objects.filter(publication=Proposal.Publication.QUEUED).exclude(
            dataset_id__in=unresolved_publications().values("dataset_id"),
        )
        for pk in list(queued.order_by("created_at").values_list("pk", flat=True)[:limit]):
            result = publish(pk)
            if result:
                self.stdout.write(f"{pk} {result}")
