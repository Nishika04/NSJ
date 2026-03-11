from rest_framework import serializers

from .models import RepairIssue


class RepairIssueSerializer(serializers.ModelSerializer):
    class Meta:
        model = RepairIssue
        fields = [
            "id",
            "company",
            "account",
            "tag_no",
            "item_name",
            "piece",
            "remark",
            "stamp",
            "gr_wt",
            "net_wt",
            "tunch",
            "wstg",
            "rate",
            "total",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "company", "created_by", "updated_by", "created_at", "updated_at"]
