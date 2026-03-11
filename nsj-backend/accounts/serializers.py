"""Serializers for account management APIs."""

from __future__ import annotations

from typing import Any, Dict, Optional

from django.db import transaction
from rest_framework import serializers

from .models import (
    Account,
    AccountBank,
    AccountContact,
    AccountOpeningBalance,
    AccountTax,
)

from .models import ACGroup, ACGroupMaster
from .models import SubAccount


class ACGroupMasterSerializer(serializers.ModelSerializer):
    class Meta:
        model = ACGroupMaster
        fields = ["id", "name"]


class ACGroupSerializer(serializers.ModelSerializer):
    ac_group = ACGroupMasterSerializer(read_only=True)
    ac_group_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = ACGroup
        fields = [
            "id",
            "ac_group",
            "ac_group_id",
            "incl_in_sale",
            "incl_in_pur",
            "incl_in_out",
            "incl_in_ir",
            "address_req",
            "restrict_credit_facility",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "created_by"]


    def create(self, validated_data: Dict[str, Any]):
       
        ac_group_id = validated_data.pop("ac_group_id", None)
        if ac_group_id:
            try:
                validated_data["ac_group_id"] = ac_group_id
            except Exception:
                pass
        return super().create(validated_data)

    def update(self, instance, validated_data: Dict[str, Any]):
        ac_group_id = validated_data.pop("ac_group_id", None)
        if ac_group_id is not None:
            validated_data["ac_group_id"] = ac_group_id
        return super().update(instance, validated_data)


class AccountContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountContact
        exclude = ["account"]




class AccountBankSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountBank
        exclude = ["account"]

   

class AccountTaxSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountTax
        exclude = ["account"]

   


class AccountOpeningBalanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountOpeningBalance
        exclude = ["account"]




class AccountSerializer(serializers.ModelSerializer):
    contact = AccountContactSerializer(required=False, allow_null=True)
    bank = AccountBankSerializer(required=False, allow_null=True)
    tax = AccountTaxSerializer(required=False, allow_null=True)
    opening_balance = AccountOpeningBalanceSerializer(required=False, allow_null=True)

    class Meta:
        model = Account
        fields = [
            "id",
            "company",
            "branch",
            "account_no",
            "account_name",
            "group_code",
            "location",
            "remarks",
            "status",
            "created_by",
            "created_at",
            "updated_at",
            "contact",
            "bank",
            "tax",
            "opening_balance",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "company", "created_by"]



    def _pop_nested(self, data: Dict[str, Any], key: str) -> Optional[Dict[str, Any]]:
        nested = data.pop(key, None)
        if nested is None:
            return None
        if not any(value is not None for value in nested.values()):
            return None
        return nested

    def create(self, validated_data: Dict[str, Any]) -> Account:
        contact_data = self._pop_nested(validated_data, "contact")
        bank_data = self._pop_nested(validated_data, "bank")
        tax_data = self._pop_nested(validated_data, "tax")
        opening_data = self._pop_nested(validated_data, "opening_balance")

        with transaction.atomic():
            account = Account.objects.create(**validated_data)
            self._upsert_related(AccountContact, account, contact_data)
            self._upsert_related(AccountBank, account, bank_data)
            self._upsert_related(AccountTax, account, tax_data)
            self._upsert_related(AccountOpeningBalance, account, opening_data)

        return account

    def update(self, instance: Account, validated_data: Dict[str, Any]) -> Account:
        contact_data = self._pop_nested(validated_data, "contact")
        bank_data = self._pop_nested(validated_data, "bank")
        tax_data = self._pop_nested(validated_data, "tax")
        opening_data = self._pop_nested(validated_data, "opening_balance")

        validated_data.pop("company", None)
        validated_data.pop("created_by", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        with transaction.atomic():
            instance.save()
            self._upsert_related(AccountContact, instance, contact_data)
            self._upsert_related(AccountBank, instance, bank_data)
            self._upsert_related(AccountTax, instance, tax_data)
            self._upsert_related(AccountOpeningBalance, instance, opening_data)

        return instance

    def _upsert_related(
        self,
        model_cls: Any,
        account: Account,
        data: Optional[Dict[str, Any]],
    ) -> None:
        if data is None:
            return
        model_cls.objects.update_or_create(account=account, defaults=data)


class SubAccountSerializer(serializers.ModelSerializer):
    # Return account id on write, and a small nested object on read
    account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.all(), required=True)
    account_detail = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = SubAccount
        fields = [
            "id",
            "account",
            "account_detail",
            "sub_account_name",
            "address",
            "phone_number",
            "ring_size",
            "bangle_size",
            "gender",
            "item_name",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "created_by", "account_detail"]

  

    def create(self, validated_data: Dict[str, Any]):
        return super().create(validated_data)

    def update(self, instance, validated_data: Dict[str, Any]):
        return super().update(instance, validated_data)

    def get_account_detail(self, obj):
        try:
            return {"id": str(obj.account_id), "name": getattr(obj.account, "account_name", None)}
        except Exception:
            return {"id": str(obj.account_id), "name": None}
