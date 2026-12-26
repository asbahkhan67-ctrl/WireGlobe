<p align="center">
  <img src="assets/wireglobe.png" alt="WireGlobe logo" width="96" />
</p>

<h1 align="center">WireGlobe</h1>

<p align="center">
  Live 3D internet traffic, submarine cable routing, and privacy inspector for desktop.
</p>

<p align="center">
  <a href="https://github.com/asbahkhan67-ctrl/WireGlobe/actions/workflows/ci.yml"><img src="https://github.com/asbahkhan67-ctrl/WireGlobe/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776ab?style=flat" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/frontend-React%20%2B%20MapLibre-0284c7?style=flat" alt="React + MapLibre" />
  <img src="https://img.shields.io/badge/license-MIT-10b981?style=flat" alt="MIT License" />
</p>

<p align="center">
  <img src="assets/preview.png" alt="WireGlobe live 3D globe and flow inspector" width="880" />
</p>

---

WireGlobe runs locally and maps your machine's outbound TCP and UDP connections onto an interactive 3D day/night Earth. Every socket is enriched offline with ASN/GeoIP metadata, DNS or TLS SNI hostnames, tracker classification, and real undersea fiber paths, without sending connection telemetry to third-party servers.

## Features

- **Real-time 3D Globe:** Renders active application flows over MapLibre GL with astronomical day/night shading, ground stations, submarine cables, and optional LEO satellite tracks.
- **Process & Domain Attribution:** Pairs `psutil` socket ownership with passive DNS and TLS ClientHello SNI inspection, DNS cache lookup, and CNAME/CDN edge resolution.
- **Zero-Driver Kernel UDP Capture:** Supports Windows Kernel ETW and Linux `AF_PACKET` (`CAP_NET_RAW`) to observe QUIC (`UDP/443`) and game traffic without installing Npcap.
- **Hop-by-Hop Traceroute & Replay:** Streams parallel ICMP/ICMPv6 probes onto the map, anchors submarine cable hops, and records sessions to local SQLite (WAL) for timeline scrubbing.
- **Privacy Scorecard:** Flags advertising and analytics endpoints offline against Disconnect.me lists and grades per-app and per-site exposure.

## Quick Start

**Requirements:** Python 3.10+ and Node.js 18+

```bash
git clone https://github.com/asbahkhan67-ctrl/WireGlobe.git
cd WireGlobe
```

### Windows
```powershell
.\start_wireglobe.bat
```

### Linux
```bash
chmod +x start_wireglobe.sh
./start_wireglobe.sh
```

On first launch, the launcher sets up `.venv`, downloads offline GeoIP, tracker, and submarine cable datasets into `data/`, builds `frontend/dist`, and opens WireGlobe in a desktop window (pass `--browser` to open in your web browser instead).

<details>
<summary>Manual setup, testing, and Windows .exe build</summary>

**Manual setup:**
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\fetch_assets.py
npm --prefix frontend ci
npm --prefix frontend run build
.\.venv\Scripts\python.exe scripts\run_wireglobe.py
```

**Run tests:**
```powershell
.\.venv\Scripts\python.exe -B -m pytest -v
.\.venv\Scripts\python.exe -B scripts\test_routing_and_intelligence.py
npm --prefix frontend test
```

**Build standalone Windows executable (`WireGlobe.exe`):**
```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\.venv\Scripts\python.exe scripts\build_exe.py
```

</details>

## Project Structure

```text
backend/
  api/          FastAPI REST routes and WebSocket telemetry stream
  capture/      Socket polling, ETW / AF_PACKET capture, traceroute engine
  enrichment/   Offline GeoIP/ASN, cable router, anycast edge, satellites, phone GPS
  storage/      SQLite WAL session recording and demo traffic generator
frontend/       React, TypeScript, Tailwind CSS, and MapLibre GL globe UI
scripts/        Asset bootstrapper, desktop launcher, PyInstaller bundler, verification
tests/          Pytest unit and integration test suite
```

## Data Attribution

- IP geolocation by [DB-IP](https://db-ip.com) (Lite City & ASN, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).
- Tracker classification via [Disconnect.me](https://github.com/disconnectme/disconnect-tracking-protection) (GPL-3.0).
- Submarine cable and landing station geometry from [TeleGeography Submarine Cable Map](https://www.submarinecablemap.com/).
- Orbital TLE/GP elements from [CelesTrak](https://celestrak.org/).
- Earth imagery composites from Esri World Imagery and NASA Black Marble (VIIRS).

## License

[MIT](LICENSE)
