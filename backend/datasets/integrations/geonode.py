import hashlib
import json
import os

import requests
from rest_framework.exceptions import NotFound

from config.errors import Conflict, IntegrationUnavailable
from datasets.resources import resource_collection


def metadata_version(metadata):
    encoded = json.dumps(metadata, sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def parse_resource(data, resource_type=None):
    try:
        keywords = sorted({
            str(item["name"] if isinstance(item, dict) else item)
            for item in data.get("keywords") or []
        })
        requested_type = resource_type
        resource_type = data.get("resource_type") or requested_type or "dataset"
        subtype = data.get("subtype")
        if resource_type == "dataset" and (
            subtype == "raster" or requested_type == "raster"
        ):
            resource_type = "raster"
        if resource_type not in {"dataset", "document", "raster"}:
            raise ValueError("Tipo de recurso GeoNode não suportado.")
        category = data.get("category")
        if isinstance(category, dict):
            category = category.get("identifier") or category.get("slug")
        metadata = {
            "abstract": str(data.get("abstract") or ""),
            "keywords": keywords,
            "category": str(category) if category is not None else None,
        }
        return {
            "id": int(data.get("pk") or data["id"]),
            "title": str(data["title"]),
            "resource_type": resource_type,
            "subtype": str(subtype) if subtype is not None else None,
            "metadata": metadata,
            "version": metadata_version(metadata),
        }
    except (AttributeError, KeyError, ValueError, TypeError) as exc:
        raise IntegrationUnavailable("O GeoNode retornou um recurso inválido.") from exc


def parse_dataset(data):
    return parse_resource(data, "dataset")


class GeoNode:
    def __init__(self):
        self.root = os.getenv("GEONODE_URL", "").rstrip("/")
        if not self.root.startswith(("https://", "http://")):
            raise IntegrationUnavailable("Configure a URL do GeoNode.")
        self.session = requests.Session()
        self.session.headers["Accept"] = "application/json"
        if token := os.getenv("GEONODE_API_TOKEN"):
            self.session.headers["Authorization"] = f"Bearer {token}"
        elif (username := os.getenv("GEONODE_USERNAME", "").strip()) and (
            password := os.getenv("GEONODE_PASSWORD", "")
        ):
            self.session.auth = (username, password)

    def _request(self, method, path="", *, resource_type="dataset", collection=None, **kwargs):
        endpoint = collection or resource_collection(resource_type)
        try:
            response = self.session.request(
                method, f"{self.root}/api/v2/{endpoint}/{path}",
                timeout=(5, 60), allow_redirects=False, **kwargs,
            )
        except requests.RequestException as exc:
            raise IntegrationUnavailable() from exc
        if response.status_code == 404 and path:
            raise NotFound()
        if response.status_code in (409, 412) and method == "PATCH":
            raise Conflict()
        if not 200 <= response.status_code < 300:
            raise IntegrationUnavailable()
        return response

    def _json(self, response):
        try:
            data = response.json()
        except ValueError as exc:
            raise IntegrationUnavailable("Resposta GeoNode inválida.") from exc
        if not isinstance(data, dict):
            raise IntegrationUnavailable("Resposta GeoNode inválida.")
        return data

    def get(self, dataset_id, resource_type="dataset"):
        data, _ = self.snapshot(dataset_id, resource_type)
        return data

    def snapshot(self, dataset_id, resource_type="dataset"):
        response = self._request("GET", f"{int(dataset_id)}/", resource_type=resource_type)
        body = self._json(response)
        resource_key = "document" if resource_type == "document" else "dataset"
        resource = parse_resource(body.get(resource_key, body.get("resource", body)), resource_type)
        if resource["id"] != dataset_id:
            raise IntegrationUnavailable("Identificador GeoNode inesperado.")
        return resource, response.headers.get("ETag")

    def list(self):
        page, limit, offset = 1, 100, 0
        seen = set()
        while True:
            response = self._request("GET", collection="resources", params={
                "page": page, "page_size": limit, "limit": limit, "offset": offset,
            })
            body = self._json(response)
            rows = body.get("resources")
            if not isinstance(rows, list):
                raise IntegrationUnavailable("Formato de catálogo GeoNode inválido.")
            for row in rows:
                resource = parse_resource(row)
                key = (resource["resource_type"], resource["id"])
                if key in seen:
                    raise IntegrationUnavailable("Paginação GeoNode retornou recursos repetidos.")
                seen.add(key)
                yield resource
            pagination = body.get("links", {})
            total = body.get("count", body.get("total"))
            if not rows or (isinstance(total, int) and offset + len(rows) >= total):
                break
            if "next" in body or isinstance(pagination, dict) and "next" in pagination:
                if not body.get("next", pagination.get("next") if isinstance(pagination, dict) else None):
                    break
            elif total is None and len(rows) < limit:
                break
            offset += len(rows)
            page += 1

    def page(self, page=1, page_size=20):
        response = self._request("GET", collection="resources", params={
            "page": page,
            "page_size": page_size,
        })
        body = self._json(response)
        rows = body.get("resources")
        if not isinstance(rows, list):
            raise IntegrationUnavailable("Formato de catálogo GeoNode inválido.")
        total = body.get("count", body.get("total"))
        if not isinstance(total, int):
            total = len(rows)
        resources = [parse_resource(row) for row in rows]
        return resources, total

    def categories(self):
        page, page_size = 1, 100
        identifiers = set()
        while True:
            try:
                response = self.session.get(
                    f"{self.root}/api/v2/categories/",
                    params={"page": page, "page_size": page_size},
                    timeout=(5, 60),
                    allow_redirects=False,
                )
            except requests.RequestException as exc:
                raise IntegrationUnavailable() from exc
            if not 200 <= response.status_code < 300:
                raise IntegrationUnavailable()
            body = self._json(response)
            rows = body.get("categories")
            if not isinstance(rows, list):
                raise IntegrationUnavailable("Formato de categorias GeoNode inválido.")
            for row in rows:
                if not isinstance(row, dict):
                    raise IntegrationUnavailable("Categoria GeoNode inválida.")
                identifier = row.get("identifier") or row.get("slug")
                if not isinstance(identifier, str) or not identifier:
                    raise IntegrationUnavailable("Categoria GeoNode sem identificador.")
                identifiers.add(identifier)
            total = body.get("total", body.get("count"))
            links = body.get("links")
            if not rows or isinstance(total, int) and len(identifiers) >= total:
                break
            if isinstance(links, dict) and "next" in links and not links["next"]:
                break
            if total is None and len(rows) < page_size:
                break
            page += 1
        return sorted(identifiers)

    def update(self, dataset_id, changes, etag, resource_type="dataset"):
        if os.getenv("GEONODE_ENABLE_WRITES") != "1":
            raise IntegrationUnavailable("A publicação GeoNode está desativada.")
        headers = {"If-Match": etag} if etag and not etag.startswith("W/") else {}
        self._request(
            "PATCH", f"{int(dataset_id)}/", resource_type=resource_type,
            json=changes, headers=headers,
        )
