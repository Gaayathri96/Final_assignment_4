import { useEffect, useMemo, useState } from "react";
import { api } from "../../api";
import { addDays, dayLabel, isoDate, mondayIndex, rupees, STATUS_STYLE, timeLabel } from "../../format";
import type { AppointmentList } from "../../types";

function mondayOf(d: Date): Date {
  return addDays(d, -mondayIndex(d));
}

export default function WeekTab() {
  const [weekStart, setWeekStart] = useState(() => mondayOf(new Date()));
  const [data, setData] = useState<AppointmentList | null>(null);
  const days = useMemo(() => Array.from({ length: 7 }, (_, i) => addDays(weekStart, i)), [weekStart]);

  useEffect(() => {
    setData(null);
    api<AppointmentList>(`/appointments?start=${isoDate(days[0])}&end=${isoDate(days[6])}`).then(setData);
  }, [days]);

  const byDay = useMemo(() => {
    const m: Record<string, AppointmentList["appointments"]> = {};
    for (const a of data?.appointments ?? []) (m[a.start_time.slice(0, 10)] ??= []).push(a);
    return m;
  }, [data]);

  const today = isoDate(new Date());

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <button className="btn-ghost px-3" onClick={() => setWeekStart(addDays(weekStart, -7))} aria-label="Previous week">‹</button>
        <h2 className="text-lg font-semibold text-slate-900">
          {dayLabel(days[0])} – {dayLabel(days[6])}
        </h2>
        <button className="btn-ghost px-3" onClick={() => setWeekStart(addDays(weekStart, 7))} aria-label="Next week">›</button>
        <button className="btn-ghost text-xs" onClick={() => setWeekStart(mondayOf(new Date()))}>This week</button>
        {data && (
          <span className="ml-auto text-sm text-slate-600">
            {data.summary.total} bookings · {data.summary.no_shows} no-shows · Est. {rupees(data.summary.estimated_revenue)}
          </span>
        )}
      </div>
      <div className="grid gap-3 md:grid-cols-7">
        {days.map((d) => {
          const key = isoDate(d);
          const list = byDay[key] ?? [];
          return (
            <div key={key} className={`card min-h-24 p-2 ${key === today ? "ring-2 ring-teal-600" : ""}`}>
              <p className="mb-2 px-1 text-xs font-semibold uppercase text-slate-500">
                {dayLabel(d)} <span className="float-right font-normal">{list.filter((a) => a.status !== "cancelled").length}</span>
              </p>
              <div className="space-y-1">
                {list.map((a) => (
                  <div key={a.id} className={`rounded-lg px-2 py-1 text-xs ${STATUS_STYLE[a.status]}`} title={`${a.customer_name} · ${a.service}`}>
                    <b>{timeLabel(a.start_time)}</b> {a.customer_name}
                    <span className="block truncate opacity-75">{a.service}</span>
                  </div>
                ))}
                {!data && <p className="px-1 text-xs text-slate-400">…</p>}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
