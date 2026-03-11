import {
  api,
  apiFetch,
  ApiError,
  clearAuthToken,
  getAuthToken,
  setAuthToken,
} from "./api";
import { API_BASE_URL, API_ENDPOINTS } from "./constants";

type QueryPrimitive = string | number | boolean;
export type QueryValue = QueryPrimitive | null | undefined | QueryPrimitive[];

export function withQuery(
  path: string,
  params?: Record<string, QueryValue>
): string {
  if (!params) return path;
  const search = new URLSearchParams();

  for (const [key, value] of Object.entries(params)) {
    if (value === null || value === undefined || value === "") continue;
    if (Array.isArray(value)) {
      value
        .filter((item) => item !== null && item !== undefined && item !== "")
        .forEach((item) => search.append(key, String(item)));
      continue;
    }
    search.append(key, String(value));
  }

  const query = search.toString();
  return query ? `${path}?${query}` : path;
}

export function createUploadFormData(
  file: Blob | File,
  fieldName = "file",
  fallbackName = "upload.csv"
): FormData {
  const formData = new FormData();
  const FileCtor: typeof File | undefined =
    typeof File !== "undefined" ? File : undefined;
  const hasName = typeof (file as File).name === "string";

  if (FileCtor && !(file instanceof FileCtor)) {
    const inferredName = hasName ? (file as File).name : fallbackName;
    const constructed = new FileCtor([file], inferredName || fallbackName, {
      type: (file as Blob).type || "application/octet-stream",
    });
    formData.append(fieldName, constructed);
    return formData;
  }

  if (file instanceof Blob && !hasName) {
    formData.append(fieldName, file, fallbackName);
  } else {
    formData.append(fieldName, file as File);
  }

  return formData;
}

export function parseFileNameFromDisposition(
  disposition: string | null | undefined
): string | undefined {
  if (!disposition) return undefined;
  // RFC5987 style: filename*=charset''encoded
  const starMatch = disposition.match(/filename\*\s*=\s*([^;]+)/i);
  if (starMatch && starMatch[1]) {
    let raw = starMatch[1].trim();
    // remove surrounding quotes if present
    raw = raw.replace(/^"|"$/g, "");
    const parts = raw.split("''");
    // parts[0] = charset, rest = encoded (may contain additional '' if weird)
    const encoded = parts.length > 1 ? parts.slice(1).join("''") : parts[0];
    try {
      return decodeURIComponent(encoded);
    } catch {
      // Fallback: return the percent-encoded portion (without the charset prefix)
      return encoded;
    }
  }

  // Quoted filename may contain semicolons; prefer quoted match first
  const quotedMatch = disposition.match(/filename\s*=\s*"([^"]+)"/i);
  if (quotedMatch && quotedMatch[1]) {
    return quotedMatch[1];
  }

  // Unquoted filename (until semicolon or end)
  const plainMatch = disposition.match(/filename\s*=\s*([^;\s]+)/i);
  if (plainMatch && plainMatch[1]) {
    return plainMatch[1].trim().replace(/^"|"$/g, "");
  }

  return undefined;
}

export type Identifier = string | number;

export type Company = {
  id: string;
  name: string;
  display_name?: string;
  is_active: boolean;
  created_at: string;
  [key: string]: unknown;
};

export type User = {
  id: Identifier;
  email: string;
  name?: string;
  [key: string]: unknown;
};

export type Template = {
  id: Identifier;
  name: string;
  content?: string;
  description?: string;
  created_at?: string;
  updated_at?: string;
  [key: string]: unknown;
};

export type Vendor = {
  id: Identifier;
  name: string;
  email?: string;
  whatsapp_number?: string;
  default_template_id?: Identifier | null;
  [key: string]: unknown;
};

export type Invoice = {
  id: Identifier;
  invoice_number?: string;
  vendor_id?: Identifier;
  payment_amount?: number;
  invoice_date?: string;
  status?: string;
  [key: string]: unknown;
};

export type Reminder = {
  id: Identifier;
  invoice_id: Identifier;
  template_id?: Identifier | null;
  message_content?: string;
  [key: string]: unknown;
};

export type SalesRecordValue = string | number | boolean | null | undefined;
export type SalesRecord = Record<string, SalesRecordValue>;

export type SalesRankingEntry = Record<string, SalesRecordValue> & {
  total_sales?: SalesRecordValue;
  value?: SalesRecordValue;
  total?: SalesRecordValue;
};

type NumericLike = string | number | null | undefined;

export type SalesRecordAggregates = {
  total_sales?: NumericLike;
  total_orders?: NumericLike;
  total_quantity?: NumericLike;
  average_order_value?: NumericLike;
  latest_month_label?: string | null;
  by_vendor?: SalesRankingEntry[];
  top_vendors_by_sales?: SalesRankingEntry[];
  by_category?: SalesRankingEntry[];
  top_products_by_sales?: SalesRankingEntry[];
  top_cat_no_by_sales?: SalesRankingEntry[];
  [key: string]: unknown;
};

export type AccountReference = {
  id: string;
  name?: string | null;
  code?: string | null;
};

export type AccountContact = {
  address_line?: string | null;
  city?: AccountReference | null;
  state?: AccountReference | null;
  country?: AccountReference | null;
  pin_code?: string | null;
  phone?: string | null;
  mobile_ccode?: string | null;
  mobile?: string | null;
  email?: string | null;
};

export type AccountBank = {
  bank_name?: string | null;
  branch?: string | null;
  ifsc?: string | null;
  account_number?: string | null;
  upi_id?: string | null;
};

export type AccountTax = {
  gstin?: string | null;
  pan?: string | null;
  tan?: string | null;
  tcs?: string | null;
  tds?: string | null;
  hm_no?: string | null;
  cst_no?: string | null;
};

export type AccountOpeningBalance = {
  balance_date?: string | null;
  gold_fine?: string | null;
  gold_drcr?: string | null;
  silver_fine?: string | null;
  silver_drcr?: string | null;
  amount?: string | null;
  amount_drcr?: string | null;
  profit_pct?: string | null;
};

export type Account = {
  id: string;
  company?: string | null;
  branch?: AccountReference | null;
  account_no?: string | null;
  account_name?: string | null;
  group_code?: string | null;
  location?: AccountReference | null;
  remarks?: string | null;
  status?: string | null;
  created_by?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  contact?: AccountContact | null;
  bank?: AccountBank | null;
  tax?: AccountTax | null;
  opening_balance?: AccountOpeningBalance | null;
};

export type Voucher = {
  id: string;
  voucher_number?: string | null;
  bill_no?: string | null;
  date?: string | null;
  item_name?: string | null;
  account?: Account | string | null;
  advance_payment_received?: number | null;
  amount?: number | null;
  status?: string | null;
  [key: string]: unknown;
};

export type VouchersListResponse = {
  count: number;
  next: string | null;
  previous: string | null;
  results: Voucher[];
};

export type AccountsListResponse = {
  count: number;
  next: string | null;
  previous: string | null;
  results: Account[];
};

export type AccountsQueryParams = {
  page?: number;
  page_size?: number;
  search?: string;
  group?: string;
  status?: string;
};

export type AccountsMastersBranch = {
  id: string;
  name: string;
  code?: string | null;
};

export type AccountsMastersLocation = {
  id: string;
  name: string;
};

export type AccountsMastersState = {
  id: string;
  name: string;
  code?: string | null;
  country_id?: string | null;
};

export type AccountsMastersCity = {
  id: string;
  name: string;
  code?: string | null;
  state_id?: string | null;
  country_id?: string | null;
};

export type AccountsMastersCountry = {
  id: string;
  name: string;
  code?: string | null;
};

export type AccountsMastersResponse = {
  branches: AccountsMastersBranch[];
  locations: AccountsMastersLocation[];
  states: AccountsMastersState[];
  cities: AccountsMastersCity[];
  countries: AccountsMastersCountry[];
};

export type AccountsMastersQuery = {
  state?: string;
  state_id?: string;
  stateId?: string;
};

export type AccountPayload = {
  account_no?: string;
  account_name?: string;
  group_code?: string;
  branch?: { id: string } | null;
  locationId?: string | null;
  status?: string;
  remarks?: string | null;
  contact?: {
    address_line?: string | null;
    city?: { id: string } | null;
    state?: { id: string } | null;
    stateId?: string | null;
    state_id?: string | null;
    country?: { id: string } | null;
    country_id?: string | null;
    phone?: string | null;
    email?: string | null;
    pin_code?: string | null;
  } | null;
  bank?: {
    bank_name?: string | null;
    branch?: string | null;
    ifsc?: string | null;
    account_number?: string | null;
    upi_id?: string | null;
  } | null;
  tax?: {
    gstin?: string | null;
    pan?: string | null;
    tan?: string | null;
    tcs?: string | null;
    tds?: string | null;
    hm_no?: string | null;
    cst_no?: string | null;
  } | null;
  opening_balance?: {
    balance_date?: string | null;
    gold_fine?: string | null;
    gold_drcr?: string | null;
    silver_fine?: string | null;
    silver_drcr?: string | null;
    amount?: string | null;
    amount_drcr?: string | null;
    profit_pct?: string | null;
  } | null;
};

export type PaginatedResponse<T> = {
  items: T[];
  results?: T[];
  total?: number;
  page?: number;
  page_size?: number;
  total_pages?: number;
  [key: string]: unknown;
};

export type LoginPayload = {
  email: string;
  password: string;
};

export type LoginResponse = {
  access_token?: string;
  accessToken?: string;
  refresh_token?: string;
  token_type?: string;
  user?: User;
  [key: string]: unknown;
};

export type UploadSummary = {
  imported?: number;
  skipped?: number;
  [key: string]: unknown;
};

export type SalesRecordListParams = {
  page?: number;
  page_size?: number;
  [key: string]: QueryValue;
};

export type ExportSalesRecordsPayload = {
  filters?: Record<string, unknown>;
  file_name?: string;
  include_columns?: string[];
};

export type ExportSalesRecordsResult = {
  blob: Blob;
  fileName?: string;
};

export type HealthResponse = {
  status?: string;
  [key: string]: unknown;
};

export function normalizePaginated<T>(
  data: PaginatedResponse<T> | T[] | undefined
): PaginatedResponse<T> {
  // Accepts either an array, a paginated shape, or undefined and
  // returns a normalized PaginatedResponse with an `items` array.
  if (Array.isArray(data)) {
    return { items: data, total: data.length };
  }

  if (!data) {
    return { items: [] };
  }

  // If the object only has `results` (common DRF shape), use that as items.
  if (!('items' in data) && Array.isArray((data as any).results)) {
    return Object.assign({}, data as any, { items: (data as any).results }) as PaginatedResponse<T>;
  }

  // If items missing, ensure we at least provide an empty array while preserving
  // any other fields (page, total, extras).
  if (!('items' in data)) {
    return Object.assign({}, data as any, { items: [] }) as PaginatedResponse<T>;
  }

  // Already normalized
  return data as PaginatedResponse<T>;
}

// Company endpoints
export async function companiesList(): Promise<Company[]> {
  const data = await api.get<PaginatedResponse<Company> | Company[]>(
    API_ENDPOINTS.COMPANIES
  );
  return normalizePaginated(data).items;
}

export async function companyCreate(body: Partial<Company>) {
  return api.post<Company>(API_ENDPOINTS.COMPANIES, body);
}

export async function companyUpdate(id: Identifier, body: Partial<Company>) {
  return api.put<Company>(`${API_ENDPOINTS.COMPANIES}${id}/`, body);
}

export async function companyDelete(id: Identifier) {
  return api.delete<void>(`${API_ENDPOINTS.COMPANIES}${id}/`);
}

export async function accountsList(
  params?: AccountsQueryParams
): Promise<AccountsListResponse> {
  return api.get<AccountsListResponse>(
    withQuery(API_ENDPOINTS.ACCOUNTS.ROOT, params)
  );
}

export async function accountDetail(id: Identifier): Promise<Account> {
  return api.get<Account>(API_ENDPOINTS.ACCOUNTS.DETAIL(id));
}

export async function accountCreate(payload: AccountPayload): Promise<Account> {
  return api.post<Account>(API_ENDPOINTS.ACCOUNTS.ROOT, payload);
}

export async function accountUpdate(
  id: Identifier,
  payload: AccountPayload
): Promise<Account> {
  return api.patch<Account>(API_ENDPOINTS.ACCOUNTS.DETAIL(id), payload);
}

export async function accountDelete(id: Identifier) {
  await api.delete<void>(API_ENDPOINTS.ACCOUNTS.DETAIL(id));
}

export type ACGroupMaster = { id: string; name: string };

export type ACGroup = {
  id: string;
  ac_group?: ACGroupMaster | null;
  ac_group_id?: string | null;
  incl_in_sale?: "YES" | "NO" | null;
  incl_in_pur?: "YES" | "NO" | null;
  incl_in_out?: "YES" | "NO" | null;
  incl_in_ir?: "YES" | "NO" | null;
  address_req?: "YES" | "NO" | null;
  restrict_credit_facility?: "YES" | "NO" | null;
  created_at?: string | null;
  updated_at?: string | null;
};

export async function acGroupMastersList(): Promise<ACGroupMaster[]> {
  const data = await api.get<{ ac_groups: ACGroupMaster[] }>(
    API_ENDPOINTS.ACCOUNTS.AC_GROUPS.MASTERS
  );
  return data?.ac_groups ?? [];
}

export type SubAccount = {
  id: string;
  account?: { id: string; name?: string } | string | null;
  account_detail?: { id: string; name?: string | null } | null;
  account_id?: string | null;
  sub_account_name?: string | null;
  address?: string | null;
  phone_number?: string | null;
  ring_size?: string | null;
  bangle_size?: string | null;
  gender?: string | null;
  item_name?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
};

export async function accountsDropdown(): Promise<{ id: string; name: string }[]> {
  const data = await api.get<{ accounts: { id: string; name: string }[] }>(
    API_ENDPOINTS.ACCOUNTS.DROPDOWN
  );
  return data?.accounts ?? [];
}

export async function subaccountsList(
  params?: Record<string, QueryValue>
): Promise<PaginatedResponse<SubAccount>> {
  const data = await api.get<PaginatedResponse<SubAccount> | SubAccount[]>(
    withQuery(API_ENDPOINTS.ACCOUNTS.SUBACCOUNTS.ROOT, params)
  );
  return normalizePaginated(data) as PaginatedResponse<SubAccount>;
}

export async function subaccountCreate(payload: Partial<SubAccount>): Promise<SubAccount> {
  return api.post<SubAccount>(API_ENDPOINTS.ACCOUNTS.SUBACCOUNTS.ROOT, payload);
}

export async function subaccountDetail(id: Identifier): Promise<SubAccount> {
  return api.get<SubAccount>(API_ENDPOINTS.ACCOUNTS.SUBACCOUNTS.DETAIL(id));
}

export async function subaccountUpdate(id: Identifier, payload: Partial<SubAccount>): Promise<SubAccount> {
  return api.patch<SubAccount>(API_ENDPOINTS.ACCOUNTS.SUBACCOUNTS.DETAIL(id), payload);
}

export async function subaccountDelete(id: Identifier) {
  await api.delete<void>(API_ENDPOINTS.ACCOUNTS.SUBACCOUNTS.DETAIL(id));
}

export async function acGroupsList(
  params?: Record<string, QueryValue>
): Promise<PaginatedResponse<ACGroup>> {
  const data = await api.get<PaginatedResponse<ACGroup> | ACGroup[]>(
    withQuery(API_ENDPOINTS.ACCOUNTS.AC_GROUPS.ROOT, params)
  );
  return normalizePaginated(data) as PaginatedResponse<ACGroup>;
}

export async function acGroupCreate(
  payload: Partial<ACGroup>
): Promise<ACGroup> {
  return api.post<ACGroup>(API_ENDPOINTS.ACCOUNTS.AC_GROUPS.ROOT, payload);
}

export async function acGroupDetail(id: Identifier): Promise<ACGroup> {
  return api.get<ACGroup>(API_ENDPOINTS.ACCOUNTS.AC_GROUPS.DETAIL(id));
}

export async function acGroupUpdate(
  id: Identifier,
  payload: Partial<ACGroup>
): Promise<ACGroup> {
  return api.patch<ACGroup>(API_ENDPOINTS.ACCOUNTS.AC_GROUPS.DETAIL(id), payload);
}

export async function acGroupDelete(id: Identifier) {
  await api.delete<void>(API_ENDPOINTS.ACCOUNTS.AC_GROUPS.DETAIL(id));
}

export type ApprovalLoose = {
  id: string;
  company?: string | null;
  account?: { id: string; name?: string } | string | null;
  account_id?: string | null;
  account_detail?: { id: string; name?: string | null } | null;
  item_name?: { id: string; name?: string } | string | null;
  item_name_id?: string | null;
  order_number?: string | null;
  stamp?: { id: string; name?: string } | string | null;
  remark?: string | null;
  piece?: number | null;
  gross_wt?: number | null;
  net_wt?: number | null;
  unit?: { id: string; name?: string } | string | null;
  tunch?: number | null;
  rate?: number | null;
  created_at?: string | null;
  updated_at?: string | null;
};

export async function approvalLooseCreate(payload: Partial<ApprovalLoose>): Promise<ApprovalLoose> {
  return api.post<ApprovalLoose>(API_ENDPOINTS.VOUCHERS.PAYMENTS.APPROVAL_LOOSE.ROOT, payload);
}

export async function approvalLooseList(params?: Record<string, QueryValue>): Promise<PaginatedResponse<ApprovalLoose>> {
  const data = await api.get<PaginatedResponse<ApprovalLoose> | ApprovalLoose[]>(
    withQuery(API_ENDPOINTS.VOUCHERS.PAYMENTS.APPROVAL_LOOSE.ROOT, params)
  );
  return normalizePaginated(data) as PaginatedResponse<ApprovalLoose>;
}

export async function approvalTagCreate(payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.post(API_ENDPOINTS.VOUCHERS.PAYMENTS.APPROVAL_TAG.ROOT, payload);
}

export async function approvalTagList(params?: Record<string, QueryValue>): Promise<PaginatedResponse<Record<string, any>>> {
  const data = await api.get<PaginatedResponse<Record<string, any>> | Record<string, any>[]>(
    withQuery(API_ENDPOINTS.VOUCHERS.PAYMENTS.APPROVAL_TAG.ROOT, params)
  );
  return normalizePaginated(data) as PaginatedResponse<Record<string, any>>;
}

export async function purAndApprovalCreate(payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.post(API_ENDPOINTS.VOUCHERS.PAYMENTS.PUR_AND_APPROVAL.ROOT, payload);
}

export async function purAndApprovalList(params?: Record<string, QueryValue>): Promise<PaginatedResponse<Record<string, any>>> {
  const data = await api.get<PaginatedResponse<Record<string, any>> | Record<string, any>[]>(
    withQuery(API_ENDPOINTS.VOUCHERS.PAYMENTS.PUR_AND_APPROVAL.ROOT, params)
  );
  return normalizePaginated(data) as PaginatedResponse<Record<string, any>>;
}

export async function purchaseDiamondCreate(payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.post(API_ENDPOINTS.VOUCHERS.PAYMENTS.PURCHASE_DIAMOND.ROOT, payload);
}

export async function purchaseDiamondList(params?: Record<string, QueryValue>): Promise<PaginatedResponse<Record<string, any>>> {
  const data = await api.get<PaginatedResponse<Record<string, any>> | Record<string, any>[]>(
    withQuery(API_ENDPOINTS.VOUCHERS.PAYMENTS.PURCHASE_DIAMOND.ROOT, params)
  );
  return normalizePaginated(data) as PaginatedResponse<Record<string, any>>;
}

export async function purchaseMCreate(payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.post<Record<string, any>>(API_ENDPOINTS.VOUCHERS.PAYMENTS.PURCHASE_M.ROOT, payload);
}

export async function purchaseMList(params?: Record<string, QueryValue>): Promise<PaginatedResponse<Record<string, any>>> {
  const data = await api.get<PaginatedResponse<Record<string, any>> | Record<string, any>[]>(
    withQuery(API_ENDPOINTS.VOUCHERS.PAYMENTS.PURCHASE_M.ROOT, params)
  );
  return normalizePaginated(data) as PaginatedResponse<Record<string, any>>;
}

export async function purchaseMDetail(id: Identifier): Promise<Record<string, any>> {
  return api.get<Record<string, any>>(API_ENDPOINTS.VOUCHERS.PAYMENTS.PURCHASE_M.DETAIL(id));
}

export async function purchaseMUpdate(id: Identifier, payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.patch<Record<string, any>>(API_ENDPOINTS.VOUCHERS.PAYMENTS.PURCHASE_M.DETAIL(id), payload);
}

export async function purchaseMDelete(id: Identifier): Promise<void> {
  await api.delete<void>(API_ENDPOINTS.VOUCHERS.PAYMENTS.PURCHASE_M.DETAIL(id));
}

export async function purchaseTagwiseCreate(payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.post<Record<string, any>>(API_ENDPOINTS.VOUCHERS.PAYMENTS.PURCHASE_TAGWISE.ROOT, payload);
}

export async function purchaseTagwiseList(params?: Record<string, QueryValue>): Promise<PaginatedResponse<Record<string, any>>> {
  const data = await api.get<PaginatedResponse<Record<string, any>> | Record<string, any>[]>(
    withQuery(API_ENDPOINTS.VOUCHERS.PAYMENTS.PURCHASE_TAGWISE.ROOT, params)
  );
  return normalizePaginated(data) as PaginatedResponse<Record<string, any>>;
}

export async function purchaseTagwiseDetail(id: Identifier): Promise<Record<string, any>> {
  return api.get<Record<string, any>>(API_ENDPOINTS.VOUCHERS.PAYMENTS.PURCHASE_TAGWISE.DETAIL(id));
}

export async function purchaseTagwiseUpdate(id: Identifier, payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.patch<Record<string, any>>(API_ENDPOINTS.VOUCHERS.PAYMENTS.PURCHASE_TAGWISE.DETAIL(id), payload);
}

export async function purchaseTagwiseDelete(id: Identifier): Promise<void> {
  await api.delete<void>(API_ENDPOINTS.VOUCHERS.PAYMENTS.PURCHASE_TAGWISE.DETAIL(id));
}

export async function repairCreate(payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.post<Record<string, any>>(API_ENDPOINTS.VOUCHERS.PAYMENTS.REPAIR.ROOT, payload);
}

export async function repairList(params?: Record<string, QueryValue>): Promise<PaginatedResponse<Record<string, any>>> {
  const data = await api.get<PaginatedResponse<Record<string, any>> | Record<string, any>[]>(
    withQuery(API_ENDPOINTS.VOUCHERS.PAYMENTS.REPAIR.ROOT, params)
  );
  return normalizePaginated(data) as PaginatedResponse<Record<string, any>>;
}

export async function repairDetail(id: Identifier): Promise<Record<string, any>> {
  return api.get<Record<string, any>>(API_ENDPOINTS.VOUCHERS.PAYMENTS.REPAIR.DETAIL(id));
}

export async function repairUpdate(id: Identifier, payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.patch<Record<string, any>>(API_ENDPOINTS.VOUCHERS.PAYMENTS.REPAIR.DETAIL(id), payload);
}

export async function repairDelete(id: Identifier): Promise<void> {
  await api.delete<void>(API_ENDPOINTS.VOUCHERS.PAYMENTS.REPAIR.DETAIL(id));
}

export async function repairIssueCreate(payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.post<Record<string, any>>(API_ENDPOINTS.ISSUES.REPAIR_ISSUES.ROOT, payload);
}

export async function repairIssueList(params?: Record<string, QueryValue>): Promise<PaginatedResponse<Record<string, any>>> {
  const data = await api.get<PaginatedResponse<Record<string, any>> | Record<string, any>[]>(
    withQuery(API_ENDPOINTS.ISSUES.REPAIR_ISSUES.ROOT, params)
  );
  return normalizePaginated(data) as PaginatedResponse<Record<string, any>>;
}

export async function repairIssueDetail(id: Identifier): Promise<Record<string, any>> {
  return api.get<Record<string, any>>(API_ENDPOINTS.ISSUES.REPAIR_ISSUES.DETAIL(id));
}

export async function repairIssueUpdate(id: Identifier, payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.patch<Record<string, any>>(API_ENDPOINTS.ISSUES.REPAIR_ISSUES.DETAIL(id), payload);
}

export async function repairIssueDelete(id: Identifier): Promise<void> {
  await api.delete<void>(API_ENDPOINTS.ISSUES.REPAIR_ISSUES.DETAIL(id));
}

export async function accountReportList(params?: Record<string, QueryValue>): Promise<PaginatedResponse<Record<string, any>>> {
  const data = await api.get<PaginatedResponse<Record<string, any>> | Record<string, any>[]>(
    withQuery(API_ENDPOINTS.REPORTS.ACCOUNT_REPORT.ROOT, params)
  );
  return normalizePaginated(data) as PaginatedResponse<Record<string, any>>;
}

// Vouchers endpoints (scaffold)
export async function vouchersList(
  params?: Record<string, QueryValue>
): Promise<VouchersListResponse> {
  return api.get<VouchersListResponse>(
    withQuery(API_ENDPOINTS.VOUCHERS.ROOT, params)
  );
}

export async function vouchersArchivesList(
  params?: Record<string, QueryValue>
): Promise<VouchersListResponse> {
  return api.get<VouchersListResponse>(withQuery(API_ENDPOINTS.VOUCHERS.ROOT + "archives/", params));
}

export async function vouchersAggregates(): Promise<{
  total: number;
  with_advance: number;
  recent_7_days: number;
}> {
  return api.get<{
    total: number;
    with_advance: number;
    recent_7_days: number;
  }>(API_ENDPOINTS.VOUCHERS.AGGREGATES);
}

export async function vouchersMasters(): Promise<{
  series: { id: string; name: string }[];
  stamps: { id: string; name: string; code?: string | null }[];
  base_metals: { id: string; name: string; code?: string | null }[];
}> {
  return api.get(API_ENDPOINTS.VOUCHERS.MASTERS);
}

// Per-master endpoints (item names, clarities, shapes, units)
export async function vouchersItemNames(): Promise<{ item_names: { id: string; name: string; code?: string | null }[] }> {
  return api.get(API_ENDPOINTS.VOUCHERS.MASTERS + "item-names/");
}

export async function vouchersClarities(): Promise<{ clarities: { id: string; name: string; code?: string | null }[] }>{
  return api.get(API_ENDPOINTS.VOUCHERS.MASTERS + "clarities/");
}

export async function vouchersShapes(): Promise<{ shapes: { id: string; name: string; code?: string | null }[] }>{
  return api.get(API_ENDPOINTS.VOUCHERS.MASTERS + "shapes/");
}

export async function vouchersUnits(): Promise<{ units: { id: string; name: string; code?: string | null }[] }>{
  return api.get(API_ENDPOINTS.VOUCHERS.MASTERS + "units/");
}

export async function voucherDetail(id: Identifier): Promise<Voucher> {
  return api.get<Voucher>(API_ENDPOINTS.VOUCHERS.DETAIL(id));
}

export async function voucherCreate(
  payload: Partial<Voucher>
): Promise<Voucher> {
  return api.post<Voucher>(API_ENDPOINTS.VOUCHERS.ROOT, payload);
}

export async function voucherUpdate(
  id: Identifier,
  payload: Partial<Voucher>
): Promise<Voucher> {
  return api.patch<Voucher>(API_ENDPOINTS.VOUCHERS.DETAIL(id), payload);
}

export async function voucherDelete(id: Identifier) {
  await api.delete<void>(API_ENDPOINTS.VOUCHERS.DETAIL(id));
}

// Archives (pending queries) helpers
export async function archiveDelete(id: Identifier): Promise<void> {
  await api.delete<void>(`/vouchers/archives/${id}/`);
}

export async function exportArchive(id: Identifier): Promise<{ blob: Blob; fileName?: string }> {
  const token = getAuthToken();
  const response = await fetch(`${API_BASE_URL}/vouchers/archives/${id}/export/`, {
    method: "GET",
    credentials: "include",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const message = (typeof data.detail === "string" && data.detail) || "Failed to export archive";
    throw new ApiError(response.status, "EXPORT_FAILED", message);
  }

  const blob = await response.blob();
  const fileName = parseFileNameFromDisposition(response.headers.get("content-disposition"));
  return { blob, fileName };
}

// Sales endpoints (new)
export async function salesList(
  params?: Record<string, QueryValue>
): Promise<VouchersListResponse> {
  return api.get<VouchersListResponse>(withQuery(API_ENDPOINTS.SALES.ROOT, params));
}

export async function saleDetail(id: Identifier): Promise<Voucher> {
  return api.get<Voucher>(API_ENDPOINTS.SALES.DETAIL(id));
}

export async function saleCreate(payload: Partial<Voucher>): Promise<Voucher> {
  return api.post<Voucher>(API_ENDPOINTS.SALES.ROOT, payload);
}

export async function saleUpdate(id: Identifier, payload: Partial<Voucher>): Promise<Voucher> {
  return api.patch<Voucher>(API_ENDPOINTS.SALES.DETAIL(id), payload);
}

export async function saleDelete(id: Identifier) {
  await api.delete<void>(API_ENDPOINTS.SALES.DETAIL(id));
}

// Pur. Return endpoints
export async function purReturnOverview(): Promise<Record<string, any>> {
  return api.get<Record<string, any>>(API_ENDPOINTS.PUR_RETURN.OVERVIEW);
}

export async function purReturnList(
  params?: Record<string, QueryValue>
): Promise<PaginatedResponse<Record<string, any>>> {
  const data = await api.get<PaginatedResponse<Record<string, any>> | Record<string, any>[]>(
    withQuery(API_ENDPOINTS.PUR_RETURN.LIST, params)
  );
  return normalizePaginated(data) as PaginatedResponse<Record<string, any>>;
}

export async function purReturnDetail(id: Identifier): Promise<Record<string, any>> {
  return api.get<Record<string, any>>(API_ENDPOINTS.PUR_RETURN.DETAIL(id));
}

export async function purReturnCreate(payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.post<Record<string, any>>(API_ENDPOINTS.PUR_RETURN.ROOT, payload);
}

export async function purReturnUpdate(id: Identifier, payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.patch<Record<string, any>>(API_ENDPOINTS.PUR_RETURN.DETAIL(id), payload);
}

export async function receiveOverview(): Promise<Record<string, any>> {
  return api.get<Record<string, any>>(API_ENDPOINTS.RECEIVE.OVERVIEW);
}

export async function receiveList(
  params?: Record<string, QueryValue>
): Promise<PaginatedResponse<Record<string, any>>> {
  const data = await api.get<PaginatedResponse<Record<string, any>> | Record<string, any>[]>(
    withQuery(API_ENDPOINTS.RECEIVE.LIST, params)
  );
  return normalizePaginated(data) as PaginatedResponse<Record<string, any>>;
}

export async function receiveDetail(id: Identifier): Promise<Record<string, any>> {
  return api.get<Record<string, any>>(API_ENDPOINTS.RECEIVE.DETAIL(id));
}

export async function receiveCreate(payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.post<Record<string, any>>(API_ENDPOINTS.RECEIVE.ROOT, payload);
}

export async function receiveUpdate(id: Identifier, payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.patch<Record<string, any>>(API_ENDPOINTS.RECEIVE.DETAIL(id), payload);
}

export async function receiveDelete(id: Identifier): Promise<void> {
  await api.delete<void>(API_ENDPOINTS.RECEIVE.DETAIL(id));
}

export async function receiptOverview(): Promise<Record<string, any>> {
  return api.get<Record<string, any>>(API_ENDPOINTS.RECEIPT.OVERVIEW);
}

export async function receiptList(
  params?: Record<string, QueryValue>
): Promise<PaginatedResponse<Record<string, any>>> {
  const data = await api.get<PaginatedResponse<Record<string, any>> | Record<string, any>[]>(
    withQuery(API_ENDPOINTS.RECEIPT.LIST, params)
  );
  return normalizePaginated(data) as PaginatedResponse<Record<string, any>>;
}

export async function receiptDetail(id: Identifier): Promise<Record<string, any>> {
  return api.get<Record<string, any>>(API_ENDPOINTS.RECEIPT.DETAIL(id));
}

export async function receiptCreate(payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.post<Record<string, any>>(API_ENDPOINTS.RECEIPT.ROOT, payload);
}

export async function receiptUpdate(id: Identifier, payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.patch<Record<string, any>>(API_ENDPOINTS.RECEIPT.DETAIL(id), payload);
}

export async function receiptDelete(id: Identifier): Promise<void> {
  await api.delete<void>(API_ENDPOINTS.RECEIPT.DETAIL(id));
}

export async function purReturnDelete(id: Identifier): Promise<void> {
  await api.delete<void>(API_ENDPOINTS.PUR_RETURN.DETAIL(id));
}

// Sales Return endpoints
export async function salesReturnOverview(): Promise<Record<string, any>> {
  return api.get<Record<string, any>>(API_ENDPOINTS.SALES_RETURN.OVERVIEW);
}

export async function salesReturnList(
  params?: Record<string, QueryValue>
): Promise<PaginatedResponse<Record<string, any>>> {
  const data = await api.get<PaginatedResponse<Record<string, any>> | Record<string, any>[]>(
    withQuery(API_ENDPOINTS.SALES_RETURN.LIST, params)
  );
  return normalizePaginated(data) as PaginatedResponse<Record<string, any>>;
}

export async function salesReturnDetail(id: Identifier): Promise<Record<string, any>> {
  return api.get<Record<string, any>>(API_ENDPOINTS.SALES_RETURN.DETAIL(id));
}

export async function salesReturnCreate(payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.post<Record<string, any>>(API_ENDPOINTS.SALES_RETURN.ROOT, payload);
}

export async function salesReturnUpdate(id: Identifier, payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.patch<Record<string, any>>(API_ENDPOINTS.SALES_RETURN.DETAIL(id), payload);
}

export async function salesReturnDelete(id: Identifier): Promise<void> {
  await api.delete<void>(API_ENDPOINTS.SALES_RETURN.DETAIL(id));
}

// Payment endpoints
export async function paymentsList(
  params?: Record<string, QueryValue>
): Promise<PaginatedResponse<Record<string, any>>> {
  const data = await api.get<PaginatedResponse<Record<string, any>> | Record<string, any>[]>(
    withQuery(API_ENDPOINTS.PAYMENTS.PAYMENT.ROOT, params)
  );
  return normalizePaginated(data);
}

export async function paymentDetail(id: Identifier): Promise<Record<string, any>> {
  return api.get<Record<string, any>>(API_ENDPOINTS.PAYMENTS.PAYMENT.DETAIL(id));
}

export async function paymentCreate(payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.post<Record<string, any>>(API_ENDPOINTS.PAYMENTS.PAYMENT.ROOT, payload);
}

export async function paymentUpdate(id: Identifier, payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.patch<Record<string, any>>(API_ENDPOINTS.PAYMENTS.PAYMENT.DETAIL(id), payload);
}

export async function paymentDelete(id: Identifier): Promise<void> {
  await api.delete<void>(API_ENDPOINTS.PAYMENTS.PAYMENT.DETAIL(id));
}

// Helpers: masters & aggregates for payments
export async function paymentMasters(): Promise<{ accounts: { id: string; name?: string }[]; sub_accounts: SubAccount[] }> {
  return api.get<{ accounts: { id: string; name?: string }[]; sub_accounts: SubAccount[] }>(
    "/payments/payment/masters/"
  );
}

export async function paymentAggregates(): Promise<{ total?: number; recent_7_days?: number; sum_dr?: number; sum_cr?: number }> {
  return api.get<{ total?: number; recent_7_days?: number; sum_dr?: number; sum_cr?: number }>(
    "/payments/payment/aggregates/"
  );
}

// Journal endpoints
export async function journalsList(
  params?: Record<string, QueryValue>
): Promise<PaginatedResponse<Record<string, any>>> {
  const data = await api.get<PaginatedResponse<Record<string, any>> | Record<string, any>[]>(
    withQuery(API_ENDPOINTS.PAYMENTS.JOURNAL.ROOT, params)
  );
  return normalizePaginated(data);
}

export async function journalDetail(id: Identifier): Promise<Record<string, any>> {
  return api.get<Record<string, any>>(API_ENDPOINTS.PAYMENTS.JOURNAL.DETAIL(id));
}

export async function journalCreate(payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.post<Record<string, any>>(API_ENDPOINTS.PAYMENTS.JOURNAL.ROOT, payload);
}

export async function journalUpdate(id: Identifier, payload: Partial<Record<string, any>>): Promise<Record<string, any>> {
  return api.patch<Record<string, any>>(API_ENDPOINTS.PAYMENTS.JOURNAL.DETAIL(id), payload);
}

export async function journalDelete(id: Identifier): Promise<void> {
  await api.delete<void>(API_ENDPOINTS.PAYMENTS.JOURNAL.DETAIL(id));
}

// Journal masters & aggregates (reuse payment masters if needed)
export async function journalMasters(): Promise<{ accounts: { id: string; name?: string }[]; sub_accounts: SubAccount[] }> {
  return api.get<{ accounts: { id: string; name?: string }[]; sub_accounts: SubAccount[] }>(
    "/payments/journal/masters/"
  );
}

export async function journalAggregates(): Promise<{ total?: number; recent_7_days?: number; sum_dr?: number; sum_cr?: number }> {
  return api.get<{ total?: number; recent_7_days?: number; sum_dr?: number; sum_cr?: number }>(
    "/payments/journal/aggregates/"
  );
}

export async function accountsMasters(
  params?: AccountsMastersQuery
): Promise<AccountsMastersResponse> {
  return api.get<AccountsMastersResponse>(
    withQuery(API_ENDPOINTS.ACCOUNTS.MASTERS, params)
  );
}

async function login(payload: LoginPayload): Promise<LoginResponse> {
  const response = await api.post<LoginResponse>(
    API_ENDPOINTS.AUTH.LOGIN,
    payload
  );
  const token =
    response?.access_token || response?.accessToken || response?.token;
  if (typeof token === "string" && token) {
    setAuthToken(token);
  }
  return response;
}

async function logout(): Promise<Record<string, unknown>> {
  let data: Record<string, unknown> | undefined;
  try {
    data = await apiFetch<Record<string, unknown>>(API_ENDPOINTS.AUTH.LOGOUT, {
      method: "POST",
      skipRefresh: true,
    });
    return data ?? {};
  } finally {
    clearAuthToken();
  }
}

async function refresh(): Promise<Record<string, unknown>> {
  const data = await apiFetch<Record<string, unknown>>(
    API_ENDPOINTS.AUTH.REFRESH,
    { method: "POST", skipRefresh: true }
  );
  const token = data?.access_token || data?.accessToken || data?.token || null;
  if (typeof token === "string" && token) {
    setAuthToken(token);
  }
  return data;
}

async function me(): Promise<User> {
  try {
    return await api.get<User>(API_ENDPOINTS.AUTH.ME);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      return api.get<User>(API_ENDPOINTS.USERS.ME);
    }
    throw error;
  }
}

async function getCurrentUser(): Promise<User> {
  return api.get<User>(API_ENDPOINTS.USERS.ME);
}

async function getHealth(): Promise<HealthResponse> {
  return api.get<HealthResponse>(API_ENDPOINTS.HEALTH);
}

async function listTemplates(): Promise<Template[]> {
  return api.get<Template[]>(API_ENDPOINTS.TEMPLATES.ROOT);
}

async function createTemplate(payload: Partial<Template>): Promise<Template> {
  return api.post<Template>(API_ENDPOINTS.TEMPLATES.ROOT, payload);
}

async function getTemplate(id: Identifier): Promise<Template> {
  return api.get<Template>(API_ENDPOINTS.TEMPLATES.DETAIL(id));
}

async function updateTemplate(
  id: Identifier,
  payload: Partial<Template>
): Promise<Template> {
  return api.put<Template>(API_ENDPOINTS.TEMPLATES.DETAIL(id), payload);
}

async function deleteTemplate(id: Identifier): Promise<Record<string, never>> {
  await api.delete(API_ENDPOINTS.TEMPLATES.DETAIL(id));
  return {};
}

async function createVendor(payload: Partial<Vendor>): Promise<Vendor> {
  return api.post<Vendor>(API_ENDPOINTS.VENDORS.ROOT, payload);
}

async function listVendors(): Promise<Vendor[]> {
  return api.get<Vendor[]>(API_ENDPOINTS.VENDORS.ROOT);
}

async function getVendor(id: Identifier): Promise<Vendor> {
  return api.get<Vendor>(API_ENDPOINTS.VENDORS.DETAIL(id));
}

async function updateVendor(
  id: Identifier,
  payload: Partial<Vendor>
): Promise<Vendor> {
  return api.put<Vendor>(API_ENDPOINTS.VENDORS.DETAIL(id), payload);
}

async function deleteVendor(id: Identifier): Promise<Record<string, never>> {
  await api.delete(API_ENDPOINTS.VENDORS.DETAIL(id));
  return {};
}

async function createInvoice(payload: Partial<Invoice>): Promise<Invoice> {
  return api.post<Invoice>(API_ENDPOINTS.INVOICES.ROOT, payload);
}

async function getInvoice(id: Identifier): Promise<Invoice> {
  return api.get<Invoice>(API_ENDPOINTS.INVOICES.DETAIL(id));
}

async function updateInvoice(
  id: Identifier,
  payload: Partial<Invoice>
): Promise<Invoice> {
  return api.put<Invoice>(API_ENDPOINTS.INVOICES.DETAIL(id), payload);
}

async function deleteInvoice(id: Identifier): Promise<Record<string, never>> {
  await api.delete(API_ENDPOINTS.INVOICES.DETAIL(id));
  return {};
}

async function listPendingInvoices(
  params?: Record<string, QueryValue>
): Promise<PaginatedResponse<Invoice>> {
  const data = await api.get<PaginatedResponse<Invoice> | Invoice[]>(
    withQuery(API_ENDPOINTS.INVOICES.PENDING, params)
  );
  return normalizePaginated(data);
}

async function uploadInvoices(file: Blob | File): Promise<UploadSummary> {
  const formData = createUploadFormData(file, "file", "invoices-upload.xlsx");
  return apiFetch<UploadSummary>(API_ENDPOINTS.INVOICES.UPLOAD, {
    method: "POST",
    body: formData,
  });
}

async function listReminders(): Promise<PaginatedResponse<Reminder>> {
  const data = await api.get<PaginatedResponse<Reminder> | Reminder[]>(
    API_ENDPOINTS.REMINDERS.ROOT
  );
  return normalizePaginated(data);
}

async function listRemindersByInvoice(
  invoiceId: Identifier
): Promise<Reminder[]> {
  return api.get<Reminder[]>(API_ENDPOINTS.REMINDERS.BY_INVOICE(invoiceId));
}

async function getReminder(id: Identifier): Promise<Reminder> {
  return api.get<Reminder>(API_ENDPOINTS.REMINDERS.DETAIL(id));
}

async function sendReminder(payload: Partial<Reminder>): Promise<Reminder> {
  return api.post<Reminder>(API_ENDPOINTS.REMINDERS.ROOT, payload);
}

async function uploadSalesRecords(file: Blob | File): Promise<UploadSummary> {
  const formData = createUploadFormData(
    file,
    "file",
    "sales-records-upload.csv"
  );
  return apiFetch<UploadSummary>(API_ENDPOINTS.SALES_RECORDS.UPLOAD, {
    method: "POST",
    body: formData,
  });
}

async function listSalesRecords(
  params?: SalesRecordListParams
): Promise<PaginatedResponse<SalesRecord>> {
  const data = await api.get<PaginatedResponse<SalesRecord> | SalesRecord[]>(
    withQuery(API_ENDPOINTS.SALES_RECORDS.ROOT, params)
  );
  return normalizePaginated(data);
}

async function getSalesAggregates(): Promise<SalesRecordAggregates> {
  return api.get<SalesRecordAggregates>(API_ENDPOINTS.SALES_RECORDS.AGGREGATES);
}

async function exportSalesRecords(
  payload: ExportSalesRecordsPayload
): Promise<ExportSalesRecordsResult> {
  const token = getAuthToken();
  const response = await fetch(
    `${API_BASE_URL}${API_ENDPOINTS.SALES_RECORDS.EXPORT}`,
    {
      method: "POST",
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        Accept: "text/csv,application/octet-stream",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(payload ?? {}),
    }
  );

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const message =
      (typeof data.detail === "string" && data.detail) ||
      (typeof data.message === "string" && data.message) ||
      "Failed to export records";
    const code = typeof data.code === "string" ? data.code : "UNKNOWN_ERROR";
    throw new ApiError(response.status, code, message);
  }

  const blob = await response.blob();
  const fileName = parseFileNameFromDisposition(
    response.headers.get("content-disposition")
  );
  return { blob, fileName };
}

export async function exportAccount(id: Identifier): Promise<{ blob: Blob; fileName?: string }> {
  const token = getAuthToken();
  const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.ACCOUNTS.EXPORT(id)}`, {
    method: "GET",
    credentials: "include",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const message = (typeof data.detail === "string" && data.detail) || "Failed to export account";
    throw new ApiError(response.status, "EXPORT_FAILED", message);
  }

  const blob = await response.blob();
  const fileName = parseFileNameFromDisposition(response.headers.get("content-disposition"));
  return { blob, fileName };
}

export async function exportAccountsAll(): Promise<{ blob: Blob; fileName?: string }> {
  const token = getAuthToken();
  const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.ACCOUNTS.EXPORT_ALL}`, {
    method: "GET",
    credentials: "include",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const message = (typeof data.detail === "string" && data.detail) || "Failed to export accounts";
    throw new ApiError(response.status, "EXPORT_FAILED", message);
  }

  const blob = await response.blob();
  const fileName = parseFileNameFromDisposition(response.headers.get("content-disposition"));
  return { blob, fileName };
}

export async function exportVoucher(id: Identifier): Promise<{ blob: Blob; fileName?: string }> {
  const token = getAuthToken();
  const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.VOUCHERS.EXPORT(id)}`, {
    method: "GET",
    credentials: "include",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const message = (typeof data.detail === "string" && data.detail) || "Failed to export order";
    throw new ApiError(response.status, "EXPORT_FAILED", message);
  }

  const blob = await response.blob();
  const fileName = parseFileNameFromDisposition(response.headers.get("content-disposition"));
  return { blob, fileName };
}

export async function exportVouchersAll(): Promise<{ blob: Blob; fileName?: string }> {
  const token = getAuthToken();
  const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.VOUCHERS.EXPORT_ALL}`, {
    method: "GET",
    credentials: "include",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const message = (typeof data.detail === "string" && data.detail) || "Failed to export orders";
    throw new ApiError(response.status, "EXPORT_FAILED", message);
  }

  const blob = await response.blob();
  const fileName = parseFileNameFromDisposition(response.headers.get("content-disposition"));
  return { blob, fileName };
}

export async function exportSale(id: Identifier): Promise<{ blob: Blob; fileName?: string }> {
  const token = getAuthToken();
  const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.SALES.EXPORT(id)}`, {
    method: "GET",
    credentials: "include",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const message = (typeof data.detail === "string" && data.detail) || "Failed to export sale";
    throw new ApiError(response.status, "EXPORT_FAILED", message);
  }

  const blob = await response.blob();
  const fileName = parseFileNameFromDisposition(response.headers.get("content-disposition"));
  return { blob, fileName };
}

export async function exportRepair(id: Identifier): Promise<{ blob: Blob; fileName?: string }> {
  const token = getAuthToken();
  const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.VOUCHERS.PAYMENTS.REPAIR.EXPORT(id)}`, {
    method: "GET",
    credentials: "include",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const message = (typeof data.detail === "string" && data.detail) || "Failed to export repair";
    throw new ApiError(response.status, "EXPORT_FAILED", message);
  }

  const blob = await response.blob();
  const fileName = parseFileNameFromDisposition(response.headers.get("content-disposition"));
  return { blob, fileName };
}

export async function exportRepairsAll(): Promise<{ blob: Blob; fileName?: string }> {
  const token = getAuthToken();
  const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.VOUCHERS.PAYMENTS.REPAIR.EXPORT_ALL}`, {
    method: "GET",
    credentials: "include",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const message = (typeof data.detail === "string" && data.detail) || "Failed to export repairs";
    throw new ApiError(response.status, "EXPORT_FAILED", message);
  }

  const blob = await response.blob();
  const fileName = parseFileNameFromDisposition(response.headers.get("content-disposition"));
  return { blob, fileName };
}

export async function exportSalesAll(): Promise<{ blob: Blob; fileName?: string }> {
  const token = getAuthToken();
  const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.SALES.EXPORT_ALL}`, {
    method: "GET",
    credentials: "include",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const message = (typeof data.detail === "string" && data.detail) || "Failed to export sales";
    throw new ApiError(response.status, "EXPORT_FAILED", message);
  }

  const blob = await response.blob();
  const fileName = parseFileNameFromDisposition(response.headers.get("content-disposition"));
  return { blob, fileName };
}

export async function exportSubaccountsAll(): Promise<{ blob: Blob; fileName?: string }> {
  const token = getAuthToken();
  const response = await fetch(`${API_BASE_URL}${API_ENDPOINTS.ACCOUNTS.SUBACCOUNTS.EXPORT}`, {
    method: "GET",
    credentials: "include",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const message = (typeof data.detail === "string" && data.detail) || "Failed to export subaccounts";
    throw new ApiError(response.status, "EXPORT_FAILED", message);
  }

  const blob = await response.blob();
  const fileName = parseFileNameFromDisposition(response.headers.get("content-disposition"));
  return { blob, fileName };
}

export const backend = {
  login,
  logout,
  refresh,
  me,
  getCurrentUser,
  getHealth,
  listTemplates,
  createTemplate,
  getTemplate,
  updateTemplate,
  deleteTemplate,
  createVendor,
  listVendors,
  getVendor,
  updateVendor,
  deleteVendor,
  createInvoice,
  getInvoice,
  updateInvoice,
  deleteInvoice,
  listPendingInvoices,
  uploadInvoices,
  listReminders,
  listRemindersByInvoice,
  getReminder,
  sendReminder,
  uploadSalesRecords,
  listSalesRecords,
  getSalesAggregates,
  exportSalesRecords,
  exportAccount,
  exportAccountsAll,
  exportVoucher,
  exportArchive,
  exportSale,
  exportVouchersAll,
  exportSalesAll,
  exportSubaccountsAll,
  vouchersList,
  approvalLooseCreate,
  approvalLooseList,
  approvalTagCreate,
  approvalTagList,
  purAndApprovalCreate,
  purAndApprovalList,
  purchaseDiamondCreate,
  purchaseDiamondList,
  purchaseMCreate,
  purchaseMList,
  purchaseMDetail,
  purchaseMUpdate,
  purchaseMDelete,
  purchaseTagwiseCreate,
  purchaseTagwiseList,
  purchaseTagwiseDetail,
  purchaseTagwiseUpdate,
  purchaseTagwiseDelete,
  repairCreate,
  repairList,
  repairDetail,
  repairUpdate,
  repairDelete,
  repairIssueCreate,
  repairIssueList,
  repairIssueDetail,
  repairIssueUpdate,
  repairIssueDelete,
  accountReportList,
  voucherDetail,
  voucherCreate,
  voucherUpdate,
  voucherDelete,
  archiveDelete,
  salesList,
  saleDetail,
  saleCreate,
  saleUpdate,
  saleDelete,
  purReturnOverview,
  purReturnList,
  purReturnDetail,
  purReturnCreate,
  purReturnUpdate,
  purReturnDelete,
  receiveOverview,
  receiveList,
  receiveDetail,
  receiveCreate,
  receiveUpdate,
  receiveDelete,
  salesReturnOverview,
  salesReturnList,
  salesReturnDetail,
  salesReturnCreate,
  salesReturnUpdate,
  salesReturnDelete,
  paymentsList,
  paymentDetail,
  paymentCreate,
  paymentUpdate,
  paymentDelete,
  paymentMasters,
  paymentAggregates,
  journalsList,
  journalDetail,
  journalCreate,
  journalUpdate,
  journalDelete,
  journalMasters,
  journalAggregates,
  companiesList,
  companyCreate,
  companyUpdate,
  companyDelete,
  acGroupMastersList,
  acGroupsList,
  acGroupCreate,
  acGroupDetail,
  acGroupUpdate,
  acGroupDelete,
  accountsDropdown,
  subaccountsList,
  subaccountCreate,
  subaccountDetail,
  subaccountUpdate,
  subaccountDelete,
};
