"use client";

import React, { useEffect, useState } from "react";
import { backend, acGroupCreate, acGroupMastersList } from "../../lib/backend";
import type { ACGroupMaster, ACGroup } from "../../lib/backend";
import { exportToExcel } from "@/lib/export";
import { useToast } from "@/hooks/use-toast";

type Props = {
  initial?: Partial<ACGroup>;
};

const YES_NO = ["YES", "NO"] as const;

export default function ACGroupForm({ initial }: Props) {
  const [masters, setMasters] = useState<ACGroupMaster[]>([]);
  const [acGroupId, setAcGroupId] = useState<string | undefined>(initial?.ac_group_id ?? "");
  const [inclInSale, setInclInSale] = useState<string | null>(initial?.incl_in_sale ?? "NO");
  const [inclInPur, setInclInPur] = useState<string | null>(initial?.incl_in_pur ?? "NO");
  const [inclInOut, setInclInOut] = useState<string | null>(initial?.incl_in_out ?? "NO");
  const [inclInIR, setInclInIR] = useState<string | null>(initial?.incl_in_ir ?? "NO");
  const [addressReq, setAddressReq] = useState<string | null>(initial?.address_req ?? "NO");
  const [restrictCredit, setRestrictCredit] = useState<string | null>(initial?.restrict_credit_facility ?? "NO");
  const [saving, setSaving] = useState(false);
  const { toast } = useToast();

  useEffect(() => {
    let mounted = true;
    acGroupMastersList()
      .then((data) => {
        if (mounted) setMasters(data);
      })
      .catch(() => {
        if (mounted) setMasters([]);
      });
    return () => {
      mounted = false;
    };
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!acGroupId) {
      alert("Please select A/C Group Name");
      return;
    }
    setSaving(true);
    try {
      const payload: Partial<ACGroup> = {
        ac_group_id: acGroupId,
        incl_in_sale: inclInSale ?? "NO",
        incl_in_pur: inclInPur ?? "NO",
        incl_in_out: inclInOut ?? "NO",
        incl_in_ir: inclInIR ?? "NO",
        address_req: addressReq ?? "NO",
        restrict_credit_facility: restrictCredit ?? "NO",
      };
      await acGroupCreate(payload);
      alert("A/C Group saved successfully");
      // reset form
      setAcGroupId("");
      setInclInSale("NO");
      setInclInPur("NO");
      setInclInOut("NO");
      setInclInIR("NO");
      setAddressReq("NO");
      setRestrictCredit("NO");
    } catch (err) {
      console.error(err);
      alert("Failed to save A/C Group");
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSave} className="p-4 bg-white rounded shadow">
      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700">A/C Group Name</label>
        <select
          value={acGroupId}
          onChange={(e) => setAcGroupId(e.target.value)}
          className="mt-1 block w-full border rounded p-2"
        >
          <option value="">-- Select A/C Group --</option>
          {masters.map((m) => (
            <option key={m.id} value={m.id}>
              {m.name}
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700">Incl. in Sale</label>
          <select value={inclInSale ?? "NO"} onChange={(e) => setInclInSale(e.target.value)} className="mt-1 block w-full border rounded p-2">
            {YES_NO.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700">Incl. in Pur</label>
          <select value={inclInPur ?? "NO"} onChange={(e) => setInclInPur(e.target.value)} className="mt-1 block w-full border rounded p-2">
            {YES_NO.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700">Incl. in Out</label>
          <select value={inclInOut ?? "NO"} onChange={(e) => setInclInOut(e.target.value)} className="mt-1 block w-full border rounded p-2">
            {YES_NO.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700">Incl. in I/R</label>
          <select value={inclInIR ?? "NO"} onChange={(e) => setInclInIR(e.target.value)} className="mt-1 block w-full border rounded p-2">
            {YES_NO.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700">Address Req</label>
          <select value={addressReq ?? "NO"} onChange={(e) => setAddressReq(e.target.value)} className="mt-1 block w-full border rounded p-2">
            {YES_NO.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700">Restrict Credit Facility</label>
          <select value={restrictCredit ?? "NO"} onChange={(e) => setRestrictCredit(e.target.value)} className="mt-1 block w-full border rounded p-2">
            {YES_NO.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="mt-4 flex items-center justify-end gap-2">
        <button type="submit" disabled={saving} className="px-4 py-2 bg-blue-600 text-white rounded">
          {saving ? "Saving..." : "Save"}
        </button>

        <button
          type="button"
          onClick={() => {
            const headers = [
              "A/C Group Name",
              "Incl. in Sale",
              "Incl. in Pur",
              "Incl. in Out",
              "Incl. in I/R",
              "Address Req",
              "Restrict Credit Facility",
            ];
            const groupName = masters.find((m) => m.id === acGroupId)?.name ?? "";
            const dataRow = [
              groupName,
              inclInSale ?? "NO",
              inclInPur ?? "NO",
              inclInOut ?? "NO",
              inclInIR ?? "NO",
              addressReq ?? "NO",
              restrictCredit ?? "NO",
            ];
            const res = exportToExcel({ formName: "A/C Group", headers, dataRow, includeFooterTimestamp: true });
            if (res.ok) {
              toast({ title: "Form data successfully exported to Excel." });
            } else {
              toast({ variant: "destructive", title: "Export failed" });
            }
          }}
          className="px-4 py-2 bg-blue-600 text-white rounded"
        >
          Export Data
        </button>
      </div>
    </form>
  );
}
