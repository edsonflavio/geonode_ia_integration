import hashlib
import json
import os

import requests
from rest_framework.exceptions import NotFound

from config.errors import Conflict, IntegrationUnavailable


def metadata_version(metadata):
    encoded = json.dumps(metadata, sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def parse_dataset(data):
    try:
        keywords = sorted({
            str(item["name"] if isinstance(item, dict) else item)
            for item in data.get("keywords") or []
        })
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
            "metadata": metadata,
            "version": metadata_version(metadata),
        }
    except (AttributeError, KeyError, ValueError, TypeError) as exc:
        raise IntegrationUnavailable("O GeoNode retornou um dataset inválido.") from exc


class GeoNode:
    def __init__(self):
        self.root = os.getenv("GEONODE_URL", "").rstrip("/")
        if not self.root.startswith(("https://", "http://")):
            raise IntegrationUnavailable("Configure a URL do GeoNode.")
        self.session = requests.Session()
        self.session.headers["Accept"] = "application/json"
        if token := os.getenv("GEONODE_API_TOKEN"):
            self.session.headers["Authorization"] = f"Bearer {token}"
        elif username := os.getenv("GEONODE_USERNAME"):
            self.session.auth = (username, os.getenv("GEONODE_PASSWORD", ""))

    def _request(self, method, path="", **kwargs):
        try:
            response = self.session.request(
                method, f"{self.root}/api/v2/datasets/{path}",
                timeout=(3, 15), allow_redirects=False, **kwargs,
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

    def get(self, dataset_id):
        data, _ = self.snapshot(dataset_id)
        return data

    def snapshot(self, dataset_id):
        response = self._request("GET", f"{int(dataset_id)}/")
        body = self._json(response)
        dataset = parse_dataset(body.get("dataset", body.get("resource", body)))
        if dataset["id"] != dataset_id:
            raise IntegrationUnavailable("Identificador GeoNode inesperado.")
        return dataset, response.headers.get("ETag")

    def list(self):
        page, limit, offset = 1, 100, 0
        seen = set()
        while True:
            response = self._request("GET", params={
                "page": page, "page_size": limit, "limit": limit, "offset": offset,
            })
            body = self._json(response)
            rows = body.get("results", body.get("datasets"))
            if not isinstance(rows, list):
                raise IntegrationUnavailable("Formato de catálogo GeoNode inválido.")
            for row in rows:
                dataset = parse_dataset(row)
                if dataset["id"] in seen:
                    raise IntegrationUnavailable("Paginação GeoNode retornou datasets repetidos.")
                seen.add(dataset["id"])
                yield dataset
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

    def update(self, dataset_id, changes, etag):
        if os.getenv("GEONODE_ENABLE_WRITES") != "1":
            raise IntegrationUnavailable("A publicação GeoNode está desativada.")
        headers = {"If-Match": etag} if etag and not etag.startswith("W/") else {}
        self._request("PATCH", f"{int(dataset_id)}/", json=changes, headers=headers)
