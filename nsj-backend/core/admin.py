from django.contrib import admin
from .models import Company, Branch, CountryMaster, StateMaster, CityMaster, LocationMaster
from .models import SeriesMaster, StampMaster, BaseMetalMaster
from .models import ItemNameMaster, ClarityMaster, ShapeMaster, UnitMaster
from .models import SizeMaster, ColourMaster, LabMaster


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "display_name", "is_active", "created_at")
    search_fields = ("name", "display_name")
    list_filter = ("is_active",)


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "company", "code", "is_active", "created_at")
    search_fields = ("name", "code")
    list_filter = ("is_active", "company")


@admin.register(CountryMaster)
class CountryMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "code")
    search_fields = ("name", "code")


@admin.register(StateMaster)
class StateMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "code", "country")
    search_fields = ("name", "code")
    list_filter = ("country",)


@admin.register(CityMaster)
class CityMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "code", "state")
    search_fields = ("name", "code")
    list_filter = ("state",)


@admin.register(LocationMaster)
class LocationMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "company")
    search_fields = ("name",)
    list_filter = ("company",)


@admin.register(SeriesMaster)
class SeriesMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "company")
    search_fields = ("name",)
    list_filter = ("company",)


@admin.register(StampMaster)
class StampMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "code", "company")
    search_fields = ("name", "code")
    list_filter = ("company",)


@admin.register(BaseMetalMaster)
class BaseMetalMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "code", "company")
    search_fields = ("name", "code")
    list_filter = ("company",)


@admin.register(ItemNameMaster)
class ItemNameMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "code", "company")
    search_fields = ("name", "code")
    list_filter = ("company",)


@admin.register(ClarityMaster)
class ClarityMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "code", "company")
    search_fields = ("name", "code")
    list_filter = ("company",)


@admin.register(ShapeMaster)
class ShapeMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "code", "company")
    search_fields = ("name", "code")
    list_filter = ("company",)


@admin.register(UnitMaster)
class UnitMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "code", "company")
    search_fields = ("name", "code")
    list_filter = ("company",)


@admin.register(SizeMaster)
class SizeMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "company")
    search_fields = ("name",)
    list_filter = ("company",)


@admin.register(ColourMaster)
class ColourMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "company")
    search_fields = ("name",)
    list_filter = ("company",)


@admin.register(LabMaster)
class LabMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "company")
    search_fields = ("name",)
    list_filter = ("company",)
