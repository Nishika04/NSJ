"use client";

import React, { useEffect, useState } from "react";
import { API_BASE_URL } from "@/lib/constants";

export default function ReceiptListPage() {
  const [data, setData] = useState<any>({ results: [], count: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    void (async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/receipt/list/?page_size=50`, { credentials: "include" });
        if (!mounted) return;
        if (!res.ok) {
          setError(`Server ${res.status}`);
          setLoading(false);
          return;
        }
        const json = await res.json();
        setData(json);
      } catch (e: any) {
        setError(e?.message ?? "Unknown");
      } finally {
        setLoading(false);
      }
    })();
    return () => { mounted = false; };
  }, []);

  if (loading) return <div className="p-6">Loading list…</div>;
  if (error) return <div className="p-6 text-red-600">{error}</div>;

  return (
    <div className="p-6">
      <h1 className="text-2xl font-semibold mb-4">Receipts</h1>
      <table className="w-full table-auto border-collapse">
        <thead>
          <tr>
            <th className="border p-2">Date</th>
            <th className="border p-2">Type</th>
            <th className="border p-2">Party</th>
            <th className="border p-2">Balance</th>
            <th className="border p-2">Dr</th>
            <th className="border p-2">Cr</th>
            <th className="border p-2">Narration</th>
          </tr>
        </thead>
        <tbody>
          {(data.results || []).map((r: any) => (
            <tr key={r.id}>
              <td className="border p-2">{r.date}</td>
              <td className="border p-2">{r.type}</td>
              <td className="border p-2">{(r.party_name || {}).name || r.party_name}</td>
              <td className="border p-2">{r.balance ?? ""}</td>
              <td className="border p-2">{r.dr ?? ""}</td>
              <td className="border p-2">{r.cr ?? ""}</td>
              <td className="border p-2">{r.narration ?? ""}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
