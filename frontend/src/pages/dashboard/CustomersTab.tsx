import { useEffect, useState } from "react";
import { api } from "../../api";
import { phoneLabel } from "../../format";
import type { CustomerRow } from "../../types";

export default function CustomersTab() {
  const [rows, setRows] = useState<CustomerRow[] | null>(null);
  const [q, setQ] = useState("");
  useEffect(() => {
    api<CustomerRow[]>("/customers").then(setRows);
  }, []);
  const shown = (rows ?? []).filter((r) => (r.name + r.phone).toLowerCase().includes(q.toLowerCase()));

  return (
    <div>
      <input className="input mb-4 max-w-sm" placeholder="Search name or phone" value={q} onChange={(e) => setQ(e.target.value)} />
      <div className="card overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
            <tr>
              <th className="px-4 py-2">Customer</th>
              <th className="px-4 py-2">Phone</th>
              <th className="px-4 py-2 text-right">Bookings</th>
              <th className="px-4 py-2 text-right">No-shows</th>
              <th className="px-4 py-2">Last visit</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {shown.map((r) => (
              <tr key={r.id}>
                <td className="px-4 py-2 font-medium text-slate-900">{r.name}</td>
                <td className="px-4 py-2 text-slate-600">{phoneLabel(r.phone)}</td>
                <td className="px-4 py-2 text-right">{r.bookings}</td>
                <td className={`px-4 py-2 text-right ${r.no_shows >= 2 ? "font-bold text-rose-700" : ""}`}>{r.no_shows}</td>
                <td className="px-4 py-2 text-slate-600">{r.last_visit}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows?.length === 0 && <p className="p-6 text-center text-slate-500">No customers yet.</p>}
      </div>
    </div>
  );
}
