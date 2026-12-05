import logging
from uuid import uuid4

from django.db import transaction
from django.views.csrf import csrf_failure

from usage.models import UsageEvent

logger = logging.getLogger(__name__)


def record(*, user=None, actor_id=None, source, action, resource, resource_id="", result,
           correlation_id, status_code=None):
    UsageEvent.objects.create(
        actor_id=actor_id if actor_id is not None else getattr(user, "pk", None),
        source=source, action=action, resource=resource, resource_id=str(resource_id or ""),
        result=result, status_code=status_code, correlation_id=correlation_id,
    )


def outcome(status):
    if status >= 500:
        return "failed"
    if status in (401, 403, 404):
        return "denied"
    if status >= 400:
        return "invalid"
    return "success"


class LoggedOperation:
    usage_actions = {}
    usage_resource = ""

    def dispatch(self, request, *args, **kwargs):
        action = self.usage_actions.get(request.method)
        if not action:
            return super().dispatch(request, *args, **kwargs)
        self.correlation_id = uuid4()
        self.usage_id = kwargs.get("pk", "")
        self.usage_result = None
        self.usage_actor_id = None

        def write(status):
            record(
                user=getattr(self.request, "user", None), actor_id=self.usage_actor_id,
                source="api", action=action,
                resource=self.usage_resource, resource_id=self.usage_id,
                result=self.usage_result or outcome(status), status_code=status,
                correlation_id=self.correlation_id,
            )

        try:
            with transaction.atomic():
                response = super().dispatch(request, *args, **kwargs)
                if response.status_code < 400:
                    write(response.status_code)
                else:
                    transaction.set_rollback(True)
        except Exception:
            try:
                write(500)
            except Exception:
                logger.exception("Falha ao persistir evento da API")
            raise
        if response.status_code >= 400:
            write(response.status_code)
        response["X-Correlation-ID"] = str(self.correlation_id)
        return response


def admin_operation(request, view):
    match = request.resolver_match
    model_admin = getattr(view, "model_admin", None)
    if match.namespace != "admin":
        return None
    if request.method == "POST" and match.url_name in {"login", "logout"}:
        return "create" if match.url_name == "login" else "delete"
    if model_admin is None:
        return None
    operation = match.url_name.rsplit("_", 1)[-1]
    if request.method == "GET" and operation == "changelist":
        return "list"
    if request.method == "POST":
        if operation == "changelist" and request.POST.get("action") == "delete_selected":
            return "delete" if request.POST.get("post") else None
        return {
            "add": "create", "change": "update", "delete": "delete",
            "changelist": "update", "review": "update",
        }.get(operation)
    return None


def admin_resource(view):
    model_admin = getattr(view, "model_admin", None)
    return model_admin.model._meta.label_lower if model_admin else "session"


def log_csrf_failure(request, reason=""):
    match = request.resolver_match
    if match and (action := admin_operation(request, match.func)):
        record(
            user=request.user, source="admin", action=action,
            resource=admin_resource(match.func),
            resource_id=match.kwargs.get("object_id") or match.kwargs.get("pk"),
            result="denied", status_code=403, correlation_id=uuid4(),
        )
    return csrf_failure(request, reason=reason)


class AdminUsageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view, args, kwargs):
        from django.template.response import SimpleTemplateResponse

        action = admin_operation(request, view)
        if not action:
            return None
        initial_actor_id = request.user.pk
        correlation = request.usage_correlation_id = uuid4()

        def write(status, result):
            record(
                user=request.user, actor_id=initial_actor_id, source="admin", action=action,
                resource=admin_resource(view),
                resource_id=kwargs.get("object_id") or kwargs.get("pk"), result=result,
                status_code=status, correlation_id=correlation,
            )

        try:
            with transaction.atomic():
                response = view(request, *args, **kwargs)
                status = response.status_code
                result = outcome(status)
                if status == 302 and str(response.get("Location", "")).startswith("/admin/login/"):
                    result = "denied"
                elif (
                    isinstance(response, SimpleTemplateResponse)
                    and request.method == "POST" and status < 400
                    and request.resolver_match.url_name != "logout"
                ):
                    result = "invalid"
                if result == "success":
                    write(status, result)
                else:
                    transaction.set_rollback(True)
        except Exception as exc:
            from django.core.exceptions import PermissionDenied
            from django.http import Http404

            status = 403 if isinstance(exc, PermissionDenied) else 404 if isinstance(exc, Http404) else 500
            try:
                write(status, outcome(status))
            except Exception:
                logger.exception("Falha ao persistir evento do administrativo")
            raise
        if result != "success":
            write(status, result)
        return response
