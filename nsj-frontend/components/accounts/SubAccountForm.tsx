"use client";

import React, { useEffect, useState } from "react";
import { accountsDropdown, subaccountCreate } from "../../lib/backend";
import type { SubAccount } from "../../lib/backend";
import { exportToExcel } from "@/lib/export";
import { useToast } from "@/hooks/use-toast";

export default function SubAccountForm() {
  const [accounts, setAccounts] = useState<{ id: string; name: string }[]>([]);
  const [accountId, setAccountId] = useState<string>("");
  const [subName, setSubName] = useState<string>("");
  const [address, setAddress] = useState<string>("");
  const [phone, setPhone] = useState<string>("");
  const [ringSize, setRingSize] = useState<string>("");
  const [bangleSize, setBangleSize] = useState<string>("");
  const [gender, setGender] = useState<string>("");
  const [itemName, setItemName] = useState<string>("");
  const [saving, setSaving] = useState(false);
  const { toast } = useToast();

  useEffect(() => {
    let mounted = true;
    accountsDropdown()
      .then((data) => {
        if (mounted) setAccounts(data);
      })
      .catch(() => {
        if (mounted) setAccounts([]);
      });
    return () => {
      mounted = false;
    };
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!accountId) {
      alert("Please select an Account");
      return;
    }
    // Client-side validation for phone (moved from backend): numeric only, max 10 digits
    if (phone && !/^[0-9]{1,10}$/.test(phone)) {
      alert("Phone must contain only numbers and be at most 10 digits");
      return;
    }
    setSaving(true);
    try {
      const payload: Partial<SubAccount> = {
        account: accountId,
        sub_account_name: subName || null,
        address: address || null,
        phone_number: phone || null,
        ring_size: ringSize || null,
        bangle_size: bangleSize || null,
        gender: gender || null,
        item_name: itemName || null,
      };
      await subaccountCreate(payload);
      alert("Sub Account saved successfully");
      // reset
      setAccountId("");
      setSubName("");
      setAddress("");
      setPhone("");
      setRingSize("");
      setBangleSize("");
      setGender("");
      setItemName("");
    } catch (err) {
      console.error(err);
      alert("Failed to save Sub Account");
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSave} className="p-4 bg-white rounded shadow">
      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700">Account</label>
        <select value={accountId} onChange={(e) => setAccountId(e.target.value)} className="mt-1 block w-full border rounded p-2">
          <option value="">-- Select Account --</option>
          {accounts.map((a) => (
            <option key={a.id} value={a.id}>{a.name}</option>
          ))}
        </select>
      </div>

      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700">Sub Account Name</label>
        <input value={subName} onChange={(e) => setSubName(e.target.value)} className="mt-1 block w-full border rounded p-2" />
      </div>

      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700">Address</label>
        <input value={address} onChange={(e) => setAddress(e.target.value)} className="mt-1 block w-full border rounded p-2" />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700">Phone</label>
          <input value={phone} onChange={(e) => setPhone(e.target.value)} className="mt-1 block w-full border rounded p-2" />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700">Ring Size</label>
          <input value={ringSize} onChange={(e) => setRingSize(e.target.value)} className="mt-1 block w-full border rounded p-2" />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700">Bangle Size</label>
          <input value={bangleSize} onChange={(e) => setBangleSize(e.target.value)} className="mt-1 block w-full border rounded p-2" />
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
        <div>
          <label className="block text-sm font-medium text-gray-700">Gender</label>
          <select value={gender} onChange={(e) => setGender(e.target.value)} className="mt-1 block w-full border rounded p-2">
            <option value="">-- Select --</option>
            <option value="MALE">Male</option>
            <option value="FEMALE">Female</option>
            <option value="OTHERS">Others</option>
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700">Item Name</label>
          <input value={itemName} onChange={(e) => setItemName(e.target.value)} className="mt-1 block w-full border rounded p-2" />
        </div>
      </div>

      <div className="mt-4 flex items-center justify-end gap-2">
        <button type="submit" disabled={saving} className="px-4 py-2 bg-blue-600 text-white rounded">
          {saving ? "Saving..." : "Save"}
        </button>

        <button
          type="button"
          onClick={() => {
            // Collect current form data and headers
            const headers = [
              "Account",
              "Sub Account Name",
              "Address",
              "Phone Number",
              "Ring Size",
              "Bangle Size",
              "Gender",
              "Item Name",
            ];
            const selectedAccount = accounts.find((a) => a.id === accountId)?.name ?? "";
            const dataRow = [
              selectedAccount,
              subName || null,
              address || null,
              phone || null,
              ringSize || null,
              bangleSize || null,
              gender || null,
              itemName || null,
            ];
            const res = exportToExcel({ formName: "Sub Account", headers, dataRow, includeFooterTimestamp: true });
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
