import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Search, Bell, Download } from "lucide-react";

// Updated placeholders to reflect orders / sales context
const summaryBalances = [
  { label: "75", sublabel: "Orders (Dec)" },
  { label: "₹1,245", sublabel: "Avg order value" },
  { label: "₹152,340", sublabel: "Total sales" },
];

// const jewelleryMetrics = [
//   { label: "Active Orders", value: "24" },
//   { label: "Orders Completed", value: "1,234" },
//   { label: "Total Sales", value: "₹152,340" },
//   { label: "Gold Rate Today", value: "₹62.45/g" },
// ];

const kpiCards = [
  {
    label: "Active Orders",
    value: "24",
    trend: "+3.8%",
    tone: "bg-indigo-100 text-indigo-700",
    badgeTone: "bg-indigo-500 text-white",
  },
  {
    label: "Orders Completed",
    value: "1,234",
    trend: "+5.1%",
    tone: "bg-emerald-100 text-emerald-700",
    badgeTone: "bg-emerald-500 text-white",
  },
  {
    label: "Total Sales",
    value: "₹152,340",
    trend: "+6.2%",
    tone: "bg-yellow-100 text-yellow-700",
    badgeTone: "bg-yellow-600 text-white",
  },
  {
    label: "Gold Rate Today",
    value: "₹62.45/g",
    trend: "−0.5%",
    tone: "bg-amber-100 text-amber-700",
    badgeTone: "bg-amber-600 text-white",
  },
  {
    label: "Average Order Value",
    value: "₹1,245",
    trend: "+2.3%",
    tone: "bg-blue-100 text-blue-700",
    badgeTone: "bg-blue-600 text-white",
  },
];
//   {
//     label: "Cash Inflow",
//     value: "124,325.42 EUR",
//     trend: "+4.19%",
//     tone: "bg-primary/10 text-primary",
//     badgeTone: "bg-primary text-primary-foreground",
//     icon: "↓",
//   },
//   {
//     label: "Cash Outflow",
//     value: "1,239,325.42 EUR",
//     trend: "+4.19%",
//     tone: "bg-green-100 text-green-700",
//     badgeTone: "bg-green-500 text-white",
//     icon: "↑",
//   },
//   {
//     label: "Net Position",
//     value: "-24,325.42 EUR",
//     trend: "-2.38%",
//     tone: "bg-rose-100 text-rose-600",
//     badgeTone: "bg-rose-500 text-white",
//     icon: "↓",
//   },
// ];

// Chart data now represents orders (count) and gold rate (₹/g) per month.
const chartData = [
  { month: "Jan", orders: 24, goldRate: 61.2 },
  { month: "Feb", orders: 32, goldRate: 62.0 },
  { month: "Mar", orders: 45, goldRate: 63.5 },
  { month: "Apr", orders: 38, goldRate: 62.8 },
  { month: "May", orders: 50, goldRate: 64.0 },
  { month: "Jun", orders: 58, goldRate: 65.2 },
  { month: "Jul", orders: 43, goldRate: 64.5 },
  { month: "Aug", orders: 67, goldRate: 66.1 },
  { month: "Sep", orders: 55, goldRate: 65.6 },
  { month: "Oct", orders: 72, goldRate: 67.0 },
  { month: "Nov", orders: 68, goldRate: 66.8 },
  { month: "Dec", orders: 75, goldRate: 67.5 },
];

const MAX_ORDER = Math.max(...chartData.map((p) => p.orders));
const GOLD_MIN = Math.min(...chartData.map((p) => p.goldRate));
const GOLD_MAX = Math.max(...chartData.map((p) => p.goldRate));

export function DashboardShell() {
  return (
    <div className="space-y-10">
      {/* Minimal top-right account info (removed large header) */}
      <div className="flex justify-end">
        <div className="flex items-center gap-3 rounded-full border border-white/70 bg-white px-4 py-2 shadow-sm">
          <div>
            <p className="text-sm font-semibold text-foreground">Grace Trans</p>
            <p className="text-xs text-muted-foreground">@gracetrans</p>
          </div>
          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-primary/15 text-sm font-semibold text-primary">
            GT
          </div>
        </div>
      </div>

      <section className="grid gap-6 lg:grid-cols-3">
        {kpiCards.map((card) => (
          <Card
            key={card.label}
            className="rounded-3xl border-white/60 bg-white p-0 shadow-sm"
          >
            <CardHeader className="flex flex-row items-start justify-between space-y-0 p-6 pb-4">
              <div
                className={`rounded-full px-3 py-1 text-xs font-semibold ${card.badgeTone}`}
              >
                {card.trend}
              </div>
              {/* <span className="text-lg font-semibold text-muted-foreground">
                {card.icon}
              </span> */}
            </CardHeader>
            <CardContent className="space-y-2 px-6 pb-6">
              <p className="text-sm font-medium uppercase tracking-[0.2em] text-muted-foreground">
                {card.label}
              </p>
              <p className="text-2xl font-semibold text-foreground">
                {card.value}
              </p>
              <div className={`mt-4 h-2 rounded-full ${card.tone}`}></div>
            </CardContent>
          </Card>
        ))}
      </section>

      <Card className="rounded-3xl border-white/60 bg-white shadow-sm">
        <CardHeader className="flex flex-col gap-6 border-b border-muted/60 pb-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <CardTitle className="text-2xl font-semibold text-foreground">
              Overview
            </CardTitle>
            <div className="flex items-center gap-3 text-sm">
              <div className="flex items-center gap-2 text-primary">
                <span className="h-3 w-3 rounded-full bg-primary"></span>
                Orders
              </div>
              <button className="inline-flex items-center gap-2 rounded-full border border-white/70 bg-white px-4 py-2 text-xs font-medium text-muted-foreground shadow-sm transition hover:text-primary">
                <Download className="h-4 w-4" />
                Export
              </button>
            </div>
          </div>
          <div className="grid gap-6 lg:grid-cols-[220px_minmax(0,1fr)]">
            <aside className="space-y-2">
              {summaryBalances.map((item) => (
                <div
                  key={item.label}
                  className="rounded-2xl border border-white/70 bg-muted px-4 py-3 shadow-inner"
                >
                  <p className="text-sm font-medium text-muted-foreground">
                    {item.sublabel}
                  </p>
                  <p className="text-lg font-semibold text-foreground">
                    {item.label}
                  </p>
                </div>
              ))}
            </aside>
            <div className="flex flex-col justify-between">
              <div className="h-64 w-full">
                <div className="grid h-full grid-cols-12 items-end gap-4 rounded-2xl border border-muted/60 bg-gradient-to-b from-white via-white to-muted/60 px-6 pb-6 pt-8">
                  {chartData.map((item) => {
                    const ordersHeight = Math.max(
                      8,
                      Math.round((item.orders / MAX_ORDER) * 100)
                    );
                    return (
                      <div
                        key={item.month}
                        className="relative flex h-full flex-col items-center justify-end gap-3 text-xs text-muted-foreground"
                      >
                        {/* numeric label positioned above the bar using percentage from ordersHeight */}
                        <span
                          className="text-sm font-semibold text-foreground"
                          style={{
                            position: "absolute",
                            bottom: `${ordersHeight + 6}%`,
                            left: "50%",
                            transform: "translateX(-50%)",
                          }}
                        >
                          {item.orders}
                        </span>

                        <div className="flex h-full w-full items-end justify-center">
                          <div
                            className="w-3/4 rounded-t-full bg-primary"
                            style={{ height: `${ordersHeight}%` }}
                          />
                        </div>
                        <span className="font-medium text-foreground/70">
                          {item.month}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          </div>
        </CardHeader>
        <CardContent className="pt-6">
          <div className="rounded-2xl border border-white/70 bg-muted px-6 py-6 shadow-inner">
            <p className="text-sm font-semibold uppercase tracking-wide text-muted-foreground">
              Latest updates
            </p>
            <ul className="mt-3 space-y-2 text-sm text-muted-foreground">
              <li>
                • Orders up 12% month-over-month — strong performance in
                October/November.
              </li>
              <li>
                • Gold rate trending up: ~₹67.5/g in Dec. Monitor 22ct / 18ct
                margins.
              </li>
              <li>
                • 18K chains running low — consider reorder for Q1 promotions.
              </li>
              <li>
                • New 24ct collection launched; early sales look promising,
                track velocity.
              </li>
            </ul>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
