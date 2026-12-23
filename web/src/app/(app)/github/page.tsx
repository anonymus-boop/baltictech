import type { Metadata } from "next";
import Link from "next/link";

import { RepoList } from "@/components/RepoList";
import { EmptyState, PageHeader, Panel } from "@/components/ui";
import { getApi, must } from "@/lib/api";

export const metadata: Metadata = { title: "GitHub trends" };

export default async function GitHubPage({ searchParams }: PageProps<"/github">) {
  const { language } = await searchParams;
  const selected = typeof language === "string" ? language : undefined;

  const api = await getApi();
  const [repos, languages] = await Promise.all([
    api
      .GET("/github/trending", { params: { query: { limit: 50, language: selected } } })
      .then(must),
    api.GET("/github/trends", { params: { query: { by: "language", limit: 10 } } }).then(must),
  ]);

  const filters = [
    { name: "All", value: undefined },
    ...languages.map((group) => ({ name: group.name, value: group.name })),
  ];

  return (
    <>
      <PageHeader
        title="GitHub trends"
        meta="Repos created in the last 30 days with 100+ stars, fastest-growing first"
      />

      <nav aria-label="Filter by language" className="mb-4">
        <ul className="flex flex-wrap gap-2">
          {filters.map((filter) => {
            const active = filter.value === selected;
            return (
              <li key={filter.name}>
                <Link
                  href={
                    filter.value ? `/github?language=${encodeURIComponent(filter.value)}` : "/github"
                  }
                  aria-current={active ? "page" : undefined}
                  className={`inline-flex min-h-11 items-center rounded-control border px-3 text-sm transition-colors duration-150 ease-out ${
                    active
                      ? "border-signal text-ink"
                      : "border-line text-muted hover:border-line-strong hover:text-ink"
                  }`}
                >
                  {filter.name}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      {repos.length === 0 ? (
        <EmptyState title={selected ? `No ${selected} repos right now` : "No data collected yet"}>
          {selected
            ? "None of the tracked repos use this language on the latest day."
            : "The daily GitHub collection runs at 06:17 Riga time."}
        </EmptyState>
      ) : (
        <Panel title={selected ? `${selected} · ${repos.length} repos` : `Top ${repos.length} repos`}>
          <RepoList repos={repos} />
        </Panel>
      )}
    </>
  );
}
