"""Eurostat collector: official business counts and purchasing power for the Baltic states.

Eurostat answers in JSON-stat: one flat list of values plus the dimensions needed to decode
each position. Free, no key. Docs: https://wikis.ec.europa.eu/display/EUROSTATHELP/API
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from types import TracebackType
from typing import Any, Self

import httpx2

API_URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
COUNTRIES = ("LV", "LT", "EE")
# Real NACE activity codes only: a sector letter, optionally 2-4 digits (M, M69, Q8623).
# Eurostat also sends aggregates like "B-S_X_O_S94", which would double-count.
NACE_CODE = re.compile(r"^[A-U](\d{2,4})?$")


@dataclass(frozen=True)
class Stat:
    country: str
    indicator: str
    code: str
    year: int
    value: float
    label: str
    level: int
    dataset: str


def parse_jsonstat(body: dict[str, Any]) -> Iterator[tuple[dict[str, str], float]]:
    """Yield ({dimension: category code}, value) for every filled cell of a JSON-stat response."""
    dims: list[str] = body["id"]
    sizes: list[int] = body["size"]
    codes_by_dim: list[list[str]] = []
    for dim in dims:
        index = body["dimension"][dim]["category"]["index"]
        codes_by_dim.append(index if isinstance(index, list) else sorted(index, key=index.get))

    for flat, value in body["value"].items():
        position, cell = int(flat), {}
        # The last dimension changes fastest, like digits in a number.
        for dim, size, codes in zip(
            reversed(dims), reversed(sizes), reversed(codes_by_dim), strict=True
        ):
            position, offset = divmod(position, size)
            cell[dim] = codes[offset]
        yield cell, float(value)


class EurostatClient:
    def __init__(self, transport: httpx2.BaseTransport | None = None) -> None:
        self._http = httpx2.Client(
            base_url=API_URL,
            timeout=60.0,
            transport=transport or httpx2.HTTPTransport(retries=3),  # retries connection errors
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._http.close()

    def enterprises(self, since_year: int) -> list[Stat]:
        """Number of enterprises per NACE activity (dataset sbs_ovw_act)."""
        body = self._get("sbs_ovw_act", indic_sbs="ENT_NR", sinceTimePeriod=since_year)
        labels = body["dimension"]["nace_r2"]["category"]["label"]
        return [
            Stat(
                country=cell["geo"],
                indicator="enterprises",
                code=cell["nace_r2"],
                year=int(cell["time"]),
                value=value,
                label=labels[cell["nace_r2"]],
                level=len(cell["nace_r2"]) - 1,  # "M" -> 0, "M69" -> 2, "M6910" -> 4
                dataset="sbs_ovw_act",
            )
            for cell, value in parse_jsonstat(body)
            if NACE_CODE.match(cell["nace_r2"])
        ]

    def gdp_per_capita_pps(self, since_year: int) -> list[Stat]:
        """GDP per capita in purchasing power standards, EU = 100 (dataset tec00114)."""
        body = self._get("tec00114", sinceTimePeriod=since_year)
        return [
            Stat(
                country=cell["geo"],
                indicator="gdp_per_capita_pps",
                code="TOTAL",
                year=int(cell["time"]),
                value=value,
                label="GDP per capita in PPS (EU = 100)",
                level=-1,
                dataset="tec00114",
            )
            for cell, value in parse_jsonstat(body)
        ]

    def _get(self, dataset: str, **params: Any) -> dict[str, Any]:
        response = self._http.get(
            f"/{dataset}",
            params={"format": "JSON", "lang": "EN", "geo": list(COUNTRIES), **params},
        )
        response.raise_for_status()
        result: dict[str, Any] = response.json()
        return result
