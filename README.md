<div align="center">
  <img src="assets/wireglobe.png" alt="WireGlobe logo" width="96" height="96" />
  <h1>WireGlobe</h1>
  <p>
    <strong>Real-Time 3D Internet Traffic, Submarine Cable &amp; Privacy Inspector</strong>
  </p>
  <p>
    Map every outbound TCP and UDP connection from your machine onto a live astronomical day/night 3D Earth with submarine cable routing, hop-by-hop traceroutes, LEO satellite tracking, offline tracker grading, and SQLite timeline replay.
  </p>

  <p>
    <a href="https://github.com/asbahkhan67-ctrl/WireGlobe/actions/workflows/ci.yml"><img src="https://github.com/asbahkhan67-ctrl/WireGlobe/actions/workflows/ci.yml/badge.svg?style=flat-square" alt="CI" /></a>
    <img src="https://img.shields.io/badge/React-19-0f172a?style=flat-square&logo=react&logoColor=38bdf8" alt="React 19" />
    <img src="https://img.shields.io/badge/TypeScript-5-2563eb?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript 5" />
    <img src="https://img.shields.io/badge/FastAPI-Python%203.10%2B-0f172a?style=flat-square&logo=fastapi&logoColor=34d399" alt="FastAPI" />
    <img src="https://img.shields.io/badge/MapLibre%20GL-3D%20Globe-1e293b?style=flat-square&logo=maplibre&logoColor=38bdf8" alt="MapLibre GL" />
    <img src="https://img.shields.io/badge/SQLite-WAL%20Replay-1e293b?style=flat-square&logo=sqlite&logoColor=60a5fa" alt="SQLite WAL" />
    <img src="https://img.shields.io/badge/License-MIT-334155?style=flat-square" alt="MIT License" />
  </p>
</div>

---

## Preview

<p align="center">
  <img src="docs/screenshots/globe-overview.png" alt="WireGlobe live 3D Solar Day/Night globe with submarine cables, ground stations, and grouped TCP/UDP application flows" width="100%" />
</p>
<p align="center">
  <sub><strong>Live Solar 3D Globe &amp; Flow Inspector</strong> — Astronomical day/night terminator, 735 TeleGeography submarine cables, ground landing stations, and grouped TCP/UDP application telemetry.</sub>
</p>

<br />

<table>
  <tr>
    <td width="50%">
      <img src="docs/screenshots/traceroute-inspector.png" alt="Hop-by-hop 3D traceroute from origin across coastal gateways to Frankfurt with OSI metadata inspector" width="100%" />
      <p align="center"><sub><strong>Hop-by-Hop Traceroute &amp; OSI Inspector</strong> — Parallel ICMP/ICMPv6 probes, clustered hop pins, TLS SNI attribution, and carrier-anchored subsea corridors.</sub></p>
    </td>
    <td width="50%">
      <img src="docs/screenshots/privacy-satellites.png" alt="Offline Disconnect.me privacy scorecard and real-time propagated LEO satellite orbits" width="100%" />
      <p align="center"><sub><strong>Privacy Scorecard &amp; LEO Satellite Layer</strong> — Offline <code>A+</code>–<code>F</code> exposure grades per app/site alongside live CelesTrak orbital tracks and optical ISL relays.</sub></p>
    </td>
  </tr>
</table>

---

## Features

- **Live Solar 3D Earth & Submarine Infrastructure**
  Composites Esri daylight satellite imagery, golden-hour twilight, and NASA VIIRS Black Marble night lights in real time over MapLibre GL. Routes intercontinental traffic across a BU-welded graph of **735+ TeleGeography undersea cables**, cable landing stations (CLS), IXPs, and satellite teleports.
- **Process, Domain & Edge Attribution**
  Pairs `psutil` process ownership with passive DNS answers, TLS ClientHello SNI, OS DNS cache lookup, CNAME chain resolution, and measured RTT / BGP PoP honesty checks so anycast CDN servers are never blindly placed at corporate headquarters.
- **Zero-Driver Kernel UDP Capture (Windows & Linux)**
  Runs safely unprivileged by default, with optional opt-in capture via **Windows Kernel-Network ETW** or **Linux `AF_PACKET` (`CAP_NET_RAW`)** to monitor QUIC (`UDP/443`) and game servers without installing Npcap. Includes a dedicated anti-flicker **UDP Monitor** with feed freeze and burst buffering.
- **Parallel Traceroute & Hop-Anchored Cable Routing**
  Streams ICMP/ICMPv6 probes with bounded rDNS lookups, inter-hop speed-of-light RTT guards, and automatic MPLS/private-hop anchoring directly onto the 3D globe.
- **Offline Privacy Scorecard & CNAME-Cloaking Detection**
  Classifies domains locally against Disconnect.me tracker lists and built-in rules, catching CNAME-cloaked trackers and scoring each application and website (`A+` to `F`) with zero cloud uploads.
- **SQLite WAL Session Replay & Precise Origin Lock**
  Records timestamped flow snapshots and traceroutes to local SQLite for variable-speed timeline scrubbing (`0.5x`–`5x`), and supports OS Wi-Fi/GNSS detection, optional Phone GPS Sync (one-time token), or direct globe pin placement.

---

## Quick Start

### Prerequisites

- **Python 3.10+** (`3.12` recommended)
- **Node.js 18+** (`npm`)

### One-Click Launch (Windows & Linux)

```bash
git clone https://github.com/asbahkhan67-ctrl/WireGlobe.git
cd WireGlobe
```

- **Windows:** run `.\start_wireglobe.bat` (or double-click it in Explorer)
- **Linux:** run `./start_wireglobe.sh`

On first run, the launcher creates `.venv`, downloads offline GeoIP, tracker, and submarine cable datasets into `data/`, builds `frontend/dist`, and opens WireGlobe in a native desktop window (pass `--browser` to launch in your default browser instead).

### Manual Setup & Standalone Windows `.exe`

```powershell
# 1. Python environment & offline datasets
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\fetch_assets.py

# 2. Build frontend & launch
npm --prefix frontend ci
npm --prefix frontend run build
.\.venv\Scripts\python.exe scripts\run_wireglobe.py
```

To package a standalone **`WireGlobe.exe`** on Windows (bundles backend + built UI + multi-resolution app icon):

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\.venv\Scripts\python.exe scripts\build_exe.py
```

---

## Architecture & Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend UI** | React 19, TypeScript 5, Vite 6, Tailwind CSS 3, Lucide React |
| **3D Globe & Telemetry Viz** | MapLibre GL JS v6 (Globe projection, custom `live-earth://` solar tile compositor) |
| **Backend Server** | FastAPI, Uvicorn, WebSockets, Pydantic v2, HTTPX |
| **Packet & OS Capture** | `psutil`, Windows Kernel ETW (`advapi32`), Linux `AF_PACKET`, optional Scapy, parallel Win32/POSIX ICMP tracer |
| **Offline Intelligence** | DB-IP Lite City/ASN (`geoip2`), Disconnect.me classifier, TeleGeography Dijkstra cable router, CelesTrak orbital propagator |
| **Persistence & Desktop** | Embedded SQLite (`aiosqlite`, WAL mode), PyWebView, PyInstaller |
| **Testing & CI** | Pytest + Pytest-AsyncIO, Vitest + Testing Library, TypeScript (`tsc -b`), GitHub Actions |

### Project Structure

```text
WireGlobe/
├── backend/
│   ├── api/                # FastAPI REST endpoints, security middleware, and /ws/live stream
│   ├── capture/            # psutil poller, Windows ETW / Linux AF_PACKET, Scapy, parallel traceroute
│   ├── enrichment/         # Offline GeoIP/ASN, cable router, anycast edge, privacy score, satellites, phone GPS
│   ├── storage/            # SQLite WAL recorder, timeline replay, and offline demo generator
│   ├── config.py           # Cross-platform paths, settings persistence, and env overrides
│   └── main.py             # Desktop PyWebView + embedded Uvicorn entrypoint
├── frontend/
│   ├── public/             # Favicon emblem
│   └── src/
│       ├── components/     # GlobeCanvas, TopHudBar, InspectorDrawer, TimelineBar, HomeSettingsModal
│       ├── hooks/          # WebSocket state, zero-blink route cache, live satellite tracks
│       ├── utils/          # Solar terminator compositor, geodesic math, replay analytics, formatting
│       └── __tests__/      # Vitest unit and React component test suites
├── tests/                  # Pytest unit, API, WebSocket, SQLite, routing, and security test suites
├── scripts/                # Asset bootstrapper, icon builder, launcher, PyInstaller bundler, verifier
├── assets/                 # WireGlobe emblem PNG and multi-resolution Windows ICO
├── docs/screenshots/       # Widescreen preview screenshots
├── .github/workflows/      # GitHub Actions CI (frontend + backend)
├── pyproject.toml          # Project metadata and pytest configuration
├── start_wireglobe.bat     # One-click Windows setup & launcher
├── start_wireglobe.sh      # One-click Linux setup & launcher
└── LICENSE                 # MIT License
```

---

## Testing & Verification

```bash
# Backend unit, API, WebSocket, database, routing & orbital physics suites (38 tests)
python -B -m pytest -v

# Comprehensive routing, anycast, satellite & security verification script
python -B scripts/test_routing_and_intelligence.py

# Frontend unit & component test suites (6 files, 17 tests) + typecheck & production build
npm --prefix frontend test
npm --prefix frontend run build
```

| Suite | Scope |
|---|---|
| `tests/test_api_and_websocket.py` | REST endpoints, session CRUD, input validation, path/origin security, WebSocket `init_state` & keepalive |
| `tests/test_database_and_replay.py` | Isolated `tmp_path` SQLite WAL lifecycle, timeline ordering, cascade deletes, legacy DB migration |
| `tests/test_privacy_and_classifier.py` | Disconnect.me suffix matching, CNAME-cloaking detection, CDN detection, temporal correlation & grading |
| `tests/test_routing_and_satellites.py` | BU-welded submarine cable Dijkstra routing, hop-anchored routes, ground stations, LEO ISL clearance |
| `tests/test_fast_tracer.py` | Parallel ICMP/ICMPv6 probes, rDNS deadline bounds, RTT delta guard, satellite vs. CPU-punt heuristics |
| `tests/test_anycast_honesty.py` | Verified PoP priority, unknown-ASN isolation, speed-of-light anti-teleportation checks |
| `tests/test_location_detection.py` | Coordinate/share-link parsing, Wi-Fi BSSID geolocation, randomized MAC filter, Phone GPS one-time tokens |
| `tests/test_udp_and_capture_stability.py` | ETW PID sanitization, inbound DPC byte attribution, self-PID tree exclusion, UDP ring-buffer hold window |
| `frontend/src/__tests__/*` | Solar terminator geometry, antimeridian arcs, zero-blink route cache, HUD filters, UDP monitor, timeline scrubber |

---

## Configuration

Copy `.env.example` or set environment variables to customize the local server binding:

| Variable | Default | Purpose |
|---|---|---|
| `WIREGLOBE_HOST` | `127.0.0.1` | Local bind interface (loopback enforced by default) |
| `WIREGLOBE_PORT` | `8765` | Preferred port for the FastAPI server and WebSocket stream |

Runtime preferences (home origin, passive mode, optional local Google Geolocation API key) are stored strictly locally in `data/settings.json`, and recorded sessions live in `data/wireglobe.db` (both gitignored).

---

## Data Attribution

- IP geolocation by [DB-IP](https://db-ip.com) (Lite City & ASN, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).
- Tracker classification via [Disconnect.me](https://github.com/disconnectme/disconnect-tracking-protection) (GPL-3.0).
- Submarine cable and landing station geometry from [TeleGeography Submarine Cable Map](https://www.submarinecablemap.com/).
- Orbital TLE/GP elements from [CelesTrak](https://celestrak.org/).
- Earth imagery composites from Esri World Imagery and NASA Black Marble (VIIRS).

## License

Released under the [MIT License](LICENSE).
