import type { components } from "@/lib/api/schema";

type RankedProduct = components["schemas"]["RankedProduct"];

const PARTS = [
  ["momentum", "Momentum", 30],
  ["commercial", "Makes money", 25],
  ["localization_need", "Needs local language", 25],
] as const;

const external = { target: "_blank", rel: "noopener noreferrer" } as const;

/** Ranked US products. Every score shows its parts and the reasons behind them. */
export function OpportunityList({ products }: { products: RankedProduct[] }) {
  return (
    <ol className="divide-y divide-line">
      {products.map((product, index) => (
        <li key={product.name + index} className="flex gap-4 py-4 first:pt-0 last:pb-0">
          <span className="w-6 shrink-0 pt-0.5 text-right font-mono text-xs text-muted tabular-nums">
            {index + 1}
          </span>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
              {product.website ? (
                <a href={product.website} {...external} className="font-semibold text-link hover:underline">
                  {product.name}
                </a>
              ) : (
                <span className="font-semibold">{product.name}</span>
              )}
              {product.yc_batch && product.yc_url && (
                <a href={product.yc_url} {...external} className="text-xs text-muted hover:text-ink">
                  YC {product.yc_batch}
                </a>
              )}
              {product.hn_points != null && product.hn_url && (
                <a href={product.hn_url} {...external} className="text-xs text-muted hover:text-ink">
                  Show HN · {product.hn_points} pts
                </a>
              )}
            </div>
            {product.description && <p className="mt-0.5 text-sm text-muted">{product.description}</p>}
            <p className="mt-1 text-xs">
              {product.price_monthly_usd != null && product.pricing_url ? (
                <a href={product.pricing_url} {...external} className="text-link hover:underline">
                  From ${product.price_monthly_usd}/month
                </a>
              ) : (
                <span className="text-muted">
                  {product.pricing_checked ? "No public price found" : "Pricing not checked yet"}
                </span>
              )}
            </p>
            <details className="mt-2 text-xs text-muted">
              <summary className="cursor-pointer hover:text-ink">Why this score</summary>
              <ul className="mt-1 list-disc pl-4">
                {product.reasons.map((reason) => (
                  <li key={reason}>{reason}</li>
                ))}
              </ul>
            </details>
          </div>
          <div className="w-32 shrink-0 text-right">
            <p className="font-mono text-lg tabular-nums">
              {product.total}
              <span className="text-xs text-muted">/{product.max_total}</span>
            </p>
            <dl className="mt-1 space-y-0.5 text-[11px] text-muted">
              {PARTS.map(([key, label, max]) => (
                <div key={key} className="flex justify-between gap-2">
                  <dt>{label}</dt>
                  <dd className="font-mono tabular-nums">
                    {product[key]}/{max}
                  </dd>
                </div>
              ))}
            </dl>
          </div>
        </li>
      ))}
    </ol>
  );
}
