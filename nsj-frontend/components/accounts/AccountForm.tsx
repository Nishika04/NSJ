"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import {
  accountCreate,
  accountsMasters,
  type AccountPayload,
  type AccountsMastersResponse,
} from "@/lib/backend";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { useToast } from "@/hooks/use-toast";
import { AccountsHeader } from "./AccountsHeader";
import { exportToExcel } from "@/lib/export";

const accountFormSchema = z.object({
  accountNo: z
    .string()
    .min(1, "Account number is required")
    .regex(/^[A-Za-z0-9\-_/]{1,50}$/, "Account number may contain letters, numbers and - _ / (max 50 chars)"),
  accountName: z.string().min(1, "Account name is required"),
  groupCode: z.enum(["CUSTOMER", "SUPPLIER", "AGENT", "STAFF"]),
  status: z.enum(["ACTIVE", "INACTIVE"]),
  branchId: z.string().optional(),
  locationId: z.string().optional(),
  remarks: z.string().optional(),
  addressLine: z.string().min(1, "Address is required"),
  state: z.string().optional(),
  city: z.string().optional(),
  country: z.string().optional(),
  email: z.string().email("Please provide a valid email"),
  // Phone: required, numeric only, maximum 10 digits
  phone: z
    .string()
    .regex(
      /^[0-9]{1,10}$/,
      "Phone must contain only numbers and be at most 10 digits"
    ),
  // PIN: required, 1-6 digits
  // PIN: required, exactly 6 digits
  pinCode: z.string().regex(/^[0-9]{6}$/, "PIN code must be exactly 6 digits"),
  // Bank name: letters, spaces and allowed symbols . , - & ' ; 2-100 chars; no leading/trailing spaces or consecutive spaces
  bankName: z
    .string()
    .regex(
      /^(?!\s)(?!.*\s$)(?!.*\s{2,})[A-Za-z\.\,&'\- ]{2,100}$/,
      "Bank name must be 2-100 characters and contain only letters, spaces and these symbols: . , - & '\n"
    )
    .optional()
    .or(z.literal("")),
  // Bank account number: numeric only, 9-18 digits, must not start with 0
  bankAccountNumber: z
    .string()
    .regex(
      /^[1-9][0-9]{8,17}$/,
      "Account number must be 9-18 digits and not start with 0"
    )
    .optional()
    .or(z.literal("")),

  // IFSC: optional, but if provided must be exactly 11 alphanumeric chars
  bankIfsc: z
    .string()
    .regex(
      /^[A-Za-z0-9]{11}$/,
      "IFSC must be exactly 11 alphanumeric characters"
    )
    .optional()
    .or(z.literal("")),

  // PAN: optional, but if provided must be exactly 10 alphanumeric chars
  pan: z
    .string()
    .regex(
      /^[A-Za-z0-9]{10}$/,
      "PAN must be exactly 10 alphanumeric characters"
    )
    .optional()
    .or(z.literal("")),
  // GSTIN: optional, but if provided must be exactly 15 alphanumeric chars
  gstin: z
    .string()
    .regex(
      /^[A-Za-z0-9]{15}$/,
      "GSTIN must be exactly 15 alphanumeric characters"
    )
    .optional()
    .or(z.literal("")),
  openingAmount: z.string().optional(),
  openingDrCr: z.enum(["Dr", "Cr"]).optional(),
});

type AccountFormValues = z.infer<typeof accountFormSchema>;

const GROUP_OPTIONS = [
  { label: "Customer", value: "CUSTOMER" },
  { label: "Supplier", value: "SUPPLIER" },
  { label: "Agent", value: "AGENT" },
  { label: "Staff", value: "STAFF" },
];

const STATUS_OPTIONS = [
  { label: "Active", value: "ACTIVE" },
  { label: "Inactive", value: "INACTIVE" },
];

function compactObject<T extends Record<string, unknown>>(
  obj: T
): T | undefined {
  const entries = Object.entries(obj).filter(([, value]) => {
    if (value === undefined || value === null) return false;
    if (typeof value === "string" && value.trim() === "") return false;
    if (typeof value === "object" && !Array.isArray(value)) {
      return Object.keys(value as Record<string, unknown>).length > 0;
    }
    return true;
  });

  if (entries.length === 0) {
    return undefined;
  }

  return Object.fromEntries(entries) as T;
}

export function AccountForm() {
  const router = useRouter();
  const { toast } = useToast();
  const [masters, setMasters] = useState<AccountsMastersResponse | null>(null);
  const [loadingMasters, setLoadingMasters] = useState(true);
  const [mastersError, setMastersError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    getValues,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<AccountFormValues>({
    resolver: zodResolver(accountFormSchema),
    mode: "onBlur",
    reValidateMode: "onChange",
    defaultValues: {
      accountNo: "",
      accountName: "",
      groupCode: "CUSTOMER",
      status: "ACTIVE",
      branchId: "",
      locationId: "",
      remarks: "",
      addressLine: "",
  state: "",
  city: "",
  country: "",
      phone: "",
      email: "",
      pinCode: "",
      bankName: "",
      bankAccountNumber: "",
      bankIfsc: "",
      gstin: "",
      pan: "",
      openingAmount: "",
      openingDrCr: "Dr",
    },
  });

  // Validate fields on blur so field-level errors (e.g. account number format)
  // are shown similarly to other inputs like IFSC.
  // Re-validate on change after initial blur.

  const selectedStateId = watch("state");

  useEffect(() => {
    let isMounted = true;

    const loadMasters = async () => {
      setLoadingMasters(true);
      setMastersError(null);
      try {
        const data = await accountsMasters();
        if (isMounted) {
          setMasters(data);
        }
      } catch (error) {
        if (isMounted) {
          setMasters(null);
          setMastersError("Failed to load master data.");
        }
        toast({
          variant: "destructive",
          title: "Unable to load masters",
          description:
            error instanceof Error ? error.message : "Something went wrong.",
        });
      } finally {
        if (isMounted) {
          setLoadingMasters(false);
        }
      }
    };

    void loadMasters();

    return () => {
      isMounted = false;
    };
  }, [toast]);

  // With free-text State/City/Country we don't need masters filtering here
  const filteredCities = useMemo(() => [], []);

  const onSubmit = async (values: AccountFormValues) => {
    const payload: AccountPayload = {
      account_no: values.accountNo.trim(),
      account_name: values.accountName.trim(),
      group_code: values.groupCode,
      status: values.status,
      remarks: values.remarks?.trim() || undefined,
      branch: values.branchId ? { id: values.branchId } : undefined,
      locationId: values.locationId || undefined,
      contact: compactObject({
        address_line: values.addressLine || undefined,
        city: values.city || undefined,
        state: values.state || undefined,
        country: values.country || undefined,
        phone: values.phone || undefined,
        email: values.email ? values.email : undefined,
        pin_code: values.pinCode || undefined,
      }),
      bank: compactObject({
        bank_name: values.bankName || undefined,
        account_number: values.bankAccountNumber || undefined,
        ifsc: values.bankIfsc || undefined,
      }),
      tax: compactObject({
        gstin: values.gstin || undefined,
        pan: values.pan || undefined,
      }),
      opening_balance: compactObject({
        amount: values.openingAmount || undefined,
        amount_drcr: values.openingDrCr || undefined,
      }),
    };

    try {
      await accountCreate(payload);
      toast({
        title: "Account created",
        description: "The account has been saved successfully.",
      });
      router.push("/accounts/list");
      router.refresh();
    } catch (error: any) {
      // Try to map server-side field errors to form fields
      try {
        const data =
          error?.errors ??
          error?.response?.errors ??
          error?.data?.errors ??
          null;
        if (data && typeof data === "object") {
          // Handle nested objects like contact, bank, tax
          if (data.contact && typeof data.contact === "object") {
            for (const [k, v] of Object.entries(data.contact)) {
              const formKey = k === "pin_code" ? "pinCode" : k;
              const msg = Array.isArray(v) ? v.join(" ") : String(v);
              try {
                setError(formKey as any, { type: "server", message: msg });
              } catch {}
            }
          }

          if (data.bank && typeof data.bank === "object") {
            for (const [k, v] of Object.entries(data.bank)) {
              const formKey =
                k === "ifsc"
                  ? "bankIfsc"
                  : k === "account_number"
                    ? "bankAccountNumber"
                    : k;
              const msg = Array.isArray(v) ? v.join(" ") : String(v);
              try {
                setError(formKey as any, { type: "server", message: msg });
              } catch {}
            }
          }

          if (data.tax && typeof data.tax === "object") {
            for (const [k, v] of Object.entries(data.tax)) {
              const formKey = k === "gstin" ? "gstin" : k === "pan" ? "pan" : k;
              const msg = Array.isArray(v) ? v.join(" ") : String(v);
              try {
                setError(formKey as any, { type: "server", message: msg });
              } catch {}
            }
          }

          // Generic top-level fields mapping
          const mapField = (backendKey: string) => {
            switch (backendKey) {
              case "account_no":
                return "accountNo";
              case "account_name":
                return "accountName";
              case "phone":
                return "phone";
              case "pin_code":
                return "pinCode";
              case "ifsc":
                return "bankIfsc";
              case "gstin":
                return "gstin";
              case "pan":
                return "pan";
              case "account_number":
                return "bankAccountNumber";
              default:
                return undefined;
            }
          };

          for (const [key, value] of Object.entries(data)) {
            if (["contact", "bank", "tax"].includes(key)) continue;
            const formKey = mapField(key) ?? undefined;
            if (!formKey) continue;
            const msg = Array.isArray(value) ? value.join(" ") : String(value);
            try {
              setError(formKey as any, { type: "server", message: msg });
            } catch {}
          }

          toast({
            variant: "destructive",
            title: "Could not create account",
            description: "Please correct the highlighted errors and try again.",
          });
          return;
        }
      } catch (err) {
        // fall through to generic error
      }

      toast({
        variant: "destructive",
        title: "Could not create account",
        description: error instanceof Error ? error.message : "Unknown error.",
      });
    }
  };

  return (
    <div className="space-y-8">
      <AccountsHeader
        title="Add new account"
        description="Capture account master data, banking details, and opening balances."
      />

      <Card>
        <CardHeader className="space-y-2">
          <CardTitle>Create account</CardTitle>
          <CardDescription>
            Fill in the details below to register a new account in NSJ.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {loadingMasters ? (
            <div className="space-y-4">
              {[...Array(6)].map((_, index) => (
                <Skeleton key={index} className="h-12 w-full" />
              ))}
            </div>
          ) : mastersError ? (
            <div className="rounded-lg border border-destructive/40 bg-destructive/10 px-6 py-4 text-sm text-destructive">
              {mastersError}
            </div>
          ) : (
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-10">
              <section className="space-y-4">
                <h2 className="text-lg font-semibold text-foreground">
                  Basic information
                </h2>
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2">
                    <Label htmlFor="accountNo">Account number</Label>
                    <Input
                      id="accountNo"
                      autoComplete="off"
                      {...register("accountNo")}
                    />
                    {errors.accountNo ? (
                      <p className="text-xs text-destructive">
                        {errors.accountNo.message}
                      </p>
                    ) : null}
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="accountName">Account name</Label>
                    <Input
                      id="accountName"
                      autoComplete="off"
                      {...register("accountName")}
                    />
                    {errors.accountName ? (
                      <p className="text-xs text-destructive">
                        {errors.accountName.message}
                      </p>
                    ) : null}
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="groupCode">Group</Label>
                    <select
                      id="groupCode"
                      className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm shadow-sm focus:outline-none focus:ring-2 focus:ring-primary"
                      {...register("groupCode")}
                    >
                      {GROUP_OPTIONS.map((option) => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="status">Status</Label>
                    <select
                      id="status"
                      className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm shadow-sm focus:outline-none focus:ring-2 focus:ring-primary"
                      {...register("status")}
                    >
                      {STATUS_OPTIONS.map((option) => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="branchId">Branch</Label>
                    <select
                      id="branchId"
                      className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm shadow-sm focus:outline-none focus:ring-2 focus:ring-primary"
                      {...register("branchId")}
                    >
                      <option value="">Select branch</option>
                      {masters?.branches.map((branch) => (
                        <option key={branch.id} value={branch.id}>
                          {branch.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="locationId">Location</Label>
                    <select
                      id="locationId"
                      className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm shadow-sm focus:outline-none focus:ring-2 focus:ring-primary"
                      {...register("locationId")}
                    >
                      <option value="">Select location</option>
                      {masters?.locations.map((location) => (
                        <option key={location.id} value={location.id}>
                          {location.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-2 md:col-span-2">
                    <Label htmlFor="remarks">Remarks</Label>
                    <Input id="remarks" {...register("remarks")} />
                  </div>
                </div>
              </section>

              <section className="space-y-4">
                <h2 className="text-lg font-semibold text-foreground">
                  Contact
                </h2>
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2 md:col-span-2">
                    <Label htmlFor="addressLine">Address</Label>
                    <Input id="addressLine" {...register("addressLine")} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="state">State</Label>
                    <Input id="state" {...register("state")} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="city">City</Label>
                    <Input id="city" {...register("city")} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="country">Country</Label>
                    <Input id="country" {...register("country")} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="phone">Phone</Label>
                    <Input id="phone" {...register("phone")} />
                    {errors.phone ? (
                      <p className="text-xs text-destructive">
                        {errors.phone.message}
                      </p>
                    ) : null}
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="email">Email</Label>
                    <Input id="email" type="email" {...register("email")} />
                    {errors.email ? (
                      <p className="text-xs text-destructive">
                        {errors.email.message}
                      </p>
                    ) : null}
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="pinCode">PIN code</Label>
                    <Input id="pinCode" {...register("pinCode")} />
                    {errors.pinCode ? (
                      <p className="text-xs text-destructive">
                        {errors.pinCode.message}
                      </p>
                    ) : null}
                  </div>
                </div>
              </section>

              <section className="space-y-4">
                <h2 className="text-lg font-semibold text-foreground">
                  Banking details
                </h2>
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2">
                    <Label htmlFor="bankName">Bank name</Label>
                    <Input id="bankName" {...register("bankName")} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="bankAccountNumber">Account number</Label>
                    <Input
                      id="bankAccountNumber"
                      {...register("bankAccountNumber")}
                    />
                    {errors.bankAccountNumber ? (
                      <p className="text-xs text-destructive">
                        {errors.bankAccountNumber.message}
                      </p>
                    ) : null}
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="bankIfsc">IFSC</Label>
                    <Input id="bankIfsc" {...register("bankIfsc")} />
                    {errors.bankIfsc ? (
                      <p className="text-xs text-destructive">
                        {errors.bankIfsc.message}
                      </p>
                    ) : null}
                  </div>
                </div>
              </section>

              <section className="space-y-4">
                <h2 className="text-lg font-semibold text-foreground">Tax</h2>
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2">
                    <Label htmlFor="gstin">GSTIN</Label>
                    <Input id="gstin" {...register("gstin")} />
                    {errors.gstin ? (
                      <p className="text-xs text-destructive">
                        {errors.gstin.message}
                      </p>
                    ) : null}
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="pan">PAN</Label>
                    <Input id="pan" {...register("pan")} />
                    {errors.pan ? (
                      <p className="text-xs text-destructive">
                        {errors.pan.message}
                      </p>
                    ) : null}
                  </div>
                </div>
              </section>

              <section className="space-y-4">
                <h2 className="text-lg font-semibold text-foreground">
                  Opening balance
                </h2>
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2">
                    <Label htmlFor="openingAmount">Amount</Label>
                    <Input id="openingAmount" {...register("openingAmount")} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="openingDrCr">Dr / Cr</Label>
                    <select
                      id="openingDrCr"
                      className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm shadow-sm focus:outline-none focus:ring-2 focus:ring-primary"
                      {...register("openingDrCr")}
                    >
                      <option value="Dr">Dr</option>
                      <option value="Cr">Cr</option>
                    </select>
                  </div>
                </div>
              </section>

              <div className="flex items-center justify-end gap-3">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => router.back()}
                  disabled={isSubmitting}
                >
                  Cancel
                </Button>
                <Button type="submit" disabled={isSubmitting}>
                  {isSubmitting ? "Saving…" : "Save account"}
                </Button>

                <Button
                  type="button"
                  onClick={() => {
                    // use react-hook-form getValues to read current form state
                    const vals = getValues();
                    const headers = [
                      "Account number",
                      "Account name",
                      "Group",
                      "Status",
                      "Branch",
                      "Location",
                      "Remarks",
                      "Address",
                      "State",
                      "City",
                      "Country",
                      "Phone",
                      "Email",
                      "PIN code",
                      "Bank name",
                      "Account number (bank)",
                      "IFSC",
                      "GSTIN",
                      "PAN",
                      "Opening amount",
                      "Opening Dr/Cr",
                    ];

                    const dataRow = [
                      vals.accountNo || null,
                      vals.accountName || null,
                      vals.groupCode || null,
                      vals.status || null,
                      vals.branchId || null,
                      vals.locationId || null,
                      vals.remarks || null,
                      vals.addressLine || null,
                      vals.state || null,
                      vals.city || null,
                      vals.country || null,
                      vals.phone || null,
                      vals.email || null,
                      vals.pinCode || null,
                      vals.bankName || null,
                      vals.bankAccountNumber || null,
                      vals.bankIfsc || null,
                      vals.gstin || null,
                      vals.pan || null,
                      vals.openingAmount || null,
                      vals.openingDrCr || null,
                    ];

                    const res = exportToExcel({ formName: "Add New Account", headers, dataRow, includeFooterTimestamp: true });
                    if (res && res.ok) {
                      toast({ title: "Form data successfully exported to Excel." });
                    } else {
                      toast({ variant: "destructive", title: "Export failed" });
                    }
                  }}
                >
                  Export Data
                </Button>
              </div>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
