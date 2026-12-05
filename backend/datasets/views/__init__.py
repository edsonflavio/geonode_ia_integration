from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from datasets.integrations.geonode import GeoNode
from datasets.permissions import access, grants_for
from datasets.serializers import CatalogPage, CatalogQuery, DatasetSerializer
from usage.services import LoggedOperation


class CatalogView(LoggedOperation, APIView):
    usage_actions = {"GET": "list"}
    usage_resource = "dataset"

    @extend_schema(parameters=[CatalogQuery], responses=CatalogPage)
    def get(self, request):
        filters = CatalogQuery(data=request.query_params)
        filters.is_valid(raise_exception=True)
        query = filters.validated_data["q"].casefold()
        page = filters.validated_data["page"]
        permitted = set(grants_for(request.user).values_list("dataset_id", flat=True))
        rows = []
        if permitted:
            for dataset in GeoNode().list():
                if dataset["id"] in permitted and query in dataset["title"].casefold():
                    rows.append(dataset)
        rows.sort(key=lambda dataset: (dataset["title"].casefold(), dataset["id"]))
        return Response(CatalogPage({
            "count": len(rows), "next_page": page + 1 if len(rows) > page * 20 else None,
            "results": rows[(page - 1) * 20:page * 20],
        }).data)


class DatasetView(APIView):
    @extend_schema(responses=DatasetSerializer)
    def get(self, request, pk):
        actions = access(request.user, pk)
        dataset = GeoNode().get(pk)
        return Response(DatasetSerializer({**dataset, "actions": actions}).data)
