from uuid import UUID, uuid4

import pytest
from django.contrib.auth.models import Group
from django.db import DatabaseError
from django.urls import reverse
from rest_framework.test import APIClient

from config.errors import IntegrationUnavailable
from datasets.integrations.geonode import metadata_version
from datasets.models import DatasetGrant
from metadata.models import AuditEvent, Proposal
from metadata.services.publication import publish
from usage.models import UsageEvent

pytestmark = pytest.mark.django_db

SOURCE_METADATA = {"abstract": "Resumo atual", "keywords": ["rio"], "category": None}


def dataset(dataset_id=10, resource_type="dataset", subtype=None, **metadata_updates):
    metadata = SOURCE_METADATA | metadata_updates
    return {
        "id": dataset_id, "title": f"Dataset {dataset_id}",
        "resource_type": resource_type, "subtype": subtype,
        "metadata": metadata, "version": metadata_version(metadata),
    }


@pytest.fixture
def identities(django_user_model):
    editor = django_user_model.objects.create_user(username="editor")
    curator = django_user_model.objects.create_user(username="curator", is_staff=True)
    viewer = django_user_model.objects.create_user(username="viewer")
    for user, role in [(editor, "Editor"), (curator, "Curator"), (viewer, "Viewer")]:
        group, _ = Group.objects.get_or_create(name=role)
        user.groups.add(group)
    DatasetGrant.objects.create(dataset_id=10, user=editor, can_edit=True)
    DatasetGrant.objects.create(dataset_id=10, user=curator, can_review=True)
    DatasetGrant.objects.create(dataset_id=20, user=viewer)
    return editor, curator, viewer


@pytest.fixture
def geonode(monkeypatch):
    class FakeGeoNode:
        rows = {("dataset", 10): dataset(), ("dataset", 20): dataset(20)}
        writes = []
        unable_to_list = False
        timeout_after_write = False

        def list(self):
            if self.unable_to_list:
                raise IntegrationUnavailable()
            yield from self.rows.values()

        def get(self, dataset_id, resource_type="dataset"):
            return self.rows[(resource_type, dataset_id)]

        def snapshot(self, dataset_id, resource_type="dataset"):
            return self.get(dataset_id, resource_type), '"etag"'

        def update(self, dataset_id, changes, etag, resource_type="dataset"):
            self.writes.append((resource_type, dataset_id, changes, etag))
            self.rows[(resource_type, dataset_id)] = dataset(
                dataset_id, resource_type=resource_type,
                **(self.rows[(resource_type, dataset_id)]["metadata"] | changes),
            )
            if self.timeout_after_write:
                raise IntegrationUnavailable()

    gateway = FakeGeoNode()
    for module in (
        "datasets.views", "metadata.services.workflow", "metadata.services.publication",
    ):
        monkeypatch.setattr(f"{module}.GeoNode", lambda: gateway)
    monkeypatch.setenv("GEONODE_ENABLE_WRITES", "1")
    return gateway


def event(response):
    return UsageEvent.objects.get(
        correlation_id=UUID(response["X-Correlation-ID"]), source="api",
    )


def submit(client, key, abstract="Resumo proposto"):
    return client.post(
        reverse("submit", args=[10]),
        {
            "source_version": metadata_version(SOURCE_METADATA),
            "changes": SOURCE_METADATA | {"abstract": abstract},
        },
        format="json", HTTP_IDEMPOTENCY_KEY=str(key),
    )


def test_catalog_filters_before_count_and_logs_empty_denied_and_failure(
    identities, geonode,
):
    editor, _, viewer = identities
    client = APIClient()
    response = client.get(reverse("datasets"))
    assert response.status_code == 401
    assert event(response).result == "denied"

    client.force_authenticate(viewer)
    response = client.get(reverse("datasets"))
    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert [row["id"] for row in response.json()["results"]] == [20]
    assert event(response).actor_id == viewer.pk
    assert client.get(reverse("dataset", args=[10])).status_code == 404
    assert client.get(reverse("dataset", args=[20])).json()["actions"]["edit"] is False

    response = client.get(reverse("datasets"), {"q": "sem correspondência"})
    assert response.json() == {"count": 0, "next_page": None, "results": []}
    assert event(response).result == "success"

    client.force_authenticate(editor)
    geonode.unable_to_list = True
    response = client.get(reverse("datasets"))
    assert response.status_code == 503
    assert event(response).result == "failed"
    assert UsageEvent.objects.filter(action="list", resource="resource").count() == 4


def test_document_proposals_use_a_distinct_resource_type(identities, geonode):
    editor, curator, _ = identities
    DatasetGrant.objects.create(
        dataset_id=10, resource_type="document", user=editor, can_edit=True,
    )
    DatasetGrant.objects.create(
        dataset_id=10, resource_type="document", user=curator, can_review=True,
    )
    geonode.rows[("document", 10)] = dataset(10, resource_type="document")
    client = APIClient()
    client.force_authenticate(editor)

    detail = client.get(reverse("resource", args=["document", 10]))
    assert detail.status_code == 200
    assert detail.json()["resource_type"] == "document"

    key = uuid4()
    response = client.post(
        reverse("resource-submit", args=["document", 10]),
        {
            "source_version": metadata_version(SOURCE_METADATA),
            "changes": {"abstract": "Resumo do documento"},
        },
        format="json", HTTP_IDEMPOTENCY_KEY=str(key),
    )
    assert response.status_code == 201
    assert response.json()["resource_type"] == "document"
    proposal_id = response.json()["id"]
    assert Proposal.objects.get(pk=proposal_id).resource_type == "document"

    client.force_authenticate(curator)
    approval = client.post(reverse("approve", args=[proposal_id]), {}, format="json")
    assert approval.status_code == 200
    assert publish(proposal_id) == Proposal.Publication.PUBLISHED
    assert geonode.writes == [
        ("document", 10, {"abstract": "Resumo do documento"}, '"etag"'),
    ]


def test_superuser_can_view_own_proposal_without_a_grant(django_user_model):
    superuser = django_user_model.objects.create_user(
        username="superuser", is_staff=True, is_superuser=True,
    )
    proposal = Proposal.objects.create(
        dataset_id=615,
        resource_type="document",
        dataset_title="Documento",
        author_id=superuser.pk,
        idempotency_key=uuid4(),
        source_version="source-version",
        original=SOURCE_METADATA,
        changes={"abstract": "Resumo proposto"},
    )
    client = APIClient()
    client.force_authenticate(superuser)

    response = client.get(reverse("proposal", args=[proposal.pk]))

    assert response.status_code == 200
    assert response.json()["resource_type"] == "document"


def test_submission_atomic_and_replay_is_logged_once_as_create_success(
    identities, geonode, monkeypatch,
):
    from metadata.services import workflow

    editor, _, viewer = identities
    client = APIClient()
    key = uuid4()
    client.force_authenticate(viewer)
    response = submit(client, key)
    assert response.status_code == 404
    assert event(response).result == "denied"

    client.force_authenticate(editor)
    response = client.post(reverse("submit", args=[10]), {}, format="json")
    assert response.status_code == 400
    assert event(response).result == "invalid"

    def broken_audit(*args, **kwargs):
        raise DatabaseError("falha simulada após inserir a proposta")

    with monkeypatch.context() as patch:
        patch.setattr(workflow, "audit", broken_audit)
        with pytest.raises(DatabaseError):
            submit(client, key)
    assert Proposal.objects.count() == 0
    assert AuditEvent.objects.count() == 0
    assert UsageEvent.objects.filter(action="create", result="failed", status_code=500).count() == 1

    response = submit(client, key)
    assert response.status_code == 201
    proposal_id = response.json()["id"]
    assert event(response).resource_id == proposal_id
    replay = submit(client, key)
    assert replay.status_code == 200
    assert replay.json()["id"] == proposal_id
    assert event(replay).result == "repeated"

    conflict = submit(client, key, abstract="Outro resumo")
    assert conflict.status_code == 409
    assert Proposal.objects.count() == 1
    assert AuditEvent.objects.count() == 1
    assert UsageEvent.objects.filter(action="create", result="success").count() == 1


def test_publication_reconciles_timeout_without_repeating_remote_write(identities, geonode):
    editor, curator, viewer = identities
    client = APIClient()
    client.force_authenticate(editor)
    proposal_id = submit(client, uuid4()).json()["id"]
    review_url = reverse("approve", args=[proposal_id])
    next_proposal_id = submit(client, uuid4(), abstract="Outra versão").json()["id"]

    client.force_authenticate(viewer)
    assert client.get(reverse("proposal", args=[proposal_id])).status_code == 404
    assert client.post(review_url, {}, format="json").status_code == 404

    client.force_authenticate(editor)
    assert client.post(review_url, {}, format="json").status_code == 403

    client.force_authenticate(curator)
    approval = client.post(review_url, {"comment": "Conferido"}, format="json")
    assert approval.status_code == 200
    assert approval.json()["publication"] == "queued"
    assert client.post(review_url, {}, format="json").status_code == 409

    assert client.post(reverse("approve", args=[next_proposal_id]), {}, format="json").status_code == 200
    geonode.timeout_after_write = True
    assert publish(proposal_id) == Proposal.Publication.UNCERTAIN
    assert publish(next_proposal_id) is None
    assert Proposal.objects.get(pk=next_proposal_id).publication == "queued"
    assert publish(proposal_id, reconcile=True) == Proposal.Publication.PUBLISHED
    assert publish(next_proposal_id) == Proposal.Publication.CONFLICT
    assert geonode.writes == [
        ("dataset", 10, SOURCE_METADATA | {"abstract": "Resumo proposto"}, '"etag"'),
    ]
    assert Proposal.objects.get(pk=proposal_id).publication == "published"
    updates = UsageEvent.objects.filter(
        source="worker", action="update", resource_id="10",
        correlation_id=event(approval).correlation_id,
    ).order_by("timestamp", "pk")
    assert list(updates.values_list("result", flat=True)) == ["uncertain", "success"]


def test_admin_rejection_records_update_and_keeps_remote_metadata(client, identities, geonode):
    editor, curator, _ = identities
    api = APIClient()
    api.force_authenticate(editor)
    proposal_id = submit(api, uuid4()).json()["id"]

    client.force_login(curator)
    response = client.post(reverse("admin:proposal_review", args=[proposal_id]), {
        "decision": "rejected", "comment": "Reveja o resumo",
    })
    assert response.status_code == 302
    proposal = Proposal.objects.get(pk=proposal_id)
    assert proposal.decision == "rejected"
    assert proposal.publication == ""
    assert proposal.comment == "Reveja o resumo"
    assert publish(proposal_id) is None
    assert geonode.writes == []
    assert UsageEvent.objects.filter(
        action="update", source="admin", actor_id=curator.pk,
        resource_id=proposal_id, result="success", correlation_id=proposal.correlation_id,
    ).exists()


def test_logging_in_and_revoking_refresh_records_create_and_delete(django_user_model):
    user = django_user_model.objects.create_user(username="editor", password="senha-de-teste")
    client = APIClient()
    login = client.post(reverse("login"), {
        "username": "editor", "password": "senha-de-teste",
    }, format="json")
    assert login.status_code == 200
    assert event(login).action == "create"
    assert event(login).actor_id == user.pk

    refresh = login.json()["refresh"]
    rotation = client.post(reverse("refresh"), {"refresh": refresh}, format="json")
    assert rotation.status_code == 200
    assert event(rotation).action == "update"
    assert event(rotation).actor_id == user.pk
    assert client.post(reverse("refresh"), {"refresh": refresh}, format="json").status_code == 401

    refresh = rotation.json()["refresh"]
    logout = client.post(reverse("logout"), {"refresh": refresh}, format="json")
    assert logout.status_code == 200
    assert event(logout).action == "delete"
    assert event(logout).actor_id == user.pk
    assert event(logout).result == "success"
    assert client.post(reverse("refresh"), {"refresh": refresh}, format="json").status_code == 401


def test_admin_grant_crud_records_usage(client, django_user_model):
    administrator = django_user_model.objects.create_superuser(username="admin")
    viewer = django_user_model.objects.create_user(username="viewer")
    client.force_login(administrator)
    prefix = "admin:datasets_datasetgrant"

    response = client.post(reverse(f"{prefix}_add"), {
        "user": viewer.pk, "dataset_id": 500, "resource_type": "dataset",
    })
    assert response.status_code == 302
    grant = DatasetGrant.objects.get(dataset_id=500, user=viewer)

    response = client.get(reverse(f"{prefix}_changelist"))
    assert response.status_code == 200

    response = client.post(reverse(f"{prefix}_change", args=[grant.pk]), {
        "user": viewer.pk, "dataset_id": 500, "resource_type": "dataset", "can_edit": "on",
    })
    assert response.status_code == 302
    grant.refresh_from_db()
    assert grant.can_edit

    response = client.post(reverse(f"{prefix}_delete", args=[grant.pk]), {"post": "yes"})
    assert response.status_code == 302
    assert not DatasetGrant.objects.filter(pk=grant.pk).exists()
    events = UsageEvent.objects.filter(
        actor_id=administrator.pk, source="admin", resource="datasets.datasetgrant",
    ).order_by("pk")
    assert list(events.values_list("action", "result")) == [
        ("create", "success"), ("list", "success"),
        ("update", "success"), ("delete", "success"),
    ]


@pytest.mark.django_db(transaction=True)
def test_one_decision_is_committed_when_two_curators_race(identities, geonode):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from django.db import connections

    editor, curator, _ = identities
    other_group = curator.groups.get(name="Curator")
    second_curator = type(curator).objects.create_user(username="other-curator", is_staff=True)
    second_curator.groups.add(other_group)
    DatasetGrant.objects.create(dataset_id=10, user=second_curator, can_review=True)

    editor_client = APIClient()
    editor_client.force_authenticate(editor)
    proposal_id = submit(editor_client, uuid4()).json()["id"]
    barrier = Barrier(2)

    def decide(user, action):
        try:
            api = APIClient()
            api.force_authenticate(user)
            barrier.wait(timeout=5)
            return api.post(reverse(action, args=[proposal_id]), {}, format="json").status_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as executor:
        approval = executor.submit(decide, curator, "approve")
        rejection = executor.submit(decide, second_curator, "reject")
        statuses = [approval.result(timeout=15), rejection.result(timeout=15)]
    assert sorted(statuses) == [200, 409]
    assert AuditEvent.objects.filter(proposal_id=proposal_id, action="review").count() == 1
    assert UsageEvent.objects.filter(
        source="api", action="update", resource_id=proposal_id, result="success",
    ).count() == 1


def test_publication_detects_external_edit_before_sending_patch(identities, geonode):
    editor, curator, _ = identities
    client = APIClient()
    client.force_authenticate(editor)
    proposal_id = submit(client, uuid4()).json()["id"]
    client.force_authenticate(curator)
    approval = client.post(reverse("approve", args=[proposal_id]), {}, format="json")
    assert approval.status_code == 200

    geonode.rows[("dataset", 10)] = dataset(abstract="Alteração feita diretamente no GeoNode")
    assert publish(proposal_id) == Proposal.Publication.CONFLICT
    assert geonode.writes == []
    assert UsageEvent.objects.filter(
        source="worker", action="update", result="conflict",
        correlation_id=event(approval).correlation_id,
    ).exists()
