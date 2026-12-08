from django.contrib import admin
from django.urls import include, path

from drf_spectacular.views import SpectacularAPIView

from config.auth import LoginView, LogoutView, MeView, RefreshView
from config.health import healthz
from datasets.views import CatalogView, DatasetView
from metadata.views import ProposalsView, ProposalView, RejectView, ReviewView, SubmitView, SuggestView

api = [
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/refresh/", RefreshView.as_view(), name="refresh"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("me/", MeView.as_view(), name="me"),
    path("datasets/", CatalogView.as_view(), name="datasets"),
    path("datasets/<int:pk>/", DatasetView.as_view(), name="dataset"),
    path("resources/<str:resource_type>/<int:pk>/", DatasetView.as_view(), name="resource"),
    path("datasets/<int:pk>/suggestions/", SuggestView.as_view(), name="suggest"),
    path("datasets/<int:pk>/proposals/", SubmitView.as_view(), name="submit"),
    path("resources/<str:resource_type>/<int:pk>/suggestions/", SuggestView.as_view(), name="resource-suggest"),
    path("resources/<str:resource_type>/<int:pk>/proposals/", SubmitView.as_view(), name="resource-submit"),
    path("proposals/", ProposalsView.as_view(), name="proposals"),
    path("proposals/<uuid:pk>/", ProposalView.as_view(), name="proposal"),
    path("proposals/<uuid:pk>/approve/", ReviewView.as_view(), name="approve"),
    path("proposals/<uuid:pk>/reject/", RejectView.as_view(), name="reject"),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
]

admin.site.site_header = "Cliente GeoNode"
urlpatterns = [
    path("healthz/", healthz, name="healthz"),
    path("admin/", admin.site.urls),
    path("api/v1/", include(api)),
]
