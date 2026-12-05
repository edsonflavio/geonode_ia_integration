from collections.abc import Mapping

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenBlacklistView, TokenObtainPairView, TokenRefreshView

from usage.services import LoggedOperation


class LoginView(LoggedOperation, TokenObtainPairView):
    usage_actions = {"POST": "create"}
    usage_resource = "session"

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.usage_actor_id = serializer.user.pk
        return Response(serializer.validated_data)


class RefreshOwner:
    def post(self, request, *args, **kwargs):
        raw_token = request.data.get("refresh") if isinstance(request.data, Mapping) else None
        if isinstance(raw_token, str):
            try:
                token = RefreshToken(raw_token)
            except TokenError:
                pass
            else:
                row = OutstandingToken.objects.select_for_update().filter(
                    jti=token[api_settings.JTI_CLAIM],
                ).first()
                if row:
                    self.usage_actor_id = row.user_id
        return super().post(request, *args, **kwargs)


class RefreshView(LoggedOperation, RefreshOwner, TokenRefreshView):
    usage_actions = {"POST": "update"}
    usage_resource = "session"


class LogoutView(LoggedOperation, RefreshOwner, TokenBlacklistView):
    usage_actions = {"POST": "delete"}
    usage_resource = "session"


class MeView(APIView):
    @extend_schema(responses=inline_serializer("Identity", fields={
        "id": serializers.IntegerField(), "username": serializers.CharField(),
        "roles": serializers.ListField(child=serializers.CharField()),
    }))
    def get(self, request):
        return Response({
            "id": request.user.pk, "username": request.user.get_username(),
            "roles": list(request.user.groups.values_list("name", flat=True)),
        })
