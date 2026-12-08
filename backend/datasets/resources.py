RESOURCE_TYPE_CHOICES = (
    ("dataset", "Conjunto de dados"),
    ("document", "Documento"),
    ("raster", "Raster"),
)

RESOURCE_TYPES = frozenset(value for value, _ in RESOURCE_TYPE_CHOICES)


def resource_collection(resource_type):
    if resource_type in {"dataset", "raster"}:
        return "datasets"
    if resource_type == "document":
        return "documents"
    raise ValueError(f"Tipo de recurso GeoNode não suportado: {resource_type}")
