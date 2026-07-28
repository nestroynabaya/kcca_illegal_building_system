from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("", include("complaints.urls")),
    path("staff/", include("dashboard.urls")),
    path("staff/", include("accounts.urls")),
    path("staff/inspections/", include("inspections.urls")),
    path("staff/approvals/", include("approvals.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
