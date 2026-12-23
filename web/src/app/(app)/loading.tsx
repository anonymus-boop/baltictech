// Same layout as the loaded page, so nothing jumps when data arrives.
export default function Loading() {
  const block = "animate-pulse rounded-panel border border-line bg-surface";
  return (
    <div aria-busy="true" aria-label="Loading market data">
      <div className="mb-6 h-8 w-56 animate-pulse rounded-control bg-surface" />
      <div className="mb-6 grid grid-cols-2 gap-3 lg:grid-cols-4">
        {Array.from({ length: 4 }, (_, i) => (
          <div key={i} className={`${block} h-[84px]`} />
        ))}
      </div>
      <div className="mb-6 grid gap-6 lg:grid-cols-2">
        <div className={`${block} h-72`} />
        <div className={`${block} h-72`} />
      </div>
      <div className={`${block} h-96`} />
    </div>
  );
}
