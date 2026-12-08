from django.conf import settings
from django.db import models

from datasets.resources import RESOURCE_TYPE_CHOICES


class DatasetGrant(models.Model):
    dataset_id = models.PositiveBigIntegerField()
    resource_type = models.CharField(max_length=16, choices=RESOURCE_TYPE_CHOICES, default="dataset")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)
    group = models.ForeignKey("auth.Group", on_delete=models.CASCADE, null=True, blank=True)
    can_edit = models.BooleanField(default=False)
    can_review = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(models.Q(user__isnull=False, group__isnull=True)
                           | models.Q(user__isnull=True, group__isnull=False)),
                name="grant_one_principal",
            ),
            models.UniqueConstraint(
                fields=["resource_type", "dataset_id", "user"], name="unique_resource_user",
            ),
            models.UniqueConstraint(
                fields=["resource_type", "dataset_id", "group"], name="unique_resource_group",
            ),
        ]

    def __str__(self):
        return f"{self.resource_type} {self.dataset_id} · {self.user or self.group}"
