"use client";

import { useEffect, useState } from "react";
import RepairIssueList from "@/components/issues/RepairIssueList";
import { VouchersHeader } from "@/components/vouchers/VouchersHeader";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
  CardFooter,
} from "@/components/ui/card";
import { repairIssueList, type RepairIssue } from "@/lib/backend";

export default function IssuesOverviewPage() {
  const [loading, setLoading] = useState(true);
  const [aggregates, setAggregates] = useState<{ total?: number; recent_7_days?: number; }>(
    {}
  );

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    void (async () => {
      try {
        const resp = await repairIssueList({ page: 1, page_size: 1000 });
        if (!mounted) return;
        const all = resp.results ?? resp.items ?? [];
        const total = typeof resp.count === "number" ? resp.count : all.length;
        const weekAgo = new Date(Date.now() - 7 * 24 * 60 * 60 * 1000);
        const recent = all.reduce((acc: number, v: any) => {
          const d = v.created_at ? new Date(v.created_at) : v.date ? new Date(v.date) : null;
          if (d && d >= weekAgo) return acc + 1;
          return acc;
        }, 0);
        if (mounted) setAggregates({ total, recent_7_days: recent });
      } catch {
        if (mounted) setAggregates({});
      } finally {
        if (mounted) setLoading(false);
      }
    })();
    return () => {
      mounted = false;
    };
  }, []);

  // compute total pieces (sum of piece field when available)
  const [totalPieces, setTotalPieces] = useState<number | null>(null);
  useEffect(() => {
    let mounted = true;
    const load = async () => {
      try {
        const resp = await repairIssueList({ page: 1, page_size: 1000 });
        if (!mounted) return;
        const all = resp.results ?? resp.items ?? [];
        const sum = all.reduce((acc: number, v: any) => {
          const p = (v as any).piece ?? (v as any).number_of_pieces ?? null;
          if (typeof p === "number") return acc + p;
          const parsed = Number(p);
          if (!Number.isNaN(parsed)) return acc + parsed;
          return acc + 1; // fallback
        }, 0);
        if (mounted) setTotalPieces(sum);
      } catch {
        if (!mounted) return;
        setTotalPieces(null);
      }
    };
    void load();
    return () => {
      mounted = false;
    };
  }, []);

  // small recent list
  const [recentList, setRecentList] = useState<any[]>([]);
  useEffect(() => {
    let mounted = true;
    void (async () => {
      try {
        const resp = await repairIssueList({ page: 1, page_size: 5 });
        if (!mounted) return;
        setRecentList(resp.results ?? resp.items ?? []);
      } catch {
        if (!mounted) return;
        setRecentList([]);
      }
    })();
    return () => {
      mounted = false;
    };
  }, []);

  return (
    <div className="space-y-8">
      <VouchersHeader
        title="Issues"
        description="Issue tracking and repair issues overview."
        subLinks={[
          { label: "Overview", href: "/vouchers/issues/overview" },
          { label: "List", href: "/vouchers/issues/list" },
          { label: "Add New", href: "/vouchers/issues/add" },
        ]}
      />

      <section className="grid gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Total issues</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-semibold">{loading ? "—" : aggregates.total ?? "—"}</div>
            <p className="text-sm text-muted-foreground">All repair issues recorded in NSJ.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Total pieces</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-semibold text-emerald-600">
              {totalPieces === null ? (loading ? "—" : "—") : totalPieces}
            </div>
            <p className="text-sm text-muted-foreground">Sum of pieces for recent issues (fallback to 1 per record).</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent (7d)</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-semibold text-amber-600">
              {loading ? "—" : aggregates.recent_7_days ?? "—"}
            </div>
            <p className="text-sm text-muted-foreground">Issues created in the last 7 days.</p>
          </CardContent>
        </Card>
      </section>

  <Card className="bg-background">
        <CardHeader>
          <CardTitle>Recent issues</CardTitle>
          <CardDescription>Latest repair issues added to the system.</CardDescription>
        </CardHeader>
        <CardContent>
          {recentList.length === 0 ? (
            <p className="text-sm text-muted-foreground">No issues available yet. Create one to get started.</p>
          ) : (
            <ul className="divide-y divide-border">
              {recentList.map((v: any) => (
                <li key={v.id} className="flex items-center justify-between py-3">
                  <div>
                    <p className="text-sm font-medium text-foreground">{v.tag_no ?? "Unnamed"}</p>
                    <p className="text-xs text-muted-foreground">
                      {v.item_name ? (v.item_name.name ?? v.item_name) : "—"}
                      {(v.unit || v.net_wt) ? (
                        <span className="ml-2 text-xs text-muted-foreground">· {v.unit ?? ""}{v.net_wt ? ` ${String(v.net_wt)}` : ""}</span>
                      ) : null}
                    </p>
                  </div>
                  <span className="text-xs font-semibold text-primary">
                    {v.account && typeof v.account === "object"
                      ? (v.account.account_name ?? v.account.name ?? "")
                      : typeof v.account === "string"
                      ? v.account
                      : ""}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
          <CardFooter className="justify-end">
          <a href="/vouchers/issues/list" className="text-sm text-primary">See all issues</a>
        </CardFooter>
      </Card>

    </div>
  );
}
