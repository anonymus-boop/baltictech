import type { Metadata } from "next";

import { ActivityTable } from "@/components/ActivityTable";
import { EmptyState, PageHeader, Panel, Stat } from "@/components/ui";
import { getApi, must } from "@/lib/api";

export const metadata: Metadata = { title: "Baltic market" };

export default async function BalticPage({ searchParams }: PageProps<"/baltic">) {
  const { q } = await searchParams;
  const query = typeof q === "string" ? q.trim().slice(0, 80) : "";

  const api = await getApi();
  const [activities, power] = await Promise.all([
    api
      .GET("/baltic/activities", {
        params: { query: { q: query || undefined, limit: query ? 50 : 25 } },
      })
      .then(must),
    api.GET("/baltic/purchasing-power").then(must),
  ]);

  if (!power && activities.length === 0 && !query) {
    return (
      <>
        <PageHeader title="Baltic market" />
        <EmptyState title="No Baltic data collected yet">
          Official statistics are loaded by the daily data collection at 06:17 Riga time.
        </EmptyState>
      </>
    );
  }

  const year = activities[0]?.year;
  return (
    <>
      <PageHeader
        title="Baltic market"
        meta="Official Eurostat statistics for Latvia, Lithuania and Estonia"
      />

      {power && (
        <section aria-label="Purchasing power" className="mb-6">
          <dl className="grid grid-cols-3 gap-3">
            <Stat label="Latvia" value={power.index.LV ?? "—"} />
            <Stat label="Lithuania" value={power.index.LT ?? "—"} />
            <Stat label="Estonia" value={power.index.EE ?? "—"} />
          </dl>
          <p className="mt-2 text-xs text-muted">
            Purchasing power: GDP per capita in PPS, {power.year}, EU average = 100. Rule of thumb,
            not a price quote: what an average EU customer pays €100 for is comparable to about €
            {power.index.LV ?? "?"} for a Latvian customer.
          </p>
        </section>
      )}

      <Panel
        title={query ? `Businesses matching “${query}”` : `Businesses per sector${year ? ` · ${year}` : ""}`}
      >
        <form role="search" action="/baltic" className="mb-4 flex gap-2">
          <label htmlFor="q" className="sr-only">
            Find an activity
          </label>
          <input
            id="q"
            name="q"
            type="search"
            defaultValue={query}
            placeholder="Find an activity, e.g. dental, restaurant, accounting"
            className="min-h-11 min-w-0 flex-1 rounded-control border border-line-strong bg-bg px-3 text-sm text-ink placeholder:text-muted"
          />
          <button
            type="submit"
            className="min-h-11 rounded-control border border-line-strong px-4 text-sm transition-colors duration-150 ease-out hover:bg-surface-2"
          >
            Search
          </button>
        </form>

        {activities.length === 0 ? (
          <p className="text-sm text-muted">
            No activity matches “{query}”. Activity names are in English; try a broader word such
            as “health” or “retail”.
          </p>
        ) : (
          <ActivityTable
            activities={activities}
            caption={query ? `Businesses matching ${query}` : "Businesses per sector"}
          />
        )}

        <p className="mt-4 text-xs text-muted">
          Number of enterprises, Eurostat dataset sbs_ovw_act. It covers the business economy, so
          some sectors (like finance) have limited data.
        </p>
      </Panel>
    </>
  );
}
