from uuid import UUID

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from datasets.integrations.geonode import GeoNode
from datasets.permissions import access
from metadata.integrations.ai import suggest
from metadata.models import Proposal
from metadata.serializers import ProposalSerializer, ReviewSerializer, SubmissionSerializer, SuggestionSerializer
from metadata.services.workflow import review, submit, visible_proposals
from usage.services import LoggedOperation


class ProposalsView(LoggedOperation, APIView):
    usage_actions = {"GET": "list"}
    usage_resource = "proposal"

    @extend_schema(parameters=[
        OpenApiParameter("limit", int), OpenApiParameter("offset", int),
        OpenApiParameter("mine", bool),
    ], responses=inline_serializer("ProposalPage", fields={
        "count": serializers.IntegerField(), "next": serializers.URLField(allow_null=True),
        "previous": serializers.URLField(allow_null=True), "results": ProposalSerializer(many=True),
    }))
    def get(self, request):
        paginator = LimitOffsetPagination()
        paginator.default_limit = 20
        paginator.max_limit = 100
        proposals = visible_proposals(request.user)
        if request.query_params.get("mine") == "true":
            proposals = proposals.filter(author_id=request.user.pk)
        page = paginator.paginate_queryset(proposals, request)
        return paginator.get_paginated_response(ProposalSerializer(page, many=True).data)


class ProposalView(APIView):
    @extend_schema(responses=ProposalSerializer)
    def get(self, request, pk):
        proposal = get_object_or_404(visible_proposals(request.user), pk=pk)
        return Response(ProposalSerializer(proposal).data)


class SubmitView(LoggedOperation, APIView):
    usage_actions = {"POST": "create"}
    usage_resource = "proposal"

    @extend_schema(request=SubmissionSerializer, responses={200: ProposalSerializer, 201: ProposalSerializer},
                   parameters=[OpenApiParameter("Idempotency-Key", UUID, "header", required=True)])
    def post(self, request, pk):
        access(request.user, pk, "edit")
        serializer = SubmissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        fields = serializer.validated_data
        try:
            key = UUID(request.headers.get("Idempotency-Key", ""))
        except ValueError as exc:
            raise ValidationError({"idempotency_key": ["Informe uma chave UUID."]}) from exc
        proposal, created = submit(request.user, pk, key, correlation=self.correlation_id, **fields)
        self.usage_id = proposal.pk
        if not created:
            self.usage_result = "repeated"
        return Response(ProposalSerializer(proposal).data, status=201 if created else 200)


class SuggestView(LoggedOperation, APIView):
    usage_actions = {"POST": "create"}
    usage_resource = "suggestion"

    @extend_schema(request=None, responses=SuggestionSerializer)
    def post(self, request, pk):
        access(request.user, pk, "edit")
        return Response(suggest(GeoNode().get(pk)))


class ReviewView(LoggedOperation, APIView):
    usage_actions = {"POST": "update"}
    usage_resource = "proposal"
    decision = Proposal.Decision.APPROVED

    @extend_schema(request=ReviewSerializer, responses=ProposalSerializer)
    def post(self, request, pk):
        serializer = ReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        proposal = review(
            request.user, pk, self.decision, serializer.validated_data["comment"], self.correlation_id,
        )
        return Response(ProposalSerializer(proposal).data)


class RejectView(ReviewView):
    decision = Proposal.Decision.REJECTED
