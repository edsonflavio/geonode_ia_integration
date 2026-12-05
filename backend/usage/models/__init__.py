from django.db import models


class UsageEvent(models.Model):
    timestamp = models.DateTimeField(auto_now_add=True)
    actor_id = models.BigIntegerField(null=True)
    source = models.CharField(max_length=16)
    action = models.CharField(max_length=6, choices=[
        ("list", "Listar"), ("create", "Criar"), ("update", "Alterar"), ("delete", "Excluir"),
    ])
    resource = models.CharField(max_length=100)
    resource_id = models.CharField(max_length=128, blank=True)
    result = models.CharField(max_length=24)
    status_code = models.PositiveSmallIntegerField(null=True)
    correlation_id = models.UUIDField(db_index=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["timestamp"], name="usage_timestamp_idx"),
            models.Index(fields=["actor_id", "timestamp"], name="usage_actor_timestamp_idx"),
            models.Index(fields=["action", "timestamp"], name="usage_action_timestamp_idx"),
        ]
