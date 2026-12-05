from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


class IntegrationUnavailable(APIException):
    status_code = 503
    default_code = "integration_unavailable"
    default_detail = "Integração temporariamente indisponível."


class Conflict(APIException):
    status_code = 409
    default_code = "conflict"
    default_detail = "O recurso foi alterado. Atualize a tela e tente novamente."


def api_error(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    detail = response.data.get("detail") if isinstance(response.data, dict) else None
    if detail is None:
        response.data = {
            "code": "invalid", "message": "Revise os dados enviados.", "fields": response.data,
        }
    else:
        response.data = {
            "code": getattr(detail, "code", "request_failed"), "message": str(detail),
        }
    return response
