import { formatRate } from "@/lib/format";
import type { components } from "@/lib/api/schema";

type TrendGroup = components["schemas"]["TrendGroup"];

/** Ranked horizontal bars. Values are real text; the bars are decoration for scanning. */
export function BarList({ items, emptyText }: { items: TrendGroup[]; emptyText: string }) {
  if (items.length === 0) return <p className="text-sm text-muted">{emptyText}</p>;
  const max = Math.max(...items.map((item) => item.stars_per_day), 1);

  return (
    <ol className="space-y-3">
      {items.map((item) => (
        <li key={item.name}>
          <div className="flex items-baseline justify-between gap-3 text-sm">
            <span className="truncate">{item.name}</span>
            <span className="shrink-0 font-mono tabular-nums">
              {formatRate(item.stars_per_day)}
              <span className="text-muted">/day</span>
              <span className="ml-2 text-xs text-muted">{item.repos} repos</span>
            </span>
          </div>
          <div aria-hidden className="mt-1.5 h-1 rounded-full bg-line">
            <div
              className="h-1 rounded-full bg-signal"
              style={{ width: `${(item.stars_per_day / max) * 100}%` }}
            />
          </div>
        </li>
      ))}
    </ol>
  );
}
