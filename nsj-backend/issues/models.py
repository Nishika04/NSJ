import uuid
from django.db import models


class RepairIssue(models.Model):
    """Repair Issue records under Issues app"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="repair_issues")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="repair_issues")
    tag_no = models.TextField(null=True, blank=True)
    item_name = models.ForeignKey("core.ItemNameMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="repair_issues")
    piece = models.IntegerField(null=True, blank=True)
    remark = models.TextField(null=True, blank=True)
    stamp = models.ForeignKey("core.StampMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="repair_issues")

    gr_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    net_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    tunch = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    wstg = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    total = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    created_by = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, related_name="created_repair_issues")
    updated_by = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_repair_issues")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "repair_issues"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"RepairIssue {self.tag_no or str(self.id)}"
