"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { journalCreate, accountsDropdown, subaccountsList } from "@/lib/backend";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { SalesHeader } from "@/components/vouchers/SalesHeader";
import { useToast } from "@/hooks/use-toast";

export default function JournalNewPage() {
  const router = useRouter();
  const { toast } = useToast();
  const [accounts, setAccounts] = useState<{ id: string; name?: string }[]>([]);
  const [subAccounts, setSubAccounts] = useState<any[]>([]);
  const [form, setForm] = useState({ accountId: "", date: "", type: "", partyId: "", subAccountId: "", balance: "", dr: "", cr: "", narration: "", total: "" });

  useEffect(() => {
    let mounted = true;
    const load = async () => {
      try {
        const ac = await accountsDropdown();
        if (!mounted) return;
        setAccounts(ac ?? []);
        const subs = await subaccountsList({ page_size: 500 });
        if (!mounted) return;
        setSubAccounts(subs.items ?? subs.results ?? []);
      } catch (err) {
        toast({ variant: "destructive", title: "Could not load masters" });
      }
    };
    void load();
    return () => {
      mounted = false;
    };
  }, [toast]);

  useEffect(() => {
    if (!form.partyId) return;
    const match = subAccounts.find((s) => {
      const accId = (s.account && (s.account.id || s.account)) || s.account_id || s.accountId;
      return String(accId) === String(form.partyId);
    });
    if (match) setForm((f) => ({ ...f, subAccountId: match.id }));
  }, [form.partyId, subAccounts]);

  const accountOptions = useMemo(() => accounts.map((a) => ({ id: a.id, name: a.name ?? a.id })), [accounts]);
  const filteredSubaccounts = useMemo(() => {
    if (!form.partyId) return subAccounts;
    return subAccounts.filter((s) => {
      const accId = (s.account && (s.account.id || s.account)) || s.account_id || s.accountId;
      return String(accId) === String(form.partyId);
    });
  }, [form.partyId, subAccounts]);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const payload: Record<string, any> = {};
    if (form.accountId) payload.account_id = form.accountId;
    if (form.date) payload.date = form.date;
    if (form.type) payload.type = form.type;
    if (form.partyId) payload.party_id = form.partyId;
    if (form.subAccountId) payload.sub_account_id = form.subAccountId;
    if (form.balance) payload.balance = Number(String(form.balance).trim());
    if (form.dr) payload.dr = Number(String(form.dr).trim());
    if (form.cr) payload.cr = Number(String(form.cr).trim());
    if (form.narration) payload.narration = form.narration;
    if (form.total) payload.total = Number(String(form.total).trim());

    try {
      await journalCreate(payload);
      toast({ title: "Journal created", description: "Saved successfully." });
      router.push("/vouchers/journal/list");
      router.refresh();
    } catch (err) {
      toast({ variant: "destructive", title: "Could not create journal" });
    }
  };

  return (
    <div className="space-y-8">
      <SalesHeader
        title="Add journal"
        description="Create a new journal entry."
        links={[
          { label: "Overview", href: "/vouchers/journal" },
          { label: "List", href: "/vouchers/journal/list" },
          { label: "Add New", href: "/vouchers/journal/new" },
        ]}
      />

      <Card>
        <CardHeader className="space-y-2">
          <CardTitle>Create journal</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} className="space-y-6">
            <div className="grid gap-4 md:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="account">Account Name</Label>
                <select id="account" className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm" value={form.accountId} onChange={(e) => setForm((f) => ({ ...f, accountId: e.target.value }))}>
                  <option value="">Select account</option>
                  {accountOptions.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
                </select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="date">Date</Label>
                <Input id="date" type="date" value={form.date} onChange={(e) => setForm((f) => ({ ...f, date: e.target.value }))} />
              </div>

              <div className="space-y-2">
                <Label htmlFor="type">Type</Label>
                <select id="type" className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm" value={form.type} onChange={(e) => setForm((f) => ({ ...f, type: e.target.value }))}>
                  <option value="">Select type</option>
                  <option value="Cr">Cr</option>
                  <option value="Dr">Dr</option>
                </select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="party">Party Name</Label>
                <select id="party" className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm" value={form.partyId} onChange={(e) => setForm((f) => ({ ...f, partyId: e.target.value }))}>
                  <option value="">Select party</option>
                  {accountOptions.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                </select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="sub">Sub Account</Label>
                <select id="sub" className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm" value={form.subAccountId} onChange={(e) => setForm((f) => ({ ...f, subAccountId: e.target.value }))}>
                  <option value="">Select sub account</option>
                  {filteredSubaccounts.map((s) => (
                    <option key={s.id} value={s.id}>{s.sub_account_name ?? s.name ?? s.id}</option>
                  ))}
                </select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="balance">Balance</Label>
                <Input id="balance" value={form.balance} onChange={(e) => setForm((f) => ({ ...f, balance: e.target.value }))} />
              </div>

              <div className="space-y-2">
                <Label htmlFor="dr">Dr</Label>
                <Input id="dr" value={form.dr} onChange={(e) => setForm((f) => ({ ...f, dr: e.target.value }))} />
              </div>

              <div className="space-y-2">
                <Label htmlFor="cr">Cr</Label>
                <Input id="cr" value={form.cr} onChange={(e) => setForm((f) => ({ ...f, cr: e.target.value }))} />
              </div>

              <div className="space-y-2 md:col-span-2">
                <Label htmlFor="narration">Narration</Label>
                <Input id="narration" value={form.narration} onChange={(e) => setForm((f) => ({ ...f, narration: e.target.value }))} />
              </div>

              <div className="space-y-2">
                <Label htmlFor="total">Total</Label>
                <Input id="total" value={form.total} onChange={(e) => setForm((f) => ({ ...f, total: e.target.value }))} />
              </div>
            </div>

            <div className="flex items-center justify-end gap-3">
              <Button type="button" variant="outline" onClick={() => router.back()}>Cancel</Button>
              <Button type="submit">Save journal</Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}

