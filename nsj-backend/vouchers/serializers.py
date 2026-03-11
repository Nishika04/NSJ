from rest_framework import serializers
from .models import Order
class OrderSerializer(serializers.ModelSerializer):
    # Treat company as read-only: the view will assign company based on request.user
    company = serializers.PrimaryKeyRelatedField(read_only=True)
    # Represent advance_payment_received as a choice field (YES/NO) to match frontend dropdown
    advance_payment_received = serializers.ChoiceField(
        choices=[("YES", "Yes"), ("NO", "No")], required=False, allow_blank=True
    )

    class Meta:
        model = Order
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "bill_no",
            "job_no",
            "company",
        )

    # Present related masters as small objects for frontend convenience
    item_name_fk = serializers.SerializerMethodField(read_only=True)
    stamp_fk = serializers.SerializerMethodField(read_only=True)
    size_fk = serializers.SerializerMethodField(read_only=True)

    # Write-only alias fields (accept UUIDs from frontend)
    item_name_fk_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    stamp_fk_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    size_fk_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    def create(self, validated_data):
        # map *_id fields into FK fields for model creation
        for fk in ("item_name_fk_id", "stamp_fk_id", "size_fk_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                # DRF/NDR expects the FK field to be provided as '<field>_id'
                validated_data[fk.replace("_id", "") + "_id"] = val
        # Calculate value_item server-side to avoid mismatch with frontend
        validated_data = self._ensure_value_calculated(validated_data)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        for fk in ("item_name_fk_id", "stamp_fk_id", "size_fk_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk.replace("_id", "") + "_id"] = val
        validated_data = self._ensure_value_calculated(validated_data)
        return super().update(instance, validated_data)

    def _present_master_obj(self, master_obj):
        if master_obj is None:
            return None
        try:
            obj_id = getattr(master_obj, "id", None) or master_obj
            name = getattr(master_obj, "name", None) or getattr(master_obj, "item_name", None)
            return {"id": str(obj_id), "name": name}
        except Exception:
            return {"id": str(master_obj), "name": None}

    def get_item_name_fk(self, obj):
        return self._present_master_obj(getattr(obj, "item_name_fk", None))

    def get_stamp_fk(self, obj):
        return self._present_master_obj(getattr(obj, "stamp_fk", None))

    def get_size_fk(self, obj):
        return self._present_master_obj(getattr(obj, "size_fk", None))

    def _ensure_value_calculated(self, data: dict):
        # Ensure wt, rate_item and discount are present as numbers
        try:
            wt = data.get("wt") or 0
            rate = data.get("rate_item") or data.get("rate") or 0
            discount = data.get("discount") or 0
            # Convert to Decimal-aware calculation if present
            value = float(wt) * float(rate)
            value = value - (value * float(discount) / 100.0)
            data["value_item"] = round(value, 2)
        except Exception:
            # If anything goes wrong, don't block creation; leave value_item as-is
            pass
        return data


# Backwards compatibility: keep the old serializer name for existing imports
VoucherSerializer = OrderSerializer


from .models import Archives


class ArchivesSerializer(OrderSerializer):
    """Serializer for archived orders. Inherits field definitions from OrderSerializer
    but binds to the Archives model so the same payload shape can be used for both.
    """

    class Meta(OrderSerializer.Meta):
        model = Archives
    
    def create(self, validated_data):
        # The Order serializer accepts several order-line fields (wt, unit,
        # rate_item, discount, value_item, pc) and write-only FK aliases
        # which do not exist on the Archives model. Remove any of those
        # keys so Model.objects.create(...) doesn't receive unexpected
        # keyword arguments and raise a TypeError.
        for fk in (
            "item_name_fk_id",
            "stamp_fk_id",
            "size_fk_id",
            "item_name_fk",
            "stamp_fk",
            "size_fk",
            "pc",
            "wt",
            "unit",
            "rate_item",
            "discount",
            "value_item",
        ):
            validated_data.pop(fk, None)
        # Use ModelSerializer.create to instantiate the Archives model with
        # only the fields that actually exist on Archives.
        return serializers.ModelSerializer.create(self, validated_data)

    def update(self, instance, validated_data):
        for fk in (
            "item_name_fk_id",
            "stamp_fk_id",
            "size_fk_id",
            "item_name_fk",
            "stamp_fk",
            "size_fk",
            "pc",
            "wt",
            "unit",
            "rate_item",
            "discount",
            "value_item",
        ):
            validated_data.pop(fk, None)
        return serializers.ModelSerializer.update(self, instance, validated_data)


from .models import Sale


class SaleSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Sale
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "company",
        )


from .models import ApprovalLooseM


class ApprovalLooseMSerializer(serializers.ModelSerializer):
    # Read-only foreign key presentation
    company = serializers.PrimaryKeyRelatedField(read_only=True)
    account = serializers.PrimaryKeyRelatedField(read_only=True)
    item_name = serializers.PrimaryKeyRelatedField(read_only=True)
    stamp = serializers.PrimaryKeyRelatedField(read_only=True)
    unit = serializers.PrimaryKeyRelatedField(read_only=True)

    # Write-only id fields for creating/updating via simple payloads
    account_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    item_name_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    stamp_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    unit_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = ApprovalLooseM
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "company",
        )

    def create(self, validated_data):
        # Move *_id fields into validated_data so model accepts account_id keyword args
        for fk in ("account_id", "item_name_id", "stamp_id", "unit_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().create(validated_data)

    def update(self, instance, validated_data):
        for fk in ("account_id", "item_name_id", "stamp_id", "unit_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().update(instance, validated_data)


from .models import ApprovalTagM


class ApprovalTagMSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(read_only=True)
    account = serializers.PrimaryKeyRelatedField(read_only=True)
    item_name = serializers.PrimaryKeyRelatedField(read_only=True)
    stamp = serializers.PrimaryKeyRelatedField(read_only=True)
    unit = serializers.PrimaryKeyRelatedField(read_only=True)

    account_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    item_name_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    stamp_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    unit_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = ApprovalTagM
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "company",
        )

    def create(self, validated_data):
        for fk in ("account_id", "item_name_id", "stamp_id", "unit_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().create(validated_data)

    def update(self, instance, validated_data):
        for fk in ("account_id", "item_name_id", "stamp_id", "unit_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().update(instance, validated_data)


from .models import PurAndApprovalM


class PurAndApprovalMSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(read_only=True)
    account = serializers.PrimaryKeyRelatedField(read_only=True)
    item_name = serializers.PrimaryKeyRelatedField(read_only=True)
    unit = serializers.PrimaryKeyRelatedField(read_only=True)
    shape = serializers.PrimaryKeyRelatedField(read_only=True)

    account_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    item_name_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    unit_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    shape_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = PurAndApprovalM
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "company",
        )

    def create(self, validated_data):
        for fk in ("account_id", "item_name_id", "unit_id", "shape_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().create(validated_data)

    def update(self, instance, validated_data):
        for fk in ("account_id", "item_name_id", "unit_id", "shape_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().update(instance, validated_data)


from .models import PurReturn


class PurReturnSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(read_only=True)
    account = serializers.PrimaryKeyRelatedField(read_only=True)
    item_name = serializers.PrimaryKeyRelatedField(read_only=True)
    stamp = serializers.PrimaryKeyRelatedField(read_only=True)
    unit = serializers.PrimaryKeyRelatedField(read_only=True)
    shape = serializers.PrimaryKeyRelatedField(read_only=True)
    clarity = serializers.PrimaryKeyRelatedField(read_only=True)

    account_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    item_name_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    stamp_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    unit_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    shape_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    clarity_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = PurReturn
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "company",
        )

    def create(self, validated_data):
        # Move *_id fields into validated_data so model accepts account_id keyword args
        for fk in ("account_id", "item_name_id", "stamp_id", "unit_id", "shape_id", "clarity_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().create(validated_data)

    def update(self, instance, validated_data):
        for fk in ("account_id", "item_name_id", "stamp_id", "unit_id", "shape_id", "clarity_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().update(instance, validated_data)


from .models import Receive


class ReceiveSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(read_only=True)
    # Present related masters as small objects so frontend can show human-readable names
    account = serializers.SerializerMethodField(read_only=True)
    item_name = serializers.SerializerMethodField(read_only=True)
    stamp = serializers.SerializerMethodField(read_only=True)
    unit = serializers.SerializerMethodField(read_only=True)

    account_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    item_name_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    stamp_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    unit_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = Receive
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "company",
        )

    def create(self, validated_data):
        # Move *_id fields into validated_data so model accepts account_id keyword args
        for fk in ("account_id", "item_name_id", "stamp_id", "unit_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().create(validated_data)

    def update(self, instance, validated_data):
        for fk in ("account_id", "item_name_id", "stamp_id", "unit_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().update(instance, validated_data)

    def _present_master_obj(self, master_obj):
        if master_obj is None:
            return None
        try:
            obj_id = getattr(master_obj, "id", None) or master_obj
            # Try common name attributes
            name = getattr(master_obj, "name", None) or getattr(master_obj, "item_name", None) or getattr(master_obj, "account_name", None)
            return {"id": str(obj_id), "name": name}
        except Exception:
            return {"id": str(master_obj), "name": None}

    def get_account(self, obj):
        return self._present_master_obj(getattr(obj, "account", None))

    def get_item_name(self, obj):
        return self._present_master_obj(getattr(obj, "item_name", None))

    def get_stamp(self, obj):
        return self._present_master_obj(getattr(obj, "stamp", None))

    def get_unit(self, obj):
        return self._present_master_obj(getattr(obj, "unit", None))


from .models import SalesReturn


class SalesReturnSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(read_only=True)
    account = serializers.PrimaryKeyRelatedField(read_only=True)
    item_name = serializers.PrimaryKeyRelatedField(read_only=True)
    stamp = serializers.PrimaryKeyRelatedField(read_only=True)
    unit = serializers.PrimaryKeyRelatedField(read_only=True)
    shape = serializers.PrimaryKeyRelatedField(read_only=True)
    clarity = serializers.PrimaryKeyRelatedField(read_only=True)

    account_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    item_name_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    stamp_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    unit_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    shape_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    clarity_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = SalesReturn
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "company",
        )

    def create(self, validated_data):
        for fk in ("account_id", "item_name_id", "stamp_id", "unit_id", "shape_id", "clarity_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().create(validated_data)

    def update(self, instance, validated_data):
        for fk in ("account_id", "item_name_id", "stamp_id", "unit_id", "shape_id", "clarity_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().update(instance, validated_data)

from .models import PurchaseDiamond


class PurchaseDiamondSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(read_only=True)
    account = serializers.PrimaryKeyRelatedField(read_only=True)
    item_name = serializers.PrimaryKeyRelatedField(read_only=True)
    shape = serializers.PrimaryKeyRelatedField(read_only=True)
    size = serializers.PrimaryKeyRelatedField(read_only=True)
    colour = serializers.PrimaryKeyRelatedField(read_only=True)
    clarity = serializers.PrimaryKeyRelatedField(read_only=True)
    lab = serializers.PrimaryKeyRelatedField(read_only=True)

    account_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    item_name_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    shape_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    size_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    colour_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    clarity_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    lab_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = PurchaseDiamond
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "company",
        )

    def create(self, validated_data):
        for fk in ("account_id", "item_name_id", "shape_id", "size_id", "colour_id", "clarity_id", "lab_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().create(validated_data)

    def update(self, instance, validated_data):
        for fk in ("account_id", "item_name_id", "shape_id", "size_id", "colour_id", "clarity_id", "lab_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().update(instance, validated_data)


from .models import PurchaseM


class PurchaseMSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(read_only=True)
    account = serializers.PrimaryKeyRelatedField(read_only=True)
    item_name = serializers.PrimaryKeyRelatedField(read_only=True)
    stamp = serializers.PrimaryKeyRelatedField(read_only=True)
    unit = serializers.PrimaryKeyRelatedField(read_only=True)

    account_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    item_name_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    stamp_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    unit_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = PurchaseM
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "company",
        )

    def create(self, validated_data):
        for fk in ("account_id", "item_name_id", "stamp_id", "unit_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().create(validated_data)

    def update(self, instance, validated_data):
        for fk in ("account_id", "item_name_id", "stamp_id", "unit_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().update(instance, validated_data)


from .models import PurchaseTagwiseM


class PurchaseTagwiseMSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(read_only=True)
    account = serializers.PrimaryKeyRelatedField(read_only=True)
    item_name = serializers.PrimaryKeyRelatedField(read_only=True)
    stamp = serializers.PrimaryKeyRelatedField(read_only=True)
    unit = serializers.PrimaryKeyRelatedField(read_only=True)

    account_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    item_name_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    stamp_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    unit_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = PurchaseTagwiseM
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "company",
        )

    def create(self, validated_data):
        for fk in ("account_id", "item_name_id", "stamp_id", "unit_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().create(validated_data)

    def update(self, instance, validated_data):
        for fk in ("account_id", "item_name_id", "stamp_id", "unit_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().update(instance, validated_data)


from .models import Repair


class RepairSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(read_only=True)
    account = serializers.PrimaryKeyRelatedField(read_only=True)
    item_name = serializers.PrimaryKeyRelatedField(read_only=True)
    stamp = serializers.PrimaryKeyRelatedField(read_only=True)

    account_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    item_name_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    stamp_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = Repair
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "company",
        )

    def create(self, validated_data):
        for fk in ("account_id", "item_name_id", "stamp_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().create(validated_data)

    def update(self, instance, validated_data):
        for fk in ("account_id", "item_name_id", "stamp_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().update(instance, validated_data)


from .models import PaymentEntry


class PaymentEntrySerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(read_only=True)
    # Present account/party/sub_account as small objects so frontend can show human-readable names
    account = serializers.SerializerMethodField(read_only=True)
    party = serializers.SerializerMethodField(read_only=True)
    sub_account = serializers.SerializerMethodField(read_only=True)

    account_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    party_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    sub_account_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = PaymentEntry
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "company",
        )

    def create(self, validated_data):
        for fk in ("account_id", "party_id", "sub_account_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().create(validated_data)

    def update(self, instance, validated_data):
        for fk in ("account_id", "party_id", "sub_account_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().update(instance, validated_data)

    def _present_account_obj(self, acct):
        if acct is None:
            return None
        try:
            acct_id = getattr(acct, "id", None) or acct
            name = getattr(acct, "account_name", None) or getattr(acct, "name", None) or getattr(acct, "sub_account_name", None)
            return {"id": str(acct_id), "name": name}
        except Exception:
            return {"id": str(acct), "name": None}

    def get_account(self, obj):
        return self._present_account_obj(getattr(obj, "account", None))

    def get_party(self, obj):
        return self._present_account_obj(getattr(obj, "party", None))

    def get_sub_account(self, obj):
        return self._present_account_obj(getattr(obj, "sub_account", None))


from .models import JournalEntry


class JournalEntrySerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(read_only=True)
    account = serializers.SerializerMethodField(read_only=True)
    party = serializers.SerializerMethodField(read_only=True)
    sub_account = serializers.SerializerMethodField(read_only=True)

    account_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    party_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)
    sub_account_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = JournalEntry
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "company",
        )

    def create(self, validated_data):
        for fk in ("account_id", "party_id", "sub_account_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().create(validated_data)

    def update(self, instance, validated_data):
        for fk in ("account_id", "party_id", "sub_account_id"):
            val = validated_data.pop(fk, None)
            if val is not None:
                validated_data[fk] = val
        return super().update(instance, validated_data)

    def _present_account_obj(self, acct):
        if acct is None:
            return None
        try:
            acct_id = getattr(acct, "id", None) or acct
            name = getattr(acct, "account_name", None) or getattr(acct, "name", None) or getattr(acct, "sub_account_name", None)
            return {"id": str(acct_id), "name": name}
        except Exception:
            return {"id": str(acct), "name": None}

    def get_account(self, obj):
        return self._present_account_obj(getattr(obj, "account", None))

    def get_party(self, obj):
        return self._present_account_obj(getattr(obj, "party", None))

    def get_sub_account(self, obj):
        return self._present_account_obj(getattr(obj, "sub_account", None))


from .models import Receipt


class ReceiptSerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(read_only=True)
    # present party_name as small object
    party_name = serializers.SerializerMethodField(read_only=True)

    party_name_id = serializers.UUIDField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = Receipt
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
            "company",
        )

    def create(self, validated_data):
        # map party_name write alias
        val = validated_data.pop("party_name_id", None)
        if val is not None:
            validated_data["party_name_id"] = val
        return super().create(validated_data)

    def update(self, instance, validated_data):
        val = validated_data.pop("party_name_id", None)
        if val is not None:
            validated_data["party_name_id"] = val
        return super().update(instance, validated_data)

    def _present_account_obj(self, acct):
        if acct is None:
            return None
        try:
            acct_id = getattr(acct, "id", None) or acct
            name = getattr(acct, "account_name", None) or getattr(acct, "name", None) or getattr(acct, "display_name", None)
            return {"id": str(acct_id), "name": name}
        except Exception:
            return {"id": str(acct), "name": None}

    def get_party_name(self, obj):
        return self._present_account_obj(getattr(obj, "party_name", None))
