import os

from django.db import IntegrityError, transaction
from django.db.models import Exists, OuterRef
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from config.errors import Conflict
from datasets.integrations.geonode import GeoNode
from datasets.permissions import access, grants_for
from metadata.models import AuditEvent, Proposal


def visible_proposals(user):
    if user.is_superuser:
        return Proposal.objects.all()
    grants = grants_for(user)
    visible = Proposal.objects.filter(Exists(grants.filter(
        dataset_id=OuterRef("dataset_id"), resource_type=OuterRef("resource_type"),
    )))
    authored = visible.filter(author_id=user.pk)
    if user.groups.filter(name="Curator").exists():
        reviewable = grants.filter(can_review=True)
        return authored | Proposal.objects.filter(Exists(reviewable.filter(
            dataset_id=OuterRef("dataset_id"), resource_type=OuterRef("resource_type"),
        )))
    return authored


def audit(proposal, actor_id, action, result, correlation):
    AuditEvent.objects.create(
        proposal=proposal, actor_id=actor_id, action=action,
        result=result, correlation_id=correlation,
    )


def submit(user, dataset_id, key, source_version, changes, correlation, resource_type="dataset"):
    access(user, dataset_id, "edit", resource_type)
    changes = {**changes}
    if "keywords" in changes:
        changes["keywords"] = sorted(set(changes["keywords"]))
    existing = Proposal.objects.filter(author_id=user.pk, idempotency_key=key)

    def replay(proposal):
        if (proposal.resource_type, proposal.dataset_id, proposal.source_version, proposal.changes) != (
            resource_type, dataset_id, source_version, changes,
        ):
            raise Conflict("Chave de idempotência já usada para outra proposta.")
        return proposal, False

    if proposal := existing.first():
        return replay(proposal)
    snapshot = GeoNode().get(dataset_id, resource_type)
    if snapshot["version"] != source_version:
        raise Conflict()
    category = changes.get("category")
    if category is not None and category != snapshot["metadata"]["category"]:
        allowed = set(filter(None, os.getenv("GEONODE_CATEGORIES", "").split(",")))
        if category not in allowed:
            raise ValidationError({"category": ["Categoria fora da taxonomia configurada."]})
    if snapshot["metadata"] | changes == snapshot["metadata"]:
        raise Conflict("Altere pelo menos um metadado.")
    try:
        with transaction.atomic():
            proposal = Proposal.objects.create(
                dataset_id=dataset_id, resource_type=resource_type,
                dataset_title=snapshot["title"][:512],
                author_id=user.pk, idempotency_key=key, source_version=source_version,
                original=snapshot["metadata"], changes=changes,
            )
            audit(proposal, user.pk, "submit", "pending", correlation)
    except IntegrityError:
        if proposal := existing.first():
            return replay(proposal)
        raise
    return proposal, True


@transaction.atomic
def review(user, pk, decision, comment, correlation):
    try:
        proposal = Proposal.objects.select_for_update().get(pk=pk)
    except Proposal.DoesNotExist as exc:
        raise NotFound() from exc
    access(user, proposal.dataset_id, "review", proposal.resource_type)
    if proposal.decision != Proposal.Decision.PENDING:
        raise Conflict("Esta proposta já tem uma decisão.")
    proposal.decision = decision
    proposal.reviewer_id = user.pk
    proposal.reviewed_at = timezone.now()
    proposal.comment = comment
    proposal.correlation_id = correlation
    if decision == Proposal.Decision.APPROVED:
        proposal.publication = Proposal.Publication.QUEUED
    proposal.save(update_fields=[
        "decision", "reviewer_id", "reviewed_at", "comment", "correlation_id", "publication",
    ])
    audit(proposal, user.pk, "review", decision, correlation)
    return proposal
