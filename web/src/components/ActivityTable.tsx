import type { components } from "@/lib/api/schema";
import { formatNumber } from "@/lib/format";

type Activity = components["schemas"]["Activity"];

const COUNTRIES = [
  ["LV", "Latvia"],
  ["LT", "Lithuania"],
  ["EE", "Estonia"],
] as const;

/** Number of enterprises per activity in each Baltic country. Latvia first: it's the main market. */
export function ActivityTable({ activities, caption }: { activities: Activity[]; caption: string }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b border-line text-left text-[13px] text-muted">
            <th scope="col" className="py-2 pr-4 font-normal">
              Activity
            </th>
            {COUNTRIES.map(([code, name]) => (
              <th key={code} scope="col" className="py-2 pl-2 text-right font-normal sm:pl-4">
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {activities.map((activity) => (
            <tr key={activity.code}>
              <th scope="row" className="py-2.5 pr-4 text-left font-normal">
                {activity.label}
                <span className="ml-2 font-mono text-xs text-muted">{activity.code}</span>
              </th>
              {COUNTRIES.map(([code]) => {
                const value = activity.enterprises[code];
                return (
                  <td key={code} className="py-2.5 pl-2 text-right font-mono text-[13px] tabular-nums sm:pl-4 sm:text-sm">
                    {value == null ? <span className="text-muted">—</span> : formatNumber(value)}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
