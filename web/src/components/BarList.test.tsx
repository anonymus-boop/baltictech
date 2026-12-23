import { render, screen, within } from "@testing-library/react";
import { expect, test } from "vitest";

import { BarList } from "./BarList";

test("lists groups in the given order with their values as text", () => {
  render(
    <BarList
      items={[
        { name: "mcp", repos: 51, stars_per_day: 12587.49 },
        { name: "llm", repos: 26, stars_per_day: 8441.05 },
      ]}
      emptyText="Nothing yet"
    />,
  );

  const rows = screen.getAllByRole("listitem");
  expect(rows).toHaveLength(2);
  expect(within(rows[0]).getByText("mcp")).toBeDefined();
  expect(rows[0].textContent).toContain("12,587/day");
  expect(rows[0].textContent).toContain("51 repos");
});

test("shows the empty message when there is no data", () => {
  render(<BarList items={[]} emptyText="Nothing yet" />);

  expect(screen.getByText("Nothing yet")).toBeDefined();
  expect(screen.queryByRole("list")).toBeNull();
});
