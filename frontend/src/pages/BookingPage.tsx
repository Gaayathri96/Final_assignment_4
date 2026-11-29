import { useEffect, useMemo, useState, type FormEvent } from "react";
import { useParams } from "react-router-dom";
import { api, ApiError } from "../api";
import { addDays, isoDate, mondayIndex, phoneLabel, rupees, timeLabel } from "../format";
import type { Booking, PublicBusiness, Service } from "../types";

interface SlotsResponse {
  slots: string[];
}

const DAYS_SHOWN = 14;

export default function BookingPage() {
  const { slug = "" } = useParams();
  const [biz, setBiz] = useState<PublicBusiness | null>(null);
  const [services, setServices] = useState<Service[]>([]);
  const [notFound, setNotFound] = useState(false);

  const [service, setService] = useState<Service | null>(null);
  const [date, setDate] = useState<string>(isoDate(new Date()));
  const [slots, setSlots] = useState<string[] | null>(null);
  const [slot, setSlot] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [booking, setBooking] = useState<Booking | null>(null);
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    Promise.all([api<PublicBusiness>(`/public/${slug}`, { auth: false }), api<Service[]>(`/public/${slug}/services`, { auth: false })])
      .then(([b, s]) => {
        setBiz(b);
        setServices(s);
        // start on the first day the business is open
        const firstOpen = Array.from({ length: DAYS_SHOWN }, (_, i) => addDays(new Date(), i)).find((d) => b.open_weekdays.includes(mondayIndex(d)));
        if (firstOpen) setDate(isoDate(firstOpen));
        document.title = `Book at ${b.name} | SlotEase`;
      })
      .catch(() => setNotFound(true));
  }, [slug]);

  const days = useMemo(() => {
    const today = new Date();
    return Array.from({ length: DAYS_SHOWN }, (_, i) => addDays(today, i));
  }, []);

  useEffect(() => {
    if (!service) return;
    setSlots(null);
    setSlot(null);
    api<SlotsResponse>(`/public/${slug}/slots?service_id=${service.id}&date=${date}`, { auth: false })
      .then((r) => setSlots(r.slots))
      .catch(() => setSlots([]));
  }, [slug, service, date, refresh]);

  async function confirm(e: FormEvent) {
    e.preventDefault();
    if (!service || !slot) return;
    setBusy(true);
    setError(null);
    try {
      const b = await api<Booking>(`/public/${slug}/bookings`, {
        method: "POST",
        auth: false,
        body: { service_id: service.id, start_time: slot, name, phone },
      });
      setBooking(b);
    } catch (err) {
      const ae = err as ApiError;
      setError(ae.message);
      if (ae.status === 409 || ae.code === "INVALID_SLOT") {
        setSlot(null);
        setRefresh((n) => n + 1); // reload free slots so the taken one disappears
      }
    } finally {
      setBusy(false);
    }
  }

  if (notFound)
    return (
      <Shell>
        <div className="card p-8 text-center">
          <p className="text-4xl">🔍</p>
          <h1 className="mt-2 text-lg font-semibold">Booking page not found</h1>
          <p className="mt-1 text-sm text-slate-500">Check the link you were sent, e.g. slotease.app/lotus-salon</p>
        </div>
      </Shell>
    );
  if (!biz) return <Shell><p className="py-16 text-center text-slate-500">Loading…</p></Shell>;

  if (booking)
    return (
      <Shell biz={biz}>
        <div className="card p-6 text-center">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-emerald-100 text-3xl">✓</div>
          <h2 className="mt-3 text-xl font-bold text-slate-900">Booking confirmed</h2>
          <p className="mt-1 text-slate-600">{booking.message}</p>
          <dl className="mt-5 space-y-2 rounded-xl bg-slate-50 p-4 text-left text-sm">
            <Row k="Reference" v={booking.booking_id} />
            <Row k="Service" v={booking.service} />
            <Row k="Time" v={`${timeLabel(booking.start_time)} - ${timeLabel(booking.end_time)}`} />
            <Row k="Name" v={name} />
          </dl>
          <a href={booking.whatsapp_link} target="_blank" rel="noreferrer" className="btn mt-5 w-full bg-[#25D366] text-white hover:bg-[#1ebe5b]">
            Send confirmation on WhatsApp
          </a>
          <button
            className="btn-ghost mt-2 w-full"
            onClick={() => {
              setBooking(null);
              setSlot(null);
              setRefresh((n) => n + 1);
            }}
          >
            Book another appointment
          </button>
        </div>
      </Shell>
    );

  return (
    <Shell biz={biz}>
      {/* 1. service */}
      <Step n={1} title="Choose a service">
        {services.length === 0 && <p className="text-sm text-slate-500">No services are available for online booking yet.</p>}
        <div className="grid gap-2">
          {services.map((s) => (
            <button
              key={s.id}
              onClick={() => setService(s)}
              className={`flex items-center justify-between rounded-xl border px-4 py-3 text-left transition ${
                service?.id === s.id ? "border-teal-600 bg-teal-50 ring-2 ring-teal-600/20" : "border-slate-200 bg-white hover:border-slate-300"
              }`}
            >
              <span>
                <span className="block font-medium text-slate-900">{s.name}</span>
                <span className="text-sm text-slate-500">{s.duration_min} min</span>
              </span>
              <span className="font-semibold text-slate-900">{rupees(s.price)}</span>
            </button>
          ))}
        </div>
      </Step>

      {service && (
        <Step n={2} title="Pick a date">
          <div className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1">
            {days.map((d) => {
              const v = isoDate(d);
              const closed = !biz.open_weekdays.includes(mondayIndex(d));
              return (
                <button
                  key={v}
                  disabled={closed}
                  onClick={() => setDate(v)}
                  className={`flex w-16 shrink-0 flex-col items-center rounded-xl border py-2 text-sm transition disabled:opacity-40 ${
                    date === v ? "border-teal-700 bg-teal-700 text-white" : "border-slate-200 bg-white text-slate-700"
                  }`}
                >
                  <span className="text-xs">{d.toLocaleDateString("en-IN", { weekday: "short" })}</span>
                  <span className="text-lg font-bold">{d.getDate()}</span>
                  <span className="text-xs">{closed ? "Closed" : d.toLocaleDateString("en-IN", { month: "short" })}</span>
                </button>
              );
            })}
          </div>
        </Step>
      )}

      {service && (
        <Step n={3} title="Pick a free time">
          {slots === null && <p className="text-sm text-slate-500">Finding free slots…</p>}
          {slots?.length === 0 && <p className="rounded-xl bg-amber-50 p-3 text-sm text-amber-800">No free slots on this day. Try another date.</p>}
          <div className="grid grid-cols-3 gap-2 sm:grid-cols-4">
            {slots?.map((s) => (
              <button
                key={s}
                onClick={() => setSlot(s)}
                className={`rounded-lg border py-2.5 text-sm font-medium transition ${
                  slot === s ? "border-teal-700 bg-teal-700 text-white" : "border-slate-200 bg-white text-slate-800 hover:border-teal-600"
                }`}
              >
                {timeLabel(s)}
              </button>
            ))}
          </div>
        </Step>
      )}

      {error && <p className="mb-4 rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800" role="alert">{error}</p>}

      {service && slot && (
        <Step n={4} title="Your details">
          <form onSubmit={confirm} className="space-y-3">
            <div>
              <label className="label" htmlFor="name">Name</label>
              <input id="name" className="input" required minLength={2} value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" placeholder="Your full name" />
            </div>
            <div>
              <label className="label" htmlFor="phone">Mobile number</label>
              <input id="phone" className="input" required inputMode="tel" value={phone} onChange={(e) => setPhone(e.target.value)} autoComplete="tel" placeholder="98765 43210" />
            </div>
            <div className="rounded-xl bg-slate-50 p-3 text-sm text-slate-700">
              {service.name} · {new Date(slot.slice(0, 10) + "T00:00").toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" })} · {timeLabel(slot)} · {rupees(service.price)}
            </div>
            <button className="btn-primary w-full py-3 text-base" disabled={busy}>
              {busy ? "Booking…" : "Confirm booking"}
            </button>
          </form>
        </Step>
      )}
    </Shell>
  );
}

function Shell({ biz, children }: { biz?: PublicBusiness; children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-gradient-to-b from-teal-50 to-slate-50">
      <div className="mx-auto max-w-lg px-4 pb-16 pt-6">
        {biz && (
          <header className="mb-6">
            <p className="text-xs font-semibold uppercase tracking-wider text-teal-700">Book online</p>
            <h1 className="text-2xl font-bold text-slate-900">{biz.name}</h1>
            <a href={`tel:+${biz.phone}`} className="text-sm text-slate-500">📞 {phoneLabel(biz.phone)}</a>
          </header>
        )}
        {children}
        <p className="mt-10 text-center text-xs text-slate-400">Powered by SlotEase</p>
      </div>
    </div>
  );
}

function Step({ n, title, children }: { n: number; title: string; children: React.ReactNode }) {
  return (
    <section className="mb-6">
      <h2 className="mb-2 flex items-center gap-2 text-sm font-semibold text-slate-800">
        <span className="flex h-6 w-6 items-center justify-center rounded-full bg-teal-700 text-xs text-white">{n}</span>
        {title}
      </h2>
      {children}
    </section>
  );
}

function Row({ k, v }: { k: string; v: string }) {
  return (
    <div className="flex justify-between gap-4">
      <dt className="text-slate-500">{k}</dt>
      <dd className="text-right font-medium text-slate-900">{v}</dd>
    </div>
  );
}
