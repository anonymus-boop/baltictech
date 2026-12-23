const whole = new Intl.NumberFormat("en", { maximumFractionDigits: 0 });
const oneDecimal = new Intl.NumberFormat("en", { maximumFractionDigits: 1 });
const compact = new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 });

/** 1234 -> "1,234" */
export const formatNumber = (n: number) => whole.format(n);

/** 40203 -> "40.2K" */
export const formatCompact = (n: number) => compact.format(n);

/** Stars per day: one decimal below 10, whole numbers above. */
export const formatRate = (perDay: number) =>
  (perDay < 10 ? oneDecimal : whole).format(perDay);

/** "just now", "5 min ago", "3 h ago", "2 days ago" */
export function timeAgo(iso: string, now: number = Date.now()): string {
  const minutes = Math.round((now - new Date(iso).getTime()) / 60_000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  const days = Math.round(hours / 24);
  return `${days} ${days === 1 ? "day" : "days"} ago`;
}
