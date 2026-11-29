import { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "../../api";
import { addDays, dayLabel, isoDate, parseDate, phoneLabel, rupees, STATUS_LABEL, STATUS_STYLE, timeLabel } from "../../format";
import type { Appointment, AppointmentList, Stats, Status } from "../../types";

export default function TodayTab() {
  const [date, setDate] = useState(isoDate(new Date()));
  const [data, setData] = useState<AppointmentList | null>(null);
  const [month, setMonth] = useState<Stats | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    api<AppointmentList>(`/appointments?date=${date}`).then(setData).catch((e: ApiError) => setError(e.message));
    api<Stats>(`/stats?month=${date.slice(0, 7)}`).then(setMonth).catch(() => setMonth(null));
  }, [date]);
  useEffect(load, [load]);

  async function setStatus(a: Appointment, status: Status) {
    setError(null);
    try {
      await api(`/appointments/${a.id}`, { method: "PATCH", body: { status } });
      load();
    } catch (e) {
      setError((e as ApiError).message);
    }
  }

  const d = parseDate(date);
  const isToday = date === isoDate(new Date());
  const s = data?.summary;

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <button className="btn-ghost px-3" onClick={() => setDate(isoDate(addDays(d, -1)))} aria-label="Previous day">‹</button>
        <h2 className="min-w-44 text-center text-lg font-semibold text-slate-900">{isToday ? "Today, " : ""}{dayLabel(d)}</h2>
        <button className="btn-ghost px-3" onClick={() => setDate(isoDate(addDays(d, 1)))} aria-label="Next day">›</button>
        {!isToday && <button className="btn-ghost text-xs" onClick={() => setDate(isoDate(new Date()))}>Today</button>}
        <input type="date" className="input ml-auto w-auto py-2 text-sm" value={date} onChange={(e) => e.target.value && setDate(e.target.value)} />
      </div>

      <div className="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Card label="Bookings" value={s ? String(s.total) : "–"} />
        <Card label="No-shows" value={s ? String(s.no_shows) : "–"} tone="rose" />
        <Card label="Completed" value={s ? String(s.completed) : "–"} tone="emerald" />
        <Card label="Est. revenue" value={s ? rupees(s.estimated_revenue) : "–"} />
      </div>

      {error && <p className="mb-3 rounded-xl bg-rose-50 p-3 text-sm text-rose-800">{error}</p>}

      <div className="card overflow-hidden">
        <div className="hidden grid-cols-[80px_1.2fr_1.2fr_1fr_auto] gap-3 border-b border-slate-200 bg-slate-50 px-4 py-2 text-xs font-semibold uppercase tracking-wide text-slate-500 md:grid">
          <span>Time</span><span>Customer</span><span>Service</span><span>Status</span><span className="text-right">Actions</span>
        </div>
        {data?.appointments.length === 0 && <p className="p-8 text-center text-slate-500">No appointments on this day.</p>}
        {data?.appointments.map((a) => (
          <div key={a.id} className="grid grid-cols-[64px_1fr] gap-x-3 gap-y-2 border-b border-slate-100 px-4 py-3 last:border-0 md:grid-cols-[80px_1.2fr_1.2fr_1fr_auto] md:items-center">
            <span className="font-mono text-sm font-semibold text-slate-900">{timeLabel(a.start_time)}</span>
            <div>
              <p className="font-medium text-slate-900">{a.customer_name}</p>
              <p className="text-xs text-slate-500">{phoneLabel(a.customer_phone)}</p>
            </div>
            <div className="col-start-2 md:col-start-auto">
              <p className="text-sm text-slate-800">{a.service}</p>
              <p className="text-xs text-slate-500">{rupees(a.price)} · {a.booking_id}</p>
            </div>
            <span className={`col-start-2 w-fit rounded-full px-2.5 py-0.5 text-xs font-semibold md:col-start-auto ${STATUS_STYLE[a.status]}`}>
              {STATUS_LABEL[a.status]}
            </span>
            <div className="col-start-2 flex flex-wrap gap-1.5 md:col-start-auto md:flex-nowrap md:justify-end">
              {a.status === "booked" ? (
                <>
                  <button className="btn bg-emerald-600 px-3 py-1.5 text-xs text-white hover:bg-emerald-700" onClick={() => setStatus(a, "completed")}>Complete</button>
                  <button className="btn bg-rose-600 px-3 py-1.5 text-xs text-white hover:bg-rose-700" onClick={() => setStatus(a, "no_show")}>No-show</button>
                  <button className="btn-ghost px-3 py-1.5 text-xs" onClick={() => confirm(`Cancel ${a.customer_name}'s booking?`) && setStatus(a, "cancelled")}>Cancel</button>
                  <a className="btn-ghost px-3 py-1.5 text-xs" href={a.whatsapp_link} target="_blank" rel="noreferrer" title="Send WhatsApp reminder">WhatsApp</a>
                </>
              ) : (
                <button className="btn-ghost px-3 py-1.5 text-xs" onClick={() => setStatus(a, "booked")}>Undo</button>
              )}
            </div>
          </div>
        ))}
      </div>

      {month && (
        <p className="mt-4 rounded-xl bg-teal-50 px-4 py-3 text-sm text-teal-900">
          This month: <b>{month.total_bookings}</b> bookings | No-show rate <b>{month.no_show_rate.toFixed(0)}%</b> | Busiest day:{" "}
          <b>{month.busiest_day ?? "–"}</b>
        </p>
      )}
    </div>
  );
}

function Card({ label, value, tone }: { label: string; value: string; tone?: "rose" | "emerald" }) {
  const color = tone === "rose" ? "text-rose-700" : tone === "emerald" ? "text-emerald-700" : "text-slate-900";
  return (
    <div className="card p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className={`mt-1 text-2xl font-bold ${color}`}>{value}</p>
    </div>
  );
}
