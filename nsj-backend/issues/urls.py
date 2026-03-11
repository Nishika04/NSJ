from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import RepairIssueViewSet

router = DefaultRouter()
# Register at empty prefix so this router can be included under vouchers/ path such as
# path("payments/repair-issues/", include("issues.urls")) and produce
# /payments/repair-issues/ and /payments/repair-issues/<id>/ endpoints.
router.register(r"", RepairIssueViewSet, basename="repairissue")

urlpatterns = [
    path("", include(router.urls)),
]
