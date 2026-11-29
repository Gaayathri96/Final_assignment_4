import { useState, type FormEvent, type ReactNode } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { ApiError } from "../api";
import { useAuth } from "../auth";

function AuthShell({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-teal-50 via-white to-sky-50 px-4 py-10">
      <div className="w-full max-w-sm">
        <Link to="/" className="mb-6 block text-center text-2xl font-extrabold text-teal-800">📅 SlotEase</Link>
        <div className="card p-6">
          <h1 className="mb-4 text-xl font-bold text-slate-900">{title}</h1>
          {children}
        </div>
      </div>
    </div>
  );
}

export function LoginPage() {
  const { login, business } = useAuth();
  const nav = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (business) return <Navigate to="/dashboard" replace />;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(email, password);
      nav("/dashboard");
    } catch (err) {
      setError((err as ApiError).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell title="Owner login">
      <form onSubmit={submit} className="space-y-3">
        <div>
          <label className="label" htmlFor="email">Email</label>
          <input id="email" type="email" className="input" required value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
        </div>
        <div>
          <label className="label" htmlFor="password">Password</label>
          <input id="password" type="password" className="input" required value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" />
        </div>
        {error && <p className="text-sm text-rose-700" role="alert">{error}</p>}
        <button className="btn-primary w-full" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
      </form>
      <p className="mt-4 text-center text-sm text-slate-600">
        New here? <Link to="/register" className="font-semibold text-teal-700">Create your booking page</Link>
      </p>
    </AuthShell>
  );
}

export function RegisterPage() {
  const { register, business } = useAuth();
  const nav = useNavigate();
  const [form, setForm] = useState({ business_name: "", slug: "", phone: "", email: "", password: "" });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (business) return <Navigate to="/dashboard" replace />;

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: e.target.value });

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await register({ ...form, slug: form.slug.trim() || undefined });
      nav("/dashboard");
    } catch (err) {
      setError((err as ApiError).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell title="Start your booking page">
      <form onSubmit={submit} className="space-y-3">
        <div>
          <label className="label" htmlFor="bn">Business name</label>
          <input id="bn" className="input" required value={form.business_name} onChange={set("business_name")} placeholder="e.g. Lotus Unisex Salon" />
        </div>
        <div>
          <label className="label" htmlFor="slug">Booking link (optional)</label>
          <div className="flex items-center rounded-xl border border-slate-300 bg-white focus-within:border-teal-600">
            <span className="pl-3 text-sm text-slate-500">slotease.app/</span>
            <input id="slug" className="w-full rounded-xl px-1 py-2.5 text-base outline-none" value={form.slug} onChange={set("slug")} placeholder="lotus-salon" pattern="[a-z0-9-]{3,60}" title="lowercase letters, numbers and dashes" />
          </div>
        </div>
        <div>
          <label className="label" htmlFor="ph">Business phone / WhatsApp</label>
          <input id="ph" className="input" required inputMode="tel" value={form.phone} onChange={set("phone")} placeholder="97900 98765" />
        </div>
        <div>
          <label className="label" htmlFor="em">Email</label>
          <input id="em" type="email" className="input" required value={form.email} onChange={set("email")} autoComplete="email" />
        </div>
        <div>
          <label className="label" htmlFor="pw">Password (min 8 characters)</label>
          <input id="pw" type="password" className="input" required minLength={8} value={form.password} onChange={set("password")} autoComplete="new-password" />
        </div>
        {error && <p className="text-sm text-rose-700" role="alert">{error}</p>}
        <button className="btn-primary w-full" disabled={busy}>{busy ? "Creating…" : "Create account · Rs 499/month"}</button>
        <p className="text-center text-xs text-slate-500">Default hours Mon-Sat 10:00-19:00. Change them any time.</p>
      </form>
      <p className="mt-4 text-center text-sm text-slate-600">
        Already registered? <Link to="/login" className="font-semibold text-teal-700">Log in</Link>
      </p>
    </AuthShell>
  );
}
