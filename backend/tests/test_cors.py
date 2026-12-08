from django.test import Client, override_settings


@override_settings(CORS_ALLOWED_ORIGINS=["http://localhost:8081"])
def test_proposal_preflight_allows_idempotency_key():
    origin = "http://localhost:8081"
    response = Client().options(
        "/api/v1/resources/document/615/proposals/",
        HTTP_ORIGIN=origin,
        HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
        HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization,content-type,idempotency-key",
    )

    assert response.status_code == 200
    assert response["access-control-allow-origin"] == origin
    assert "idempotency-key" in response["access-control-allow-headers"].lower()
