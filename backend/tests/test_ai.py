import json
import logging

import pytest
import requests

from config.errors import IntegrationUnavailable
from metadata.integrations.ai import suggest
from metadata.views import suggestion_categories


def test_provider_http_error_is_logged_without_response_body(monkeypatch, caplog):
    response = requests.Response()
    response.status_code = 404
    response._content = b'{"error":{"code":"model_not_found","message":"private response"}}'
    error = requests.HTTPError(response=response)

    def fail_request(*args, **kwargs):
        raise error

    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("AI_MODEL", "test-model")
    monkeypatch.setenv("OPENAI_API_KEY", "test-secret")
    monkeypatch.setattr("metadata.integrations.ai.requests.post", fail_request)

    with caplog.at_level(logging.ERROR), pytest.raises(IntegrationUnavailable):
        suggest({"title": "test", "metadata": {"category": None}})

    assert "status=404" in caplog.text
    assert "code=model_not_found" in caplog.text
    assert "private response" not in caplog.text
    assert "test-secret" not in caplog.text


def test_openai_base_url_can_target_9router(monkeypatch):
    response = requests.Response()
    response.status_code = 200
    response._content = json.dumps({
        "choices": [{
            "message": {
                "content": json.dumps({
                    "abstract": "Resumo",
                    "keywords": ["rio"],
                    "category": "environment",
                    "quality_score": 90,
                }),
            },
        }],
    }).encode()
    captured = {}

    def complete(url, **kwargs):
        captured["url"] = url
        captured["headers"] = kwargs["headers"]
        captured["payload"] = kwargs["json"]
        return response

    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("AI_MODEL", "router-model")
    monkeypatch.setenv("OPENAI_BASE_URL", "http://host.docker.internal:20128/v1/")
    monkeypatch.setenv("OPENAI_API_KEY", "router-secret")
    monkeypatch.setattr("metadata.integrations.ai.requests.post", complete)

    result = suggest(
        {"title": "test", "metadata": {"category": None}},
        {"environment", "inlandWaters"},
    )

    assert captured["url"] == (
        "http://host.docker.internal:20128/v1/chat/completions"
    )
    assert captured["headers"]["Authorization"] == "Bearer router-secret"
    response_schema = captured["payload"]["response_format"]["json_schema"]["schema"]
    assert response_schema["properties"]["category"]["enum"] == [
        "environment", "inlandWaters",
    ]
    request_data = json.loads(captured["payload"]["messages"][1]["content"])
    assert request_data["categories"] == ["environment", "inlandWaters"]
    assert result["category"] == "environment"
    assert result["quality_score"] == 90


def test_unknown_configured_categories_fall_back_to_geonode_identifiers(
    monkeypatch, caplog,
):
    class FakeGeoNode:
        def categories(self):
            return ["environment", "inlandWaters"]

    monkeypatch.setenv("GEONODE_CATEGORIES", "clima, environment ")

    assert suggestion_categories(FakeGeoNode()) == {
        "environment", "inlandWaters",
    }
    assert "clima" in caplog.text


def test_invalid_quality_score_does_not_discard_category_suggestion(monkeypatch):
    response = requests.Response()
    response.status_code = 200
    response._content = json.dumps({
        "choices": [{
            "message": {
                "content": json.dumps({
                    "abstract": "Resumo",
                    "keywords": ["rio"],
                    "category": "environment",
                    "quality_score": 101,
                }),
            },
        }],
    }).encode()

    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("AI_MODEL", "router-model")
    monkeypatch.setenv("OPENAI_API_KEY", "router-secret")
    monkeypatch.setattr("metadata.integrations.ai.requests.post", lambda *args, **kwargs: response)

    result = suggest(
        {"title": "test", "metadata": {"category": None}},
        {"environment", "inlandWaters"},
    )

    assert result["category"] == "environment"
    assert result["quality_score"] is None


def test_missing_category_does_not_fall_back_to_null_source(monkeypatch):
    response = requests.Response()
    response.status_code = 200
    response._content = json.dumps({
        "choices": [{
            "message": {
                "content": json.dumps({
                    "abstract": "Resumo",
                    "keywords": ["rio"],
                    "category": None,
                    "quality_score": 90,
                }),
            },
        }],
    }).encode()

    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("AI_MODEL", "router-model")
    monkeypatch.setenv("OPENAI_API_KEY", "router-secret")
    monkeypatch.setattr("metadata.integrations.ai.requests.post", lambda *args, **kwargs: response)

    with pytest.raises(IntegrationUnavailable, match="categoria válida"):
        suggest(
            {"title": "test", "metadata": {"category": None}},
            {"environment", "inlandWaters"},
        )
