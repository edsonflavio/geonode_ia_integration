from rest_framework import serializers

from datasets.resources import RESOURCE_TYPE_CHOICES


class MetadataSerializer(serializers.Serializer):
    abstract = serializers.CharField(max_length=20000, allow_blank=True)
    keywords = serializers.ListField(
        child=serializers.CharField(max_length=100), max_length=50,
    )
    category = serializers.CharField(max_length=120, allow_null=True)


class DatasetSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    title = serializers.CharField()
    resource_type = serializers.ChoiceField(choices=RESOURCE_TYPE_CHOICES, default="dataset")
    subtype = serializers.CharField(max_length=64, allow_blank=True, allow_null=True, default=None)
    metadata = MetadataSerializer()
    version = serializers.CharField()
    actions = serializers.DictField(child=serializers.BooleanField(), required=False)


class CatalogQuery(serializers.Serializer):
    q = serializers.CharField(required=False, allow_blank=True, default="", max_length=200)
    page = serializers.IntegerField(min_value=1, max_value=100000, default=1)


class CatalogPage(serializers.Serializer):
    count = serializers.IntegerField()
    next_page = serializers.IntegerField(allow_null=True)
    results = DatasetSerializer(many=True)
