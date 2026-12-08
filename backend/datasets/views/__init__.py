from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from datasets.integrations.geonode import GeoNode
from datasets.permissions import access, grants_for
from datasets.resources import RESOURCE_TYPES
from datasets.serializers import CatalogPage, CatalogQuery, DatasetSerializer
from usage.services import LoggedOperation


class CatalogView(LoggedOperation, APIView):
    usage_actions = {"GET": "list"}
    usage_resource = "resource"

    @extend_schema(parameters=[CatalogQuery], responses=CatalogPage)
    def get(self, request):
        filters = CatalogQuery(data=request.query_params)
        filters.is_valid(raise_exception=True)
        query = filters.validated_data["q"].casefold()
        page = filters.validated_data["page"]
        permitted = None if request.user.is_superuser else set(
            grants_for(request.user).values_list("resource_type", "dataset_id")
        )
        rows = []
        total = 0
        if request.user.is_superuser:
            datasets, total = GeoNode().page(page=page, page_size=20)
            rows = [
                resource for resource in datasets
                if query in resource["title"].casefold()
            ]
        elif permitted:
            for resource in GeoNode().list():
                key = (resource["resource_type"], resource["id"])
                if key in permitted and query in resource["title"].casefold():
                    rows.append(resource)
            total = len(rows)
        rows.sort(key=lambda resource: (
            resource["title"].casefold(), resource["id"], resource["resource_type"],
        ))
        if not request.user.is_superuser:
            rows = rows[(page - 1) * 20:page * 20]
        return Response(CatalogPage({
            "count": total, "next_page": page + 1 if page * 20 < total else None,
            "results": rows,
        }).data)


class DatasetView(APIView):
    @extend_schema(responses=DatasetSerializer)
    def get(self, request, pk, resource_type="dataset"):
        if resource_type not in RESOURCE_TYPES:
            raise NotFound()
        actions = access(request.user, pk, resource_type=resource_type)
        resource = GeoNode().get(pk, resource_type)
        return Response(DatasetSerializer({**resource, "actions": actions}).data)
