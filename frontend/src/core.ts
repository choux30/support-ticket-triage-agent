import type { Ticket, Rate } from "./api/types";
export function format(s: string) {
  return (
    new Date(s).toLocaleString("en-US", {
      timeZone: "UTC",
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    }) + " UTC"
  );
}
export function duration(m: number) {
  let v = Math.abs(m);
  return (
    (v >= 1440
      ? Math.floor(v / 1440) + "d " + Math.floor((v % 1440) / 60) + "h"
      : v >= 60
        ? Math.floor(v / 60) + "h " + (v % 60 ? (v % 60) + "m" : "")
        : v + "m"
    ).trim() + (m < 0 ? " overdue" : "")
  );
}
export function remaining(t: Ticket, now: string) {
  return Math.ceil((Date.parse(t.sla.first.target) - Date.parse(now)) / 60000);
}
export function rate(r: Rate) {
  return r.d
    ? ((100 * r.n) / r.d).toFixed(1) + "% (" + r.n + "/" + r.d + ")"
    : "Not available · no eligible cases";
}
export const rank = ["Critical", "High", "Normal", "Low"];
export function sortBy(a: Ticket, b: Ticket, sort: string) {
  const risk = Date.parse(a.sla.first.target) - Date.parse(b.sla.first.target);
  const level = rank.indexOf(a.urgency) - rank.indexOf(b.urgency);
  return (
    (sort === "Newest"
      ? Date.parse(b.created_at) - Date.parse(a.created_at)
      : sort === "Urgency"
        ? level || risk
        : risk || level) || a.id - b.id
  );
}
export const title = (t: Ticket) => t.subject || t.body.slice(0, 90);
