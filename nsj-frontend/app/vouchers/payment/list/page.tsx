"use client";

import { useEffect, useState } from "react";
import { paymentsList, paymentDelete } from "@/lib/backend";
import { SalesHeader } from "@/components/vouchers/SalesHeader";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useToast } from "@/hooks/use-toast";

export default function PaymentsListPage() {
  const { toast } = useToast();
  const [records, setRecords] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const PAGE_SIZE = 10;

  useEffect(() => {
    let mounted = true;
    const fetch = async () => {
      setLoading(true);
      setError(null);
      try {
        const resp = await paymentsList({ page, page_size: PAGE_SIZE });
        if (!mounted) return;
        setRecords(resp.results ?? resp.items ?? []);
      } catch (err) {
        setRecords([]);
        setError("Failed to load payments. Please try again.");
        toast({ variant: "destructive", title: "Unable to load payments" });
      } finally {
        if (mounted) setLoading(false);
      }
    };
    void fetch();
    return () => {
      mounted = false;
    };
  }, [page, search, toast]);

  const handleDelete = async (id: string) => {
    if (!confirm("Are you sure you want to delete this payment?")) return;
    setDeletingId(id);
    try {
      await paymentDelete(id);
      toast({ title: "Payment deleted" });
      setRecords((r) => r.filter((x) => x.id !== id));
    } catch (err) {
      toast({ variant: "destructive", title: "Delete failed" });
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="space-y-8">
      <SalesHeader
        title="Payments"
        description="Manage payment entries."
        links={[
          { label: "Overview", href: "/vouchers/payment" },
          { label: "List", href: "/vouchers/payment/list" },
          { label: "Add New", href: "/vouchers/payment/new" },
        ]}
      />

      <Card>
        <CardHeader className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-xl">Payments list</CardTitle>
              <CardDescription>Search and manage payment entries.</CardDescription>
            </div>
            <div>
              <a href="/vouchers/payment/new" className="text-sm text-primary">Create payment</a>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="space-y-3">{[...Array(5)].map((_, i) => <Skeleton key={i} className="h-12 w-full" />)}</div>
          ) : error ? (
            <div className="rounded-lg border border-destructive/40 bg-destructive/10 px-6 py-4 text-sm text-destructive">{error}</div>
          ) : records.length === 0 ? (
            <div className="rounded-lg border border-dashed border-muted-foreground/40 bg-muted/30 px-6 py-14 text-center text-sm text-muted-foreground">No payments found.</div>
          ) : (
            <div className="overflow-x-auto rounded-lg border">
              <table className="min-w-full divide-y divide-border">
                <thead className="bg-muted/40">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-muted-foreground">Date</th>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-muted-foreground">Account</th>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-muted-foreground">Party</th>
                    <th className="px-4 py-3 text-right text-xs font-semibold uppercase tracking-wide text-muted-foreground">Amount</th>
                    <th className="px-4 py-3 text-right text-xs font-semibold uppercase tracking-wide text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border bg-background">
                  {records.map((rec) => {
                    const acct = rec.account ?? rec.account_detail ?? null;
                    const party = rec.party ?? rec.party_detail ?? null;
                    const acctName = acct ? (typeof acct === "string" ? acct : acct.account_name ?? acct.name ?? acct.sub_account_name ?? acct.id) : "—";
                    const partyName = party ? (typeof party === "string" ? party : party.sub_account_name ?? party.name ?? party.account_name ?? party.id) : "—";
                    return (
                      <tr key={rec.id} className="hover:bg-muted/40">
                        <td className="px-4 py-4 text-sm text-muted-foreground">{rec.date ?? "—"}</td>
                        <td className="px-4 py-4 text-sm text-muted-foreground">{acctName}</td>
                        <td className="px-4 py-4 text-sm text-muted-foreground">{partyName}</td>
                        <td className="px-4 py-4 text-sm text-muted-foreground text-right">{rec.total ?? rec.balance ?? "—"}</td>
                        <td className="flex items-center justify-end gap-2 px-4 py-4 text-sm">
                          <Button variant="ghost" size="sm" className="text-destructive hover:bg-destructive/10" onClick={() => handleDelete(rec.id)} disabled={deletingId === rec.id}>
                            {deletingId === rec.id ? "Deleting…" : "Delete"}
                          </Button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

