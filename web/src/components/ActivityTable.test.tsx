import { render, screen, within } from "@testing-library/react";
import { expect, test } from "vitest";

import { ActivityTable } from "./ActivityTable";

test("shows counts per country with Latvia first and a dash for missing data", () => {
  render(
    <ActivityTable
      caption="Businesses per activity"
      activities={[
        {
          code: "Q8623",
          label: "Dental practice activities",
          level: 4,
          year: 2024,
          enterprises: { LV: 806, LT: 1707, EE: null },
        },
      ]}
    />,
  );

  const headers = screen.getAllByRole("columnheader").map((th) => th.textContent);
  expect(headers).toEqual(["Activity", "Latvia", "Lithuania", "Estonia"]);

  const row = screen.getByRole("row", { name: /Dental practice activities/ });
  const cells = within(row).getAllByRole("cell").map((td) => td.textContent);
  expect(cells).toEqual(["806", "1,707", "—"]);
});
