"""
National summaries of the CPCB station feed (v5.1).

The station feed lists ~500 stations one by one; these endpoints answer the usual questions -- how bad is it
nationally, which states and cities are worst, which pollutant drives the AQI -- in one call each.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from statistics import mean

from fastapi import APIRouter, Query

from app.routers.live import _load, _meta
from app.services import cpcb_client as cpcb

router = APIRouter(tags=["Live CPCB Data"])

CATEGORIES = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"]


def _stations(state: str | None = None) -> tuple[dict, list[dict]]:
    data = _load(state, None)
    st = cpcb.station_aqi(data["rows"])
    return data, [s for s in st if s.get("valid") and s.get("aqi") is not None]


@router.get("/live/summary", summary="National air-quality picture from the CPCB station feed",
            description="Stations reporting, mean AQI, how many stations fall in each CPCB category, the "
                        "prominent pollutant count, the worst stations and the state ranking, in one call.")
def summary(top: int = Query(10, ge=1, le=50)):
    data, st = _stations()
    cats = Counter(s["category"] for s in st)
    poll = Counter(s.get("prominent_pollutant") for s in st if s.get("prominent_pollutant"))
    by_state: dict[str, list[int]] = defaultdict(list)
    for s in st:
        by_state[s["state"]].append(s["aqi"])
    states = sorted(({"state": k, "stations": len(v), "mean_aqi": round(mean(v)), "max_aqi": max(v)}
                     for k, v in by_state.items()), key=lambda r: -r["mean_aqi"])
    worst = sorted(st, key=lambda s: -s["aqi"])[:top]
    n = len(st)
    poor = sum(cats.get(c, 0) for c in ("Poor", "Very Poor", "Severe"))
    return {
        **_meta(data), "stations_with_valid_aqi": n,
        "mean_aqi": round(mean(s["aqi"] for s in st)) if st else None,
        "share_poor_or_worse": round(poor / n, 4) if n else None,
        "categories": [{"category": c, "stations": cats.get(c, 0), "share": round(cats.get(c, 0) / n, 4) if n else 0}
                       for c in CATEGORIES],
        "prominent_pollutants": [{"pollutant": p, "stations": k} for p, k in poll.most_common()],
        "states": states,
        "worst_stations": [{"station": s["station"], "city": s["city"], "state": s["state"], "aqi": s["aqi"],
                            "category": s["category"], "prominent_pollutant": s.get("prominent_pollutant")}
                           for s in worst],
    }


@router.get("/live/states", summary="States ranked by mean station AQI")
def states():
    return {k: v for k, v in summary(top=1).items() if k not in ("worst_stations",)}


@router.get("/export/live-stations.csv", summary="Download every station's AQI and pollutant averages as CSV")
def export_stations(state: str | None = None):
    from app.ui import to_csv_response

    _, st = _stations(state)
    polls = sorted({p for s in st for p in s.get("pollutants", {})})
    rows = [{"state": s["state"], "city": s["city"], "station": s["station"], "latitude": s.get("latitude"),
             "longitude": s.get("longitude"), "last_update": s.get("last_update"), "aqi": s["aqi"],
             "category": s["category"], "prominent_pollutant": s.get("prominent_pollutant"),
             "value_interpretation": s.get("value_interpretation"),
             **{f"{p}_avg": (s["pollutants"].get(p) or {}).get("avg") for p in polls}} for s in st]
    return to_csv_response(rows, "cpcb-live-stations.csv")
