import type { ReactNode } from "react";

export function PageHeader({ title, meta }: { title: string; meta?: ReactNode }) {
  return (
    <header className="mb-6 flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
      <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
      {meta && <p className="text-[13px] text-muted">{meta}</p>}
    </header>
  );
}

export function Panel({
  title,
  action,
  children,
}: {
  title: string;
  action?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="rounded-panel border border-line bg-surface">
      <div className="flex items-center justify-between border-b border-line px-4 py-3">
        <h2 className="text-sm font-medium">{title}</h2>
        {action}
      </div>
      <div className="p-4">{children}</div>
    </section>
  );
}

export function Stat({ label, value, note }: { label: string; value: ReactNode; note?: ReactNode }) {
  return (
    <div className="rounded-panel border border-line bg-surface px-4 py-3">
      <dt className="text-[13px] text-muted">{label}</dt>
      <dd className="mt-1 font-mono text-2xl tabular-nums">{value}</dd>
      {note && <dd className="mt-1 text-xs text-muted">{note}</dd>}
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="rounded-panel border border-dashed border-line-strong px-6 py-12 text-center">
      <h2 className="text-base font-medium">{title}</h2>
      <div className="mx-auto mt-2 max-w-prose text-sm text-muted">{children}</div>
    </div>
  );
}

/** Marks a number that's an estimate rather than measured (see docs/06-design.md). */
export function EstimateTag() {
  return (
    <abbr
      title="Estimated: total stars ÷ repo age, until 7 days of daily snapshots exist"
      className="ml-1 rounded-sm border border-line-strong px-1 font-sans text-[11px] text-muted no-underline"
    >
      est.
    </abbr>
  );
}
