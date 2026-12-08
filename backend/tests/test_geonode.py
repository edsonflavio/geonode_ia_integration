from unittest.mock import Mock

import pytest
import requests
from rest_framework.exceptions import NotFound

from config.errors import IntegrationUnavailable
from datasets.integrations.geonode import GeoNode


def response(status, data=None):
    reply = Mock(status_code=status)
    reply.json.return_value = data
    return reply


@pytest.fixture
def gateway(monkeypatch):
    monkeypatch.setenv("GEONODE_URL", "https://catalogo.example")
    monkeypatch.setenv("GEONODE_API_TOKEN", "token-de-teste")
    client = GeoNode()
    client.session.request = Mock()
    return client


def test_lists_multiple_pages_preserving_configured_origin(gateway):
    gateway.session.request.side_effect = [
        response(200, {"resources": [
            {"pk": 1, "title": "Rios", "resource_type": "dataset", "subtype": "vector"},
        ], "total": 2,
                       "links": {"next": "https://example.invalid/fora"}}),
        response(200, {"resources": [
            {"pk": 2, "title": "Estradas", "resource_type": "document", "subtype": "presentation"},
        ], "total": 2}),
    ]
    resources = list(gateway.list())
    assert [item["id"] for item in resources] == [1, 2]
    assert [item["resource_type"] for item in resources] == ["dataset", "document"]
    requests_made = gateway.session.request.call_args_list
    assert [call.kwargs["params"]["offset"] for call in requests_made] == [0, 1]
    assert {call.args[1] for call in requests_made} == {"https://catalogo.example/api/v2/resources/"}
    assert requests_made[0].kwargs["timeout"] == (5, 60)


def test_distinguishes_empty_catalog_and_timeout(gateway):
    gateway.session.request.return_value = response(200, {"resources": [], "total": 0})
    assert list(gateway.list()) == []
    gateway.session.request.side_effect = requests.Timeout
    with pytest.raises(IntegrationUnavailable):
        list(gateway.list())


def test_pages_unified_resource_catalog(gateway):
    gateway.session.request.return_value = response(200, {
        "resources": [
            {"pk": 15, "title": "Perfil", "resource_type": "document", "subtype": "presentation"},
            {"pk": 22, "title": "Imagem", "resource_type": "dataset", "subtype": "raster"},
        ],
        "total": 2,
    })

    resources, total = gateway.page()

    assert total == 2
    assert [resource["resource_type"] for resource in resources] == ["document", "raster"]
    assert gateway.session.request.call_args.args[1] == "https://catalogo.example/api/v2/resources/"


def test_lists_category_identifiers(gateway):
    gateway.session.request.return_value = response(200, {
        "categories": [
            {"identifier": "environment"},
            {"identifier": "inlandWaters"},
        ],
        "total": 2,
        "links": {"next": None},
    })

    assert gateway.categories() == ["environment", "inlandWaters"]
    call = gateway.session.request.call_args
    assert call.args == ("GET", "https://catalogo.example/api/v2/categories/")
    assert call.kwargs["params"] == {"page": 1, "page_size": 100}


@pytest.mark.parametrize(("status", "error"), [
    (401, IntegrationUnavailable), (403, IntegrationUnavailable),
    (404, NotFound), (503, IntegrationUnavailable),
])
def test_remote_http_error_does_not_look_like_a_dataset(gateway, status, error):
    gateway.session.request.return_value = response(status)
    with pytest.raises(error):
        gateway.get(10)


def test_get_supports_document_and_raster_resource_types(gateway):
    gateway.session.request.side_effect = [
        response(200, {"document": {
            "pk": 10, "title": "Documento", "resource_type": "document",
            "subtype": "presentation", "category": {"identifier": "environment"},
        }}),
        response(200, {"dataset": {
            "pk": 11, "title": "Raster", "resource_type": "dataset", "subtype": "raster",
        }}),
    ]

    document = gateway.get(10, "document")
    raster = gateway.get(11, "raster")

    assert document["resource_type"] == "document"
    assert document["metadata"]["category"] == "environment"
    assert raster["resource_type"] == "raster"
    assert [call.args[1] for call in gateway.session.request.call_args_list] == [
        "https://catalogo.example/api/v2/documents/10/",
        "https://catalogo.example/api/v2/datasets/11/",
    ]


def test_document_update_uses_document_endpoint(gateway, monkeypatch):
    monkeypatch.setenv("GEONODE_ENABLE_WRITES", "1")
    gateway.session.request.return_value = response(200)

    gateway.update(10, {"abstract": "Resumo"}, None, "document")

    call = gateway.session.request.call_args
    assert call.args == ("PATCH", "https://catalogo.example/api/v2/documents/10/")
