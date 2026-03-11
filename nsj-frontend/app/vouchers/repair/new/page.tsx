"use client";

import RepairForm from "@/components/vouchers/RepairForm";
import { useSearchParams } from "next/navigation";
import { VouchersHeader } from "@/components/vouchers/VouchersHeader";

export default function RepairNewPage() {
  const search = useSearchParams();
  const id = search?.get("id") ?? undefined;
  return (
    <div className="space-y-8">
      <VouchersHeader
        title="Add repair"
        description="Create a new repair."
        subLinks={[
          { label: "Overview", href: "/vouchers/repair" },
          { label: "List", href: "/vouchers/repair/list" },
          { label: "Add New", href: "/vouchers/repair/new" },
        ]}
      />

      <RepairForm id={id} />
    </div>
  );
}
