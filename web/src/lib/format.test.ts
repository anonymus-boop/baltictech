import { describe, expect, test } from "vitest";

import { formatCompact, formatNumber, formatRate, timeAgo } from "./format";

describe("number formatting", () => {
  test("whole numbers get thousands separators", () => {
    expect(formatNumber(40203)).toBe("40,203");
  });

  test("large star counts are compacted", () => {
    expect(formatCompact(40203)).toBe("40.2K");
  });

  test("rates keep one decimal only when small", () => {
    expect(formatRate(4.26)).toBe("4.3");
    expect(formatRate(5505.5)).toBe("5,506");
  });
});

describe("timeAgo", () => {
  const now = Date.parse("2026-12-23T12:00:00Z");

  test.each([
    ["2026-12-23T11:59:40Z", "just now"],
    ["2026-12-23T11:55:00Z", "5 min ago"],
    ["2026-12-23T09:00:00Z", "3 h ago"],
    ["2026-12-22T12:00:00Z", "1 day ago"],
    ["2026-12-20T12:00:00Z", "3 days ago"],
  ])("%s -> %s", (iso, expected) => {
    expect(timeAgo(iso, now)).toBe(expected);
  });
});
