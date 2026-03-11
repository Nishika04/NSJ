from rest_framework import viewsets, permissions, filters, serializers
from rest_framework.pagination import PageNumberPagination

from .models import RepairIssue
from .serializers import RepairIssueSerializer


class StandardResultsSetPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = "page_size"


class RepairIssueViewSet(viewsets.ModelViewSet):
    serializer_class = RepairIssueSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["tag_no", "remark"]
    ordering_fields = ["created_at", "rate", "total"]

    def get_queryset(self):
        qs = RepairIssue.objects.select_related("company", "account", "item_name", "stamp", "created_by").all().order_by("-created_at")
        user = getattr(self.request, "user", None)
        if user and getattr(user, "company_id", None):
            qs = qs.filter(company_id=user.company_id)
        else:
            qs = qs.none()
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        company = getattr(user, "company", None)
        if company is None:
            raise serializers.ValidationError({"company": ["User does not belong to a company"]})
        serializer.save(company=company, created_by=user)

    def perform_update(self, serializer):
        user = self.request.user
        serializer.save(updated_by=user)
