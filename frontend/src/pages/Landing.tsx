import { Link } from "react-router-dom";

const FEATURES = [
  ["📱", "Book in 30 seconds", "Customers pick a service, a date and a free slot from their phone. No calls, no WhatsApp back-and-forth."],
  ["🔒", "No double bookings", "Every slot is locked in a database transaction. Two people can never get the same time."],
  ["📋", "Run your day from one screen", "Today's list, weekly calendar, one-tap Completed / No-show, and WhatsApp reminders."],
  ["📈", "Know your numbers", "Monthly bookings, no-show rate, busiest day and an estimate of revenue."],
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-teal-50 via-white to-sky-50">
      <nav className="mx-auto flex max-w-5xl items-center justify-between px-4 py-4">
        <span className="text-xl font-extrabold text-teal-800">📅 SlotEase</span>
        <div className="flex gap-2">
          <Link to="/login" className="btn-ghost">Log in</Link>
          <Link to="/register" className="btn-primary">Start</Link>
        </div>
      </nav>
      <main className="mx-auto max-w-5xl px-4 pb-20 pt-10">
        <section className="max-w-2xl">
          <h1 className="text-4xl font-extrabold leading-tight text-slate-900 sm:text-5xl">
            Online booking for clinics and salons. <span className="text-teal-700">Rs 499 / month.</span>
          </h1>
          <p className="mt-4 text-lg text-slate-600">
            Stop taking bookings on phone and WhatsApp. Share one link, and your customers book a free slot themselves while you
            manage the day from one dashboard.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link to="/register" className="btn-primary px-6 py-3 text-base">Create your booking page</Link>
            <Link to="/lotus-salon" className="btn-ghost px-6 py-3 text-base">See a demo page</Link>
          </div>
        </section>
        <section className="mt-14 grid gap-4 sm:grid-cols-2">
          {FEATURES.map(([icon, title, text]) => (
            <div key={title} className="card p-5">
              <p className="text-2xl">{icon}</p>
              <h3 className="mt-2 font-semibold text-slate-900">{title}</h3>
              <p className="mt-1 text-sm text-slate-600">{text}</p>
            </div>
          ))}
        </section>
      </main>
    </div>
  );
}
