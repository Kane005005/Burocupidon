from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("bureau-cupidon/", include("apps.dashboard.urls")),
    path("", include("apps.core.urls")),
    path("", include("apps.invitations.urls")),
]

handler404 = "apps.core.views.not_found"
