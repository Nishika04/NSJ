from django.contrib import admin
from .models import RepairIssue


@admin.register(RepairIssue)
class RepairIssueAdmin(admin.ModelAdmin):
    list_display = ("tag_no", "company", "account", "item_name", "piece", "rate", "total", "created_at")
    search_fields = ("tag_no", "remark")
