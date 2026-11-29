import { useEffect, useState, type FormEvent } from "react";
import { api, ApiError } from "../../api";
import { rupees } from "../../format";
import type { Service } from "../../types";

const EMPTY = { name: "", duration_min: 30, price: 300, is_active: true };

export default function ServicesTab() {
  const [services, setServices] = useState<Service[]>([]);
  const [form, setForm] = useState(EMPTY);
  const [editing, setEditing] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => api<Service[]>("/services").then(setServices);
  useEffect(() => {
    load();
  }, []);

  async function save(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      if (editing) await api(`/services/${editing}`, { method: "PUT", body: form });
      else await api("/services", { method: "POST", body: form });
      setForm(EMPTY);
      setEditing(null);
      load();
    } catch (err) {
      setError((err as ApiError).message);
    }
  }

  async function remove(s: Service) {
    if (!confirm(`Remove "${s.name}"? Services with past bookings are hidden instead of deleted.`)) return;
    await api(`/services/${s.id}`, { method: "DELETE" });
    load();
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
      <div className="card divide-y divide-slate-100">
        {services.length === 0 && <p className="p-6 text-center text-slate-500">Add your first service to open online booking.</p>}
        {services.map((s) => (
          <div key={s.id} className="flex flex-wrap items-center gap-3 px-4 py-3">
            <div className="min-w-0 flex-1">
              <p className={`font-medium ${s.is_active ? "text-slate-900" : "text-slate-400 line-through"}`}>{s.name}</p>
              <p className="text-sm text-slate-500">{s.duration_min} min · {rupees(s.price)} {!s.is_active && "· hidden from booking page"}</p>
            </div>
            <button
              className="btn-ghost px-3 py-1.5 text-xs"
              onClick={() => {
                setEditing(s.id);
                setForm({ name: s.name, duration_min: s.duration_min, price: s.price, is_active: s.is_active ?? true });
              }}
            >
              Edit
            </button>
            {s.is_active && <button className="btn-ghost px-3 py-1.5 text-xs text-rose-700" onClick={() => remove(s)}>Remove</button>}
          </div>
        ))}
      </div>

      <form onSubmit={save} className="card h-fit space-y-3 p-4">
        <h3 className="font-semibold text-slate-900">{editing ? "Edit service" : "Add a service"}</h3>
        <div>
          <label className="label" htmlFor="sn">Name</label>
          <input id="sn" className="input" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Haircut" />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="label" htmlFor="sd">Duration (min)</label>
            <input id="sd" type="number" min={5} max={480} step={5} className="input" required value={form.duration_min} onChange={(e) => setForm({ ...form, duration_min: Number(e.target.value) })} />
          </div>
          <div>
            <label className="label" htmlFor="sp">Price (Rs)</label>
            <input id="sp" type="number" min={0} className="input" required value={form.price} onChange={(e) => setForm({ ...form, price: Number(e.target.value) })} />
          </div>
        </div>
        <label className="flex items-center gap-2 text-sm text-slate-700">
          <input type="checkbox" checked={form.is_active} onChange={(e) => setForm({ ...form, is_active: e.target.checked })} /> Show on booking page
        </label>
        {error && <p className="text-sm text-rose-700">{error}</p>}
        <div className="flex gap-2">
          <button className="btn-primary flex-1">{editing ? "Save changes" : "Add service"}</button>
          {editing && <button type="button" className="btn-ghost" onClick={() => { setEditing(null); setForm(EMPTY); }}>Cancel</button>}
        </div>
      </form>
    </div>
  );
}
