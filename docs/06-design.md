# 06 · Design direction

## Direction

- **Who it's for:** the founder doing a 2-minute daily check ("what moved overnight?"), and interviewers seeing it once.
- **Mood:** a quiet signal desk. Dense, dark, scannable, closer to a trading watchlist than a marketing page.
- **The one memorable thing:** honesty as visual language. Every number is tabular and monospaced, and anything that's an estimate is visibly marked as one. The same verified / estimate / hypothesis distinction the reports use (see [architecture](02-architecture.md#evidence-rules)) carries all the way into the UI.

## What's borrowed from where

References observed on 2026-12-23 (TradingView's markets page was also planned, but access was declined):

| Reference | Borrowed |
|---|---|
| [GitHub Trending](https://github.com/trending) | Row anatomy for repos: `owner / name` with the name emphasized, one-line description, language, and the growth number right-aligned. |
| [Grafana Play](https://play.grafana.org) | Dashboard chrome: near-black canvas, 1px borders instead of shadows, compact top bar, muted secondary text. |

Deliberately avoided: purple-blue gradients, glassmorphism, cards inside cards, emoji icons, oversized hero text.

## Tokens

Defined once in [`web/src/app/globals.css`](../web/src/app/globals.css) and used everywhere through Tailwind classes (`bg-surface`, `text-muted`, …).

| Token | Value | Use | Contrast on `bg` |
|---|---|---|---|
| `bg` | `#0B0E13` | Page canvas | — |
| `surface` | `#12161E` | Panels | — |
| `surface-2` | `#181D27` | Hover rows | — |
| `line` | `#232A36` | Panel borders, dividers (decorative) | — |
| `line-strong` | `#5A6577` | Input borders | 3.3:1 (meets 3:1 for UI parts) |
| `ink` | `#E8ECF2` | Primary text | 17:1 |
| `muted` | `#8E98AA` | Secondary text | 6.6:1 |
| `signal` | `#F0A944` | Momentum bars, focus ring, primary button | 9.7:1 |
| `link` | `#7CB7FF` | Links | 9.3:1 |
| `up` / `down` | `#46D594` / `#FF6B6B` | Healthy / failed states | 10:1 / 7:1 |

- **Type:** IBM Plex Sans for text, IBM Plex Mono for numbers. Both loaded with the `latin-ext` subset, so Latvian, Lithuanian and Estonian characters (ā, č, ė, ų, õ, ž…) render in the real font.
- **Scale:** 12 / 13 / 14 / 16 / 20 / 24 px. **Spacing:** 4 px base. **Radius:** 6 px controls, 8 px panels. No shadows.
- **Motion:** 150 ms ease-out, only for hover and focus; turned off under `prefers-reduced-motion`.
- **Focus:** 2 px `signal` outline on every interactive element (`:focus-visible`).

## States every view handles

| State | Trigger | What the user sees |
|---|---|---|
| Loading | Server fetch in progress | Skeleton rows in the same layout, so nothing jumps |
| Empty | No collection has run yet | What's missing, and when the next daily run happens |
| Partial | Fewer than 7 days of snapshots | Numbers shown, marked "est." with an explanation |
| Error | API down or failed | Plain message plus a "Try again" button |
| Permission | Not logged in, or session expired | Redirect to login; after signing in, the overview |
| Success | Data loaded | The data; the last collection run's time and status in the header |
