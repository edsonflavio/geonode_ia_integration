from django.db.models import Q
from rest_framework.exceptions import NotFound, PermissionDenied

from datasets.models import DatasetGrant
from datasets.resources import RESOURCE_TYPES


def grants_for(user):
    return DatasetGrant.objects.filter(Q(user=user) | Q(group__in=user.groups.all()))


def access(user, dataset_id, action=None, resource_type="dataset"):
    if resource_type not in RESOURCE_TYPES:
        raise NotFound()
    if user.is_superuser:
        actions = {"edit": True, "review": True}
        return actions
    grants = list(grants_for(user).filter(
        dataset_id=dataset_id, resource_type=resource_type,
    ).values("can_edit", "can_review"))
    if not grants:
        raise NotFound()
    roles = set(user.groups.values_list("name", flat=True))
    actions = {
        "edit": "Editor" in roles and any(grant["can_edit"] for grant in grants),
        "review": "Curator" in roles and any(grant["can_review"] for grant in grants),
    }
    if action and not actions[action]:
        raise PermissionDenied()
    return actions
