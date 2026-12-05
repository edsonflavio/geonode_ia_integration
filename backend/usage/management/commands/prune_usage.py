from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from usage.models import UsageEvent


class Command(BaseCommand):
    help = "Aplica a política de retenção dos eventos de uso"

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, required=True)
        parser.add_argument("--apply", action="store_true")

    def handle(self, *, days, apply, **options):
        if days < 1:
            raise CommandError("Informe um período positivo.")
        expired = UsageEvent.objects.filter(timestamp__lt=timezone.now() - timedelta(days=days))
        count = expired.delete()[0] if apply else expired.count()
        self.stdout.write(str(count))
