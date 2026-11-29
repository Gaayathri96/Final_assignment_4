import { useEffect, useState } from "react";
import { api, ApiError } from "../../api";
import { WEEKDAYS } from "../../format";
import type { WorkingHours } from "../../types";

type Range = { open_time: string; close_time: string };

export default function HoursTab() {
  const [week, setWeek] = useState<Range[][]>(() => WEEKDAYS.map(() => []));
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    api<WorkingHours[]>("/working-hours").then((rows) => {
      const w: Range[][] = WEEKDAYS.map(() => []);
      for (const r of rows) w[r.weekday].push({ open_time: r.open_time.slice(0, 5), close_time: r.close_time.slice(0, 5) });
      setWeek(w);
    });
  }, []);

  const update = (day: number, fn: (r: Range[]) => Range[]) => setWeek(week.map((r, i) => (i === day ? fn(r) : r)));

  async function save() {
    setMsg(null);
    const body = week.flatMap((ranges, weekday) => ranges.map((r) => ({ weekday, ...r })));
    try {
      await api("/working-hours", { method: "PUT", body });
      setMsg({ ok: true, text: "Working hours saved. Your booking page now uses them." });
    } catch (e) {
      setMsg({ ok: false, text: (e as ApiError).message });
    }
  }

  return (
    <div className="max-w-2xl">
      <p className="mb-4 text-sm text-slate-600">Slots are offered only inside these hours. Add a second range for a lunch break (split shift). A day with no range is closed.</p>
      <div className="card divide-y divide-slate-100">
        {WEEKDAYS.map((name, day) => (
          <div key={name} className="flex flex-wrap items-start gap-3 px-4 py-3">
            <span className="w-28 pt-2 font-medium text-slate-900">{name}</span>
            <div className="flex flex-1 flex-col gap-2">
              {week[day].length === 0 && <span className="pt-2 text-sm text-slate-400">Closed</span>}
              {week[day].map((r, i) => (
                <div key={i} className="flex items-center gap-2">
                  <input type="time" className="input w-32 py-1.5" value={r.open_time} onChange={(e) => update(day, (rs) => rs.map((x, j) => (j === i ? { ...x, open_time: e.target.value } : x)))} />
                  <span className="text-slate-400">to</span>
                  <input type="time" className="input w-32 py-1.5" value={r.close_time} onChange={(e) => update(day, (rs) => rs.map((x, j) => (j === i ? { ...x, close_time: e.target.value } : x)))} />
                  <button className="btn-ghost px-2 py-1 text-xs" onClick={() => update(day, (rs) => rs.filter((_, j) => j !== i))} aria-label="Remove range">✕</button>
                </div>
              ))}
            </div>
            <button className="btn-ghost px-3 py-1.5 text-xs" onClick={() => update(day, (rs) => [...rs, rs.length ? { open_time: "16:00", close_time: "20:00" } : { open_time: "10:00", close_time: "19:00" }])}>
              + Add hours
            </button>
          </div>
        ))}
      </div>
      {msg && <p className={`mt-3 rounded-xl p-3 text-sm ${msg.ok ? "bg-emerald-50 text-emerald-800" : "bg-rose-50 text-rose-800"}`}>{msg.text}</p>}
      <button className="btn-primary mt-4" onClick={save}>Save working hours</button>
    </div>
  );
}
