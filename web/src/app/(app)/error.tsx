"use client"; // error boundaries must be Client Components

export default function Error({ retry }: { error: unknown; retry: () => void }) {
  return (
    <div role="alert" className="rounded-panel border border-line bg-surface px-6 py-12 text-center">
      <h1 className="text-base font-medium">Couldn&apos;t load market data</h1>
      <p className="mx-auto mt-2 max-w-prose text-sm text-muted">
        The BalticTech API didn&apos;t respond. If you&apos;re running locally, check that the
        backend is running on port 8000.
      </p>
      <button
        type="button"
        onClick={() => retry()}
        className="mt-6 min-h-11 rounded-control border border-line-strong px-4 text-sm transition-colors duration-150 ease-out hover:bg-surface-2"
      >
        Try again
      </button>
    </div>
  );
}
