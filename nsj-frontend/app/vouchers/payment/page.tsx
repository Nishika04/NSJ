"use client";

import { useEffect, useState } from "react";
import { SalesHeader } from "@/components/vouchers/SalesHeader";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
  CardFooter,
} from "@/components/ui/card";
import { paymentsList, paymentAggregates, type QueryValue } from "@/lib/backend";

export default function PaymentsOverviewPage() {
  const [loading, setLoading] = useState(true);
  const [aggregates, setAggregates] = useState<{ total?: number; recent_7_days?: number } | null>(null);
  const [recent, setRecent] = useState<any[]>([]);

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    void (async () => {
      try {
        const agg = await paymentAggregates();
        if (mounted) setAggregates(agg ?? null);
      } catch {
        if (mounted) setAggregates(null);
      } finally {
        if (mounted) setLoading(false);
      }
    })();

    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    let mounted = true;
    void (async () => {
      try {
        const resp = await paymentsList({ page: 1, page_size: 5 } as Record<string, QueryValue>);
        if (!mounted) return;
        setRecent(resp.results ?? resp.items ?? []);
      } catch {
        if (!mounted) return;
        setRecent([]);
      }
    })();
    return () => {
      mounted = false;
    };
  }, []);

  return (
    <div className="space-y-8">
      <SalesHeader
        title="Payments overview"
        description="Monitor payment entries and create new payments."
        links={[
          { label: "Overview", href: "/vouchers/payment" },
          { label: "List", href: "/vouchers/payment/list" },
          { label: "Add New", href: "/vouchers/payment/new" },
        ]}
      />

      <section className="grid gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Total payments</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-semibold">{loading ? "—" : aggregates?.total ?? "—"}</div>
            <p className="text-sm text-muted-foreground">All payment entries recorded.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent (7 days)</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-semibold">{loading ? "—" : aggregates?.recent_7_days ?? "—"}</div>
            <p className="text-sm text-muted-foreground">Payments created in the last week.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent payments</CardTitle>
          </CardHeader>
          <CardContent>
            {recent.length === 0 ? (
              <p className="text-sm text-muted-foreground">No recent payments.</p>
            ) : (
              <ul className="divide-y divide-border">
                {recent.map((r) => (
                  <li key={r.id} className="flex items-center justify-between py-3">
                    <div>
                      <p className="text-sm font-medium text-foreground">{r.id}</p>
                      <p className="text-xs text-muted-foreground">{r.date ?? "—"}</p>
                    </div>
                    <span className="text-xs font-semibold text-primary">{r.account ? (r.account.account_name ?? r.account.name) : "—"}</span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
          <CardFooter className="justify-end">
            <a href="/vouchers/payment/list" className="text-sm text-primary">See all payments</a>
          </CardFooter>
        </Card>
      </section>
    </div>
  );
}

