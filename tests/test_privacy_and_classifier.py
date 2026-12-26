"""Unit tests for Disconnect.me / CNAME traffic classification and privacy scoring."""

from __future__ import annotations

import time
from pathlib import Path

from backend.enrichment.classifier import TrafficClassifier
from backend.enrichment.privacy_score import (
    _root_site,
    compute_privacy_report,
    score_to_grade,
)
from backend.models import ConnectionFlow


def _make_flow(
    flow_id: str,
    *,
    app_name: str = "Microsoft Edge",
    domain: str = "example.com",
    remote_ip: str = "93.184.216.34",
    remote_port: int = 443,
    category: str = "normal",
    tracker_group: str = "",
    tracker_owner: str = "",
    is_encrypted: bool = True,
    last_seen: float | None = None,
    country: str = "Germany",
) -> ConnectionFlow:
    now = last_seen if last_seen is not None else time.time()
    return ConnectionFlow(
        flow_id=flow_id,
        app_name=app_name,
        process_name="msedge.exe",
        protocol="TCP",
        remote_ip=remote_ip,
        remote_port=remote_port,
        domain=domain,
        category=category,  # type: ignore[arg-type]
        tracker_group=tracker_group,
        tracker_owner=tracker_owner,
        is_encrypted=is_encrypted,
        first_seen=now - 2.0,
        last_seen=now,
        country=country,
        country_code="DE",
    )


def test_classifier_tracker_subdomain_and_cname_cloaking(tmp_path: Path):
    clf = TrafficClassifier(trackers_dir=tmp_path)

    # Exact & deep subdomain tracker matches
    exact = clf.classify(domain="doubleclick.net")
    assert exact.category == "tracker"
    assert exact.tracker_group == "Advertising"
    assert exact.tracker_owner == "Google"

    sub = clf.classify(domain="cm.g.doubleclick.net")
    assert sub.category == "tracker" and sub.tracker_owner == "Google"

    ads = clf.classify(domain="bat.bing.com")
    assert ads.category == "tracker"
    assert clf.classify(domain="www.bing.com").category == "normal"

    # CNAME cloaking must override a clean first-party domain AND CDN ASN
    cloaked = clf.classify(
        domain="metrics.shop.example",
        cname_chain=["collector.segment.io"],
        asn=13335,
        org_name="Cloudflare, Inc.",
    )
    assert cloaked.category == "tracker"
    assert cloaked.tracker_owner == "Twilio Segment"


def test_classifier_cdn_detection_and_major_first_party_whitelist():
    clf = TrafficClassifier()

    # Major first-party services must not be over-flagged as trackers
    for clean_domain in ("google.com", "youtube.com", "github.com", "discord.com"):
        res = clf.classify(domain=clean_domain)
        assert res.category != "tracker", f"{clean_domain} should not be flagged as tracker"

    # CDN detection by domain prefix, CDN suffix, CDN ASN, and org keyword
    assert clf.classify(domain="cdn.example.org").category == "cdn"
    assert clf.classify(domain="d111111abcdef8.cloudfront.net").category == "cdn"
    assert clf.classify(domain="api.example.org", asn=13335).category == "cdn"
    assert clf.classify(domain="api.example.org", org_name="Fastly, Inc.").category == "cdn"
    assert clf.classify(domain="docs.python.org", asn=15169, org_name="Python Software Foundation").category == "normal"


def test_privacy_score_grades_root_sites_and_temporal_correlation():
    assert score_to_grade(98) == "A+"
    assert score_to_grade(90) == "A"
    assert score_to_grade(82) == "B+"
    assert score_to_grade(74) == "B"
    assert score_to_grade(65) == "C+"
    assert score_to_grade(54) == "C"
    assert score_to_grade(42) == "D"
    assert score_to_grade(20) == "F"

    assert _root_site("sub.docs.github.com") == "github.com"
    assert _root_site("news.bbc.co.uk") == "bbc.co.uk"
    assert _root_site("portal.ptcl.com.pk") == "ptcl.com.pk"

    # Empty flow list -> perfect clean baseline
    empty = compute_privacy_report([])
    assert empty.overall_score == 100
    assert empty.overall_grade == "A+"
    assert empty.apps == [] and empty.sites == []

    # Clean encrypted flows (plus DNS port 53 which must NOT count as unencrypted penalty)
    t0 = 1_700_000_000.0
    clean_report = compute_privacy_report([
        _make_flow("f1", domain="github.com", is_encrypted=True, last_seen=t0),
        _make_flow("f2", domain="dns.google", remote_port=53, is_encrypted=False, last_seen=t0),
    ])
    assert clean_report.unencrypted_flows == 0
    assert clean_report.overall_score == 100
    assert clean_report.overall_grade == "A+"

    # Mixed session with trackers, temporal correlation window (<=15s vs >15s), and cleartext HTTP
    mixed = compute_privacy_report([
        _make_flow("m1", app_name="Chrome", domain="news.example.com", last_seen=t0),
        _make_flow(
            "m2",
            app_name="Chrome",
            domain="ad.doubleclick.net",
            category="tracker",
            tracker_group="Advertising",
            tracker_owner="Google",
            last_seen=t0 + 4.0,  # within 15s window -> correlates with news.example.com
        ),
        _make_flow(
            "m3",
            app_name="Chrome",
            domain="miner.evil.test",
            category="tracker",
            tracker_group="Cryptomining",
            last_seen=t0 + 60.0,  # outside 15s window of news.example.com
        ),
        _make_flow(
            "m4",
            app_name="LegacyApp",
            domain="plain.example.org",
            remote_port=80,
            is_encrypted=False,
            last_seen=t0,
        ),
    ])
    assert mixed.total_flows == 4
    assert mixed.tracker_flows == 2
    assert mixed.unencrypted_flows == 1
    assert mixed.overall_score < clean_report.overall_score

    by_site = {s.site: s for s in mixed.sites}
    assert "ad.doubleclick.net" in by_site["example.com"].tracker_domains
    assert "miner.evil.test" not in by_site["example.com"].tracker_domains
    assert by_site["example.org"].encrypted_ratio == 0.0
