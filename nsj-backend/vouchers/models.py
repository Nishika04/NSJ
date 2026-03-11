import uuid
import time
from django.db import models
from django.core.validators import MinValueValidator


class Order(models.Model):
    # Choices mirror the frontend "Add Order" (voucher) form dropdowns
    SERIES_CHOICES = [
        ("DEFAULT", "Default"),
        ("S1", "S1"),
        ("S2", "S2"),
    ]

    STAMP_CHOICES = [
        ("", "None"),
        ("22K", "22K"),
        ("18K", "18K"),
    ]


    BASE_METAL_CHOICES = [
        ("YELLOW_GOLD", "Yellow Gold"),
        ("WHITE_GOLD", "White Gold"),
        ("ROSE_GOLD", "Rose Gold"),
        ("SILVER_ALLOY", "Silver Alloy"),
        ("PLATINUM", "Platinum"),
        ("TITANIUM", "Titanium"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Tenant scoping
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="vouchers")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="vouchers")

    # Basic fields requested
    series = models.CharField(max_length=32, null=True, blank=True, choices=SERIES_CHOICES)
    date = models.DateField(null=True, blank=True)
    bill_no = models.CharField(max_length=64, null=True, blank=True, unique=True)

    item_name = models.TextField(null=True, blank=True)
    design = models.TextField(null=True, blank=True)
    job_no = models.CharField(max_length=64, null=True, blank=True, unique=True)
    # Optional uploaded file (image / pdf) attached to the order
    upload_file = models.FileField(upload_to="order_uploads/", null=True, blank=True)
    # Stamp values are backed by dynamic masters (StampMaster) returned to the frontend.
    # Keep this as a simple CharField so frontend-provided stamp names/codes (e.g. "BEADS")
    # can be stored without triggering Django/DRF choices validation failures.
    stamp = models.CharField(max_length=64, null=True, blank=True)

    gold_rate = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    # Base metal is provided from BaseMetalMaster. Store as free text to allow
    # display names (e.g. "Yellow Gold") or codes from the frontend without
    # failing model-level choice validation.
    base_metal = models.CharField(max_length=64, null=True, blank=True)
    # rhodium_instruction removed: not used by frontend Add Order form
    size = models.CharField(max_length=64, null=True, blank=True)

    number_of_pieces = models.IntegerField(default=1, validators=[MinValueValidator(1)])

    # New order line / weight fields (added for improved Order Add UI)
    # Keep these nullable to remain backward-compatible with existing records.
    item_name_fk = models.ForeignKey("core.ItemNameMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="orders_itemname")
    stamp_fk = models.ForeignKey("core.StampMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="orders_stamp")
    size_fk = models.ForeignKey("core.SizeMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="orders_size")
    pc = models.IntegerField(null=True, blank=True)
    wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    unit = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    rate_item = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    discount = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, default=0)
    value_item = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    estimated_gross_weight = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    estimated_gold_weight = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    estimated_diamond_weight = models.DecimalField(max_digits=12, decimal_places=3, default=0)

    tunch_percent = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    average_diamond_rate = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    gemstone_stone_weight = models.DecimalField(max_digits=12, decimal_places=3, default=0)

    craftsmanship_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Advance payment: store as a simple choice YES/NO to match frontend dropdown
    ADVANCE_CHOICES = [
        ("YES", "Yes"),
        ("NO", "No"),
    ]

    advance_payment_received = models.CharField(
        max_length=3, choices=ADVANCE_CHOICES, null=True, blank=True, default="NO"
    )

    # Audit
    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_vouchers"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_vouchers"
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # keep existing DB table name to avoid an automatic table rename/migration
        db_table = "vouchers"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order {self.bill_no or self.id}"

    def save(self, *args, **kwargs):
        # Auto-generate bill_no and job_no if not provided
        if not self.bill_no:
            # use company short hint and a short UUID fragment to avoid collisions
            prefix = getattr(self.company, "code", "V") if getattr(self, "company", None) else "V"
            import uuid as _uuid
            self.bill_no = f"{prefix}-{_uuid.uuid4().hex[:10].upper()}"

        if not self.job_no:
            # Ensure job_no is unique even when multiple orders are created in the same second.
            # Use a UUID4-based suffix rather than relying on timestamp alone.
            import uuid as _uuid
            self.job_no = f"JOB-{_uuid.uuid4().hex[:12].upper()}"

        # advance_payment_received is optional for sales; do not enforce presence here.

        super().save(*args, **kwargs)

# Backwards compatibility: some code imports `Voucher` elsewhere. Keep a name pointing to the same model class.
Voucher = Order


class Archives(models.Model):
    """Archived orders for entries where advance_payment_received = NO.

    This mirrors the `Order` model so archived records keep the same shape
    while being stored separately from active orders.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Tenant scoping
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="archives")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="archives")

    series = models.CharField(max_length=32, null=True, blank=True, choices=Order.SERIES_CHOICES)
    date = models.DateField(null=True, blank=True)
    bill_no = models.CharField(max_length=64, null=True, blank=True)

    item_name = models.TextField(null=True, blank=True)
    design = models.TextField(null=True, blank=True)
    job_no = models.CharField(max_length=64, null=True, blank=True)
    stamp = models.CharField(max_length=64, null=True, blank=True)
    # Optional uploaded file (image / pdf) attached to the archived order
    upload_file = models.FileField(upload_to="order_uploads/", null=True, blank=True)

    gold_rate = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    base_metal = models.CharField(max_length=64, null=True, blank=True)
    size = models.CharField(max_length=64, null=True, blank=True)

    number_of_pieces = models.IntegerField(default=1, validators=[MinValueValidator(1)])

    estimated_gross_weight = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    estimated_gold_weight = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    estimated_diamond_weight = models.DecimalField(max_digits=12, decimal_places=3, default=0)

    tunch_percent = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    average_diamond_rate = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    gemstone_stone_weight = models.DecimalField(max_digits=12, decimal_places=3, default=0)

    craftsmanship_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    ADVANCE_CHOICES = [
        ("YES", "Yes"),
        ("NO", "No"),
    ]

    advance_payment_received = models.CharField(
        max_length=3, choices=ADVANCE_CHOICES, null=True, blank=True, default="NO"
    )

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_archives"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_archives"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "archives"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Archive {self.bill_no or self.id}"


class Sale(models.Model):
    """Backend model for Sales section (matches frontend Sales Add New form)."""

    # These options are now backed by backend-manageable master tables.
    # Keep the DB storage flexible (CharField) so values added in admin
    # can be stored without model-level choices validation.

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="sales")
    # Optional account link kept for parity with other models
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales")

    tag_no = models.CharField(max_length=64, null=True, blank=True)
    item_name = models.CharField(max_length=128, null=True, blank=True)
    shape = models.CharField(max_length=64, null=True, blank=True)
    clarity = models.CharField(max_length=32, null=True, blank=True)
    order_no = models.CharField(max_length=64, null=True, blank=True)
    # stamp values are backed by core.StampMaster; store as free text
    stamp = models.CharField(max_length=64, null=True, blank=True)
    remarks = models.TextField(null=True, blank=True)
    batch = models.CharField(max_length=64, null=True, blank=True)
    unit = models.CharField(max_length=32, null=True, blank=True)

    piece = models.IntegerField(null=True, blank=True)
    gr_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    net_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    rate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_sales"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_sales"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "sales"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Sale {self.order_no or self.id}"


class ApprovalLooseM(models.Model):
    """Payment -> Approval Loose M entries for Purchase workflows."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="approval_loose_m")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="approval_loose_m")
    item_name = models.ForeignKey("core.ItemNameMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="approval_loose_m")
    order_number = models.CharField(max_length=128, null=True, blank=True)
    stamp = models.ForeignKey("core.StampMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="approval_loose_m")
    remark = models.TextField(null=True, blank=True)

    piece = models.IntegerField(null=True, blank=True)
    gross_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    net_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    unit = models.ForeignKey("core.UnitMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="approval_loose_m")
    tunch = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    rate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_approval_loose_m"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_approval_loose_m"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "approval_loose_m"
        ordering = ["-created_at"]

    def __str__(self):
        return f"ApprovalLooseM {self.order_number or self.id}"


class ApprovalTagM(models.Model):
    """Payment -> Approval Tag M entries for Purchase workflows."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="approval_tag_m")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="approval_tag_m")
    item_name = models.ForeignKey("core.ItemNameMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="approval_tag_m")
    order_number = models.CharField(max_length=128, null=True, blank=True)
    stamp = models.ForeignKey("core.StampMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="approval_tag_m")
    remark = models.TextField(null=True, blank=True)
    design = models.CharField(max_length=256, null=True, blank=True)

    unit = models.ForeignKey("core.UnitMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="approval_tag_m")
    piece = models.IntegerField(null=True, blank=True)
    gross_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    net_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    tunch = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    rate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_approval_tag_m"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_approval_tag_m"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "approval_tag_m"
        ordering = ["-created_at"]

    def __str__(self):
        return f"ApprovalTagM {self.order_number or self.id}"


class PurAndApprovalM(models.Model):
    """Payment -> Pur and Approval M entries for Purchase workflows."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="pur_and_approval_m")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="pur_and_approval_m")
    tag_no = models.CharField(max_length=128, null=True, blank=True)
    item_name = models.ForeignKey("core.ItemNameMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="pur_and_approval_m")
    order_no = models.CharField(max_length=128, null=True, blank=True)
    remark = models.TextField(null=True, blank=True)

    unit = models.ForeignKey("core.UnitMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="pur_and_approval_m")
    piece = models.IntegerField(null=True, blank=True)
    shape = models.ForeignKey("core.ShapeMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="pur_and_approval_m")
    gross_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    net_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    divide = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    tunch = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    wstg = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    rate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_pur_and_approval_m"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_pur_and_approval_m"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pur_and_approval_m"
        ordering = ["-created_at"]

    def __str__(self):
        return f"PurAndApprovalM {self.order_no or self.id}"


class PurReturn(models.Model):
    """Purchase Return records used by the Pur. Return frontend module.

    Fields are chosen to match the frontend Add-New form and follow existing
    voucher patterns: tenant-scoped company, optional account FK, audit fields,
    and readable FK references to core master tables.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="pur_returns")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="pur_returns")

    tag_no = models.CharField(max_length=128, null=True, blank=True)
    date = models.DateField(null=True, blank=True)
    # Link to ItemNameMaster so frontend-selected item ids map cleanly
    item_name = models.ForeignKey("core.ItemNameMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="pur_returns")
    order_no = models.CharField(max_length=128, null=True, blank=True)
    stamp = models.ForeignKey("core.StampMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="pur_returns")
    remark = models.TextField(null=True, blank=True)

    unit = models.ForeignKey("core.UnitMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="pur_returns")
    piece = models.IntegerField(null=True, blank=True)
    gr_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    net_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    divide = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    tunch = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    wstg = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    rate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    mrp = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    shape = models.ForeignKey("core.ShapeMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="pur_returns")
    clarity = models.ForeignKey("core.ClarityMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="pur_returns")
    category = models.CharField(max_length=256, null=True, blank=True)

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_pur_returns"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_pur_returns"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pur_return"
        ordering = ["-created_at"]

    def __str__(self):
        return f"PurReturn {self.order_no or self.tag_no or self.id}"


class SalesReturn(models.Model):
    """Sales Return records used by the Sales Return frontend module.

    This mirrors `PurReturn` exactly but is stored in a separate DB table
    (`sales_return`) and uses distinct related_name values so it remains
    fully isolated from PurReturn and other voucher models.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="sales_returns")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_returns")

    tag_no = models.CharField(max_length=128, null=True, blank=True)
    date = models.DateField(null=True, blank=True)
    item_name = models.ForeignKey("core.ItemNameMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_returns")
    order_no = models.CharField(max_length=128, null=True, blank=True)
    stamp = models.ForeignKey("core.StampMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_returns")
    remark = models.TextField(null=True, blank=True)

    unit = models.ForeignKey("core.UnitMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_returns")
    piece = models.IntegerField(null=True, blank=True)
    gr_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    net_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    divide = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    tunch = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    wstg = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    rate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    mrp = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    shape = models.ForeignKey("core.ShapeMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_returns")
    clarity = models.ForeignKey("core.ClarityMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="sales_returns")
    category = models.CharField(max_length=256, null=True, blank=True)

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_sales_returns"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_sales_returns"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "sales_return"
        ordering = ["-created_at"]

    def __str__(self):
        return f"SalesReturn {self.order_no or self.tag_no or self.id}"


class Receive(models.Model):
    """Receive records for the Receive section (tenant-scoped)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="receives")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="receives")

    date = models.DateField(null=True, blank=True)
    tag_no = models.CharField(max_length=128, null=True, blank=True)
    # Link to ItemNameMaster so frontend-selected item ids map cleanly
    item_name = models.ForeignKey("core.ItemNameMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="receives")
    remark = models.TextField(null=True, blank=True)
    stamp = models.ForeignKey("core.StampMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="receives")

    unit = models.ForeignKey("core.UnitMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="receives")
    pc = models.IntegerField(null=True, blank=True)
    gr_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    net_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    tunch = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    wstg = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    rate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    total = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_receives"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_receives"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "receive"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Receive {self.tag_no or self.id}"


class PurchaseM(models.Model):
    """Purchase M entries (similar to PurAndApprovalM)"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="purchase_m")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_m")
    tag_no = models.CharField(max_length=128, null=True, blank=True)
    item_name = models.ForeignKey("core.ItemNameMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_m")
    order_no = models.CharField(max_length=128, null=True, blank=True)
    stamp = models.ForeignKey("core.StampMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_m")
    remark = models.TextField(null=True, blank=True)

    piece = models.IntegerField(null=True, blank=True)
    gr_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    net_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    unit = models.ForeignKey("core.UnitMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_m")
    tunch = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    rate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    date = models.DateField(null=True, blank=True)
    bill_no = models.CharField(max_length=128, null=True, blank=True)

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_purchase_m"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_purchase_m"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "purchase_m"
        ordering = ["-created_at"]

    def __str__(self):
        return f"PurchaseM {self.order_no or self.id}"


class PurchaseTagwiseM(models.Model):
    """Purchase Tagwise M entries"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="purchase_tagwise_m")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_tagwise_m")
    item_name = models.ForeignKey("core.ItemNameMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_tagwise_m")
    order_no = models.CharField(max_length=128, null=True, blank=True)
    stamp = models.ForeignKey("core.StampMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_tagwise_m")
    remark = models.TextField(null=True, blank=True)
    design = models.CharField(max_length=256, null=True, blank=True)

    unit = models.ForeignKey("core.UnitMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_tagwise_m")
    piece = models.IntegerField(null=True, blank=True)
    gr_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    net_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    tunch = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True)
    rate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    supplier_name = models.CharField(max_length=256, null=True, blank=True)
    date = models.DateField(null=True, blank=True)
    bill_no = models.CharField(max_length=128, null=True, blank=True)

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_purchase_tagwise_m"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_purchase_tagwise_m"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "purchase_tagwise_m"
        ordering = ["-created_at"]

    def __str__(self):
        return f"PurchaseTagwiseM {self.order_no or self.id}"


class PurchaseDiamond(models.Model):
    """Payment -> Purchase Diamond entries for Purchase workflows."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="purchase_diamond")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_diamond")
    item_name = models.ForeignKey("core.ItemNameMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_diamond")
    batch = models.CharField(max_length=128, null=True, blank=True)
    shape = models.ForeignKey("core.ShapeMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_diamond")
    size = models.ForeignKey("core.SizeMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_diamond")
    colour = models.ForeignKey("core.ColourMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_diamond")
    clarity = models.ForeignKey("core.ClarityMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_diamond")

    piece = models.IntegerField(null=True, blank=True)
    wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    less_percent = models.DecimalField(max_digits=6, decimal_places=3, null=True, blank=True)
    ex_rate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    remark = models.TextField(null=True, blank=True)
    inr_ct = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    lab = models.ForeignKey("core.LabMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_diamond")

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_purchase_diamond"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_purchase_diamond"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "purchase_diamond"
        ordering = ["-created_at"]

    def __str__(self):
        return f"PurchaseDiamond {self.batch or self.id}"


class Repair(models.Model):
    """Repair records (similar shape to Order/Sale)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="repairs")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="repairs")
    date = models.DateField(null=True, blank=True)
    type = models.CharField(max_length=128, null=True, blank=True)
    tag_no = models.CharField(max_length=128, null=True, blank=True)
    item_name = models.ForeignKey("core.ItemNameMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="repairs")
    remark = models.CharField(max_length=512, null=True, blank=True)
    stamp = models.ForeignKey("core.StampMaster", on_delete=models.SET_NULL, null=True, blank=True, related_name="repairs")

    gr_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    net_wt = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    rate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    piece = models.IntegerField(null=True, blank=True)
    total = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    supplier = models.CharField(max_length=256, null=True, blank=True)

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_repairs"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_repairs"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "repairs"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Repair {self.tag_no or self.id}"


class PaymentEntry(models.Model):
    """Generic payment voucher entry used by the frontend Payment module."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="payments")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="payments")
    date = models.DateField(null=True, blank=True)
    # Cr/Dr
    TYPE_CHOICES = [("Cr", "Cr"), ("Dr", "Dr")]
    type = models.CharField(max_length=2, choices=TYPE_CHOICES, null=True, blank=True)
    # party (another account)
    party = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="payments_as_party")
    # optional sub-account (link to SubAccount if available)
    sub_account = models.ForeignKey("accounts.SubAccount", on_delete=models.SET_NULL, null=True, blank=True, related_name="payments")

    balance = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    dr = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    cr = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    narration = models.TextField(null=True, blank=True)
    total = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_payments"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_payments"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "payments_entries"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Payment {self.id} ({self.date})"


class JournalEntry(models.Model):
    """Generic journal voucher entry used by the frontend Journal module."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="journals")
    account = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="journals")
    date = models.DateField(null=True, blank=True)
    TYPE_CHOICES = [("Cr", "Cr"), ("Dr", "Dr")]
    type = models.CharField(max_length=2, choices=TYPE_CHOICES, null=True, blank=True)
    party = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="journals_as_party")
    sub_account = models.ForeignKey("accounts.SubAccount", on_delete=models.SET_NULL, null=True, blank=True, related_name="journals")

    balance = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    dr = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    cr = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    narration = models.TextField(null=True, blank=True)
    total = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_journals"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_journals"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "journals_entries"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Journal {self.id} ({self.date})"


class Receipt(models.Model):
    """Receipt records for the Receipt section (Cr/Dr entries)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="receipts")
    # Cr/Dr type
    TYPE_CHOICES = [("Cr", "Cr"), ("Dr", "Dr")]
    type = models.CharField(max_length=2, choices=TYPE_CHOICES, null=True, blank=True)

    # party_name links to Account master
    party_name = models.ForeignKey("accounts.Account", on_delete=models.SET_NULL, null=True, blank=True, related_name="receipts_as_party")

    balance = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    dr = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    cr = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    narration = models.TextField(null=True, blank=True)
    date = models.DateField(null=True, blank=True)

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_receipts"
    )
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_receipts"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "receipt"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Receipt {self.id} ({self.type})"
