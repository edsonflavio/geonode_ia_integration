from django.contrib import admin
from django.core.exceptions import ValidationError
from django import forms

from datasets.models import DatasetGrant


class GrantForm(forms.ModelForm):
    class Meta:
        model = DatasetGrant
        fields = "__all__"

    def clean(self):
        values = super().clean()
        if bool(values.get("user")) == bool(values.get("group")):
            raise ValidationError("Selecione um usuário ou um grupo.")
        return values


@admin.register(DatasetGrant)
class DatasetGrantAdmin(admin.ModelAdmin):
    form = GrantForm
    list_display = ("resource_type", "dataset_id", "user", "group", "can_edit", "can_review")
    list_filter = ("resource_type", "can_edit", "can_review")
    list_display_links = ("dataset_id",)
