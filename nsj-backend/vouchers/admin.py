from django.contrib import admin
from .models import Voucher, Sale

from .models import ApprovalLooseM


@admin.register(Voucher)
class VoucherAdmin(admin.ModelAdmin):
    list_display = ("bill_no", "account", "date", "advance_payment_received", "created_at")
    search_fields = ("bill_no", "item_name", "job_no")
    list_filter = ("base_metal",)


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("order_no", "item_name", "account", "created_at")
    search_fields = ("order_no", "item_name", "tag_no")
    list_filter = ("item_name", "unit")


@admin.register(ApprovalLooseM)
class ApprovalLooseMAdmin(admin.ModelAdmin):
    list_display = ("order_number", "account", "item_name", "piece", "created_at")
    search_fields = ("order_number", "item_name__name", "account__account_name")
    list_filter = ("unit", "stamp")


from .models import ApprovalTagM


@admin.register(ApprovalTagM)
class ApprovalTagMAdmin(admin.ModelAdmin):
    list_display = ("order_number", "item_name", "piece", "created_at")
    search_fields = ("order_number", "item_name__name", "design")
    list_filter = ("unit", "stamp")


from .models import PurAndApprovalM


@admin.register(PurAndApprovalM)
class PurAndApprovalMAdmin(admin.ModelAdmin):
    list_display = ("order_no", "tag_no", "account", "item_name", "piece", "created_at")
    search_fields = ("order_no", "tag_no", "item_name__name", "account__account_name")
    list_filter = ("unit", "shape")


from .models import PurchaseDiamond
from .models import Archives
from .models import PurchaseM, PurchaseTagwiseM
from .models import Repair
from .models import PaymentEntry, JournalEntry
from .models import PurReturn, SalesReturn
from .models import Receive
from .models import Receipt


@admin.register(PurchaseDiamond)
class PurchaseDiamondAdmin(admin.ModelAdmin):
    list_display = ("batch", "account", "item_name", "piece", "wt", "created_at")
    search_fields = ("batch", "item_name__name", "account__account_name")
    list_filter = ("shape", "size", "colour", "clarity")


@admin.register(Archives)
class ArchivesAdmin(admin.ModelAdmin):
    list_display = ("bill_no", "account", "date", "advance_payment_received", "created_at")
    search_fields = ("bill_no", "item_name", "job_no")
    list_filter = ("base_metal",)


@admin.register(PurchaseM)
class PurchaseMAdmin(admin.ModelAdmin):
    list_display = ("order_no", "tag_no", "account", "item_name", "piece", "created_at")
    search_fields = ("order_no", "tag_no", "item_name__name", "account__account_name")
    list_filter = ("unit", "stamp")


@admin.register(PurchaseTagwiseM)
class PurchaseTagwiseMAdmin(admin.ModelAdmin):
    list_display = ("order_no", "account", "item_name", "piece", "created_at")
    search_fields = ("order_no", "item_name__name", "supplier_name")
    list_filter = ("unit", "stamp")


@admin.register(PurReturn)
class PurReturnAdmin(admin.ModelAdmin):
    list_display = ("order_no", "tag_no", "account", "item_name", "piece", "created_at")
    search_fields = ("order_no", "tag_no", "item_name__name", "account__account_name")
    list_filter = ("unit", "shape")


@admin.register(SalesReturn)
class SalesReturnAdmin(admin.ModelAdmin):
    list_display = ("order_no", "tag_no", "account", "item_name", "piece", "created_at")
    search_fields = ("order_no", "tag_no", "item_name__name", "account__account_name")
    list_filter = ("unit", "shape")


@admin.register(Repair)
class RepairAdmin(admin.ModelAdmin):
    list_display = ("tag_no", "account", "item_name", "piece", "total", "created_at")
    search_fields = ("tag_no", "item_name__name", "account__account_name")
    list_filter = ("stamp",)


@admin.register(PaymentEntry)
class PaymentEntryAdmin(admin.ModelAdmin):
    list_display = ("id", "account", "party", "date", "dr", "cr", "total", "created_at")
    search_fields = ("narration", "account__account_name", "party__account_name")
    list_filter = ("type",)


@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ("id", "account", "party", "date", "dr", "cr", "total", "created_at")
    search_fields = ("narration", "account__account_name", "party__account_name")
    list_filter = ("type",)


@admin.register(Receive)
class ReceiveAdmin(admin.ModelAdmin):
    list_display = ("tag_no", "account", "date", "pc", "net_wt", "rate", "total", "created_at")
    search_fields = ("tag_no", "item_name__name", "account__account_name")
    list_filter = ("unit", "stamp")


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = ("id", "party_name", "date", "type", "dr", "cr", "balance", "created_at")
    search_fields = ("party_name__account_name", "party_name__name", "narration")
    list_filter = ("type",)
    
    def changelist_view(self, request, extra_context=None):
        """Show a friendly message instead of a Django crash when the DB table is missing.

        This avoids the raw OperationalError page in the admin UI if the repository
        contains the migration file but migrations haven't been applied yet.
        """
        from django.db.utils import OperationalError
        from django.http import HttpResponse

        try:
            return super().changelist_view(request, extra_context=extra_context)
        except OperationalError:
            return HttpResponse(
                "<h2>Receipt table not available</h2><p>Please run <code>python manage.py migrate vouchers</code> to create the table.</p>",
                status=500,
            )
