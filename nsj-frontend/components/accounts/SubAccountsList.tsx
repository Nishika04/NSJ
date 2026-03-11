"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  subaccountsList,
  subaccountDelete,
  subaccountDetail,
  subaccountUpdate,
  exportSubaccountsAll,
  type SubAccount,
  } from "@/lib/backend";
import { exportRowsToExcel, exportToExcel } from "@/lib/export";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useToast } from "@/hooks/use-toast";
// Simple inline modal used here to avoid relying on a missing shared Dialog component.

type EditState = {
  open: boolean;
  record?: SubAccount | null;
};

export function SubAccountsList() {
  const { toast } = useToast();
  const [records, setRecords] = useState<SubAccount[]>([]);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(20);
  const [search, setSearch] = useState("");
  const [total, setTotal] = useState(0);
  const [editing, setEditing] = useState<EditState>({ open: false, record: null });
  const [saving, setSaving] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const params = { page, page_size: pageSize, search } as Record<string, unknown>;
      const data = await subaccountsList(params);
      setRecords(data.items ?? data.results ?? []);
      setTotal(data.total ?? data.count ?? data.results?.length ?? 0);
    } catch (err) {
      toast({ variant: "destructive", title: "Unable to load sub accounts" });
      setRecords([]);
      setTotal(0);
    } finally {
      setLoading(false);
    }
  }, [page, pageSize, search, toast]);

  useEffect(() => {
    void fetchData();
  }, [fetchData]);

  const handleDelete = useCallback(
    async (id: string) => {
      const confirmed = window.confirm("Are you sure you want to delete this sub account?");
      if (!confirmed) return;
      try {
        await subaccountDelete(id);
        toast({ title: "Deleted", description: "Sub account removed" });
        void fetchData();
      } catch (err) {
        toast({ variant: "destructive", title: "Delete failed" });
      }
    },
    [fetchData, toast]
  );

  const openEdit = useCallback(async (record: SubAccount) => {
    // Ensure we have fresh data
    try {
      const data = await subaccountDetail(record.id);
      setEditing({ open: true, record: data });
    } catch (err) {
      toast({ variant: "destructive", title: "Failed to load record" });
    }
  }, [toast]);

  const closeEdit = useCallback(() => setEditing({ open: false, record: null }), []);

  const handleSaveEdit = useCallback(async (payload: Partial<SubAccount>) => {
    if (!editing.record) return;
    setSaving(true);
    try {
      await subaccountUpdate(editing.record.id, payload);
      toast({ title: "Saved", description: "Sub account updated" });
      closeEdit();
      void fetchData();
    } catch (err) {
      toast({ variant: "destructive", title: "Save failed" });
    } finally {
      setSaving(false);
    }
  }, [editing, fetchData, closeEdit, toast]);

  const totalPages = useMemo(() => Math.max(1, Math.ceil(total / pageSize)), [total, pageSize]);

  return (
    <div className="space-y-8">
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between gap-4">
            <div>
              <CardTitle>Sub Accounts List</CardTitle>
              <CardDescription>Browse and manage sub accounts.</CardDescription>
            </div>
            <div className="flex items-center gap-2">
              <Input placeholder="Search by sub account or item" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
                <Button onClick={() => void fetchData()}>Search</Button>
                <Button size="sm" onClick={async () => {
                  // Export all subaccounts from backend
                  try {
                    const btn = document.activeElement as HTMLElement | null;
                    // show temporary in-component state by disabling the button via DOM while exporting
                    const { blob, fileName } = await exportSubaccountsAll();
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url;
                    a.download = fileName ?? 'subaccounts_data.xlsx';
                    document.body.appendChild(a);
                    a.click();
                    a.remove();
                    URL.revokeObjectURL(url);
                    toast({ title: 'Sub accounts exported' });
                  } catch (err) {
                    toast({ variant: 'destructive', title: 'Export failed' });
                  }
                }}>Export Data</Button>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="space-y-3">
              {[...Array(5)].map((_, i) => (
                <Skeleton key={i} className="h-12 w-full" />
              ))}
            </div>
          ) : records.length === 0 ? (
            <div className="rounded-lg border border-dashed border-muted-foreground/40 bg-muted/30 px-6 py-14 text-center text-sm text-muted-foreground">
              No sub accounts found.
            </div>
          ) : (
            <div className="overflow-x-auto rounded-lg border">
              <table className="min-w-full divide-y divide-border">
                <thead className="bg-muted/40">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-muted-foreground">Account</th>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-muted-foreground">Sub Account</th>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-muted-foreground">Item Name</th>
                    <th className="px-4 py-3 text-right text-xs font-semibold uppercase tracking-wide text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border bg-background">
                  {records.map((r) => (
                    <tr key={r.id} className="hover:bg-muted/40">
                      <td className="px-4 py-4 text-sm text-muted-foreground">{(r as any)?.account_detail?.name ?? (typeof r.account === 'string' ? r.account : (r.account?.name ?? '—'))}</td>
                      <td className="px-4 py-4 text-sm text-foreground">{r.sub_account_name ?? '—'}</td>
                      <td className="px-4 py-4 text-sm text-muted-foreground">{r.item_name ?? '—'}</td>
                      <td className="flex items-center justify-end gap-2 px-4 py-4">
                        <Button variant="ghost" size="sm" onClick={() => void openEdit(r)}>View / Edit</Button>
                        <Button variant="ghost" size="sm" className="text-destructive" onClick={() => void handleDelete(r.id)}>Delete</Button>
                        <Button variant="ghost" size="sm" onClick={() => {
                          const account = (r as any)?.account_detail?.name ?? (typeof r.account === 'string' ? r.account : (r.account?.name ?? ''));
                          const headers = ["Account", "Sub Account", "Item Name"];
                          const dataRow = [account, r.sub_account_name ?? '', r.item_name ?? ''];
                          const res = exportToExcel({ formName: `SubAccount_${account}`, headers, dataRow, includeFooterTimestamp: true });
                          if (res.ok) {
                            toast({ title: "Form data successfully exported to Excel." });
                          } else {
                            toast({ variant: "destructive", title: "Export failed" });
                          }
                        }}>Export</Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="flex items-center justify-between border-t border-border pt-4">
            <div className="text-sm text-muted-foreground">Page {page} of {totalPages} · {total} total</div>
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page <= 1}>Previous</Button>
              <Button variant="outline" size="sm" onClick={() => setPage((p) => Math.min(totalPages, p + 1))} disabled={page >= totalPages}>Next</Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Edit dialog */}
      {editing.open && editing.record ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center">
          <div className="fixed inset-0 bg-black/40" onClick={closeEdit} />
          <div className="relative z-10 w-full max-w-2xl rounded bg-white p-6 shadow-lg">
            <h3 className="text-lg font-semibold mb-2">Edit Sub Account</h3>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700">Account</label>
                <div className="mt-1 p-2 border rounded bg-muted/10">{(editing.record as any)?.account_detail?.name ?? (typeof editing.record.account === 'string' ? editing.record.account : (editing.record.account?.name ?? ''))}</div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700">Sub Account Name</label>
                <Input defaultValue={editing.record.sub_account_name ?? ""} id="editSubName" />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700">Item Name</label>
                <Input defaultValue={editing.record.item_name ?? ""} id="editItemName" />
              </div>

              <div className="flex items-center justify-end gap-2">
                <Button variant="outline" onClick={closeEdit}>Cancel</Button>
                <Button onClick={async () => {
                  const elSub = document.getElementById('editSubName') as HTMLInputElement | null;
                  const elItem = document.getElementById('editItemName') as HTMLInputElement | null;
                  const payload: Partial<SubAccount> = {};
                  if (elSub) payload.sub_account_name = elSub.value || null;
                  if (elItem) payload.item_name = elItem.value || null;
                  await handleSaveEdit(payload);
                }} disabled={saving}>{saving ? 'Saving…' : 'Save'}</Button>
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
