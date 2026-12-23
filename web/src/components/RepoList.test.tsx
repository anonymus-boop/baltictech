import { render, screen, within } from "@testing-library/react";
import { expect, test } from "vitest";

import type { components } from "@/lib/api/schema";
import { RepoList } from "./RepoList";

type RepoTrend = components["schemas"]["RepoTrend"];

const repo = (overrides: Partial<RepoTrend>): RepoTrend => ({
  full_name: "walidboulanouar/freefall",
  url: "https://github.com/walidboulanouar/freefall",
  description: "Voice agent",
  language: "Python",
  topics: ["voice", "agents"],
  stars: 40203,
  stars_1d: null,
  stars_7d: null,
  stars_per_day: 5025.38,
  estimated: true,
  velocity_z: null,
  is_anomaly: false,
  computed_on: "2026-12-23",
  ...overrides,
});

test("marks estimated velocity and links to the repo safely", () => {
  render(
    <RepoList
      repos={[repo({}), repo({ full_name: "a/b", url: "https://github.com/a/b", estimated: false })]}
    />,
  );
  const [estimated, measured] = screen.getAllByRole("listitem");

  expect(within(estimated).getByText("est.")).toBeDefined();
  expect(within(measured).queryByText("est.")).toBeNull();

  const link = within(estimated).getByRole("link");
  expect(link.getAttribute("href")).toBe("https://github.com/walidboulanouar/freefall");
  expect(link.getAttribute("rel")).toBe("noopener noreferrer");
});

test("flags unusual growth", () => {
  render(<RepoList repos={[repo({ is_anomaly: true, estimated: false })]} />);

  expect(screen.getByText("unusual growth")).toBeDefined();
});
