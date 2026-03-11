"""Standard Django views that power the accounts JSON API."""

import json
from typing import Iterable, List, Optional
import uuid
import decimal

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.db import IntegrityError
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from core.models import Branch, CityMaster, CountryMaster, LocationMaster, StateMaster
from openpyxl import Workbook
from django.utils.text import slugify

from .models import Account
from .serializers import AccountSerializer
from .models import ACGroup, ACGroupMaster
from .serializers import ACGroupSerializer, ACGroupMasterSerializer
from .serializers import SubAccountSerializer
from .models import SubAccount


SELECT_RELATED_FIELDS: List[str] = [
    "company",
    "branch",
    "location",
    "created_by",
    "contact",
    "bank",
    "tax",
    "opening_balance",
]


def _base_queryset(user) -> Iterable[Account]:
    queryset = Account.objects.select_related(*SELECT_RELATED_FIELDS).order_by("account_name")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(company_id=user.company_id)
    else:
        queryset = queryset.none()
    return queryset


def _serialize(account: Account) -> dict:
    data = AccountSerializer(account).data

    branch = account.branch
    if branch:
        data["branch"] = {
            "id": str(branch.id),
            "name": branch.name,
            "code": getattr(branch, "code", None),
        }
    else:
        data["branch"] = None

    location = account.location
    if location:
        data["location"] = {
            "id": str(location.id),
            "name": location.name,
        }
    else:
        data["location"] = None

    contact = getattr(account, "contact", None)
    if contact and data.get("contact"):
        contact_data = data["contact"]
        # contact.city/state/country may now be free-text strings (frontend sends plain text)
        # If they are strings, return them directly. If they are FK objects (older data),
        # preserve the previous object-shape for compatibility.
        if getattr(contact, "city", None):
            if isinstance(contact.city, str):
                contact_data["city"] = contact.city
            else:
                contact_data["city"] = {
                    "id": str(contact.city.id),
                    "name": contact.city.name,
                    "code": getattr(contact.city, "code", None),
                }
        if getattr(contact, "state", None):
            if isinstance(contact.state, str):
                contact_data["state"] = contact.state
            else:
                contact_data["state"] = {
                    "id": str(contact.state.id),
                    "name": contact.state.name,
                    "code": getattr(contact.state, "code", None),
                }
        if getattr(contact, "country", None):
            if isinstance(contact.country, str):
                contact_data["country"] = contact.country
            else:
                contact_data["country"] = {
                    "id": str(contact.country.id),
                    "name": contact.country.name,
                    "code": getattr(contact.country, "code", None),
                }

    return data


@login_required
@require_http_methods(["GET"])
def account_export_view(request, pk):
    """Return an Excel (.xlsx) file containing full account details for the requested account."""
    user = request.user
    queryset = _base_queryset(user)
    try:
        account = queryset.get(pk=pk)
    except Account.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    data = _serialize(account)

    # Build an Excel workbook with two columns: Field | Value
    wb = Workbook()
    ws = wb.active
    ws.title = "Account Details"

    row = 1
    def write_row(label, value):
        nonlocal row
        ws.cell(row=row, column=1, value=label)
        ws.cell(row=row, column=2, value=value if value is not None else "")
        row += 1

    # Core fields in a logical order
    write_row("Account Name", data.get("account_name"))
    write_row("Account Number", data.get("account_no"))
    write_row("Group", data.get("group_code"))
    write_row("Status", data.get("status"))
    branch = data.get("branch")
    write_row("Branch", branch.get("name") if isinstance(branch, dict) else branch)
    location = data.get("location")
    write_row("Location", location.get("name") if isinstance(location, dict) else location)
    write_row("Remarks", data.get("remarks"))

    # Contact details
    contact = data.get("contact") or {}
    write_row("Contact - Address Line", contact.get("address_line") if isinstance(contact, dict) else contact)
    write_row("Contact - City", (contact.get("city")["name"] if isinstance(contact.get("city"), dict) else contact.get("city")) if isinstance(contact, dict) else "")
    write_row("Contact - State", (contact.get("state")["name"] if isinstance(contact.get("state"), dict) else contact.get("state")) if isinstance(contact, dict) else "")
    write_row("Contact - Country", (contact.get("country")["name"] if isinstance(contact.get("country"), dict) else contact.get("country")) if isinstance(contact, dict) else "")
    write_row("Contact - Phone", contact.get("phone") if isinstance(contact, dict) else "")
    write_row("Contact - Email", contact.get("email") if isinstance(contact, dict) else "")

    # Bank and tax
    bank = data.get("bank") or {}
    write_row("Bank - Name", bank.get("bank_name") if isinstance(bank, dict) else "")
    write_row("Bank - Branch", bank.get("branch") if isinstance(bank, dict) else "")
    write_row("Bank - IFSC", bank.get("ifsc") if isinstance(bank, dict) else "")
    write_row("Bank - Account Number", bank.get("account_number") if isinstance(bank, dict) else "")

    tax = data.get("tax") or {}
    write_row("Tax - GSTIN", tax.get("gstin") if isinstance(tax, dict) else "")
    write_row("Tax - PAN", tax.get("pan") if isinstance(tax, dict) else "")

    # Opening balance
    opening = data.get("opening_balance") or {}
    write_row("Opening - Amount", opening.get("amount") if isinstance(opening, dict) else "")

    # Footer timestamp
    row += 1
    from datetime import datetime
    ws.cell(row=row, column=1, value="Exported On")
    ws.cell(row=row, column=2, value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    # Prepare response
    safe_name = slugify(data.get("account_name") or "account")[:30]
    filename = f"Account_{safe_name}_Details.xlsx"
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


def _parse_json(body: bytes) -> dict:
    try:
        return json.loads(body.decode("utf-8")) if body else {}
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


def _normalise_foreign_key_value(value: Optional[object]) -> Optional[object]:
    if isinstance(value, dict):
        return value.get("id") or value.get("pk")
    if isinstance(value, str) and not value.strip():
        return None
    return value


def _apply_fk_alias(payload: dict, canonical: str, aliases: Iterable[str]) -> None:
    for alias in aliases:
        if alias in payload and canonical not in payload:
            payload[canonical] = payload.pop(alias)


def _normalise_account_payload(payload: dict) -> dict:
    if payload is None:
        return None

    payload.pop("company", None)
    payload.pop("created_by", None)

    # top-level foreign keys
    _apply_fk_alias(payload, "branch", ["branch_id", "branchId"])
    _apply_fk_alias(payload, "location", ["location_id", "locationId"])

    if "branch" in payload:
        payload["branch"] = _normalise_foreign_key_value(payload["branch"])
    if "location" in payload:
        payload["location"] = _normalise_foreign_key_value(payload["location"])

    # nested contact
    contact = payload.get("contact")
    if isinstance(contact, dict):
        for key in ("city", "state", "country"):
            _apply_fk_alias(contact, key, [f"{key}_id", f"{key}Id"])
            if key in contact:
                contact[key] = _normalise_foreign_key_value(contact[key])

    return payload


def _serialize_branch(branch: Branch) -> dict:
    return {
        "id": str(branch.id),
        "name": branch.name,
        "code": getattr(branch, "code", None),
    }


def _serialize_location(location: LocationMaster) -> dict:
    return {
        "id": str(location.id),
        "name": location.name,
    }


def _serialize_state(state: StateMaster) -> dict:
    return {
        "id": str(state.id),
        "name": state.name,
        "code": getattr(state, "code", None),
        "country_id": str(state.country_id) if state.country_id else None,
    }


def _serialize_city(city: CityMaster) -> dict:
    return {
        "id": str(city.id),
        "name": city.name,
        "code": getattr(city, "code", None),
        "state_id": str(city.state_id) if city.state_id else None,
        "country_id": str(city.state.country_id) if city.state_id else None,
    }


def _serialize_country(country: CountryMaster) -> dict:
    return {
        "id": str(country.id),
        "name": country.name,
        "code": getattr(country, "code", None),
    }


def _flatten_dict(d: dict, parent_key: str = "", sep: str = ".") -> dict:
    """Flatten nested dictionaries into a single-level dict with joined keys.

    Example: {"contact": {"phone": "123"}} -> {"contact.phone": "123"}
    """
    items = {}
    for k, v in (d or {}).items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            # attempt to collapse simple FK objects to their name if present
            if "name" in v and len(v.keys()) <= 4:
                items[new_key] = v.get("name")
            else:
                items.update(_flatten_dict(v, new_key, sep=sep))
        else:
            items[new_key] = v
    return items


def _excel_safe_value(v):
    """Convert a Python value into something openpyxl can write into a cell.

    - UUIDs -> str
    - dicts -> collapse to name if present else JSON
    - lists/tuples -> JSON
    - bytes -> utf-8 decode if possible else repr
    - Decimals -> float (best-effort)
    - Other non-primitive -> str()
    """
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
        # prefer human-readable name when available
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
    # Fallback: string representation
    return str(v)


@login_required
@require_http_methods(["GET"])
def accounts_export_all_view(request):
    """Export all accounts for the user's company as an Excel file.

    This view fetches all records (no pagination), flattens nested fields and
    writes a header row with one column per flattened key. For FK objects
    that are represented as dicts (with `name`), the `name` value is used so
    the output is human-readable.
    """
    try:
        user = request.user
        queryset = _base_queryset(user)
        accounts = list(queryset)

        # Serialize and flatten each account
        rows = []
        for acc in accounts:
            data = _serialize(acc)
            flat = _flatten_dict(data)
            rows.append(flat)

        # Determine columns (union of keys)
        cols = []
        seen = set()
        for r in rows:
            for k in r.keys():
                if k not in seen:
                    cols.append(k)
                    seen.add(k)

        # Build workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Accounts"

        # Header row
        for c_idx, col in enumerate(cols, start=1):
            header = col.replace(".", " ").replace("_", " ").title()
            ws.cell(row=1, column=c_idx, value=header)

        # Data rows
        for r_idx, r in enumerate(rows, start=2):
            for c_idx, col in enumerate(cols, start=1):
                raw_val = r.get(col, "")
                val = _excel_safe_value(raw_val)
                ws.cell(row=r_idx, column=c_idx, value=val)

        # Auto-fit column widths (simple heuristic)
        from openpyxl.utils import get_column_letter
        for i, col in enumerate(cols, start=1):
            letter = get_column_letter(i)
            maxlen = len(col)
            for cell in ws[letter]:
                if cell.value is not None:
                    maxlen = max(maxlen, len(str(cell.value)))
            ws.column_dimensions[letter].width = min(100, max(10, maxlen + 2))

        # Footer timestamp
        from datetime import datetime
        footer_row = len(rows) + 3
        ws.cell(row=footer_row, column=1, value="Exported On")
        ws.cell(row=footer_row, column=2, value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

        filename = "accounts_data.xlsx"
        response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        wb.save(response)
        return response
    except Exception as exc:
        # Return JSON error to the frontend to help debugging rather than HTML
        import traceback
        tb = traceback.format_exc()
        return JsonResponse({"detail": str(exc), "trace": tb}, status=500)


@login_required
@require_http_methods(["GET"])
def subaccounts_export_all_view(request):
    """Export all SubAccount records for the user's company as an Excel file."""
    try:
        user = request.user
        queryset = SubAccount.objects.select_related("account").order_by("sub_account_name")
        if user.is_authenticated and getattr(user, "company_id", None):
            queryset = queryset.filter(created_by__company_id=user.company_id)
        else:
            queryset = queryset.none()

        rows = []
        for obj in queryset:
            data = SubAccountSerializer(obj).data
            # collapse account_detail/name where possible
            if isinstance(data.get("account_detail"), dict):
                # prefer human-readable account name in the main `account` column
                acct_name = data.get("account_detail").get("name")
                if acct_name:
                    data["account"] = acct_name
                # also provide an explicit flattened key for downstream consumers
                data["account_detail.name"] = acct_name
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
        ws.title = "SubAccounts"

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

        filename = "subaccounts_data.xlsx"
        response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        wb.save(response)
        return response
    except Exception as exc:
        import traceback
        tb = traceback.format_exc()
        return JsonResponse({"detail": str(exc), "trace": tb}, status=500)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def accounts_collection_view(request):
    user = request.user
    queryset = _base_queryset(user)

    if request.method == "GET":
        group_code = request.GET.get("group")
        if group_code:
            queryset = queryset.filter(group_code=group_code)

        status = request.GET.get("status")
        if status:
            queryset = queryset.filter(status=status)

        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(
                Q(account_name__icontains=search) | Q(account_no__icontains=search)
            )

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        results = [_serialize(account) for account in queryset[start:end]]

        payload = {
            "count": total,
            "next": None,
            "previous": None,
            "results": results,
        }
        return JsonResponse(payload, status=200)

    payload = _parse_json(request.body)
    if payload is None:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    payload = _normalise_account_payload(payload)

    # Pass company into serializer context so validate() can check uniqueness
    serializer = AccountSerializer(data=payload, context={"company": getattr(user, "company", None)})
    if serializer.is_valid():
        try:
            account = serializer.save(company=getattr(user, "company", None), created_by=user)
        except IntegrityError:
            # Defensive: convert DB integrity errors into a friendly 400
            return JsonResponse({"errors": {"account_no": ["Account number already exists for this company"]}}, status=400)
        return JsonResponse(_serialize(account), status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def account_detail_view(request, pk):
    user = request.user
    queryset = _base_queryset(user)
    try:
        account = queryset.get(pk=pk)
    except Account.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(_serialize(account), status=200)

    if request.method == "DELETE":
        account.delete()
        return HttpResponse(status=204)

    payload = _parse_json(request.body)
    if payload is None:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    payload = _normalise_account_payload(payload)

    # Pass company into serializer context so uniqueness validation works on update
    serializer = AccountSerializer(account, data=payload, partial=True, context={"company": getattr(user, "company", None)})
    if serializer.is_valid():
        try:
            updated = serializer.save(company=getattr(user, "company", None))
        except IntegrityError:
            return JsonResponse({"errors": {"account_no": ["Account number already exists for this company"]}}, status=400)
        return JsonResponse(_serialize(updated), status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@login_required
@require_http_methods(["GET"])
def account_master_list_view(request):
    user = request.user
    company = getattr(user, "company", None)
    if not company:
        return JsonResponse({"branches": [], "locations": [], "states": [], "cities": []})

    branches = Branch.objects.filter(company=company).order_by("name")
    locations = LocationMaster.objects.filter(company=company).order_by("name")

    state_id = request.GET.get("state") or request.GET.get("state_id") or request.GET.get("stateId")
    city_filters = {}
    if state_id:
        city_filters["state_id"] = state_id

    states = StateMaster.objects.select_related("country").order_by("name")
    cities = CityMaster.objects.filter(**city_filters).order_by("name")

    countries = CountryMaster.objects.order_by("name")

    payload = {
        "branches": [_serialize_branch(b) for b in branches],
        "locations": [_serialize_location(loc) for loc in locations],
        "states": [_serialize_state(state) for state in states],
        "cities": [_serialize_city(city) for city in cities],
        "countries": [_serialize_country(country) for country in countries],
    }

    return JsonResponse(payload, status=200)


@login_required
@require_http_methods(["GET"])
def accounts_dropdown_view(request):
    """Return minimal list of accounts for dropdowns in frontend forms."""
    user = request.user
    queryset = _base_queryset(user)
    accounts = queryset.order_by("account_name").values("id", "account_name")
    data = [{"id": str(a["id"]), "name": a["account_name"]} for a in accounts]
    return JsonResponse({"accounts": data}, status=200)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def subaccounts_collection_view(request):
    user = request.user
    queryset = SubAccount.objects.select_related("account").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(created_by__company_id=user.company_id)
    else:
        queryset = queryset.none()

    if request.method == "GET":
        # allow client to filter by search term (sub account, item name or parent account name)
        search = request.GET.get("search")
        if search:
            queryset = queryset.filter(
                Q(sub_account_name__icontains=search)
                | Q(item_name__icontains=search)
                | Q(account__account_name__icontains=search)
            )

        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        results = [SubAccountSerializer(obj).data for obj in queryset[start:end]]

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    payload = _parse_json(request.body)
    if payload is None:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # normalize account foreign key
    acc = payload.get("account")
    if isinstance(acc, dict):
        payload["account"] = acc.get("id") or acc.get("pk")

    serializer = SubAccountSerializer(data=payload)
    if serializer.is_valid():
        obj = serializer.save(created_by=user)
        return JsonResponse(SubAccountSerializer(obj).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def subaccount_detail_view(request, pk):
    user = request.user
    queryset = SubAccount.objects.select_related("account").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(created_by__company_id=user.company_id)
    else:
        queryset = queryset.none()

    try:
        obj = queryset.get(pk=pk)
    except SubAccount.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(SubAccountSerializer(obj).data, status=200)

    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)

    payload = _parse_json(request.body)
    if payload is None:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    acc = payload.get("account")
    if isinstance(acc, dict):
        payload["account"] = acc.get("id") or acc.get("pk")

    serializer = SubAccountSerializer(obj, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(SubAccountSerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)


@login_required
@require_http_methods(["GET"])
def subaccount_export_view(request, pk):
    """Export a single SubAccount record as an Excel file (field | value)."""
    user = request.user
    queryset = SubAccount.objects.select_related("account").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(created_by__company_id=user.company_id)
    else:
        queryset = queryset.none()

    try:
        obj = queryset.get(pk=pk)
    except SubAccount.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    data = SubAccountSerializer(obj).data

    from openpyxl import Workbook
    from django.utils.text import slugify
    wb = Workbook()
    ws = wb.active
    ws.title = "SubAccount Details"
    row = 1
    def write(label, value):
        nonlocal row
        ws.cell(row=row, column=1, value=label)
        ws.cell(row=row, column=2, value=value if value is not None else "")
        row += 1

    write("Account", (data.get("account_detail") or {}).get("name") if isinstance(data.get("account_detail"), dict) else data.get("account"))
    write("Sub Account Name", data.get("sub_account_name"))
    write("Item Name", data.get("item_name"))
    write("Address", data.get("address"))
    write("Phone Number", data.get("phone_number"))
    write("Ring Size", data.get("ring_size"))
    write("Bangle Size", data.get("bangle_size"))
    write("Gender", data.get("gender"))

    # footer
    from datetime import datetime
    row += 1
    ws.cell(row=row, column=1, value="Exported On")
    ws.cell(row=row, column=2, value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    safe_name = slugify(data.get("sub_account_name") or "subaccount")[:30]
    filename = f"SubAccount_{safe_name}_Details.xlsx"
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


@login_required
@require_http_methods(["GET"])
def ac_group_master_list_view(request):
    """Return available A/C Group master options (editable in admin)."""
    masters = ACGroupMaster.objects.order_by("name")
    data = [ACGroupMasterSerializer(m).data for m in masters]
    return JsonResponse({"ac_groups": data}, status=200)


@csrf_exempt
@login_required
@require_http_methods(["GET", "POST"])
def ac_groups_collection_view(request):
    user = request.user
    queryset = ACGroup.objects.select_related("ac_group").order_by("-created_at")
    # scope by user's company if possible via created_by relation
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(created_by__company_id=user.company_id)
    else:
        queryset = queryset.none()

    if request.method == "GET":
        page_size = int(request.GET.get("page_size", 50))
        page = int(request.GET.get("page", 1)) if request.GET.get("page") else 1
        page = page if page > 0 else 1
        total = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        results = [ACGroupSerializer(obj).data for obj in queryset[start:end]]

        payload = {"count": total, "next": None, "previous": None, "results": results}
        return JsonResponse(payload, status=200)

    payload = _parse_json(request.body)
    if payload is None:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    # accept ac_group as id or dict
    ac_group = payload.get("ac_group") or payload.get("ac_group_id")
    if isinstance(ac_group, dict):
        ac_group = ac_group.get("id") or ac_group.get("pk")
    payload["ac_group_id"] = ac_group

    serializer = ACGroupSerializer(data=payload)
    if serializer.is_valid():
        obj = serializer.save(created_by=user)
        return JsonResponse(ACGroupSerializer(obj).data, status=201)

    return JsonResponse({"errors": serializer.errors}, status=400)


@csrf_exempt
@login_required
@require_http_methods(["GET", "PATCH", "DELETE"])
def ac_group_detail_view(request, pk):
    user = request.user
    queryset = ACGroup.objects.select_related("ac_group").order_by("-created_at")
    if user.is_authenticated and getattr(user, "company_id", None):
        queryset = queryset.filter(created_by__company_id=user.company_id)
    else:
        queryset = queryset.none()

    try:
        obj = queryset.get(pk=pk)
    except ACGroup.DoesNotExist:
        return JsonResponse({"detail": "Not found"}, status=404)

    if request.method == "GET":
        return JsonResponse(ACGroupSerializer(obj).data, status=200)

    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)

    payload = _parse_json(request.body)
    if payload is None:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    ac_group = payload.get("ac_group") or payload.get("ac_group_id")
    if isinstance(ac_group, dict):
        ac_group = ac_group.get("id") or ac_group.get("pk")
    if ac_group is not None:
        payload["ac_group_id"] = ac_group

    serializer = ACGroupSerializer(obj, data=payload, partial=True)
    if serializer.is_valid():
        updated = serializer.save()
        return JsonResponse(ACGroupSerializer(updated).data, status=200)

    return JsonResponse({"errors": serializer.errors}, status=400)
