"use client";

import React from "react";
import ACGroupForm from "../../../components/accounts/ACGroupForm";
import { AccountsHeader } from "@/components/accounts/AccountsHeader";

export default function ACGroupPage() {
  return (
    <div className="space-y-8">
      <AccountsHeader
        title="A/C Groups"
        description="Configure ledger A/C group options and related flags."
      />

      <div className="p-6">
        <ACGroupForm />
      </div>
    </div>
  );
}
