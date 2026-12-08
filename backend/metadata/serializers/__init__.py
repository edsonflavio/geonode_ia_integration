from rest_framework import serializers

from datasets.serializers import MetadataSerializer
from metadata.models import Proposal


class MetadataChangesSerializer(MetadataSerializer):
    def get_fields(self):
        fields = super().get_fields()
        for field in fields.values():
            field.required = False
        return fields

    def to_internal_value(self, data):
        if isinstance(data, dict) and data.keys() - self.fields.keys():
            raise serializers.ValidationError("Há campos de metadados desconhecidos.")
        fields = super().to_internal_value(data)
        if not fields:
            raise serializers.ValidationError("Informe pelo menos uma alteração.")
        return fields


class ProposalSerializer(serializers.ModelSerializer):
    original = MetadataSerializer()
    changes = MetadataChangesSerializer()

    class Meta:
        model = Proposal
        fields = (
            "id", "dataset_id", "dataset_title", "author_id", "reviewer_id", "original", "changes",
            "resource_type", "source_version", "decision", "publication", "comment", "created_at", "reviewed_at",
        )


class SubmissionSerializer(serializers.Serializer):
    source_version = serializers.RegexField(r"^[a-f0-9]{64}$")
    changes = MetadataChangesSerializer()


class ReviewSerializer(serializers.Serializer):
    comment = serializers.CharField(required=False, default="", allow_blank=True, max_length=4000)


class SuggestionSerializer(MetadataSerializer):
    quality_score = serializers.IntegerField(min_value=0, max_value=100, required=False, allow_null=True)
