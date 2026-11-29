export interface Business {
  id: number;
  name: string;
  slug: string;
  phone: string;
  plan: string;
  timezone: string;
}

export interface PublicBusiness {
  name: string;
  slug: string;
  phone: string;
  timezone: string;
  open_weekdays: number[];
  booking_window_days: number;
}

export interface Service {
  id: number;
  name: string;
  duration_min: number;
  price: number;
  is_active?: boolean;
}

export interface WorkingHours {
  id?: number;
  weekday: number;
  open_time: string;
  close_time: string;
}

export type Status = "booked" | "completed" | "cancelled" | "no_show";

export interface Appointment {
  id: number;
  booking_id: string;
  start_time: string;
  end_time: string;
  status: Status;
  service_id: number;
  service: string;
  price: number;
  customer_name: string;
  customer_phone: string;
  whatsapp_link: string;
}

export interface DaySummary {
  total: number;
  booked: number;
  completed: number;
  no_shows: number;
  cancelled: number;
  estimated_revenue: number;
}

export interface AppointmentList {
  start: string;
  end: string;
  timezone: string;
  summary: DaySummary;
  appointments: Appointment[];
}

export interface Booking {
  booking_id: string;
  service: string;
  start_time: string;
  end_time: string;
  status: Status;
  message: string;
  whatsapp_link: string;
}

export interface Stats {
  month: string;
  total_bookings: number;
  completed: number;
  no_shows: number;
  cancelled: number;
  upcoming: number;
  no_show_rate: number;
  revenue_estimate: number;
  busiest_day: string | null;
  bookings_by_weekday: Record<string, number>;
  top_services: { name: string; bookings: number }[];
}

export interface CustomerRow {
  id: number;
  name: string;
  phone: string;
  bookings: number;
  completed: number;
  no_shows: number;
  last_visit: string | null;
}
