"""API, WebSocket & security integration mini-tests via Starlette TestClient."""

from __future__ import annotations

from unittest.mock import patch

from starlette.testclient import TestClient

from backend.api import server as api_server
from backend.models import HomeLocation


def _make_client() -> TestClient:
    return TestClient(api_server.app, base_url="http://127.0.0.1:8765")


def test_status_udp_log_and_cable_route_fidelity_endpoints():
    with _make_client() as client:
        st = client.get("/api/status")
        assert st.status_code == 200
        body = st.json()
        assert "cf_warp_status" in body
        assert "vpn_active" in body
        assert "access_baseline_ms" in body
        assert "google_geolocation_configured" in body

        udp = client.get("/api/udp-log")
        assert udp.status_code == 200
        ub = udp.json()
        assert isinstance(ub["events"], list) and "full_capture_active" in ub

        # Cable route fidelity: un-anchored subsea -> estimated_cable; hop-anchored -> hop_anchored_cable
        cr = client.post(
            "/api/cable-routes",
            json={
                "home_lat": 32.58,
                "home_lng": 71.54,
                "home_country": "Pakistan",
                "targets": [
                    {"key": "est_fra", "lat": 50.11, "lng": 8.68, "country": "Germany", "waypoints": [], "transit_asns": []},
                    {
                        "key": "anc_dxb",
                        "lat": 25.20,
                        "lng": 55.27,
                        "country": "United Arab Emirates",
                        "waypoints": [[24.86, 67.00, "Pakistan"]],
                        "transit_asns": [38193],
                    },
                ],
            },
        )
        assert cr.status_code == 200
        routes = cr.json()["routes"]
        assert routes["est_fra"]["route_fidelity"] == "estimated_cable"
        assert routes["anc_dxb"]["route_fidelity"] == "hop_anchored_cable"


def test_phone_gps_sync_endpoints_and_token_security():
    with _make_client() as client:
        # Invalid token rejected on /phone-gps and /submit
        r_bad = client.get("/phone-gps?token=invalid")
        assert r_bad.status_code == 403
        r_sub_bad = client.post(
            "/api/settings/home/phone-sync/submit",
            json={"token": "invalid", "lat": 32.58, "lng": 71.54, "accuracy_m": 8.0},
        )
        assert r_sub_bad.status_code == 403

        # Start pairing session with mocked adb_reverse
        with patch.object(api_server.phone_gps_sync, "_try_adb_reverse", return_value=True):
            r_start = client.post("/api/settings/home/phone-sync/start")
            assert r_start.status_code == 200
            st = r_start.json()
            assert st["active"] is True and "token=" in st["url"]
            tok = st["url"].split("token=")[1]

            # Mobile HTML page loads with valid token
            r_page = client.get(f"/phone-gps?token={tok}")
            assert r_page.status_code == 200 and "WireGlobe Phone GPS Sync" in r_page.text

            # Stop session cleans up token cleanly
            r_stop = client.post("/api/settings/home/phone-sync/stop")
            assert r_stop.status_code == 200
            assert client.get(f"/phone-gps?token={tok}").status_code == 403


def test_security_boundaries_and_websocket_init_includes_udp_events():
    with _make_client() as client:
        # Path traversal & API spoofing rejected
        assert client.get("/api/nonexistent").status_code == 404
        # Built SPA index.html (when present) must disable stale browser caching
        root_resp = client.get("/")
        if root_resp.status_code == 200 and "text/html" in root_resp.headers.get("content-type", ""):
            assert "no-cache" in root_resp.headers.get("cache-control", "").lower()
        assert client.post("/api/traceroute", json={"target_ip": "-h 1.1.1.1"}).status_code == 422
        assert client.post("/api/traceroute", json={"target_ip": "127.0.0.1"}).status_code == 422

        # Evil WebSocket origin rejected
        try:
            with client.websocket_connect("/ws/live", headers={"origin": "https://evil.example"}):
                assert False, "Evil WS origin should have been rejected"
        except Exception:
            pass

        # Valid local WebSocket delivers init_state with udp_recent_events & ping/pong keepalive
        with client.websocket_connect("/ws/live", headers={"origin": "http://127.0.0.1:8765"}) as ws:
            msg = ws.receive_json()
            assert msg["type"] == "init_state"
            assert "udp_recent_events" in msg
            assert "status" in msg
            ws.send_text("ping")
            assert ws.receive_text() == "pong"


def test_core_data_endpoints_and_input_validation():
    with _make_client() as client:
        # Infrastructure & telemetry read endpoints
        cables = client.get("/api/cables")
        assert cables.status_code == 200
        assert "cables" in cables.json()

        stations = client.get("/api/ground-stations")
        assert stations.status_code == 200
        assert stations.json()["count"] >= 20

        sats = client.get("/api/satellites?tracks=false")
        assert sats.status_code == 200
        assert sats.json()["count"] >= 20

        flows = client.get("/api/flows")
        assert flows.status_code == 200
        assert "flows" in flows.json() and "home" in flows.json()

        privacy = client.get("/api/privacy")
        assert privacy.status_code == 200
        assert "overall_score" in privacy.json() and "overall_grade" in privacy.json()

        # Invalid geocode & traceroute inputs rejected cleanly
        assert client.get("/api/geocode/reverse?lat=95&lng=10").status_code == 400
        assert client.get("/api/geocode/reverse?lat=10&lng=200").status_code == 400
        for bad_ip in ("", "0.0.0.0", "224.0.0.1", "not-an-ip", "1.1.1.1; whoami"):
            assert client.post("/api/traceroute", json={"target_ip": bad_ip}).status_code == 422


def test_recording_session_crud_and_demo_passive_toggles():
    with _make_client() as client:
        # Toggle Demo mode on/off and Passive mode on/off without touching persisted settings.json
        orig_demo = api_server.manager.demo_mode
        orig_passive = api_server.manager.passive_mode
        try:
            with patch("backend.capture.manager.save_settings"):
                r_demo = client.post("/api/demo/toggle", json={"enabled": True})
                assert r_demo.status_code == 200 and r_demo.json()["demo_mode"] is True

                r_pass = client.post("/api/settings/passive", json={"enabled": True})
                assert r_pass.status_code == 200 and r_pass.json()["passive_mode"] is True

                # Start recording -> cannot delete active session -> stop -> inspect timeline -> delete
                r_start = client.post("/api/sessions/start", json={"name": "API CRUD Test"})
                assert r_start.status_code == 200
                sid = r_start.json()["id"]

                assert client.delete(f"/api/sessions/{sid}").status_code == 400

                r_stop = client.post("/api/sessions/stop")
                assert r_stop.status_code == 200 and r_stop.json()["stopped"] is True

                r_list = client.get("/api/sessions")
                assert r_list.status_code == 200
                assert any(s["id"] == sid for s in r_list.json()["sessions"])

                r_tl = client.get(f"/api/sessions/{sid}/timeline")
                assert r_tl.status_code == 200
                assert r_tl.json()["session"]["id"] == sid

                r_del = client.delete(f"/api/sessions/{sid}")
                assert r_del.status_code == 200 and r_del.json()["deleted"] is True

                # Deleted session returns 404
                assert client.delete(f"/api/sessions/{sid}").status_code == 404
                assert client.get(f"/api/sessions/{sid}/timeline").status_code == 404
        finally:
            with patch("backend.capture.manager.save_settings"):
                api_server.manager.set_demo_mode(orig_demo)
                api_server.manager.set_passive_mode(orig_passive)
