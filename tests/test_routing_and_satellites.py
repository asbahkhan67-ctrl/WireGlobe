"""Pytest verification for submarine cable routing, ground stations, and LEO satellite physics."""

from __future__ import annotations

import time

from backend.enrichment.cable_router import SubmarineCableRouter
from backend.enrichment.geoip import haversine_km
from backend.enrichment.ground_stations import GroundStationRegistry
from backend.enrichment.satellites import (
    FALLBACK_ELEMENTS,
    SatelliteTracker,
    _llh_to_ecef,
    propagate_gp_element,
)


def test_submarine_cable_router_global_and_hop_anchored_routes():
    router = SubmarineCableRouter()
    assert router.ready, "SubmarineCableRouter requires TeleGeography datasets"
    assert len(router.landing_nodes) > 900

    # Long-distance subsea corridors from Pakistan should exit via Karachi
    for label, lat, lng, country, max_km in [
        ("Dubai", 25.2048, 55.2708, "United Arab Emirates", 3000.0),
        ("Singapore", 1.3521, 103.8198, "Singapore", 8500.0),
        ("Frankfurt", 50.1109, 8.6821, "Germany", 11800.0),
        ("Ashburn", 39.0438, -77.4874, "United States", 19500.0),
    ]:
        route = router.compute_route(32.58, 71.54, "Pakistan", lat, lng, country)
        assert route["route_type"] == "subsea", f"{label}: expected subsea route"
        assert route["fiber_km"] <= max_km, f"{label}: excessive fiber_km {route['fiber_km']}"
        assert route["min_fiber_rtt_ms"] > 0
        assert any("Karachi" in st for st in route["landing_stations"]), f"{label}: expected Karachi gateway"

    # Nearby domestic destination (< 120 km) stays direct without unnecessary subsea detour
    local = router.compute_route(32.58, 71.54, "Pakistan", 32.80, 71.70, "Pakistan")
    assert local["route_fidelity"] == "direct_geoip"

    # Hop-anchored route with measured Karachi waypoint and transit ASN
    anchored = router.compute_hop_anchored_route(
        32.58,
        71.54,
        "Pakistan",
        25.2048,
        55.2708,
        "United Arab Emirates",
        waypoints=[(24.86, 67.00, "Pakistan")],
        transit_asns=(38193,),
    )
    assert anchored["route_fidelity"] == "hop_anchored_cable"
    assert anchored["hop_anchored"] is True


def test_ground_station_registry_covers_all_infrastructure_types():
    registry = GroundStationRegistry()
    payload = registry.get_payload()
    assert payload["count"] == len(payload["stations"])
    assert payload["count"] >= 20

    types_present = {s["station_type"] for s in payload["stations"]}
    assert {"cls", "ixp", "teleport"}.issubset(types_present)

    for st in payload["stations"]:
        assert -90.0 <= float(st["lat"]) <= 90.0
        assert -180.0 <= float(st["lng"]) <= 180.0
        assert st["name"]


def test_satellite_orbital_propagation_and_single_constellation_isl_clearance():
    iss = next(el for el in FALLBACK_ELEMENTS if "ISS" in el["OBJECT_NAME"])
    t0 = time.time()
    p1 = propagate_gp_element(iss, t0)
    p2 = propagate_gp_element(iss, t0 + 60.0)
    assert p1 is not None and p2 is not None
    assert 350.0 <= p1["alt_km"] <= 460.0

    moved_km = haversine_km(p1["lat"], p1["lng"], p2["lat"], p2["lng"])
    assert 300.0 <= moved_km <= 520.0, f"Unexpected ISS ground-track speed: {moved_km:.1f} km/min"

    tracker = SatelliteTracker()
    snap = tracker.snapshot(32.5839, 71.5370, ts=t0, include_tracks=False)
    assert snap["count"] >= 20
    assert isinstance(snap["satellites"], list)

    # Intercontinental LEO relay must stay within one constellation and clear 50 km altitude
    route = tracker.compute_satellite_route(32.5839, 71.5370, 37.7749, -122.4194, ts=t0)
    assert route["route_type"] == "satellite"
    sats = route["satellites"]
    assert len(sats) >= 2
    assert len({s["constellation"] for s in sats}) == 1

    ecefs = [_llh_to_ecef(s["lat"], s["lng"], s["alt_km"]) for s in sats]
    for a_e, b_e in zip(ecefs, ecefs[1:]):
        assert SatelliteTracker._segment_min_alt_km(a_e, b_e) >= 50.0
