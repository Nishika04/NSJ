"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import type { Resolver } from "react-hook-form";
import { z } from "zod";
import { saleCreate, accountsList, vouchersItemNames, vouchersClarities, vouchersShapes, vouchersUnits, vouchersMasters, type Voucher } from "@/lib/backend";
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
import { SalesHeader } from "./SalesHeader";

// options are fetched from backend masters

const salesFormSchema = z.object({
  tagNo: z.string().optional(),
  // Required fields
  itemName: z.string().min(1, "Item name is required"),
  shape: z.string().min(1, "Shape is required"),
  clarity: z.string().min(1, "Clarity is required"),
  orderNo: z.string().min(1, "Order No is required"),
  stamp: z.string().optional(),
  remarks: z.string().optional(),
  batch: z.string().optional(),
  unit: z.string().min(1, "Unit is required"),
  piece: z.preprocess((v) => (v === "" ? undefined : Number(v)), z.number().optional()),
  grWt: z.preprocess((v) => (v === "" ? undefined : Number(v)), z.number().optional()),
  netWt: z.preprocess((v) => (v === "" ? undefined : Number(v)), z.number().optional()),
  rate: z.preprocess((v) => (v === "" ? undefined : Number(v)), z.number().optional()),
});

type SalesFormValues = z.infer<typeof salesFormSchema>;

export function SalesForm() {
  const router = useRouter();
  const { toast } = useToast();
  const [accounts, setAccounts] = useState<string[]>([]);
  const [loadingAccounts, setLoadingAccounts] = useState(true);
  const [itemOptions, setItemOptions] = useState<string[]>([]);
  const [stampOptions, setStampOptions] = useState<string[]>([]);
  const [unitOptions, setUnitOptions] = useState<string[]>([]);
  const [shapeOptions, setShapeOptions] = useState<string[]>([]);
  const [clarityOptions, setClarityOptions] = useState<string[]>([]);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<SalesFormValues>({
    resolver: zodResolver(salesFormSchema) as unknown as Resolver<SalesFormValues>,
    defaultValues: {},
  });

  useEffect(() => {
    let mounted = true;
    const loadAccounts = async () => {
      setLoadingAccounts(true);
      try {
        const data = await accountsList({ page: 1, page_size: 500 });
        if (!mounted) return;
        setAccounts((data.results ?? []).map((a) => `${a.id}::${a.account_name || a.account_no}`));
      } catch (err) {
        toast({
          variant: "destructive",
          title: "Unable to load accounts",
          description: err instanceof Error ? err.message : "",
        });
      } finally {
        if (mounted) setLoadingAccounts(false);
      }
    };
    void loadAccounts();
    // load dynamic master lists
    const loadMasters = async () => {
      try {
        const itemsResp = await vouchersItemNames();
        if (mounted && itemsResp && Array.isArray(itemsResp.item_names)) {
          setItemOptions(itemsResp.item_names.map((i) => i.name));
        }

        const clarResp = await vouchersClarities();
        if (mounted && clarResp && Array.isArray(clarResp.clarities)) {
          setClarityOptions(clarResp.clarities.map((c) => c.name));
        }

        const shapeResp = await vouchersShapes();
        if (mounted && shapeResp && Array.isArray(shapeResp.shapes)) {
          setShapeOptions(shapeResp.shapes.map((s) => s.name));
        }

        const unitResp = await vouchersUnits();
        if (mounted && unitResp && Array.isArray(unitResp.units)) {
          setUnitOptions(unitResp.units.map((u) => u.name));
        }
        // load stamp options from the combined vouchers masters endpoint
        const mastersResp = await vouchersMasters();
        if (mounted && mastersResp && Array.isArray(mastersResp.stamps)) {
          setStampOptions(mastersResp.stamps.map((s) => s.name));
        }
      } catch (err) {
        // ignore — fall back to empty lists
      }
    };
    void loadMasters();
    return () => {
      mounted = false;
    };
  }, [toast]);

  const onSubmit = async (values: SalesFormValues) => {
    const payload: Record<string, unknown> = {};
    if (values.tagNo) payload.tag_no = values.tagNo;
    if (values.itemName) payload.item_name = values.itemName;
    if (values.shape) payload.shape = values.shape;
    if (values.clarity) payload.clarity = values.clarity;
    if (values.orderNo) payload.order_no = values.orderNo;
    if (values.stamp) payload.stamp = values.stamp;
    if (values.remarks) payload.remarks = values.remarks;
    if (values.batch) payload.batch = values.batch;
    if (values.unit) payload.unit = values.unit;
    if (typeof values.piece === "number") payload.piece = values.piece;
    if (typeof values.grWt === "number") payload.gr_wt = values.grWt;
    if (typeof values.netWt === "number") payload.net_wt = values.netWt;
    if (typeof values.rate === "number") payload.rate = values.rate;

    try {
      // Do NOT include advance_payment_received for Sales -- removed per requirement.
  await saleCreate(payload as Partial<Voucher>);
      toast({ title: "Sale created", description: "Sale saved successfully." });
      router.push("/vouchers/sale/list");
      router.refresh();
    } catch (err) {
      toast({ variant: "destructive", title: "Could not create sale", description: err instanceof Error ? err.message : "Unknown error" });
    }
  };

  const accountOptions = useMemo(() => {
    return accounts.map((s) => {
      const [id, name] = s.split("::");
      return { id, name };
    });
  }, [accounts]);

  return (
    <div className="space-y-8">
      <SalesHeader title="Add sale" description="Create a new sale." />

      <Card>
        <CardHeader className="space-y-2">
          <CardTitle>Create sale</CardTitle>
          <CardDescription>Fill in sale details below.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
            <section className="space-y-4">
              <h2 className="text-lg font-semibold text-foreground">Basic</h2>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="tagNo">Tag No</Label>
                  <Input id="tagNo" {...register("tagNo")} />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="itemName">Item Name <span className="text-destructive">*</span></Label>
                  <select id="itemName" className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm" {...register("itemName")}>
                    <option value="">Select item</option>
                    {itemOptions.map((it) => (
                      <option key={it} value={it}>{it}</option>
                    ))}
                  </select>
                  {errors.itemName ? (
                    <p className="text-xs text-destructive">{errors.itemName.message as string}</p>
                  ) : null}
                </div>

                <div className="space-y-2">
                  <Label htmlFor="orderNo">Order No <span className="text-destructive">*</span></Label>
                  <Input id="orderNo" {...register("orderNo")} />
                  {errors.orderNo ? (
                    <p className="text-xs text-destructive">{errors.orderNo.message as string}</p>
                  ) : null}
                </div>

                <div className="space-y-2">
                  <Label htmlFor="stamp">Stamp</Label>
                  <select id="stamp" className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm" {...register("stamp")}>
                    <option value="">Select stamp</option>
                    {stampOptions.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="shape">Shape <span className="text-destructive">*</span></Label>
                  <select id="shape" className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm" {...register("shape")}>
                    <option value="">Select shape</option>
                    {shapeOptions.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                  {errors.shape ? (
                    <p className="text-xs text-destructive">{errors.shape.message as string}</p>
                  ) : null}
                </div>

                <div className="space-y-2">
                  <Label htmlFor="clarity">Clarity <span className="text-destructive">*</span></Label>
                  <select id="clarity" className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm" {...register("clarity")}>
                    <option value="">Select clarity</option>
                    {clarityOptions.map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                  {errors.clarity ? (
                    <p className="text-xs text-destructive">{errors.clarity.message as string}</p>
                  ) : null}
                </div>

                <div className="space-y-2 md:col-span-2">
                  <Label htmlFor="remarks">Remarks</Label>
                  <Input id="remarks" {...register("remarks")} />
                </div>
              </div>
            </section>

            <section className="space-y-4">
              <h2 className="text-lg font-semibold text-foreground">Batch & Unit</h2>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="batch">Batch</Label>
                  <Input id="batch" {...register("batch")} />
                </div>

                {/* single Unit dropdown below (required) - duplicate removed */}

                <div className="space-y-2">
                  <Label htmlFor="unit">Unit <span className="text-destructive">*</span></Label>
                  <select id="unit" className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm" {...register("unit")}>
                    <option value="">Select unit</option>
                    {unitOptions.map((u) => (
                      <option key={u} value={u}>{u}</option>
                    ))}
                  </select>
                  {errors.unit ? (
                    <p className="text-xs text-destructive">{errors.unit.message as string}</p>
                  ) : null}
                </div>

                <div className="space-y-2">
                  <Label htmlFor="piece">Piece</Label>
                  <Input id="piece" type="number" {...register("piece", { valueAsNumber: true })} />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="grWt">Gross. Wt</Label>
                  <Input id="grWt" type="number" step="0.001" {...register("grWt", { valueAsNumber: true })} />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="netWt">Net Wt</Label>
                  <Input id="netWt" type="number" step="0.001" {...register("netWt", { valueAsNumber: true })} />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="rate">Rate</Label>
                  <Input id="rate" type="number" step="0.01" {...register("rate", { valueAsNumber: true })} />
                </div>
              </div>
            </section>

            <div className="flex items-center justify-end gap-3">
              <Button type="button" variant="outline" onClick={() => router.back()} disabled={isSubmitting}>
                Cancel
              </Button>
              <Button type="submit" disabled={isSubmitting}>
                {isSubmitting ? "Saving…" : "Save sale"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
