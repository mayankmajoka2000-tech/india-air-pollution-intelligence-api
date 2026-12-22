from fastapi import FastAPI, Request
from pathlib import Path
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.ui import TimingCacheMiddleware, mount_docs
from app.routers import health, india, emissions, aqi, monitoring, forecast, policy, msme, analytics, gis, auth, data, alerts, health_impact, source_attribution, live, insights

VERSION = "5.1.0"
DASHBOARD_URL = "https://mayankmajoka2000-tech.github.io/india-air-pollution-intelligence-api/"

app = FastAPI(
    title="India Air Pollution Intelligence API",
    version=VERSION,
    docs_url=None, redoc_url=None,
    description=("India-scale air pollution intelligence platform covering monitoring, emissions, AQI, forecasting, "
                 "GIS, source attribution, policy, MSMEs, health/economic impacts, alerts and ML.\n\n"
                 "**Real data:** /live/* serves CPCB station AQI (data.gov.in). Analytics, GIS and source-attribution "
                 "endpoints run on a labelled synthetic development dataset.\n\n"
                 f"**Live dashboard:** {DASHBOARD_URL}"),
    contact={"name": "Mayank Majoka", "url": "https://github.com/mayankmajoka2000-tech/india-air-pollution-intelligence-api",
             "email": "mmajokadsf27@iifmbhopal.edu.in"},
)

app.add_middleware(TimingCacheMiddleware)
app.add_middleware(GZipMiddleware, minimum_size=800)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
                   expose_headers=["X-Response-Time"])
mount_docs(app)

for r in [insights.router, health.router, india.router, emissions.router, aqi.router, monitoring.router,
          forecast.router, policy.router, msme.router, analytics.router, gis.router,
          auth.router, data.router, alerts.router, health_impact.router, source_attribution.router, live.router]:
    app.include_router(r)

_LANDING = (Path(__file__).resolve().parent.parent / "web" / "index.html").read_text(encoding="utf-8")


@app.get("/", include_in_schema=False)
def root(request: Request):
    # Browsers get the landing page (live map, rankings, module guide, links to /docs).
    # API clients (curl, scripts) still get the JSON status below.
    if "text/html" in request.headers.get("accept", ""):
        return HTMLResponse(_LANDING)
    return {
        "name": "India Air Pollution Intelligence API",
        "version": VERSION,
        "dashboard": DASHBOARD_URL,
        "status": "operational",
        "docs": "/docs",
        "live_data": "/live/stations  (real CPCB station data via data.gov.in)",
        "modules": [
            "monitoring","emissions","AQI","forecasting","anomaly detection",
            "GIS","source attribution","policy simulation","policy optimization",
            "MSME","health impact","economic impact","alerts","analytics","authentication","live CPCB data"
        ]
    }
