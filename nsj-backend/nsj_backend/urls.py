# nsj_backend/urls.py
from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from core.views import health_check, company_list, company_detail, cors_test
# from accounts.views import accounts_collection_view, account_detail_view, account_master_list_view

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health_check, name="health"),
    path("api/companies/", company_list, name="company_list"),
    path("api/companies/<uuid:pk>/", company_detail, name="company_detail"),
    path("api/", include("users.urls")),
    path("api/", include("accounts.urls")),
    path("api/", include("vouchers.urls")),
    path("api/", include("issues.urls")),
    path("api/reports/", include("reports.urls")),
    path("api/cors-test/", cors_test),

]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
