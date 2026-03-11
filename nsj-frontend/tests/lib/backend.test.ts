/**
 * Unit and integration tests for backend.ts utility functions and error/edge cases.
 * Covers query string helpers, file upload, filename parsing, and backend error flows.
 */
import * as backendModule from "@/lib/backend";
describe("backend utility functions", () => {
  it("withQuery builds query strings correctly", () => {
    const withQuery = backendModule["withQuery"];
    expect(withQuery("/api", { a: 1, b: "x", c: undefined, d: null })).toBe(
      "/api?a=1&b=x"
    );
    expect(withQuery("/api")).toBe("/api");
  });

  it("createUploadFormData returns FormData with correct file name", () => {
    const createUploadFormData = backendModule["createUploadFormData"];
    const file = new File(["foo"], "bar.csv");
    const formData = createUploadFormData(file, "file", "fallback.csv");
    expect(formData.get("file")).toBeInstanceOf(File);
    expect((formData.get("file") as File).name).toBe("bar.csv");
    // fallback name
    const blob = new Blob(["foo"]);
    const formData2 = createUploadFormData(blob, "file", "fallback.csv");
    expect((formData2.get("file") as File).name).toBe("fallback.csv");
  });

  it("parseFileNameFromDisposition parses filename from header", () => {
    const parseFileNameFromDisposition =
      backendModule["parseFileNameFromDisposition"];
    expect(parseFileNameFromDisposition('filename="report.csv"')).toBe(
      "report.csv"
    );
    expect(
      parseFileNameFromDisposition("filename*=UTF-8''export%20file.csv")
    ).toBe("export file.csv");
    expect(parseFileNameFromDisposition(null)).toBeUndefined();
    expect(parseFileNameFromDisposition("inline")).toBeUndefined();
  });
});
// Network-dependent integration tests removed from frontend test run per request.
// Keep lightweight unit tests above; full backend client/integration tests run in CI or local dev with MSW configured.
// @ts-nocheck

import { describe, it, expect, beforeEach } from "vitest";
import { http, HttpResponse } from "msw";
import { backend } from "@/lib/backend";
import { clearAuthToken, setAuthToken } from "@/lib/api";
import { API_ENDPOINTS } from "@/lib/constants";
import { server } from "../mocks/server";

const templatesFixture = [
  {
    id: 1,
    name: "Payment Reminder",
    content: "Dear {vendor_name}, your payment of {amount} is pending.",
    description: "Standard payment reminder",
    created_at: "2024-01-01T00:00:00Z",
    updated_at: "2024-01-01T00:00:00Z",
  },
];

const invoiceFixture = {
  id: 42,
  invoice_number: "INV-042",
  vendor_id: 3,
  payment_amount: 12500,
  invoice_date: "2024-02-01",
  status: "pending",
  created_at: "2024-02-02T00:00:00Z",
  updated_at: "2024-02-02T00:00:00Z",
};

