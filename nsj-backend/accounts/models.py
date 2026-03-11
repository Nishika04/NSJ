import uuid
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class Account(models.Model):
    """Account master - Party master for customers, suppliers, agents, staff"""

    GROUP_CHOICES = [
        ("CUSTOMER", "Customer"),
        ("SUPPLIER", "Supplier"),
        ("AGENT", "Agent"),
        ("STAFF", "Staff"),
    ]

    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("INACTIVE", "Inactive"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Tenant scoping
    company = models.ForeignKey("core.Company", on_delete=models.CASCADE, related_name="accounts")
    branch = models.ForeignKey(
        "core.Branch", on_delete=models.SET_NULL, null=True, blank=True, related_name="accounts"
    )

    # Account details
    account_no = models.TextField()  # Unique within company
    account_name = models.TextField()
    group_code = models.CharField(max_length=20, choices=GROUP_CHOICES)
    location = models.ForeignKey(
        "core.LocationMaster", on_delete=models.SET_NULL, null=True, blank=True
    )
    remarks = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="ACTIVE")

    # Audit
    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_accounts"
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts"
        unique_together = [["company", "account_no"]]
        ordering = ["account_name"]

    def __str__(self):
        return f"{self.account_no} - {self.account_name}"


class AccountContact(models.Model):
    """Account contact details - 1:1 with account"""

    account = models.OneToOneField(
        Account, on_delete=models.CASCADE, primary_key=True, related_name="contact"
    )

    # Address details
    address_line = models.TextField()
    # City/State/Country are stored as free-text to match frontend free-text inputs
    city = models.TextField(null=True, blank=True)
    state = models.TextField(null=True, blank=True)
    country = models.TextField(null=True, blank=True)
    pin_code = models.TextField(null=True, blank=True)

    # Contact details (frontend only uses phone and email)
    phone = models.TextField(null=True, blank=True)
    email = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "account_contact"

    def __str__(self):
        return f"Contact for {self.account.account_name}"


class AccountBank(models.Model):
    """Account bank details - 1:1 with account"""

    account = models.OneToOneField(
        Account, on_delete=models.CASCADE, primary_key=True, related_name="bank"
    )

    # Frontend only collects bank name, account number and IFSC
    bank_name = models.TextField(null=True, blank=True)
    ifsc = models.TextField(null=True, blank=True)
    account_number = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "account_bank"

    def __str__(self):
        return f"Bank details for {self.account.account_name}"


class AccountTax(models.Model):
    """Account tax details - 1:1 with account"""

    account = models.OneToOneField(
        Account, on_delete=models.CASCADE, primary_key=True, related_name="tax"
    )

    # Frontend collects only GSTIN and PAN
    gstin = models.TextField(null=True, blank=True)
    pan = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "account_tax"

    def __str__(self):
        return f"Tax details for {self.account.account_name}"


class AccountOpeningBalance(models.Model):
    """Account opening balance - 1:1 with account"""

    DRCR_CHOICES = [
        ("Dr", "Debit"),
        ("Cr", "Credit"),
    ]

    account = models.OneToOneField(
        Account, on_delete=models.CASCADE, primary_key=True, related_name="opening_balance"
    )
    # Opening balance - frontend collects only amount and Dr/Cr
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    amount_drcr = models.CharField(max_length=2, choices=DRCR_CHOICES, null=True, blank=True)

    class Meta:
        db_table = "account_opening_balance"

    def __str__(self):
        return f"Opening balance for {self.account.account_name}"


class SubAccount(models.Model):
    """SubAccount - linked to a main Account"""

    GENDER_CHOICES = [
        ("MALE", "Male"),
        ("FEMALE", "Female"),
        ("OTHERS", "Others"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Link to main account
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="sub_accounts")

    sub_account_name = models.CharField(max_length=255)
    address = models.TextField(null=True, blank=True)
    phone_number = models.CharField(max_length=50, null=True, blank=True)
    ring_size = models.CharField(max_length=50, null=True, blank=True)
    bangle_size = models.CharField(max_length=50, null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, null=True, blank=True)
    item_name = models.CharField(max_length=255, null=True, blank=True)

    # Audit
    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_subaccounts"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "sub_accounts"
        ordering = ["-created_at"]
        verbose_name = "Sub Accounts"
        verbose_name_plural = "Sub Accounts"

    def __str__(self):
        return f"{self.sub_account_name} ({self.account.account_name})"


class ACGroupMaster(models.Model):
    """Master table for A/C Group dropdown options (editable via admin)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True)

    class Meta:
        db_table = "ac_group_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class ACGroup(models.Model):
    """A/C Group entries created from the frontend form."""

    YES_NO_CHOICES = [("YES", "YES"), ("NO", "NO")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # selected A/C group option (FK to master so options can be edited)
    ac_group = models.ForeignKey(ACGroupMaster, on_delete=models.PROTECT, related_name="ac_groups")

    incl_in_sale = models.CharField(max_length=3, choices=YES_NO_CHOICES, default="NO")
    incl_in_pur = models.CharField(max_length=3, choices=YES_NO_CHOICES, default="NO")
    incl_in_out = models.CharField(max_length=3, choices=YES_NO_CHOICES, default="NO")
    incl_in_ir = models.CharField(max_length=3, choices=YES_NO_CHOICES, default="NO")
    address_req = models.CharField(max_length=3, choices=YES_NO_CHOICES, default="NO")
    restrict_credit_facility = models.CharField(max_length=3, choices=YES_NO_CHOICES, default="NO")

    created_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, related_name="created_acgroups"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "ac_groups"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.ac_group.name}"
