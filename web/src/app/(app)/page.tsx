import Link from "next/link";

import { BarList } from "@/components/BarList";
import { RepoList } from "@/components/RepoList";
import { EmptyState, PageHeader, Panel, Stat } from "@/components/ui";
import { getApi, must } from "@/lib/api";
import { formatNumber, timeAgo } from "@/lib/format";

export default async function OverviewPage() {
  const api = await getApi();
  const [overview, trending, topics, languages] = await Promise.all([
    api.GET("/github/overview").then(must),
    api.GET("/github/trending", { params: { query: { limit: 6 } } }).then(must),
    api.GET("/github/trends", { params: { query: { by: "topic", limit: 8 } } }).then(must),
    api.GET("/github/trends", { params: { query: { by: "language", limit: 8 } } }).then(must),
  ]);

  if (overview.latest_day === null) {
    return (
      <>
        <PageHeader title="Market overview" />
        <EmptyState title="No data collected yet">
          The daily GitHub collection runs at 06:17 Riga time. You can also start it from the
          repository&apos;s Actions tab with &quot;Run workflow&quot;.
        </EmptyState>
      </>
    );
  }

  const run = overview.last_run;
  const warmingUp = overview.estimated_repos > 0;

  return (
    <>
      <PageHeader
        title="Market overview"
        meta={<>New US repositories on GitHub · data for {overview.latest_day}</>}
      />

      {warmingUp && (
        <p className="mb-6 rounded-panel border border-line bg-surface px-4 py-3 text-sm text-muted">
          <span className="text-ink">Still building history.</span> {overview.estimated_repos} of{" "}
          {overview.scored_repos} repos are scored from total stars ÷ age (marked{" "}
          <span className="font-mono">est.</span>). Real 7-day velocity and anomaly detection start
          after a week of daily snapshots.
        </p>
      )}

      <dl className="mb-6 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Tracked repos" value={formatNumber(overview.tracked_repos)} />
        <Stat label="Scored today" value={formatNumber(overview.scored_repos)} />
        <Stat
          label="Unusual growth"
          value={warmingUp ? "—" : formatNumber(overview.anomalies)}
          note={warmingUp ? "Needs 7 days of data" : "vs each repo's own baseline"}
        />
        <Stat
          label="Last collection"
          value={
            run ? (
              <span className={run.status === "success" ? "text-up" : "text-down"}>
                {run.status}
              </span>
            ) : (
              "—"
            )
          }
          note={run ? timeAgo(run.finished_at ?? run.started_at) : "Never ran"}
        />
      </dl>

      <div className="mb-6 grid gap-6 lg:grid-cols-2">
        <Panel title="Fastest-growing topics">
          <BarList items={topics} emptyText="No topics yet." />
        </Panel>
        <Panel title="Languages">
          <BarList items={languages} emptyText="No languages yet." />
        </Panel>
      </div>

      <Panel
        title="Fastest-growing repos"
        action={
          <Link
            href="/github"
            className="-my-3 inline-flex min-h-11 items-center text-sm text-link hover:underline"
          >
            See all
          </Link>
        }
      >
        <RepoList repos={trending} />
      </Panel>
    </>
  );
}
