from django.contrib import admin

from usage.models import UsageEvent


@admin.register(UsageEvent)
class UsageEventAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "actor_id", "source", "action", "resource", "resource_id", "result")
    list_filter = ("action", "source", "result")
    search_fields = ("resource_id", "=correlation_id")

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser or super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
