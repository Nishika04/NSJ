/**
 * Application constants and API endpoint definitions.
 */

const maybeProcess =
  typeof globalThis !== "undefined"
    ? (
        globalThis as {
          process?: { env?: Record<string, string | undefined> };
        }
      ).process
    : undefined;

const runtimeEnv = maybeProcess?.env ?? {};

export const API_BASE_URL =
  runtimeEnv.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";

export const API_ENDPOINTS = {
  AUTH: {
    LOGIN: "/auth/login",
    LOGOUT: "/auth/logout",
    REFRESH: "/auth/refresh",
    ME: "/auth/me",
    CSRF: "/auth/csrf",
  },
  PAYMENTS: {
    PAYMENT: {
      ROOT: "/payments/payment/",
      DETAIL: (id: number | string) => `/payments/payment/${id}/`,
      AGGREGATES: "/payments/payment/aggregates/",
      MASTERS: "/payments/payment/masters/",
    },
    JOURNAL: {
      ROOT: "/payments/journal/",
      DETAIL: (id: number | string) => `/payments/journal/${id}/`,
      AGGREGATES: "/payments/journal/aggregates/",
      MASTERS: "/payments/journal/masters/",
    },
  },
  COMPANIES: "/companies/",
  ACCOUNTS: {
    ROOT: "/accounts/",
    DETAIL: (id: number | string) => `/accounts/${id}/`,
    EXPORT: (id: number | string) => `/accounts/${id}/export/`,
  EXPORT_ALL: "/accounts/export/",
    MASTERS: "/accounts/masters/",
    DROPDOWN: "/accounts/dropdown/",
    SUBACCOUNTS: {
      ROOT: "/accounts/sub-accounts/",
      DETAIL: (id: number | string) => `/accounts/sub-accounts/${id}/`,
      EXPORT: "/accounts/sub-accounts/export/",
    },
    AC_GROUPS: {
      MASTERS: "/accounts/ac-groups/masters/",
      ROOT: "/accounts/ac-groups/",
      DETAIL: (id: number | string) => `/accounts/ac-groups/${id}/`,
    },
  },
  SALES_RECORDS: {
    ROOT: "/sales-records",
    UPLOAD: "/sales-records/upload",
    AGGREGATES: "/sales-records/aggregates",
    EXPORT: "/sales-records/export",
  },
  USERS: {
    ME: "/users/me",
  },
  TEMPLATES: {
    ROOT: "/templates",
    DETAIL: (id: number | string) => `/templates/${id}`,
  },
  VENDORS: {
    ROOT: "/vendors",
    DETAIL: (id: number | string) => `/vendors/${id}`,
  },
  INVOICES: {
    ROOT: "/invoices",
    DETAIL: (id: number | string) => `/invoices/${id}`,
    PENDING: "/invoices/pending",
    UPLOAD: "/invoices/upload",
  },
  VOUCHERS: {
    ROOT: "/vouchers/",
    AGGREGATES: "/vouchers/aggregates/",
    EXPORT_ALL: "/vouchers/export/",
    MASTERS: "/vouchers/masters/",
    DETAIL: (id: number | string) => `/vouchers/${id}/`,
  EXPORT: (id: number | string) => `/vouchers/${id}/export/`,
    PAYMENTS: {
      APPROVAL_LOOSE: {
        ROOT: "/payments/approval-loose/",
        DETAIL: (id: number | string) => `/payments/approval-loose/${id}/`,
      },
      APPROVAL_TAG: {
        ROOT: "/payments/approval-tag/",
        DETAIL: (id: number | string) => `/payments/approval-tag/${id}/`,
      },
      PUR_AND_APPROVAL: {
        ROOT: "/payments/pur-and-approval/",
        DETAIL: (id: number | string) => `/payments/pur-and-approval/${id}/`,
      },
      PURCHASE_DIAMOND: {
        ROOT: "/payments/purchase-diamond/",
        DETAIL: (id: number | string) => `/payments/purchase-diamond/${id}/`,
      },
      PURCHASE_M: {
        ROOT: "/payments/purchase-m/",
        DETAIL: (id: number | string) => `/payments/purchase-m/${id}/`,
      },
      PURCHASE_TAGWISE: {
        ROOT: "/payments/purchase-tagwise/",
        DETAIL: (id: number | string) => `/payments/purchase-tagwise/${id}/`,
      },
      REPAIR: {
        ROOT: "/payments/repair/",
        DETAIL: (id: number | string) => `/payments/repair/${id}/`,
        EXPORT: (id: number | string) => `/payments/repair/${id}/export/`,
        EXPORT_ALL: "/payments/repair/export/",
      },
      PAYMENT: {
        ROOT: "/payments/payment/",
        DETAIL: (id: number | string) => `/payments/payment/${id}/`,
      },
      JOURNAL: {
        ROOT: "/payments/journal/",
        DETAIL: (id: number | string) => `/payments/journal/${id}/`,
      },
    },
  },
  ISSUES: {
    REPAIR_ISSUES: {
      // Exposed under vouchers payments namespace: /payments/repair-issues/
      ROOT: "/payments/repair-issues/",
      DETAIL: (id: number | string) => `/payments/repair-issues/${id}/`,
    },
  },
  SALES: {
    ROOT: "/sales/",
    DETAIL: (id: number | string) => `/sales/${id}/`,
    EXPORT: (id: number | string) => `/sales/${id}/export/`,
    EXPORT_ALL: "/sales/export/",
  },
  PUR_RETURN: {
    ROOT: "/pur-return/",
    LIST: "/pur-return/list/",
    OVERVIEW: "/pur-return/overview/",
    DETAIL: (id: number | string) => `/pur-return/${id}/`,
  },
  RECEIVE: {
    ROOT: "/receive/",
    LIST: "/receive/list/",
    OVERVIEW: "/receive/overview/",
    DETAIL: (id: number | string) => `/receive/${id}/`,
  },
  RECEIPT: {
    ROOT: "/receipt/",
    LIST: "/receipt/list/",
    OVERVIEW: "/receipt/overview/",
    DETAIL: (id: number | string) => `/receipt/${id}/`,
  },
  SALES_RETURN: {
    ROOT: "/sales-return/",
    LIST: "/sales-return/list/",
    OVERVIEW: "/sales-return/overview/",
    DETAIL: (id: number | string) => `/sales-return/${id}/`,
  },
  REMINDERS: {
    ROOT: "/reminders",
    DETAIL: (id: number | string) => `/reminders/${id}`,
    BY_INVOICE: (invoiceId: number | string) =>
      `/reminders/invoice/${invoiceId}`,
  },
  HEALTH: "/health",
  REPORTS: {
    ACCOUNT_REPORT: {
      ROOT: "/reports/account-report/",
    },
  },
} as const;

export type ApiEndpoints = typeof API_ENDPOINTS;
