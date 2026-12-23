import { EstimateTag } from "@/components/ui";
import { formatCompact, formatRate } from "@/lib/format";
import type { components } from "@/lib/api/schema";

type RepoTrend = components["schemas"]["RepoTrend"];

/** Row layout borrowed from GitHub Trending: owner / name, description, meta, growth on the right. */
export function RepoList({ repos }: { repos: RepoTrend[] }) {
  return (
    <ol className="divide-y divide-line">
      {repos.map((repo, index) => {
        const [owner, name] = repo.full_name.split("/");
        return (
          <li key={repo.full_name} className="flex gap-4 py-3 first:pt-0 last:pb-0">
            <span className="w-6 shrink-0 pt-0.5 text-right font-mono text-xs text-muted tabular-nums">
              {index + 1}
            </span>
            <div className="min-w-0 flex-1">
              <a
                href={repo.url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-link hover:underline"
              >
                {owner} / <span className="font-semibold">{name}</span>
              </a>
              {repo.is_anomaly && (
                <span className="ml-2 rounded-sm bg-signal px-1.5 py-0.5 text-[11px] font-medium text-signal-ink">
                  unusual growth
                </span>
              )}
              {repo.description && (
                <p className="mt-0.5 line-clamp-1 text-sm text-muted">{repo.description}</p>
              )}
              <p className="mt-1 text-xs text-muted">
                {[repo.language, ...repo.topics.slice(0, 3)].filter(Boolean).join(" · ")}
              </p>
            </div>
            <div className="shrink-0 text-right">
              <p className="font-mono text-sm tabular-nums">
                {formatRate(repo.stars_per_day)}
                <span className="text-muted">/day</span>
                {repo.estimated && <EstimateTag />}
              </p>
              <p className="mt-0.5 font-mono text-xs text-muted tabular-nums">
                ★ {formatCompact(repo.stars)}
              </p>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
