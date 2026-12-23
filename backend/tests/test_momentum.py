from datetime import date, timedelta

from baltictech.scoring.momentum import compute_star_metrics

TODAY = date(2026, 12, 23)
CREATED = date(2026, 12, 1)  # 22 days before TODAY


def history(daily_gains: list[int], start: int = 1000) -> dict[date, int]:
    """Star totals ending TODAY; the last gain is today's."""
    days = len(daily_gains)
    totals = {TODAY - timedelta(days=days): start}
    total = start
    for i, gain in enumerate(daily_gains):
        total += gain
        totals[TODAY - timedelta(days=days - 1 - i)] = total
    return totals


def test_first_snapshot_estimates_velocity_from_total_stars_and_age() -> None:
    metrics = compute_star_metrics({TODAY: 2200}, TODAY, CREATED)

    assert metrics.estimated
    assert metrics.stars_per_day == 100.0
    assert metrics.stars_1d is None
    assert metrics.velocity_z is None
    assert not metrics.is_anomaly


def test_steady_growth_is_not_an_anomaly() -> None:
    metrics = compute_star_metrics(history([50] * 15), TODAY, CREATED)

    assert (metrics.stars_1d, metrics.stars_7d) == (50, 350)
    assert not metrics.estimated
    assert metrics.stars_per_day == 50.0
    assert metrics.velocity_z == 0.0
    assert not metrics.is_anomaly


def test_spike_far_above_the_repos_own_baseline_is_an_anomaly() -> None:
    metrics = compute_star_metrics(history([48, 52] * 7 + [400]), TODAY, CREATED)

    assert metrics.velocity_z == 175.0  # (400 - mean 50) / std 2
    assert metrics.is_anomaly


def test_small_spike_below_minimum_gain_is_ignored() -> None:
    metrics = compute_star_metrics(history([0] * 14 + [20]), TODAY, CREATED)

    assert metrics.velocity_z == 20.0  # std of a flat baseline is floored at 1
    assert not metrics.is_anomaly


def test_needs_a_week_of_history_before_judging_spikes() -> None:
    metrics = compute_star_metrics(history([5] * 5 + [500]), TODAY, CREATED)

    assert metrics.velocity_z is None
    assert not metrics.is_anomaly
