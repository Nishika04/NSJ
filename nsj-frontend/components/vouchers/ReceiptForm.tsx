"use client";

import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useToast } from "@/hooks/use-toast";
import { receiptCreate, accountsDropdown } from "@/lib/backend";

export function ReceiptForm() {
  const { toast } = useToast();
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [date, setDate] = useState<string>(new Date().toISOString().slice(0, 10));
  const [type, setType] = useState<string>("Cr");
  const [partyId, setPartyId] = useState<string | null>(null);
  const [balance, setBalance] = useState<number | undefined>(undefined);
  const [dr, setDr] = useState<number | undefined>(undefined);
  const [cr, setCr] = useState<number | undefined>(undefined);
  const [narration, setNarration] = useState("");
  const [parties, setParties] = useState<any[]>([]);

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    accountsDropdown().then((r) => { if (mounted) setParties(r || []); }).catch(() => {}).finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; };
  }, []);

  const handleSubmit = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const payload: any = { date, type, narration };
      if (partyId) payload.party_name_id = partyId;
      if (balance !== undefined && balance !== null && !Number.isNaN(balance)) payload.balance = balance;
      if (dr !== undefined && dr !== null && !Number.isNaN(dr)) payload.dr = dr;
      if (cr !== undefined && cr !== null && !Number.isNaN(cr)) payload.cr = cr;

      await receiptCreate(payload);
      toast({ title: "Receipt created", description: "New receipt saved." });
      // Reset form
      setPartyId(null);
      setBalance(undefined);
      setDr(undefined);
      setCr(undefined);
      setNarration("");
    } catch (err) {
      toast({ variant: "destructive", title: "Create failed", description: err instanceof Error ? err.message : "Could not create receipt." });
    } finally {
      setSubmitting(false);
    }
  }, [date, type, partyId, balance, dr, cr, narration, toast]);

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div className="grid grid-cols-2 gap-4">
        <div>
          <Label>Date</Label>
          <Input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </div>

        <div>
          <Label>Type</Label>
          <select value={type} onChange={(e) => setType(e.target.value)} className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm">
            <option value="Cr">Cr</option>
            <option value="Dr">Dr</option>
          </select>
        </div>

        <div>
          <Label>Party</Label>
          <select value={partyId ?? ""} onChange={(e) => setPartyId(e.target.value || null)} className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm">
            <option value="">— select party —</option>
            {parties.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        </div>

        <div>
          <Label>Balance</Label>
          <Input type="number" value={balance ?? ""} onChange={(e) => setBalance(e.target.value === "" ? undefined : Number(e.target.value))} />
        </div>

        <div>
          <Label>Dr</Label>
          <Input type="number" value={dr ?? ""} onChange={(e) => setDr(e.target.value === "" ? undefined : Number(e.target.value))} />
        </div>

        <div>
          <Label>Cr</Label>
          <Input type="number" value={cr ?? ""} onChange={(e) => setCr(e.target.value === "" ? undefined : Number(e.target.value))} />
        </div>
      </div>

      <div>
        <Label>Narration</Label>
        <textarea value={narration} onChange={(e) => setNarration(e.target.value)} className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm" />
      </div>

      <div className="flex items-center justify-end gap-2">
        <Button type="submit" disabled={submitting}>{submitting ? 'Saving…' : 'Save'}</Button>
      </div>
    </form>
  );
}
