import type { Metadata } from "next";

import { OpportunityList } from "@/components/OpportunityList";
import { EmptyState, PageHeader, Panel } from "@/components/ui";
import { getApi, must } from "@/lib/api";

export const metadata: Metadata = { title: "Opportunities" };

export default async function OpportunitiesPage() {
  const api = await getApi();
  const products = await api
    .GET("/products/ranking", { params: { query: { limit: 50 } } })
    .then(must);

  return (
    <>
      <PageHeader
        title="Opportunities"
        meta="US B2B products from Show HN and new YC companies, scored as Baltic alternatives"
      />
      <p className="mb-6 rounded-panel border border-line bg-surface px-4 py-3 text-sm text-muted">
        <span className="text-ink">Score v1, out of 80.</span> Momentum, visible pricing and need
        for the local language. The fourth part, whether Baltic competitors already exist (20
        points), comes with research reports. Pricing pages are checked about 25 per day. YC data
        via the community yc-oss mirror.
      </p>
      {products.length === 0 ? (
        <EmptyState title="No products collected yet">
          The daily data collection at 06:17 Riga time gathers products from Show HN and YC.
        </EmptyState>
      ) : (
        <Panel title={`Top ${products.length} opportunities`}>
          <OpportunityList products={products} />
        </Panel>
      )}
    </>
  );
}
