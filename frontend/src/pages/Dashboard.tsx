import { useState } from "react";
import { useAuth } from "../auth";
import CustomersTab from "./dashboard/CustomersTab";
import HoursTab from "./dashboard/HoursTab";
import ServicesTab from "./dashboard/ServicesTab";
import StatsTab from "./dashboard/StatsTab";
import TodayTab from "./dashboard/TodayTab";
import WeekTab from "./dashboard/WeekTab";

const TABS = [
  ["today", "Today"],
  ["week", "Week"],
  ["services", "Services"],
  ["hours", "Hours"],
  ["stats", "Stats"],
  ["customers", "Customers"],
] as const;
type Tab = (typeof TABS)[number][0];

export default function Dashboard() {
  const { business, email, logout } = useAuth();
  const [tab, setTab] = useState<Tab>("today");
  const [copied, setCopied] = useState(false);
  if (!business) return null;
  const link = `${window.location.origin}/${business.slug}`;

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-teal-700">📅 SlotEase</p>
            <h1 className="text-lg font-bold uppercase text-slate-900">{business.name}</h1>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              className="btn-ghost text-xs"
              onClick={() => {
                navigator.clipboard?.writeText(link);
                setCopied(true);
                setTimeout(() => setCopied(false), 1500);
              }}
              title={link}
            >
              🔗 {copied ? "Copied!" : `/${business.slug}`}
            </button>
            <a href={`/${business.slug}`} target="_blank" rel="noreferrer" className="btn-ghost text-xs">Open booking page</a>
            <button className="btn-ghost text-xs" onClick={logout} title={email ?? ""}>Log out</button>
          </div>
        </div>
        <nav className="mx-auto flex max-w-6xl gap-1 overflow-x-auto px-4">
          {TABS.map(([id, label]) => (
            <button
              key={id}
              onClick={() => setTab(id)}
              className={`shrink-0 border-b-2 px-3 py-2.5 text-sm font-medium transition ${
                tab === id ? "border-teal-700 text-teal-800" : "border-transparent text-slate-500 hover:text-slate-800"
              }`}
            >
              {label}
            </button>
          ))}
        </nav>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">
        {tab === "today" && <TodayTab />}
        {tab === "week" && <WeekTab />}
        {tab === "services" && <ServicesTab />}
        {tab === "hours" && <HoursTab />}
        {tab === "stats" && <StatsTab />}
        {tab === "customers" && <CustomersTab />}
      </main>
    </div>
  );
}
