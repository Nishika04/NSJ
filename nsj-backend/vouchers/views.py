import json
from typing import Iterable, Optional

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db.models import Q

from .models import Voucher, Sale, PurReturn, SalesReturn
from .models import Archives
from .models import PurchaseDiamond
from .serializers import VoucherSerializer, SaleSerializer, PurReturnSerializer, SalesReturnSerializer
from .serializers import ArchivesSerializer
from .serializers import PurchaseDiamondSerializer
from .serializers import PurchaseMSerializer, PurchaseTagwiseMSerializer
from .models import ApprovalLooseM
from .serializers import ApprovalLooseMSerializer
from .models import ApprovalTagM
from .serializers import ApprovalTagMSerializer
from .models import PurAndApprovalM
from .serializers import PurAndApprovalMSerializer
from .models import Repair
from .serializers import RepairSerializer
from .serializers import PaymentEntrySerializer, JournalEntrySerializer
from django.utils import timezone
from datetime import timedelta
from core.models import SeriesMaster, StampMaster, BaseMetalMaster
from django.db.models import Sum
from accounts.models import Account, SubAccount
from django.db.utils import OperationalError
from core.models import ItemNameMaster, ClarityMaster, ShapeMaster, UnitMaster, SizeMaster, ColourMaster, LabMaster
from openpyxl import Workbook
from django.utils.text import slugify
import decimal
import uuid

# Receive model/serializer
from .models import Receive
from .serializers import ReceiveSerializer

# Receipt model/serializer
from .models import Receipt
from .serializers import ReceiptSerializer


def _base_queryset(user) -> Iterable[Voucher]:
    queryset = Voucher.objects.select_related("company", "account", "created_by", "updated_by").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none()
    return queryset


def _parse_json(body: bytes) -> Optional[dict]:
    try:
        return json.loads(body.decode("utf-8")) if body else {}
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


def _flatten_dict(d: dict, parent_key: str = "", sep: str = ".") -> dict:
    items = {}
    for k, v in (d or {}).items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            # collapse simple fk dicts to name
            if "name" in v and len(v.keys()) <= 4:
                items[new_key] = v.get("name")
            else:
                items.update(_flatten_dict(v, new_key, sep=sep))
        else:
            items[new_key] = v
    return items


def _excel_safe_value(v):
    if v is None:
        return ""
    if isinstance(v, uuid.UUID):
        return str(v)
    if isinstance(v, decimal.Decimal):
        try:
            return float(v)
        except Exception:
            return str(v)
    if isinstance(v, (list, tuple)):
        try:
            return json.dumps(v)
        except Exception:
            return str(v)
    if isinstance(v, dict):
        if "name" in v:
            return v.get("name")
        try:
            return json.dumps(v)
        except Exception:
            return str(v)
    if isinstance(v, bytes):
        try:
            return v.decode("utf-8")
        except Exception:
            return repr(v)
    if isinstance(v, (str, int, float, bool)):
        return v
    return str(v)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def vouchers_collection_view(request):
    user = request.user
    queryset = _base_queryset(user)

    if request.method == "GET":
        status = request.GET.get("status")
        if status:
            queryset = queryset.filter(status=status)

        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(Q(bill_no__icontains=search) | Q(item_name__icontains=search))

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        results = [VoucherSerializer(v, context={"request": request}).data for v in queryset[start:end]]

        payload = {
            "count": total,
            "next": None,
            "previous": None,
            "results": results,
        }
        return JsonResponse(payload, status=200)

    # Accept either application/json or multipart/form-data
    if request.content_type and "multipart" in request.content_type:
        # request.POST is a QueryDict; convert lists to single values where applicable
        try:
            raw = {k: v[0] if isinstance(v, (list, tuple)) and len(v) == 1 else v for k, v in request.POST.lists()}
        except Exception:
            raw = dict(request.POST)

        # Try to parse JSON-encoded fields (common when frontend stringifies some objects)
        for k, v in list(raw.items()):
            if isinstance(v, str) and (v.startswith("{") or v.startswith("[")):
                try:
                    raw[k] = json.loads(v)
                except Exception:
                    pass

        payload = raw
        # include uploaded file object so serializer can accept it
        if request.FILES.get("upload_file"):
            payload["upload_file"] = request.FILES.get("upload_file")
    else:
        payload = _parse_json(request.body)
        if payload is None:
            return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Normalize FK aliases
    if isinstance(payload.get("account"), dict):
        payload["account"] = payload["account"].get("id") or payload["account"].get("pk")

    # Ensure the request user has a company assigned; we set company on save.
    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = VoucherSerializer(data=payload)
    # Route to Archives when advance_payment_received == "NO"
    advance_val = payload.get("advance_payment_received")
    if isinstance(advance_val, str) and advance_val.upper() == "NO":
        # create archive record instead of active order
        archive_serializer = ArchivesSerializer(data=payload)
        if archive_serializer.is_valid():
            archive = archive_serializer.save(company=company, created_by=user)
            return JsonResponse({"message": "Record archived for review", "result": ArchivesSerializer(archive, context={"request": request}).data}, status=201)
        return JsonResponse({"errors": archive_serializer.errors}, status=400)

    if serializer.is_valid():
        voucher = serializer.save(company=company, created_by=user)
        return JsonResponse({"message": "Order successfully created", "result": VoucherSerializer(voucher, context={"request": request}).data}, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def sales_return_collection_view(request):
    """List or create SalesReturn entries for the current user's company."""
    user = request.user
    queryset = SalesReturn.objects.select_related("company", "account", "item_name", "stamp", "unit", "shape", "clarity", "created_by", "updated_by").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none()

    if request.method == "GET":
        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(Q(order_no__icontains=search) | Q(remark__icontains=search) | Q(tag_no__icontains=search))

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        results = [SalesReturnSerializer(v).data for v in queryset[start:end]]

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Map incoming FK aliases to write-only *_id fields
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    if isinstance(payload.get("shape"), dict):
        payload["shape_id"] = payload["shape"].get("id") or payload["shape"].get("pk")
    elif payload.get("shape"):
        payload["shape_id"] = payload.get("shape")

    if isinstance(payload.get("clarity"), dict):
        payload["clarity_id"] = payload["clarity"].get("id") or payload["clarity"].get("pk")
    elif payload.get("clarity"):
        payload["clarity_id"] = payload.get("clarity")

    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = SalesReturnSerializer(data=payload)
    if serializer.is_valid():
        obj = serializer.save(company=company, created_by=user)
        return JsonResponse(SalesReturnSerializer(obj).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@login_required
@require_http_methods(["GET"])
def sales_return_overview_view(request):
    """Return aggregates and recent entries for Sales.Return overview page."""
    user = request.user
    qs = SalesReturn.objects.select_related("company", "account").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        qs = qs.filter(company_id=user.company_id)
    else:
        qs = qs.none()

    total_count = qs.count()
    total_piece = 0
    total_value = 0
    for rec in qs.values("net_wt", "rate", "piece"):
        nw = rec.get("net_wt") or 0
        rt = rec.get("rate") or 0
        pc = rec.get("piece") or 0
        try:
            total_piece += int(pc)
        except Exception:
            try:
                total_piece += int(float(pc))
            except Exception:
                pass
        try:
            total_value += float(rt) * float(nw)
        except Exception:
            pass

    recent_qs = qs[:5]
    recent = [SalesReturnSerializer(r).data for r in recent_qs]

    payload = {
        "total_count": total_count,
        "total_piece": total_piece,
        "total_value": total_value,
        "recent": recent,
    }
    return JsonResponse(payload, status=200)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def sales_return_detail_view(request, pk):
    user = request.user
    try:
        obj = SalesReturn.objects.select_related("company", "account", "item_name", "stamp", "unit", "shape", "clarity", "created_by", "updated_by").get(pk=pk)
    except SalesReturn.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    if getattr(user, "company_id", None) and obj.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(SalesReturnSerializer(obj).data, status=200)

    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Normalize FK aliases
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    if isinstance(payload.get("shape"), dict):
        payload["shape_id"] = payload["shape"].get("id") or payload["shape"].get("pk")
    elif payload.get("shape"):
        payload["shape_id"] = payload.get("shape")

    if isinstance(payload.get("clarity"), dict):
        payload["clarity_id"] = payload["clarity"].get("id") or payload["clarity"].get("pk")
    elif payload.get("clarity"):
        payload["clarity_id"] = payload.get("clarity")

    serializer = SalesReturnSerializer(obj, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(SalesReturnSerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def voucher_detail_view(request, pk):
    user = request.user
    queryset = _base_queryset(user)
    try:
        voucher = queryset.get(pk=pk)
    except Voucher.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(VoucherSerializer(voucher, context={"request": request}).data, status=200)

    if request.method == "PATCH":
        # Accept multipart/form-data for PATCH as well (file updates)
        if request.content_type and "multipart" in request.content_type:
            try:
                raw = {k: v[0] if isinstance(v, (list, tuple)) and len(v) == 1 else v for k, v in request.POST.lists()}
            except Exception:
                raw = dict(request.POST)

            for k, v in list(raw.items()):
                if isinstance(v, str) and (v.startswith("{") or v.startswith("[")):
                    try:
                        raw[k] = json.loads(v)
                    except Exception:
                        pass

            payload = raw
            if request.FILES.get("upload_file"):
                payload["upload_file"] = request.FILES.get("upload_file")
        else:
            payload = _parse_json(request.body)
            if payload is None:
                return JsonResponse({"detail": "Invalid JSON"}, status=400)

        if isinstance(payload.get("account"), dict):
            payload["account"] = payload["account"].get("id") or payload["account"].get("pk")

        serializer = VoucherSerializer(voucher, data=payload, partial=True)
        if serializer.is_valid():
            updated = serializer.save()
            return JsonResponse(VoucherSerializer(updated, context={"request": request}).data, status=200)

        return JsonResponse({"errors": serializer.errors}, status=400)

    if request.method == "DELETE":
        voucher.delete()
        return HttpResponse(status=204)


@login_required
@require_http_methods(["GET"])
def voucher_export_view(request, pk):
    """Export a full voucher/order as an Excel file (field | value)."""
    user = request.user
    queryset = _base_queryset(user)
    try:
        voucher = queryset.get(pk=pk)
    except Voucher.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    data = VoucherSerializer(voucher, context={"request": request}).data

    wb = Workbook()
    ws = wb.active
    ws.title = "Order Details"
    row = 1
    def w(label, value):
        nonlocal row
        ws.cell(row=row, column=1, value=label)
        ws.cell(row=row, column=2, value=value if value is not None else "")
        row += 1

    # Pick common voucher fields; serializer contains all saved fields
    w("Order Number", data.get("bill_no") or data.get("voucher_number"))
    w("Date", data.get("date"))
    w("Item Name", (data.get("item_name") or {}).get("name") if isinstance(data.get("item_name"), dict) else data.get("item_name"))
    w("Account", (data.get("account") or {}).get("name") if isinstance(data.get("account"), dict) else data.get("account"))
    # include a selection of numeric/text fields if present
    for key in ("rate", "gross_wt", "net_wt", "unit", "tunch", "remark", "amount", "advance_payment_received"):
        val = data.get(key)
        if isinstance(val, dict) and "name" in val:
            val = val.get("name")
        w(key.replace("_", " ").title(), val)

    # footer
    from datetime import datetime
    row += 1
    ws.cell(row=row, column=1, value="Exported On")
    ws.cell(row=row, column=2, value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    safe_name = slugify((data.get("bill_no") or data.get("voucher_number") or "order"))[:30]
    filename = f"Order_{safe_name}_Details.xlsx"
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


@login_required
@require_http_methods(["GET"])
def vouchers_export_all_view(request):
    """Export all vouchers/orders for the user's company as an Excel file."""
    try:
        user = request.user
        queryset = _base_queryset(user)
        vouchers = list(queryset)

        rows = []
        for v in vouchers:
            data = VoucherSerializer(v, context={"request": request}).data
            # prefer human-readable account/item names
            if isinstance(data.get("account"), dict) and data.get("account").get("name"):
                data["account"] = data.get("account").get("name")
            if isinstance(data.get("item_name"), dict) and data.get("item_name").get("name"):
                data["item_name"] = data.get("item_name").get("name")
            rows.append(_flatten_dict(data))

        cols = []
        seen = set()
        for r in rows:
            for k in r.keys():
                if k not in seen:
                    cols.append(k)
                    seen.add(k)

        wb = Workbook()
        ws = wb.active
        ws.title = "Orders"

        for c_idx, col in enumerate(cols, start=1):
            header = col.replace(".", " ").replace("_", " ").title()
            ws.cell(row=1, column=c_idx, value=header)

        for r_idx, r in enumerate(rows, start=2):
            for c_idx, col in enumerate(cols, start=1):
                raw_val = r.get(col, "")
                val = _excel_safe_value(raw_val)
                ws.cell(row=r_idx, column=c_idx, value=val)

        from openpyxl.utils import get_column_letter
        for i, col in enumerate(cols, start=1):
            letter = get_column_letter(i)
            maxlen = len(col)
            for cell in ws[letter]:
                if cell.value is not None:
                    maxlen = max(maxlen, len(str(cell.value)))
            ws.column_dimensions[letter].width = min(100, max(10, maxlen + 2))

        from datetime import datetime
        footer_row = len(rows) + 3
        ws.cell(row=footer_row, column=1, value="Exported On")
        ws.cell(row=footer_row, column=2, value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

        filename = "orders_data.xlsx"
        response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        wb.save(response)
        return response
    except Exception as exc:
        import traceback
        tb = traceback.format_exc()
        return JsonResponse({"detail": str(exc), "trace": tb}, status=500)

    # Accept multipart/form-data for PATCH as well (file updates)
    if request.content_type and "multipart" in request.content_type:
        try:
            raw = {k: v[0] if isinstance(v, (list, tuple)) and len(v) == 1 else v for k, v in request.POST.lists()}
        except Exception:
            raw = dict(request.POST)

        for k, v in list(raw.items()):
            if isinstance(v, str) and (v.startswith("{") or v.startswith("[")):
                try:
                    raw[k] = json.loads(v)
                except Exception:
                    pass

        payload = raw
        if request.FILES.get("upload_file"):
            payload["upload_file"] = request.FILES.get("upload_file")
    else:
        payload = _parse_json(request.body)
        if payload is None:
            return JsonResponse({"detail": "Invalid JSON"}, status=400)

    if isinstance(payload.get("account"), dict):
        payload["account"] = payload["account"].get("id") or payload["account"].get("pk")

    serializer = VoucherSerializer(voucher, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
    return JsonResponse(VoucherSerializer(updated, context={"request": request}).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@login_required
@require_http_methods(["GET"])
def voucher_receipt_view(request, pk):
    """Return a compact payload suitable for printing a receipt for the given order.

    Response shape:
    {
      "order": { ...VoucherSerializer fields... },
      "company": { "id": "..", "name": "..", "display_name": "..", "registration_number": "..", "gstin": ".." }
    }
    """
    user = request.user
    queryset = _base_queryset(user)
    try:
        voucher = queryset.get(pk=pk)
    except Voucher.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    company = getattr(user, "company", None) or getattr(voucher, "company", None)

    data = VoucherSerializer(voucher, context={"request": request}).data
    company_data = None
    if company:
        company_data = {
            "id": str(company.id),
            "name": getattr(company, "name", None),
            "display_name": getattr(company, "display_name", None),
            "registration_number": getattr(company, "registration_number", None),
            "gstin": getattr(company, "gstin", None),
        }

    # Prefer a human-readable account object in the order payload so
    # frontend receipt rendering can show the account name instead of a raw UUID.
    try:
        acct = getattr(voucher, "account", None)
        if acct is not None:
            acct_payload = {"id": str(getattr(acct, "id", ""))}
            # Account model uses `account_name`; map it to `name` for frontend compatibility
            acct_name = getattr(acct, "account_name", None) or getattr(acct, "name", None) or getattr(acct, "display_name", None)
            if acct_name:
                acct_payload["name"] = acct_name
            # also include account_no if available (useful fallback)
            acct_no = getattr(acct, "account_no", None)
            if acct_no:
                acct_payload["account_no"] = acct_no
            data["account"] = acct_payload
    except Exception:
        # best-effort: if anything goes wrong, leave serializer data as-is
        pass

    return JsonResponse({"order": data, "company": company_data}, status=200)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def pur_and_approval_collection_view(request):
    """List or create PurAndApprovalM entries for the current user's company."""
    user = request.user
    queryset = PurAndApprovalM.objects.select_related("company", "account", "item_name", "unit", "shape", "created_by", "updated_by").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none()

    if request.method == "GET":
        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(Q(order_no__icontains=search) | Q(remark__icontains=search) | Q(tag_no__icontains=search))

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        results = [PurAndApprovalMSerializer(v).data for v in queryset[start:end]]

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Map incoming FK aliases to write-only *_id fields
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    if isinstance(payload.get("shape"), dict):
        payload["shape_id"] = payload["shape"].get("id") or payload["shape"].get("pk")
    elif payload.get("shape"):
        payload["shape_id"] = payload.get("shape")

    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = PurAndApprovalMSerializer(data=payload)
    if serializer.is_valid():
        obj = serializer.save(company=company, created_by=user)
        return JsonResponse(PurAndApprovalMSerializer(obj).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def pur_and_approval_detail_view(request, pk):
    user = request.user
    try:
        obj = PurAndApprovalM.objects.select_related("company", "account", "item_name", "unit", "shape", "created_by", "updated_by").get(pk=pk)
    except PurAndApprovalM.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    if getattr(user, "company_id", None) and obj.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(PurAndApprovalMSerializer(obj).data, status=200)

    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    if isinstance(payload.get("shape"), dict):
        payload["shape_id"] = payload["shape"].get("id") or payload["shape"].get("pk")
    elif payload.get("shape"):
        payload["shape_id"] = payload.get("shape")

    serializer = PurAndApprovalMSerializer(obj, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(PurAndApprovalMSerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def pur_return_collection_view(request):
    """List or create PurReturn entries for the current user's company."""
    user = request.user
    queryset = PurReturn.objects.select_related("company", "account", "item_name", "stamp", "unit", "shape", "clarity", "created_by", "updated_by").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none()

    if request.method == "GET":
        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(Q(order_no__icontains=search) | Q(remark__icontains=search) | Q(tag_no__icontains=search))

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        results = [PurReturnSerializer(v).data for v in queryset[start:end]]

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Map incoming FK aliases to write-only *_id fields
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    if isinstance(payload.get("shape"), dict):
        payload["shape_id"] = payload["shape"].get("id") or payload["shape"].get("pk")
    elif payload.get("shape"):
        payload["shape_id"] = payload.get("shape")

    if isinstance(payload.get("clarity"), dict):
        payload["clarity_id"] = payload["clarity"].get("id") or payload["clarity"].get("pk")
    elif payload.get("clarity"):
        payload["clarity_id"] = payload.get("clarity")

    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = PurReturnSerializer(data=payload)
    if serializer.is_valid():
        obj = serializer.save(company=company, created_by=user)
        return JsonResponse(PurReturnSerializer(obj).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@login_required
@require_http_methods(["GET"])
def pur_return_overview_view(request):
    """Return aggregates and recent entries for Pur.Return overview page."""
    user = request.user
    qs = PurReturn.objects.select_related("company", "account").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        qs = qs.filter(company_id=user.company_id)
    else:
        qs = qs.none()

    total_count = qs.count()
    # sum piece and estimate total value as sum(rate * net_wt) where available
    total_piece = 0
    total_value = 0
    for rec in qs.values("net_wt", "rate", "piece"):
        nw = rec.get("net_wt") or 0
        rt = rec.get("rate") or 0
        pc = rec.get("piece") or 0
        try:
            # piece is expected to be an integer count
            total_piece += int(pc)
        except Exception:
            try:
                total_piece += int(float(pc))
            except Exception:
                pass
        try:
            total_value += float(rt) * float(nw)
        except Exception:
            pass

    recent_qs = qs[:5]
    recent = [PurReturnSerializer(r).data for r in recent_qs]

    payload = {
        "total_count": total_count,
        "total_piece": total_piece,
        "total_value": total_value,
        "recent": recent,
    }
    return JsonResponse(payload, status=200)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def pur_return_detail_view(request, pk):
    user = request.user
    try:
        obj = PurReturn.objects.select_related("company", "account", "item_name", "stamp", "unit", "shape", "clarity", "created_by", "updated_by").get(pk=pk)
    except PurReturn.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    if getattr(user, "company_id", None) and obj.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(PurReturnSerializer(obj).data, status=200)

    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Normalize FK aliases
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    if isinstance(payload.get("shape"), dict):
        payload["shape_id"] = payload["shape"].get("id") or payload["shape"].get("pk")
    elif payload.get("shape"):
        payload["shape_id"] = payload.get("shape")

    if isinstance(payload.get("clarity"), dict):
        payload["clarity_id"] = payload["clarity"].get("id") or payload["clarity"].get("pk")
    elif payload.get("clarity"):
        payload["clarity_id"] = payload.get("clarity")

    serializer = PurReturnSerializer(obj, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(PurReturnSerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def receive_collection_view(request):
    """List or create Receive entries for the current user's company."""
    user = request.user
    queryset = Receive.objects.select_related("company", "account", "item_name", "stamp", "unit", "created_by", "updated_by").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none()

    if request.method == "GET":
        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(Q(tag_no__icontains=search) | Q(remark__icontains=search) | Q(item_name__icontains=search))

        # support date range filtering
        start_date = request.GET.get("start_date")
        end_date = request.GET.get("end_date")
        if start_date:
            queryset = queryset.filter(date__gte=start_date)
        if end_date:
            queryset = queryset.filter(date__lte=end_date)

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        results = [ReceiveSerializer(v).data for v in queryset[start:end]]

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Map incoming FK aliases to write-only *_id fields
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = ReceiveSerializer(data=payload)
    if serializer.is_valid():
        obj = serializer.save(company=company, created_by=user)
        return JsonResponse(ReceiveSerializer(obj).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@login_required
@require_http_methods(["GET"])
def receive_overview_view(request):
    """Return aggregates and recent entries for Receive overview page."""
    user = request.user
    qs = Receive.objects.select_related("company", "account").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        qs = qs.filter(company_id=user.company_id)
    else:
        qs = qs.none()

    total_count = qs.count()
    total_piece = 0
    total_value = 0
    for rec in qs.values("net_wt", "rate", "pc"):
        nw = rec.get("net_wt") or 0
        rt = rec.get("rate") or 0
        pc = rec.get("pc") or 0
        try:
            total_piece += int(pc)
        except Exception:
            try:
                total_piece += int(float(pc))
            except Exception:
                pass
        try:
            total_value += float(rt) * float(nw)
        except Exception:
            pass

    recent_qs = qs[:5]
    recent = [ReceiveSerializer(r).data for r in recent_qs]

    payload = {
        "total_count": total_count,
        "total_piece": total_piece,
        "total_value": total_value,
        "recent": recent,
    }
    return JsonResponse(payload, status=200)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def receive_detail_view(request, pk):
    user = request.user
    try:
        obj = Receive.objects.select_related("company", "account", "item_name", "stamp", "unit", "created_by", "updated_by").get(pk=pk)
    except Receive.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    if getattr(user, "company_id", None) and obj.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(ReceiveSerializer(obj).data, status=200)

    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Normalize FK aliases
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    serializer = ReceiveSerializer(obj, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(ReceiveSerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def purchase_m_collection_view(request):
    """List or create PurchaseM entries for the current user's company."""
    user = request.user
    qs = None
    try:
        from .models import PurchaseM
    except Exception:
        PurchaseM = None

    queryset = PurchaseM.objects.select_related("company", "account", "item_name", "stamp", "unit", "created_by", "updated_by").order_by("-created_at") if PurchaseM else []
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none() if hasattr(queryset, 'none') else []

    if request.method == "GET":
        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(Q(tag_no__icontains=search) | Q(order_no__icontains=search) | Q(remark__icontains=search))

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count() if hasattr(queryset, 'count') else 0
        start = (page - 1) * page_size
        end = start + page_size
        results = [PurchaseMSerializer(v).data for v in queryset[start:end]] if hasattr(queryset, '__iter__') else []

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Map incoming FK aliases to write-only *_id fields
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = PurchaseMSerializer(data=payload)
    if serializer.is_valid():
        obj = serializer.save(company=company, created_by=user)
        return JsonResponse(PurchaseMSerializer(obj).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def purchase_m_detail_view(request, pk):
    user = request.user
    try:
        from .models import PurchaseM
    except Exception:
        PurchaseM = None

    try:
        obj = PurchaseM.objects.select_related("company", "account", "item_name", "stamp", "unit", "created_by", "updated_by").get(pk=pk)
    except Exception:
        return JsonResponse({"detail": "Not found"}, status=404)

    if getattr(user, "company_id", None) and obj.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(PurchaseMSerializer(obj).data, status=200)

    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    serializer = PurchaseMSerializer(obj, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(PurchaseMSerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def purchase_tagwise_collection_view(request):
    """List or create PurchaseTagwiseM entries for the current user's company."""
    user = request.user
    try:
        from .models import PurchaseTagwiseM
    except Exception:
        PurchaseTagwiseM = None

    queryset = PurchaseTagwiseM.objects.select_related("company", "account", "item_name", "stamp", "unit", "created_by", "updated_by").order_by("-created_at") if PurchaseTagwiseM else []
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none() if hasattr(queryset, 'none') else []

    if request.method == "GET":
        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(Q(order_no__icontains=search) | Q(remark__icontains=search) | Q(design__icontains=search))

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count() if hasattr(queryset, 'count') else 0
        start = (page - 1) * page_size
        end = start + page_size
        results = [PurchaseTagwiseMSerializer(v).data for v in queryset[start:end]] if hasattr(queryset, '__iter__') else []

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = PurchaseTagwiseMSerializer(data=payload)
    if serializer.is_valid():
        obj = serializer.save(company=company, created_by=user)
        return JsonResponse(PurchaseTagwiseMSerializer(obj).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def purchase_tagwise_detail_view(request, pk):
    user = request.user
    try:
        from .models import PurchaseTagwiseM
    except Exception:
        PurchaseTagwiseM = None

    try:
        obj = PurchaseTagwiseM.objects.select_related("company", "account", "item_name", "stamp", "unit", "created_by", "updated_by").get(pk=pk)
    except Exception:
        return JsonResponse({"detail": "Not found"}, status=404)

    if getattr(user, "company_id", None) and obj.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(PurchaseTagwiseMSerializer(obj).data, status=200)

    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    serializer = PurchaseTagwiseMSerializer(obj, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(PurchaseTagwiseMSerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def purchase_diamond_collection_view(request):
    """List or create PurchaseDiamond entries for the current user's company."""
    user = request.user
    queryset = PurchaseDiamond.objects.select_related("company", "account", "item_name", "shape", "size", "colour", "clarity", "lab", "created_by", "updated_by").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none()

    if request.method == "GET":
        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(Q(batch__icontains=search) | Q(remark__icontains=search) | Q(item_name__icontains=search))

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        results = [PurchaseDiamondSerializer(v).data for v in queryset[start:end]]

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Map incoming FK aliases to write-only *_id fields
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("shape"), dict):
        payload["shape_id"] = payload["shape"].get("id") or payload["shape"].get("pk")
    elif payload.get("shape"):
        payload["shape_id"] = payload.get("shape")

    if isinstance(payload.get("size"), dict):
        payload["size_id"] = payload["size"].get("id") or payload["size"].get("pk")
    elif payload.get("size"):
        payload["size_id"] = payload.get("size")

    if isinstance(payload.get("colour"), dict):
        payload["colour_id"] = payload["colour"].get("id") or payload["colour"].get("pk")
    elif payload.get("colour"):
        payload["colour_id"] = payload.get("colour")

    if isinstance(payload.get("clarity"), dict):
        payload["clarity_id"] = payload["clarity"].get("id") or payload["clarity"].get("pk")
    elif payload.get("clarity"):
        payload["clarity_id"] = payload.get("clarity")

    if isinstance(payload.get("lab"), dict):
        payload["lab_id"] = payload["lab"].get("id") or payload["lab"].get("pk")
    elif payload.get("lab"):
        payload["lab_id"] = payload.get("lab")

    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = PurchaseDiamondSerializer(data=payload)
    if serializer.is_valid():
        obj = serializer.save(company=company, created_by=user)
        return JsonResponse(PurchaseDiamondSerializer(obj).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def purchase_diamond_detail_view(request, pk):
    user = request.user
    try:
        obj = PurchaseDiamond.objects.select_related("company", "account", "item_name", "shape", "size", "colour", "clarity", "lab", "created_by", "updated_by").get(pk=pk)
    except PurchaseDiamond.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    if getattr(user, "company_id", None) and obj.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(PurchaseDiamondSerializer(obj).data, status=200)

        return JsonResponse(PurchaseDiamondSerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def sales_collection_view(request):
    user = request.user
    queryset = Sale.objects.select_related("company", "account", "created_by", "updated_by").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none()

    if request.method == "GET":
        # simple list with optional search
        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(Q(order_no__icontains=search) | Q(item_name__icontains=search))

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        results = [SaleSerializer(s).data for s in queryset[start:end]]

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    payload = _parse_json(request.body)
    if payload is None:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    if isinstance(payload.get("account"), dict):
        payload["account"] = payload["account"].get("id") or payload["account"].get("pk")

    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = SaleSerializer(data=payload)
    if serializer.is_valid():
        sale = serializer.save(company=company, created_by=user)
        return JsonResponse(SaleSerializer(sale).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def sale_detail_view(request, pk):
    user = request.user
    queryset = Sale.objects.select_related("company", "account", "created_by", "updated_by").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none()

    try:
        sale = queryset.get(pk=pk)
    except Sale.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(SaleSerializer(sale).data, status=200)


@login_required
@require_http_methods(["GET"])
def sale_export_view(request, pk):
    """Export a single sale record as an Excel (.xlsx) file."""
    user = request.user
    queryset = Sale.objects.select_related("company", "account").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none()

    try:
        sale = queryset.get(pk=pk)
    except Sale.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    data = SaleSerializer(sale).data

    wb = Workbook()
    ws = wb.active
    ws.title = "Sale Details"
    row = 1
    def w(label, value):
        nonlocal row
        ws.cell(row=row, column=1, value=label)
        ws.cell(row=row, column=2, value=value if value is not None else "")
        row += 1

    w("Invoice/Tag No", data.get("tag_no") or data.get("order_no") or data.get("bill_no"))
    w("Date", data.get("date"))
    w("Item Name", data.get("item_name"))
    w("Order No", data.get("order_no"))
    w("Unit", data.get("unit"))
    w("Net Wt", data.get("net_wt"))
    w("Amount", data.get("amount"))
    w("Remarks", data.get("remark"))

    from datetime import datetime
    row += 1
    ws.cell(row=row, column=1, value="Exported On")
    ws.cell(row=row, column=2, value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    safe_name = slugify((data.get("tag_no") or data.get("order_no") or "sale"))[:30]
    filename = f"Sale_{safe_name}_Details.xlsx"
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response



@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def repair_collection_view(request):
    """List or create Repair entries for the current user's company."""
    user = request.user
    try:
        from .models import Repair
    except Exception:
        Repair = None

    queryset = Repair.objects.select_related("company", "account", "item_name", "stamp", "created_by", "updated_by").order_by("-created_at") if Repair else []
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none() if hasattr(queryset, 'none') else []

    if request.method == "GET":
        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(Q(tag_no__icontains=search) | Q(remark__icontains=search) | Q(item_name__icontains=search))

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count() if hasattr(queryset, 'count') else 0
        start = (page - 1) * page_size
        end = start + page_size
        results = [RepairSerializer(v).data for v in queryset[start:end]] if hasattr(queryset, '__iter__') else []

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Map incoming FK aliases to write-only *_id fields
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = RepairSerializer(data=payload)
    if serializer.is_valid():
        obj = serializer.save(company=company, created_by=user)
        return JsonResponse(RepairSerializer(obj).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)



@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def payment_collection_view(request):
    """List or create PaymentEntry records for the current user's company."""
    user = request.user
    try:
        from .models import PaymentEntry
    except Exception:
        PaymentEntry = None

    queryset = PaymentEntry.objects.select_related("company", "account", "party", "sub_account", "created_by", "updated_by").order_by("-created_at") if PaymentEntry else []
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none() if hasattr(queryset, 'none') else []

    if request.method == "GET":
        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(Q(narration__icontains=search))

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count() if hasattr(queryset, 'count') else 0
        start = (page - 1) * page_size
        end = start + page_size
        results = [PaymentEntrySerializer(v).data for v in queryset[start:end]] if hasattr(queryset, '__iter__') else []

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Map incoming FK aliases -> write-only *_id fields
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("party"), dict):
        payload["party_id"] = payload["party"].get("id") or payload["party"].get("pk")
    elif payload.get("party"):
        payload["party_id"] = payload.get("party")

    if isinstance(payload.get("sub_account"), dict):
        payload["sub_account_id"] = payload["sub_account"].get("id") or payload["sub_account"].get("pk")
    elif payload.get("sub_account"):
        payload["sub_account_id"] = payload.get("sub_account")

    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = PaymentEntrySerializer(data=payload)
    if serializer.is_valid():
        obj = serializer.save(company=company, created_by=user)
        return JsonResponse(PaymentEntrySerializer(obj).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)



@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def payment_detail_view(request, pk):
    user = request.user
    try:
        from .models import PaymentEntry
    except Exception:
        PaymentEntry = None

    try:
        obj = PaymentEntry.objects.select_related("company", "account", "party", "sub_account", "created_by", "updated_by").get(pk=pk)
    except Exception:
        return JsonResponse({"detail": "Not found"}, status=404)

    if getattr(user, "company_id", None) and obj.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(PaymentEntrySerializer(obj).data, status=200)

    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("party"), dict):
        payload["party_id"] = payload["party"].get("id") or payload["party"].get("pk")
    elif payload.get("party"):
        payload["party_id"] = payload.get("party")

    if isinstance(payload.get("sub_account"), dict):
        payload["sub_account_id"] = payload["sub_account"].get("id") or payload["sub_account"].get("pk")
    elif payload.get("sub_account"):
        payload["sub_account_id"] = payload.get("sub_account")

    serializer = PaymentEntrySerializer(obj, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(PaymentEntrySerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def journal_collection_view(request):
    """List or create JournalEntry records for the current user's company."""
    user = request.user
    try:
        from .models import JournalEntry
    except Exception:
        JournalEntry = None

    queryset = JournalEntry.objects.select_related("company", "account", "party", "sub_account", "created_by", "updated_by").order_by("-created_at") if JournalEntry else []
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none() if hasattr(queryset, 'none') else []

    if request.method == "GET":
        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(Q(narration__icontains=search))

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count() if hasattr(queryset, 'count') else 0
        start = (page - 1) * page_size
        end = start + page_size
        results = [JournalEntrySerializer(v).data for v in queryset[start:end]] if hasattr(queryset, '__iter__') else []

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Map incoming FK aliases -> write-only *_id fields
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("party"), dict):
        payload["party_id"] = payload["party"].get("id") or payload["party"].get("pk")
    elif payload.get("party"):
        payload["party_id"] = payload.get("party")

    if isinstance(payload.get("sub_account"), dict):
        payload["sub_account_id"] = payload["sub_account"].get("id") or payload["sub_account"].get("pk")
    elif payload.get("sub_account"):
        payload["sub_account_id"] = payload.get("sub_account")

    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = JournalEntrySerializer(data=payload)
    if serializer.is_valid():
        obj = serializer.save(company=company, created_by=user)
        return JsonResponse(JournalEntrySerializer(obj).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def journal_detail_view(request, pk):
    user = request.user
    try:
        from .models import JournalEntry
    except Exception:
        JournalEntry = None

    try:
        obj = JournalEntry.objects.select_related("company", "account", "party", "sub_account", "created_by", "updated_by").get(pk=pk)
    except Exception:
        return JsonResponse({"detail": "Not found"}, status=404)

    if getattr(user, "company_id", None) and obj.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(JournalEntrySerializer(obj).data, status=200)

    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("party"), dict):
        payload["party_id"] = payload["party"].get("id") or payload["party"].get("pk")
    elif payload.get("party"):
        payload["party_id"] = payload.get("party")

    if isinstance(payload.get("sub_account"), dict):
        payload["sub_account_id"] = payload["sub_account"].get("id") or payload["sub_account"].get("pk")
    elif payload.get("sub_account"):
        payload["sub_account_id"] = payload.get("sub_account")

    serializer = JournalEntrySerializer(obj, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(JournalEntrySerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def receipt_collection_view(request):
    """List or create Receipt entries for the current user's company."""
    user = request.user
    try:
        queryset = Receipt.objects.select_related("company", "party_name", "created_by", "updated_by").order_by("-created_at")
        if user.is_authenticated and getattr(user, "company_id", None):
            queryset = queryset.filter(company_id=user.company_id)
        else:
            queryset = queryset.none()
    except Exception as exc:
        # Likely migrations have not been applied yet or model/table missing.
        return JsonResponse({"detail": "Receipt model unavailable. Please run makemigrations and migrate for the vouchers app."}, status=500)

    if request.method == "GET":
        search = request.GET.get("search")
        if search:
            # search by party name or type
            queryset = queryset.filter(Q(narration__icontains=search) | Q(party_name__account_name__icontains=search) | Q(party_name__name__icontains=search))

        t = request.GET.get("type")
        if t:
            queryset = queryset.filter(type=t)

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        results = [ReceiptSerializer(v).data for v in queryset[start:end]]

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Map incoming FK aliases to write-only *_id fields
    if isinstance(payload.get("party_name"), dict):
        payload["party_name_id"] = payload["party_name"].get("id") or payload["party_name"].get("pk")
    elif payload.get("party_name"):
        payload["party_name_id"] = payload.get("party_name")

    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = ReceiptSerializer(data=payload)
    if serializer.is_valid():
        try:
            obj = serializer.save(company=company, created_by=user)
            return JsonResponse(ReceiptSerializer(obj).data, status=201)
        except OperationalError:
            return JsonResponse({"detail": "Receipt table not found. Please run `python manage.py migrate vouchers`."}, status=500)
        except Exception as exc:
            # Return a generic error while avoiding exposing raw tracebacks
            return JsonResponse({"detail": str(exc)}, status=500)

    return JsonResponse({"errors": serializer.errors}, status=400)


@login_required
@require_http_methods(["GET"])
def receipt_overview_view(request):
    """Return aggregates and recent entries for Receipt overview page."""
    user = request.user
    try:
        qs = Receipt.objects.select_related("company", "party_name").order_by("-created_at")
        if user.is_authenticated and getattr(user, "company_id", None):
            qs = qs.filter(company_id=user.company_id)
        else:
            qs = qs.none()
    except Exception:
        return JsonResponse({"detail": "Receipt model unavailable. Please run makemigrations and migrate for the vouchers app."}, status=500)

    total_count = qs.count()
    total_dr = 0
    total_cr = 0
    for rec in qs.values("dr", "cr"):
        try:
            total_dr += float(rec.get("dr") or 0)
        except Exception:
            pass
        try:
            total_cr += float(rec.get("cr") or 0)
        except Exception:
            pass

    running_balance = total_cr - total_dr

    recent_qs = qs[:5]
    recent = [ReceiptSerializer(r).data for r in recent_qs]

    payload = {
        "total_count": total_count,
        "total_dr": total_dr,
        "total_cr": total_cr,
        "running_balance": running_balance,
        "recent": recent,
    }
    return JsonResponse(payload, status=200)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def receipt_detail_view(request, pk):
    user = request.user
    try:
        obj = Receipt.objects.select_related("company", "party_name", "created_by", "updated_by").get(pk=pk)
    except Receipt.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)
    except Exception:
        return JsonResponse({"detail": "Receipt model unavailable. Please run makemigrations and migrate for the vouchers app."}, status=500)

    if getattr(user, "company_id", None) and obj.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(ReceiptSerializer(obj).data, status=200)

    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    if isinstance(payload.get("party_name"), dict):
        payload["party_name_id"] = payload["party_name"].get("id") or payload["party_name"].get("pk")
    elif payload.get("party_name"):
        payload["party_name_id"] = payload.get("party_name")

    serializer = ReceiptSerializer(obj, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(ReceiptSerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def repair_detail_view(request, pk):
    user = request.user
    try:
        from .models import Repair
    except Exception:
        Repair = None

    try:
        obj = Repair.objects.select_related("company", "account", "item_name", "stamp", "created_by", "updated_by").get(pk=pk)
    except Exception:
        return JsonResponse({"detail": "Not found"}, status=404)

    if getattr(user, "company_id", None) and obj.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(RepairSerializer(obj).data, status=200)

    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    serializer = RepairSerializer(obj, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(RepairSerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@login_required
@require_http_methods(["GET"])
def repair_export_view(request, pk):
    """Export a single repair record as an Excel (.xlsx) file."""
    user = request.user
    try:
        repair = Repair.objects.select_related("company", "account", "item_name", "stamp").get(pk=pk)
    except Exception:
        return JsonResponse({"detail": "Not found"}, status=404)

    if getattr(user, "company_id", None) and repair.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    data = RepairSerializer(repair).data

    wb = Workbook()
    ws = wb.active
    ws.title = "Repair Details"
    row = 1
    def w(label, value):
        nonlocal row
        ws.cell(row=row, column=1, value=label)
        ws.cell(row=row, column=2, value=value if value is not None else "")
        row += 1

    w("Tag No", data.get("tag_no"))
    w("Date", data.get("date"))
    w("Item Name", (data.get("item_name") or {}).get("name") if isinstance(data.get("item_name"), dict) else data.get("item_name"))
    w("Account", (data.get("account") or {}).get("name") if isinstance(data.get("account"), dict) else data.get("account"))
    for key in ("gr_wt", "net_wt", "rate", "piece", "total", "remark"):
        val = data.get(key)
        if isinstance(val, dict) and "name" in val:
            val = val.get("name")
        w(key.replace("_", " ").title(), val)

    from datetime import datetime
    row += 1
    ws.cell(row=row, column=1, value="Exported On")
    ws.cell(row=row, column=2, value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    safe_name = slugify((data.get("tag_no") or "repair"))[:30]
    filename = f"Repair_{safe_name}_Details.xlsx"
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


@login_required
@require_http_methods(["GET"])
def repairs_export_all_view(request):
    try:
        user = request.user
        queryset = Repair.objects.select_related("company", "account", "item_name", "stamp").order_by("-created_at")
        if user.is_authenticated and getattr(user, "company_id", None):
            queryset = queryset.filter(company_id=user.company_id)
        else:
            queryset = queryset.none()

        rows = []
        for r in queryset:
            data = RepairSerializer(r).data
            if isinstance(data.get("account"), dict) and data.get("account").get("name"):
                data["account"] = data.get("account").get("name")
            rows.append(_flatten_dict(data))

        cols = []
        seen = set()
        for rr in rows:
            for k in rr.keys():
                if k not in seen:
                    cols.append(k)
                    seen.add(k)

        wb = Workbook()
        ws = wb.active
        ws.title = "Repairs"

        for c_idx, col in enumerate(cols, start=1):
            header = col.replace(".", " ").replace("_", " ").title()
            ws.cell(row=1, column=c_idx, value=header)

        for r_idx, r in enumerate(rows, start=2):
            for c_idx, col in enumerate(cols, start=1):
                raw_val = r.get(col, "")
                val = _excel_safe_value(raw_val)
                ws.cell(row=r_idx, column=c_idx, value=val)

        from openpyxl.utils import get_column_letter
        for i, col in enumerate(cols, start=1):
            letter = get_column_letter(i)
            maxlen = len(col)
            for cell in ws[letter]:
                if cell.value is not None:
                    maxlen = max(maxlen, len(str(cell.value)))
            ws.column_dimensions[letter].width = min(100, max(10, maxlen + 2))

        from datetime import datetime
        footer_row = len(rows) + 3
        ws.cell(row=footer_row, column=1, value="Exported On")
        ws.cell(row=footer_row, column=2, value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

        filename = "repairs_data.xlsx"
        response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        wb.save(response)
        return response
    except Exception as exc:
        import traceback
        tb = traceback.format_exc()
        return JsonResponse({"detail": str(exc), "trace": tb}, status=500)


@login_required
@require_http_methods(["GET"])
def sales_export_all_view(request):
    """Export all Sale records for the user's company as an Excel file."""
    try:
        user = request.user
        queryset = Sale.objects.select_related("company", "account").order_by("-created_at")
        if user.is_authenticated and getattr(user, "company_id", None):
            queryset = queryset.filter(company_id=user.company_id)
        else:
            queryset = queryset.none()

        rows = []
        for s in queryset:
            data = SaleSerializer(s).data
            # prefer human-readable account/item names
            if isinstance(data.get("account"), dict) and data.get("account").get("name"):
                data["account"] = data.get("account").get("name")
            rows.append(_flatten_dict(data))

        cols = []
        seen = set()
        for r in rows:
            for k in r.keys():
                if k not in seen:
                    cols.append(k)
                    seen.add(k)

        wb = Workbook()
        ws = wb.active
        ws.title = "Sales"

        for c_idx, col in enumerate(cols, start=1):
            header = col.replace(".", " ").replace("_", " ").title()
            ws.cell(row=1, column=c_idx, value=header)

        for r_idx, r in enumerate(rows, start=2):
            for c_idx, col in enumerate(cols, start=1):
                raw_val = r.get(col, "")
                val = _excel_safe_value(raw_val)
                ws.cell(row=r_idx, column=c_idx, value=val)

        from openpyxl.utils import get_column_letter
        for i, col in enumerate(cols, start=1):
            letter = get_column_letter(i)
            maxlen = len(col)
            for cell in ws[letter]:
                if cell.value is not None:
                    maxlen = max(maxlen, len(str(cell.value)))
            ws.column_dimensions[letter].width = min(100, max(10, maxlen + 2))

        from datetime import datetime
        footer_row = len(rows) + 3
        ws.cell(row=footer_row, column=1, value="Exported On")
        ws.cell(row=footer_row, column=2, value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

        filename = "sales_data.xlsx"
        response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        wb.save(response)
        return response
    except Exception as exc:
        import traceback
        tb = traceback.format_exc()
        return JsonResponse({"detail": str(exc), "trace": tb}, status=500)

    if request.method == "DELETE":
        sale.delete()
        return HttpResponse(status=204)

    payload = _parse_json(request.body)
    if payload is None:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    if isinstance(payload.get("account"), dict):
        payload["account"] = payload["account"].get("id") or payload["account"].get("pk")

    serializer = SaleSerializer(sale, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(SaleSerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET"])
def vouchers_aggregates_view(request):
    """Return simple aggregates for the current user's company.

    Response shape:
    {
        "total": int,
        "with_advance": int,
        "recent_7_days": int
    }
    """
    user = request.user
    queryset = _base_queryset(user)

    total = queryset.count()
    # advance_payment_received is now a YES/NO choice field
    with_advance = queryset.filter(advance_payment_received="YES").count()
    week_ago = timezone.now() - timedelta(days=7)
    recent = queryset.filter(created_at__gte=week_ago).count()

    payload = {"total": total, "with_advance": with_advance, "recent_7_days": recent}
    return JsonResponse(payload, status=200)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def approval_loose_collection_view(request):
    """List or create ApprovalLooseM entries for the current user's company."""
    user = request.user
    queryset = ApprovalLooseM.objects.select_related("company", "account", "item_name", "stamp", "unit", "created_by", "updated_by").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none()

    if request.method == "GET":
        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(Q(order_number__icontains=search) | Q(remark__icontains=search))

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        results = [ApprovalLooseMSerializer(v).data for v in queryset[start:end]]

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    # POST
    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Normalize FK aliases -> use write-only *_id fields expected by serializer
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = ApprovalLooseMSerializer(data=payload)
    if serializer.is_valid():
        obj = serializer.save(company=company, created_by=user)
        return JsonResponse(ApprovalLooseMSerializer(obj).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def approval_tag_collection_view(request):
    """List or create ApprovalTagM entries for the current user's company."""
    user = request.user
    queryset = ApprovalTagM.objects.select_related("company", "item_name", "stamp", "unit", "created_by", "updated_by").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none()

    if request.method == "GET":
        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(Q(order_number__icontains=search) | Q(remark__icontains=search) | Q(design__icontains=search))

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        results = [ApprovalTagMSerializer(v).data for v in queryset[start:end]]

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Map incoming FK aliases to write-only *_id fields
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    serializer = ApprovalTagMSerializer(data=payload)
    if serializer.is_valid():
        obj = serializer.save(company=company, created_by=user)
        return JsonResponse(ApprovalTagMSerializer(obj).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def approval_tag_detail_view(request, pk):
    user = request.user
    try:
        obj = ApprovalTagM.objects.select_related("company", "item_name", "stamp", "unit", "created_by", "updated_by").get(pk=pk)
    except ApprovalTagM.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    if getattr(user, "company_id", None) and obj.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(ApprovalTagMSerializer(obj).data, status=200)

    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    serializer = ApprovalTagMSerializer(obj, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(ApprovalTagMSerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def approval_loose_detail_view(request, pk):
    user = request.user
    try:
        obj = ApprovalLooseM.objects.select_related("company", "account", "item_name", "stamp", "unit", "created_by", "updated_by").get(pk=pk)
    except ApprovalLooseM.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    if getattr(user, "company_id", None) and obj.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(ApprovalLooseMSerializer(obj).data, status=200)

    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)

    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except Exception:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # Normalize FK aliases -> use write-only *_id fields expected by serializer
    if isinstance(payload.get("account"), dict):
        payload["account_id"] = payload["account"].get("id") or payload["account"].get("pk")
    elif payload.get("account"):
        payload["account_id"] = payload.get("account")

    if isinstance(payload.get("item_name"), dict):
        payload["item_name_id"] = payload["item_name"].get("id") or payload["item_name"].get("pk")
    elif payload.get("item_name"):
        payload["item_name_id"] = payload.get("item_name")

    if isinstance(payload.get("stamp"), dict):
        payload["stamp_id"] = payload["stamp"].get("id") or payload["stamp"].get("pk")
    elif payload.get("stamp"):
        payload["stamp_id"] = payload.get("stamp")

    if isinstance(payload.get("unit"), dict):
        payload["unit_id"] = payload["unit"].get("id") or payload["unit"].get("pk")
    elif payload.get("unit"):
        payload["unit_id"] = payload.get("unit")

    serializer = ApprovalLooseMSerializer(obj, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(ApprovalLooseMSerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET"])
def vouchers_master_list_view(request):
    """Return master data for vouchers/orders (series, stamps, base metals).

    Response shape:
    {
        "series": [{"id": "...","name": "..."}, ...],
        "stamps": [{"id":"...","name":"...","code":"..."}, ...],
        "base_metals": [{"id":"...","name":"...","code":"..."}, ...]
    }
    """
    user = request.user
    company = getattr(user, "company", None)

    # Return company-scoped masters plus global masters (company IS NULL) so
    # frontend users see both shared and tenant-specific options.
    if company:
        series_qs = SeriesMaster.objects.filter(Q(company=company) | Q(company__isnull=True)).order_by("name")
        stamps_qs = StampMaster.objects.filter(Q(company=company) | Q(company__isnull=True)).order_by("name")
        metals_qs = BaseMetalMaster.objects.filter(Q(company=company) | Q(company__isnull=True)).order_by("name")
        item_qs = ItemNameMaster.objects.filter(Q(company=company) | Q(company__isnull=True)).order_by("name")
        clarity_qs = ClarityMaster.objects.filter(Q(company=company) | Q(company__isnull=True)).order_by("name")
        shape_qs = ShapeMaster.objects.filter(Q(company=company) | Q(company__isnull=True)).order_by("name")
        unit_qs = UnitMaster.objects.filter(Q(company=company) | Q(company__isnull=True)).order_by("name")
        size_qs = SizeMaster.objects.filter(Q(company=company) | Q(company__isnull=True)).order_by("name")
        colour_qs = ColourMaster.objects.filter(Q(company=company) | Q(company__isnull=True)).order_by("name")
        lab_qs = LabMaster.objects.filter(Q(company=company) | Q(company__isnull=True)).order_by("name")
    else:
        series_qs = SeriesMaster.objects.order_by("name")
        stamps_qs = StampMaster.objects.order_by("name")
        metals_qs = BaseMetalMaster.objects.order_by("name")
        item_qs = ItemNameMaster.objects.order_by("name")
        clarity_qs = ClarityMaster.objects.order_by("name")
        shape_qs = ShapeMaster.objects.order_by("name")
        unit_qs = UnitMaster.objects.order_by("name")
        size_qs = SizeMaster.objects.order_by("name")
        colour_qs = ColourMaster.objects.order_by("name")
        lab_qs = LabMaster.objects.order_by("name")

    payload = {
        "series": [{"id": str(s.id), "name": s.name} for s in series_qs],
        "stamps": [{"id": str(s.id), "name": s.name, "code": s.code} for s in stamps_qs],
        "base_metals": [{"id": str(m.id), "name": m.name, "code": m.code} for m in metals_qs],
        "item_names": [{"id": str(i.id), "name": i.name, "code": i.code} for i in item_qs],
        "clarities": [{"id": str(c.id), "name": c.name, "code": c.code} for c in clarity_qs],
        "shapes": [{"id": str(s.id), "name": s.name, "code": s.code} for s in shape_qs],
    "units": [{"id": str(u.id), "name": u.name, "code": u.code} for u in unit_qs],
    "sizes": [{"id": str(s.id), "name": s.name} for s in size_qs],
    "colours": [{"id": str(c.id), "name": c.name} for c in colour_qs],
    "labs": [{"id": str(l.id), "name": l.name} for l in lab_qs],
    }

    return JsonResponse(payload, status=200)


@login_required
@require_http_methods(["GET"])
def payment_master_view(request):
    """Return dropdown data needed by the frontend Payment Add page.

    Response shape:
    {
        "accounts": [{"id": "..", "name": ".."}, ...],
        "sub_accounts": [{"id":"..","name":"..","account_id":".."}, ...]
    }
    """
    user = request.user
    company = getattr(user, "company", None)

    if company:
        accounts_qs = Account.objects.filter(company=company).order_by("account_name")
        sub_qs = SubAccount.objects.filter(created_by__company=company).order_by("sub_account_name")
    else:
        accounts_qs = Account.objects.none()
        sub_qs = SubAccount.objects.none()

    accounts = [{"id": str(a.id), "name": getattr(a, "account_name", None) or getattr(a, "name", None)} for a in accounts_qs]
    sub_accounts = [{"id": str(s.id), "name": s.sub_account_name, "account_id": str(s.account_id) if s.account_id else None} for s in sub_qs]

    return JsonResponse({"accounts": accounts, "sub_accounts": sub_accounts}, status=200)


@login_required
@require_http_methods(["GET"])
def payment_aggregates_view(request):
    """Return simple aggregates for Payments overview page."""
    user = request.user
    try:
        from .models import PaymentEntry
    except Exception:
        PaymentEntry = None

    if not PaymentEntry:
        return JsonResponse({"total": 0, "recent_7_days": 0, "sum_dr": 0, "sum_cr": 0}, status=200)

    if user.is_authenticated and getattr(user, "company_id", None):
        qs = PaymentEntry.objects.filter(company_id=user.company_id)
    else:
        qs = PaymentEntry.objects.none()

    total = qs.count()
    week_ago = timezone.now() - timedelta(days=7)
    recent = qs.filter(created_at__gte=week_ago).count()
    sums = qs.aggregate(sum_dr=Sum("dr"), sum_cr=Sum("cr"))
    sum_dr = float(sums.get("sum_dr") or 0)
    sum_cr = float(sums.get("sum_cr") or 0)

    return JsonResponse({"total": total, "recent_7_days": recent, "sum_dr": sum_dr, "sum_cr": sum_cr}, status=200)


@login_required
@require_http_methods(["GET"])
def journal_master_view(request):
    """Return dropdown data needed by the frontend Journal Add page.

    Reuses the same account/sub-account lists as payments.
    """
    return payment_master_view(request)


@login_required
@require_http_methods(["GET"])
def journal_aggregates_view(request):
    """Return simple aggregates for Journals overview page."""
    user = request.user
    try:
        from .models import JournalEntry
    except Exception:
        JournalEntry = None

    if not JournalEntry:
        return JsonResponse({"total": 0, "recent_7_days": 0, "sum_dr": 0, "sum_cr": 0}, status=200)

    if user.is_authenticated and getattr(user, "company_id", None):
        qs = JournalEntry.objects.filter(company_id=user.company_id)
    else:
        qs = JournalEntry.objects.none()

    total = qs.count()
    week_ago = timezone.now() - timedelta(days=7)
    recent = qs.filter(created_at__gte=week_ago).count()
    sums = qs.aggregate(sum_dr=Sum("dr"), sum_cr=Sum("cr"))
    sum_dr = float(sums.get("sum_dr") or 0)
    sum_cr = float(sums.get("sum_cr") or 0)

    return JsonResponse({"total": total, "recent_7_days": recent, "sum_dr": sum_dr, "sum_cr": sum_cr}, status=200)


@csrf_exempt
@login_required
@require_http_methods(["GET"])
def archives_list_view(request):
    """Return archived orders for the current user's company.

    This mirrors the vouchers list but reads from the Archives model which
    stores records where advance_payment_received == "NO".
    """
    user = request.user
    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    queryset = Archives.objects.select_related("company", "account", "created_by", "updated_by").order_by("-created_at")
    if getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none()

    search = request.GET.get("search")
    if search:
        queryset = queryset.filter(Q(bill_no__icontains=search) | Q(item_name__icontains=search))

    page_size = int(request.GET.get("page_size", 50))
    page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
    page = page if page > 0 else 1
    total = queryset.count()
    start = (page - 1) * page_size
    end = start + page_size
    results = [ArchivesSerializer(v, context={"request": request}).data for v in queryset[start:end]]

    payload = {
        "count": total,
        "next": None,
        "previous": None,
        "results": results,
    }
    return JsonResponse(payload, status=200)


@csrf_exempt
@login_required
@require_http_methods(["GET", "DELETE"])
def archives_detail_view(request, pk):
    """Detail / delete view for an Archives record.

    Provides a DELETE handler so the frontend can remove pending query records
    using an archives-specific URL (vouchers/archives/<pk>/).
    """
    user = request.user
    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    try:
        archive = Archives.objects.select_related("company", "account", "created_by", "updated_by").get(pk=pk)
    except Archives.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    if getattr(user, "company_id", None) and archive.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(ArchivesSerializer(archive, context={"request": request}).data, status=200)

    # DELETE
    archive.delete()
    return HttpResponse(status=204)


@login_required
@require_http_methods(["GET"])
def archives_export_view(request, pk):
    """Export a single archived order as an Excel file (field | value)."""
    user = request.user
    company = getattr(user, "company", None)
    if company is None:
        return JsonResponse({"errors": {"company": ["User does not belong to a company"]}}, status=400)

    try:
        archive = Archives.objects.get(pk=pk)
    except Archives.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    # ensure company scope
    if getattr(user, "company_id", None) and archive.company_id != user.company_id:
        return JsonResponse({"detail": "Not found"}, status=404)

    data = ArchivesSerializer(archive, context={"request": request}).data

    wb = Workbook()
    ws = wb.active
    ws.title = "Archived Order Details"
    row = 1
    def w(label, value):
        nonlocal row
        ws.cell(row=row, column=1, value=label)
        ws.cell(row=row, column=2, value=value if value is not None else "")
        row += 1

    w("Order Number", data.get("bill_no") or data.get("voucher_number"))
    w("Date", data.get("date"))
    # try to surface item_name/account names where available
    item = (data.get("item_name") or {}).get("name") if isinstance(data.get("item_name"), dict) else data.get("item_name")
    acct = (data.get("account") or {}).get("name") if isinstance(data.get("account"), dict) else data.get("account")
    w("Item Name", item)
    w("Account", acct)

    for key in ("rate", "gross_wt", "net_wt", "unit", "tunch", "remark", "amount", "advance_payment_received"):
        val = data.get(key)
        if isinstance(val, dict) and "name" in val:
            val = val.get("name")
        w(key.replace("_", " ").title(), val)

    from datetime import datetime
    row += 1
    ws.cell(row=row, column=1, value="Exported On")
    ws.cell(row=row, column=2, value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    safe_name = slugify((data.get("bill_no") or data.get("voucher_number") or "archive"))[:30]
    filename = f"Archived_Order_{safe_name}_Details.xlsx"
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


@csrf_exempt
@login_required
@require_http_methods(["GET"])
def item_names_master_view(request):
    """Return item name masters (tenant + global) as a small list.

    This endpoint allows the frontend to fetch item names on-demand so admin
    changes become visible immediately to the UI.
    """
    user = request.user
    company = getattr(user, "company", None)
    if company:
        qs = ItemNameMaster.objects.filter(Q(company=company) | Q(company__isnull=True)).order_by("name")
    else:
        qs = ItemNameMaster.objects.order_by("name")

    payload = [{"id": str(i.id), "name": i.name, "code": i.code} for i in qs]
    return JsonResponse({"item_names": payload}, status=200)


@csrf_exempt
@login_required
@require_http_methods(["GET"])
def clarity_master_view(request):
    user = request.user
    company = getattr(user, "company", None)
    if company:
        qs = ClarityMaster.objects.filter(Q(company=company) | Q(company__isnull=True)).order_by("name")
    else:
        qs = ClarityMaster.objects.order_by("name")

    payload = [{"id": str(c.id), "name": c.name, "code": c.code} for c in qs]
    return JsonResponse({"clarities": payload}, status=200)


@csrf_exempt
@login_required
@require_http_methods(["GET"])
def shape_master_view(request):
    user = request.user
    company = getattr(user, "company", None)
    if company:
        qs = ShapeMaster.objects.filter(Q(company=company) | Q(company__isnull=True)).order_by("name")
    else:
        qs = ShapeMaster.objects.order_by("name")

    payload = [{"id": str(s.id), "name": s.name, "code": s.code} for s in qs]
    return JsonResponse({"shapes": payload}, status=200)


@csrf_exempt
@login_required
@require_http_methods(["GET"])
def unit_master_view(request):
    user = request.user
    company = getattr(user, "company", None)
    if company:
        qs = UnitMaster.objects.filter(Q(company=company) | Q(company__isnull=True)).order_by("name")
    else:
        qs = UnitMaster.objects.order_by("name")

    payload = [{"id": str(u.id), "name": u.name, "code": u.code} for u in qs]
    return JsonResponse({"units": payload}, status=200)
