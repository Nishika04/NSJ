"use client";

import React from "react";
import { useSearchParams } from "next/navigation";
import ReceiptClient from "@/components/receipt/ReceiptClient";

export default function ReceiptIndexPage() {
  const sp = useSearchParams();
  const id = sp?.get("id") ?? "";
  return <ReceiptClient id={id} />;
}
