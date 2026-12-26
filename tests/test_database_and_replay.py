"""Isolated SQLite WAL database lifecycle, cascade deletion, and migration tests."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from backend.models import ConnectionFlow, HomeLocation, TracerouteHop, TracerouteResult
from backend.storage.database import WireGlobeDatabase


def _sample_home() -> HomeLocation:
    return HomeLocation(
        city="Mianwali",
        country="Pakistan",
        country_code="PK",
        lat=32.5839,
        lng=71.5370,
    )


def _sample_flow(flow_id: str, category: str = "normal") -> ConnectionFlow:
    now = time.time()
    return ConnectionFlow(
        flow_id=flow_id,
        app_name="Microsoft Edge",
        process_name="msedge.exe",
        protocol="TCP",
        remote_ip="140.82.121.4",
        remote_port=443,
        domain="github.com" if category == "normal" else "doubleclick.net",
        category=category,  # type: ignore[arg-type]
        country="Germany",
        country_code="DE",
        city="Frankfurt",
        lat=50.1109,
        lng=8.6821,
        first_seen=now,
        last_seen=now,
        is_encrypted=True,
    )


@pytest.mark.asyncio
async def test_session_crud_timeline_and_cascade_deletion(tmp_path: Path):
    db = WireGlobeDatabase(tmp_path / "wireglobe.db")
    await db.initialize()
    try:
        assert await db.has_demo_session() is False

        t0 = 1_700_000_000.0
        sess = await db.create_session("Unit Capture", home=_sample_home(), is_demo=False, started_at=t0)
        assert sess.home_country == "Pakistan"
        assert sess.home_country_code == "PK"

        await db.append_snapshot(sess.id, [_sample_flow("f1", "normal")], timestamp=t0 + 1.0)
        await db.append_snapshot(
            sess.id,
            [_sample_flow("f1", "normal"), _sample_flow("f2", "tracker")],
            timestamp=t0 + 3.0,
        )

        trace = TracerouteResult(
            id="tr-unit-1",
            target_ip="140.82.121.4",
            target_domain="github.com",
            app_name="Microsoft Edge",
            started_at=t0 + 2.0,
            completed_at=t0 + 2.5,
            engine="test",
            hops=[TracerouteHop(ttl=1, ip="192.168.1.1", rtt_ms=1.2, is_private=True)],
        )
        await db.save_traceroute(trace, session_id=sess.id)

        finished = await db.finish_session(sess.id)
        assert finished is not None
        assert finished.event_count == 2
        assert finished.total_flows == 2
        assert finished.tracker_hits == 1
        assert finished.duration_sec == 3.0

        timeline = await db.get_session_timeline(sess.id)
        assert timeline["session"]["id"] == sess.id
        assert len(timeline["frames"]) == 2
        assert timeline["frames"][0]["timestamp"] < timeline["frames"][1]["timestamp"]
        assert timeline["frames"][1]["tracker_count"] == 1

        # Cascade deletion removes session, snapshots, and linked traceroutes
        assert await db.delete_session(sess.id) is True
        assert await db.delete_session(sess.id) is False
        assert await db.get_session(sess.id) is None
        assert "error" in await db.get_session_timeline(sess.id)

        assert db._conn is not None
        cur_snaps = await db._conn.execute("SELECT COUNT(*) FROM snapshots WHERE session_id = ?", (sess.id,))
        assert (await cur_snaps.fetchone())[0] == 0
        cur_tr = await db._conn.execute("SELECT COUNT(*) FROM traceroutes WHERE session_id = ?", (sess.id,))
        assert (await cur_tr.fetchone())[0] == 0
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_legacy_netscope_db_migrates_automatically_to_wireglobe_db(tmp_path: Path):
    legacy_path = tmp_path / "netscope.db"
    legacy_db = WireGlobeDatabase(legacy_path)
    await legacy_db.initialize()
    try:
        created = await legacy_db.create_session("Legacy Demo", home=_sample_home(), is_demo=True)
        saved_id = created.id
    finally:
        await legacy_db.close()

    assert legacy_path.exists()

    # Initializing WireGlobeDatabase at wireglobe.db migrates legacy netscope.db cleanly
    migrated = WireGlobeDatabase(tmp_path / "wireglobe.db")
    await migrated.initialize()
    try:
        assert (tmp_path / "wireglobe.db").exists()
        assert await migrated.has_demo_session() is True
        loaded = await migrated.get_session(saved_id)
        assert loaded is not None and loaded.name == "Legacy Demo"
    finally:
        await migrated.close()
