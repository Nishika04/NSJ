"use client";

import type { ComponentType } from "react";
import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  Layers,
  FileText,
  UtensilsCrossed,
  BarChart3,
  Tag,
  Settings,
} from "lucide-react";
import { cn } from "@/lib/utils";

type NavItem = {
  label: string;
  href: string;
  icon: ComponentType<{ className?: string }>;
  subLinks: Array<{ label: string; href: string }>;
};

const NAV_ITEMS: NavItem[] = [
  {
    label: "Dashboard",
    href: "/dashboard",
    icon: LayoutDashboard,
    subLinks: [],
  },
  {
    label: "Accounts",
    href: "/accounts",
    icon: Layers,
    subLinks: [
      { label: "Overview", href: "/accounts" },
      { label: "List", href: "/accounts/list" },
      { label: "Add New", href: "/accounts/new" },
  { label: "Sub Accounts", href: "/accounts/sub-account" },
  { label: "Sub Accounts List", href: "/accounts/sub-accounts-list" },
  { label: "A/C Group", href: "/accounts/ac-group" },
    ],
  },
  {
    label: "Voucher",
    href: "/vouchers",
    icon: FileText,
    subLinks: [
      { label: "Order", href: "/vouchers" },
      { label: "Sale", href: "/vouchers/sale" },
      { label: "Receive", href: "/vouchers/receive" },
      { label: "Receipt", href: "/vouchers/receipt" },
      { label: "Purchase", href: "/vouchers/purchase" },
      { label: "Pur. Return", href: "/vouchers/pur-return" },
      { label: "Sales Return", href: "/vouchers/sales-return" },
      { label: "Repair", href: "/vouchers/repair" },
      { label: "Payment", href: "/vouchers/payment" },
      { label: "Journal", href: "/vouchers/journal" },
      // Issues moved under Voucher
      { label: "Issues", href: "/vouchers/issues/overview" },
    ],
  },
  
  {
    label: "Feeding",
    href: "/feeding",
    icon: UtensilsCrossed,
    subLinks: [
      { label: "Overview", href: "/feeding" },
      { label: "Upload", href: "/feeding/upload" },
      { label: "History", href: "/feeding/history" },
    ],
  },
  {
    label: "Reports",
    href: "/reports/account-report",
    icon: BarChart3,
    subLinks: [
      { label: "Account Report", href: "/reports/account-report" },
    ],
  },
  {
    label: "Tagging",
    href: "/tagging",
    icon: Tag,
    subLinks: [
      { label: "Overview", href: "/tagging" },
      { label: "Tag Rules", href: "/tagging/rules" },
      { label: "Maintenance", href: "/tagging/maintenance" },
    ],
  },
  {
    label: "Utilities",
    href: "/utilities",
    icon: Settings,
    subLinks: [
      { label: "Integrations", href: "/utilities/integrations" },
      { label: "Audit Log", href: "/utilities/audit-log" },
      { label: "Preferences", href: "/utilities/preferences" },
    ],
  },
];

export function SidebarNav() {
  const pathname = usePathname();

  const basePath = pathname ? pathname.split("?")[0] : "";

  // Hide the sidebar on the login page (mobile and desktop)
  if (basePath === "/login" || basePath.startsWith("/login/")) {
    return null;
  }

  return (
    <>
  <aside className="no-print relative hidden min-h-screen w-64 flex-col border-r border-border bg-white text-foreground shadow-md lg:flex">
        <div className="flex flex-1 flex-col">
          <div className="flex items-center gap-3 border-b border-border/60 px-6 pb-6 pt-8">
            <div className="flex h-10 w-10 items-center justify-center">
              <Image
                src={require("../logo.png")}
                alt="Niti Shah Jewels"
                className="h-10 w-10 object-cover"
                width={40}
                height={40}
              />
            </div>
            <div>
              <p className="text-lg font-semibold tracking-wide text-foreground">
                Niti Shah Jewels
              </p>
            </div>
          </div>

          <nav className="flex-1 overflow-y-auto px-4 py-6">
            <ul className="space-y-2">
              {NAV_ITEMS.map((item) => {
                const itemBase = item.href.split("?")[0];
                const isActive = basePath.startsWith(itemBase);
                const Icon = item.icon;

                return (
                  <li key={item.label} className="group relative">
                    <Link
                      href={item.href}
                      className={cn(
                        "flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium transition-colors",
                        isActive
                          ? "bg-primary text-primary-foreground shadow-sm"
                          : "text-foreground hover:bg-secondary hover:text-primary"
                      )}
                    >
                      <Icon className="h-5 w-5" />
                      <span>{item.label}</span>
                    </Link>
                    {!!item.subLinks.length && (() => {
                      // By default submenus are hidden and revealed on hover.
                      // For Voucher we use the same hover-expand behavior but add a
                      // subtle background, rounding and shadow on hover so the
                      // options are clearly visible when the user hovers the parent.
                      const baseHidden = "max-h-0 overflow-hidden pl-9 pt-0 text-xs text-muted-foreground opacity-0 transition-all duration-150";
                      // When hovered, expand to a tall scrollable box (60vh) so long lists
                      // become scrollable without pushing the whole sidebar. Add a
                      // white background, rounding and shadow for clarity.
                      const hoverShow = "group-hover:max-h-[60vh] group-hover:overflow-y-auto group-hover:opacity-100 group-hover:pt-2";
                      const hoverDecor = "group-hover:bg-white group-hover:shadow-sm group-hover:rounded-md group-hover:z-40";

                      const subContainerClass = `${baseHidden} ${hoverShow} ${hoverDecor}`;

                      return (
                        <div className={subContainerClass}>
                          <ul className="space-y-2">
                            {item.subLinks.map((subLink) => {
                              const subActive = basePath === subLink.href;
                              return (
                                <li key={subLink.label}>
                                  <Link
                                    href={subLink.href}
                                    className={cn(
                                      "block rounded-lg px-3 py-2 transition-colors",
                                      subActive
                                        ? "bg-primary/10 text-primary"
                                        : "hover:bg-secondary hover:text-primary"
                                    )}
                                  >
                                    {subLink.label}
                                  </Link>
                                </li>
                              );
                            })}
                          </ul>
                        </div>
                      );
                    })()}
                  </li>
                );
              })}
            </ul>
          </nav>

          <div className="border-t border-border/60 px-6 py-6 text-xs text-muted-foreground">
            <p className="font-semibold text-foreground">Need help?</p>
            <p className="mt-2 leading-relaxed">
              Support is available Monday through Friday, 9am – 6pm CET.
            </p>
          </div>
        </div>
      </aside>

  <div className="no-print sticky top-0 z-40 flex w-full items-center justify-between border-b border-border bg-white px-4 py-3 shadow-sm lg:hidden">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center">
            <Image
              src={require("../logo.png")}
              alt="Niti Shah Jewels"
              className="h-9 w-9 object-cover"
              width={36}
              height={36}
            />
          </div>
          <div>
            <p className="text-base font-semibold text-foreground">
              Niti Shah Jewels
            </p>
          </div>
        </div>
        <Link
          href="/dashboard"
          className="rounded-full bg-primary px-4 py-2 text-xs font-medium text-primary-foreground shadow-sm"
        >
          Go to Dashboard
        </Link>
      </div>
    </>
  );
}
