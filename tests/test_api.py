from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def test_health(): assert client.get("/health").status_code==200
def test_india(): assert client.get("/india/states").json()["count"]>=30
def test_emission():
    r=client.post("/emissions/calculate",json={"activity":100,"emission_factor":2,"control_efficiency":.25})
    assert r.json()["net"]==150


def test_root_serves_landing_page_to_browsers():
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    r = c.get("/", headers={"accept": "text/html,application/xhtml+xml"})
    assert r.status_code == 200 and "India's air" in r.text and 'href="/docs"' in r.text
    j = c.get("/", headers={"accept": "application/json"})
    assert j.status_code == 200 and j.json()["status"] == "operational"


def test_v51_live_summary_export_and_docs():
    s = client.get("/live/summary", params={"top": 5})
    if s.status_code == 503:  # no live feed and no snapshot in this environment
        return
    b = s.json()
    assert sum(c["stations"] for c in b["categories"]) == b["stations_with_valid_aqi"]
    assert len(b["worst_stations"]) <= 5
    assert b["states"] == sorted(b["states"], key=lambda r: -r["mean_aqi"])
    r = client.get("/export/live-stations.csv")
    assert r.headers["content-type"].startswith("text/csv")
    assert "swagger-ui" in client.get("/docs").text
    assert "x-response-time" in client.get("/health").headers
