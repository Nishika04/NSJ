import uuid
from django.db import models


class TimeStampedModel(models.Model):
    """Abstract base model for created_at and updated_at timestamps"""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class CountryMaster(models.Model):
    """Country master data"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=3, unique=True, null=True, blank=True)  # ISO country code

    class Meta:
        db_table = "country_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class StateMaster(models.Model):
    """State master data"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=10, null=True, blank=True)
    country = models.ForeignKey(CountryMaster, on_delete=models.CASCADE, related_name="states")

    class Meta:
        db_table = "state_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class CityMaster(models.Model):
    """City master data"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=10, null=True, blank=True)
    state = models.ForeignKey(StateMaster, on_delete=models.CASCADE, related_name="cities")

    class Meta:
        db_table = "city_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class LocationMaster(models.Model):
    """Location master for accounts"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    company = models.ForeignKey(
        "Company", on_delete=models.CASCADE, related_name="locations", null=True, blank=True
    )

    class Meta:
        db_table = "location_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class SeriesMaster(models.Model):
    """Series master for vouchers/orders"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    company = models.ForeignKey(
        "Company", on_delete=models.CASCADE, related_name="series", null=True, blank=True
    )

    class Meta:
        db_table = "series_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class StampMaster(models.Model):
    """Stamp master for vouchers/orders"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50, null=True, blank=True)
    company = models.ForeignKey(
        "Company", on_delete=models.CASCADE, related_name="stamps", null=True, blank=True
    )

    class Meta:
        db_table = "stamp_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class BaseMetalMaster(models.Model):
    """Base metal master for vouchers/orders"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50, null=True, blank=True)
    company = models.ForeignKey(
        "Company", on_delete=models.CASCADE, related_name="base_metals", null=True, blank=True
    )

    class Meta:
        db_table = "base_metal_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class ItemNameMaster(models.Model):
    """Item name master for sales dropdowns"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=50, null=True, blank=True)
    company = models.ForeignKey(
        "Company", on_delete=models.CASCADE, related_name="item_names", null=True, blank=True
    )

    class Meta:
        db_table = "item_name_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class ClarityMaster(models.Model):
    """Clarity master for diamond clarity dropdowns"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50, null=True, blank=True)
    company = models.ForeignKey(
        "Company", on_delete=models.CASCADE, related_name="clarities", null=True, blank=True
    )

    class Meta:
        db_table = "clarity_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class ShapeMaster(models.Model):
    """Shape master for gemstone/diamond shapes"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50, null=True, blank=True)
    company = models.ForeignKey(
        "Company", on_delete=models.CASCADE, related_name="shapes", null=True, blank=True
    )

    class Meta:
        db_table = "shape_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class UnitMaster(models.Model):
    """Unit master for unit dropdowns (Carat, Gm, Pc, etc)"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=50)
    code = models.CharField(max_length=20, null=True, blank=True)
    company = models.ForeignKey(
        "Company", on_delete=models.CASCADE, related_name="units", null=True, blank=True
    )

    class Meta:
        db_table = "unit_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class SizeMaster(models.Model):
    """Size master for diamonds/jewellery sizing"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    company = models.ForeignKey(
        "Company", on_delete=models.CASCADE, related_name="sizes", null=True, blank=True
    )

    class Meta:
        db_table = "size_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class ColourMaster(models.Model):
    """Colour master for diamonds/gemstones"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    company = models.ForeignKey(
        "Company", on_delete=models.CASCADE, related_name="colours", null=True, blank=True
    )

    class Meta:
        db_table = "colour_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class LabMaster(models.Model):
    """Lab master for diamond certification labs"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    company = models.ForeignKey(
        "Company", on_delete=models.CASCADE, related_name="labs", null=True, blank=True
    )

    class Meta:
        db_table = "lab_master"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Company(models.Model):
    """Company/Tenant model"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    display_name = models.CharField(max_length=200)
    registration_number = models.CharField(max_length=100, null=True, blank=True)
    gstin = models.CharField(max_length=15, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "companies"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Branch(models.Model):
    """Branch model"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="branches")
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=50, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "branches"
        ordering = ["name"]

    def __str__(self):
        return f"{self.company.name} - {self.name}"
