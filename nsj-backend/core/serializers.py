# core/serializers.py
from rest_framework import serializers
from .models import Company  # same app as your Company model


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ["id", "name", "display_name", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


from .models import ItemNameMaster, ClarityMaster, ShapeMaster, UnitMaster


class ItemNameMasterSerializer(serializers.ModelSerializer):
    class Meta:
        model = ItemNameMaster
        fields = ["id", "name", "code", "company"]
        read_only_fields = ["id"]


class ClarityMasterSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClarityMaster
        fields = ["id", "name", "code", "company"]
        read_only_fields = ["id"]


class ShapeMasterSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShapeMaster
        fields = ["id", "name", "code", "company"]
        read_only_fields = ["id"]


class UnitMasterSerializer(serializers.ModelSerializer):
    class Meta:
        model = UnitMaster
        fields = ["id", "name", "code", "company"]
        read_only_fields = ["id"]
