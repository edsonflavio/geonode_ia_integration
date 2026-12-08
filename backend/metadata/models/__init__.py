import uuid

from django.db import models

from datasets.resources import RESOURCE_TYPE_CHOICES


class Proposal(models.Model):
    class Decision(models.TextChoices):
        PENDING = "pending", "Pendente"
        APPROVED = "approved", "Aprovada"
        REJECTED = "rejected", "Rejeitada"

    class Publication(models.TextChoices):
        QUEUED = "queued", "Na fila"
        APPLYING = "applying", "Em publicação"
        PUBLISHED = "published", "Publicada"
        FAILED = "failed", "Falhou"
        UNCERTAIN = "uncertain", "A confirmar"
        CONFLICT = "conflict", "Em conflito"

    id = models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)
    dataset_id = models.PositiveBigIntegerField(db_index=True)
    resource_type = models.CharField(max_length=16, choices=RESOURCE_TYPE_CHOICES, default="dataset")
    dataset_title = models.CharField(max_length=512)
    author_id = models.PositiveBigIntegerField()
    reviewer_id = models.PositiveBigIntegerField(null=True)
    idempotency_key = models.UUIDField()
    correlation_id = models.UUIDField(null=True)
    original = models.JSONField()
    changes = models.JSONField()
    source_version = models.CharField(max_length=64)
    decision = models.CharField(max_length=10, choices=Decision.choices, default=Decision.PENDING)
    publication = models.CharField(max_length=10, choices=Publication.choices, blank=True, default="")
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["author_id", "idempotency_key"], name="proposal_author_key"),
        ]
        indexes = [models.Index(fields=["publication", "created_at"], name="proposal_pub_created_idx")]

    def __str__(self):
        return self.dataset_title


class AuditEvent(models.Model):
    proposal = models.ForeignKey(Proposal, models.PROTECT, related_name="history")
    actor_id = models.PositiveBigIntegerField(null=True)
    action = models.CharField(max_length=24)
    result = models.CharField(max_length=24)
    timestamp = models.DateTimeField(auto_now_add=True)
    correlation_id = models.UUIDField()
