import { useEffect, useState } from "react";
import { api } from "../../api";
import { isoDate, rupees } from "../../format";
import type { Stats } from "../../types";

export default function StatsTab() {
  const [month, setMonth] = useState(() => isoDate(new Date()).slice(0, 7));
  const [s, setS] = useState<Stats | null>(null);
  useEffect(() => {
    api<Stats>(`/stats?month=${month}`).then(setS);
  }, [month]);

  const max = s ? Math.max(1, ...Object.values(s.bookings_by_weekday)) : 1;

  return (
    <div>
      <div className="mb-4 flex items-center gap-3">
        <h2 className="text-lg font-semibold text-slate-900">Monthly stats</h2>
        <input type="month" className="input w-auto py-2 text-sm" value={month} onChange={(e) => e.target.value && setMonth(e.target.value)} />
      </div>
      {s && (
        <>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            <Tile label="Bookings" value={String(s.total_bookings)} hint={`${s.upcoming} upcoming · ${s.cancelled} cancelled`} />
            <Tile label="No-show rate" value={`${s.no_show_rate.toFixed(1)}%`} hint={`${s.no_shows} of ${s.completed + s.no_shows} finished`} />
            <Tile label="Revenue estimate" value={rupees(s.revenue_estimate)} hint="completed + upcoming" />
            <Tile label="Busiest day" value={s.busiest_day ?? "–"} hint="by number of bookings" />
          </div>
          <div className="mt-6 grid gap-6 lg:grid-cols-2">
            <div className="card p-4">
              <h3 className="mb-3 font-semibold text-slate-900">Bookings by weekday</h3>
              <div className="space-y-2">
                {Object.entries(s.bookings_by_weekday).map(([day, n]) => (
                  <div key={day} className="flex items-center gap-3 text-sm">
                    <span className="w-24 text-slate-600">{day}</span>
                    <div className="h-5 flex-1 rounded bg-slate-100">
                      <div className={`h-5 rounded ${day === s.busiest_day ? "bg-teal-700" : "bg-teal-400"}`} style={{ width: `${(100 * n) / max}%` }} />
                    </div>
                    <span className="w-8 text-right font-medium text-slate-900">{n}</span>
                  </div>
                ))}
              </div>
            </div>
            <div className="card p-4">
              <h3 className="mb-3 font-semibold text-slate-900">Top services</h3>
              {s.top_services.length === 0 && <p className="text-sm text-slate-500">No bookings this month.</p>}
              <ol className="space-y-2 text-sm">
                {s.top_services.map((t, i) => (
                  <li key={t.name} className="flex justify-between">
                    <span>{i + 1}. {t.name}</span>
                    <b>{t.bookings}</b>
                  </li>
                ))}
              </ol>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

function Tile({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="card p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-bold text-slate-900">{value}</p>
      <p className="mt-0.5 text-xs text-slate-500">{hint}</p>
    </div>
  );
}
