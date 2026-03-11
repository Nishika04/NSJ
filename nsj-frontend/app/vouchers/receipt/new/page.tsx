"use client";

import { ReceiptForm } from "@/components/vouchers/ReceiptForm";

export default function ReceiptNewPage() {
  return (
    <div className="p-6">
      <h1 className="text-2xl font-semibold">New Receipt</h1>
      <div className="mt-6">
        <ReceiptForm />
      </div>
    </div>
  );
}
