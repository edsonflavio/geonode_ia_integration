from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import path
from rest_framework.exceptions import APIException, ValidationError

from metadata.models import AuditEvent, Proposal
from metadata.serializers import ReviewSerializer
from metadata.services.workflow import review, visible_proposals


class AuditInline(admin.TabularInline):
    model = AuditEvent
    extra = 0
    can_delete = False
    readonly_fields = ("actor_id", "action", "result", "timestamp", "correlation_id")
    fields = readonly_fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return True


@admin.register(Proposal)
class ProposalAdmin(admin.ModelAdmin):
    change_form_template = "admin/proposal_change.html"
    list_display = ("resource_type", "dataset_title", "decision", "publication", "created_at")
    list_filter = ("resource_type", "decision", "publication")
    readonly_fields = tuple(field.name for field in Proposal._meta.fields)
    inlines = [AuditInline]
    actions = None

    def has_view_permission(self, request, obj=None):
        return request.user.is_staff and (
            request.user.is_superuser or request.user.groups.filter(name="Curator").exists()
        )

    def get_queryset(self, request):
        proposals = super().get_queryset(request)
        if request.user.is_superuser:
            return proposals
        return proposals.filter(pk__in=visible_proposals(request.user).values("pk"))

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_urls(self):
        view = self.admin_site.admin_view(self.review_view)
        view.model_admin = self
        return [path("<uuid:pk>/review/", view, name="proposal_review")] + super().get_urls()

    def review_view(self, request, pk):
        if not self.has_view_permission(request):
            raise PermissionDenied
        proposal = get_object_or_404(self.get_queryset(request), pk=pk)
        context = {
            **self.admin_site.each_context(request), "title": "Revisar proposta", "proposal": proposal,
        }
        if request.method != "POST":
            return TemplateResponse(request, "admin/proposal_review.html", context)
        try:
            decision = request.POST.get("decision")
            serializer = ReviewSerializer(data=request.POST)
            serializer.is_valid(raise_exception=True)
            if decision not in (Proposal.Decision.APPROVED, Proposal.Decision.REJECTED):
                raise ValidationError("Escolha uma decisão.")
            review(
                request.user, pk, decision, serializer.validated_data["comment"],
                request.usage_correlation_id,
            )
        except APIException as exc:
            return TemplateResponse(request, "admin/proposal_review.html", {
                **context, "error": exc.detail,
            }, status=exc.status_code)
        self.message_user(request, "Decisão registrada.", level=messages.SUCCESS)
        return redirect("admin:metadata_proposal_change", pk)
