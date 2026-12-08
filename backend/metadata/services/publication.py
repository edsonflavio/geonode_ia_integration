import os
from contextlib import contextmanager

from django.contrib.auth import get_user_model
from django.db import connection, transaction
from rest_framework.exceptions import NotFound, PermissionDenied

from config.errors import Conflict, IntegrationUnavailable
from datasets.integrations.geonode import GeoNode
from datasets.permissions import access
from metadata.models import Proposal
from metadata.services.workflow import audit
from usage.services import record

State = Proposal.Publication
UNRESOLVED = (State.APPLYING, State.UNCERTAIN)


def unresolved_publications():
    return Proposal.objects.filter(publication__in=UNRESOLVED)


@contextmanager
def publication_lock(resource_type, dataset_id):
    key = f"geonode-publication:{resource_type}:{dataset_id}"
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_lock(hashtextextended(%s, 0))", [key])
        acquired = cursor.fetchone()[0]
    try:
        yield acquired
    finally:
        if acquired:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_unlock(hashtextextended(%s, 0))", [key])


@transaction.atomic
def save_result(proposal, result):
    proposal.publication = result
    proposal.save(update_fields=["publication"])
    audit(proposal, proposal.reviewer_id, "publication", result, proposal.correlation_id)
    record(
        actor_id=proposal.reviewer_id, source="worker", action="update", resource=proposal.resource_type,
        resource_id=proposal.dataset_id, result="success" if result == State.PUBLISHED else result,
        correlation_id=proposal.correlation_id,
    )


def publish(proposal_id, *, reconcile=False, retry_failed=False):
    proposal = Proposal.objects.get(pk=proposal_id)
    with publication_lock(proposal.resource_type, proposal.dataset_id) as acquired:
        if not acquired:
            return
        proposal.refresh_from_db()
        if reconcile:
            states = UNRESOLVED
        else:
            states = {State.FAILED} if retry_failed else {State.QUEUED}
        if proposal.publication not in states:
            return
        if not reconcile and unresolved_publications().filter(
            resource_type=proposal.resource_type, dataset_id=proposal.dataset_id,
        ).exists():
            return
        expected = proposal.original | proposal.changes
        sent = reconcile
        try:
            client = GeoNode()
            dataset, etag = client.snapshot(proposal.dataset_id, proposal.resource_type)
            if dataset["metadata"] == expected:
                result = State.PUBLISHED
            elif dataset["version"] != proposal.source_version:
                result = State.CONFLICT
            elif reconcile:
                result = State.UNCERTAIN
            elif os.getenv("GEONODE_ENABLE_WRITES") != "1":
                result = State.FAILED
            else:
                reviewer = get_user_model().objects.filter(pk=proposal.reviewer_id, is_active=True).first()
                if reviewer is None:
                    raise PermissionDenied()
                access(reviewer, proposal.dataset_id, "review", proposal.resource_type)
                with transaction.atomic():
                    proposal.publication = State.APPLYING
                    proposal.save(update_fields=["publication"])
                    audit(proposal, reviewer.pk, "publication", State.APPLYING, proposal.correlation_id)
                sent = True
                client.update(
                    proposal.dataset_id, proposal.changes, etag, proposal.resource_type,
                )
                confirmed = client.get(proposal.dataset_id, proposal.resource_type)
                result = State.PUBLISHED if confirmed["metadata"] == expected else State.UNCERTAIN
        except Conflict:
            result = State.CONFLICT
        except (IntegrationUnavailable, NotFound, PermissionDenied):
            result = State.UNCERTAIN if sent else State.FAILED
        save_result(proposal, result)
        return result
