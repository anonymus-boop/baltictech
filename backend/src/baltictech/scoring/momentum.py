"""Star velocity and anomaly detection for one repository.

A spike is judged against the repo's *own* recent behaviour, not against other repos:
a repo that always gets 500 stars/day isn't unusual at 520, but one that gets 5/day is at 300.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from statistics import fmean, pstdev

BASELINE_DAYS = 14  # compare today with the previous two weeks
MIN_BASELINE_DAYS = 7  # fewer days than this and the z-score is meaningless ("warming up")
ANOMALY_Z = 3.0  # today's gain is 3+ standard deviations above normal
ANOMALY_MIN_GAIN = 25  # ignore tiny repos jumping from 1 to 6 stars/day
MIN_STD = 1.0  # a perfectly steady repo has std 0; this stops division blow-ups

ONE_DAY = timedelta(days=1)


@dataclass(frozen=True)
class StarMetrics:
    stars: int
    stars_1d: int | None
    stars_7d: int | None
    stars_30d: int | None
    stars_per_day: float
    estimated: bool  # stars_per_day is total stars / age, because there's < 7 days of history
    velocity_z: float | None
    is_anomaly: bool


def compute_star_metrics(history: dict[date, int], today: date, created_on: date) -> StarMetrics:
    """`history` maps snapshot date -> total stars and must contain `today`."""
    stars = history[today]

    def gain_since(days: int) -> int | None:
        past = history.get(today - timedelta(days=days))
        return None if past is None else stars - past

    stars_1d, stars_7d, stars_30d = gain_since(1), gain_since(7), gain_since(30)

    baseline = [
        history[day] - history[day - ONE_DAY]
        for day in (today - timedelta(days=i) for i in range(1, BASELINE_DAYS + 1))
        if day in history and day - ONE_DAY in history
    ]
    velocity_z = None
    if stars_1d is not None and len(baseline) >= MIN_BASELINE_DAYS:
        velocity_z = round((stars_1d - fmean(baseline)) / max(pstdev(baseline), MIN_STD), 2)

    if stars_7d is not None:
        stars_per_day, estimated = stars_7d / 7, False
    else:
        stars_per_day, estimated = stars / max((today - created_on).days, 1), True

    return StarMetrics(
        stars=stars,
        stars_1d=stars_1d,
        stars_7d=stars_7d,
        stars_30d=stars_30d,
        stars_per_day=round(stars_per_day, 2),
        estimated=estimated,
        velocity_z=velocity_z,
        is_anomaly=(
            velocity_z is not None
            and stars_1d is not None
            and velocity_z >= ANOMALY_Z
            and stars_1d >= ANOMALY_MIN_GAIN
        ),
    )
