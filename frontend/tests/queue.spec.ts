import { test, expect } from "@playwright/test";
import { duration, rate, sortBy } from "../src/core";
import type { Ticket } from "../src/api/types";
test("time and missing denominators", () => {
  expect(rate({ n: 0, d: 0 })).toContain("Not available");
  expect(duration(-15)).toBe("15m overdue");
  expect(duration(64)).toBe("1h 4m");
});
test("priority breaks ties independently of tone", () => {
  const base = { sla: { first: { target: "2026-12-23T14:00Z" } } };
  expect(
    sortBy(
      { ...base, urgency: "Critical", sentiment: "Neutral" } as Ticket,
      { ...base, urgency: "Normal", sentiment: "Negative" } as Ticket,
      "SLA risk",
    ),
  ).toBeLessThan(0);
});
