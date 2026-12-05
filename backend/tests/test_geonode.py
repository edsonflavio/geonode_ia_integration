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
        response(200, {"datasets": [{"pk": 1, "title": "Rios"}], "total": 2,
                       "links": {"next": "https://example.invalid/fora"}}),
        response(200, {"datasets": [{"pk": 2, "title": "Estradas"}], "total": 2}),
    ]
    assert [item["id"] for item in gateway.list()] == [1, 2]
    requests_made = gateway.session.request.call_args_list
    assert [call.kwargs["params"]["offset"] for call in requests_made] == [0, 1]
    assert {call.args[1] for call in requests_made} == {"https://catalogo.example/api/v2/datasets/"}
    assert requests_made[0].kwargs["timeout"] == (3, 15)


def test_distinguishes_empty_catalog_and_timeout(gateway):
    gateway.session.request.return_value = response(200, {"results": [], "count": 0})
    assert list(gateway.list()) == []
    gateway.session.request.side_effect = requests.Timeout
    with pytest.raises(IntegrationUnavailable):
        list(gateway.list())


@pytest.mark.parametrize(("status", "error"), [
    (401, IntegrationUnavailable), (403, IntegrationUnavailable),
    (404, NotFound), (503, IntegrationUnavailable),
])
def test_remote_http_error_does_not_look_like_a_dataset(gateway, status, error):
    gateway.session.request.return_value = response(status)
    with pytest.raises(error):
        gateway.get(10)
