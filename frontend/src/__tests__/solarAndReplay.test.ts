import { describe, expect, it } from 'vitest';
import {
  buildSolarTerminatorGeoJSON,
  getSubsolarPoint,
  solarElevationDeg,
} from '../utils/solarEarth';
import {
  categoryBadgeStyle,
  countryFlag,
  formatBps,
  formatBytes,
  formatDistance,
  formatDuration,
  gradeColor,
} from '../utils/format';
import { computeReplayBwHistory, computeReplayPrivacy } from '../utils/replayStats';
import type { ConnectionFlow, ReplayFrame } from '../types/network';

function makeFlow(overrides: Partial<ConnectionFlow> = {}): ConnectionFlow {
  return {
    flow_id: 'Edge|TCP|140.82.121.4:443',
    app_name: 'Microsoft Edge',
    app_category: 'Browsers',
    service_name: 'GitHub',
    process_name: 'msedge.exe',
    exe_path: '',
    pid: 1001,
    protocol: 'TCP',
    app_protocol: 'HTTPS',
    local_ip: '',
    local_port: 51000,
    remote_ip: '140.82.121.4',
    remote_port: 443,
    status: 'ESTABLISHED',
    domain: 'github.com',
    cname_chain: [],
    domain_source: 'dns',
    category: 'normal',
    tracker_group: '',
    tracker_owner: '',
    country: 'Germany',
    country_code: 'DE',
    city: 'Frankfurt',
    lat: 50.11,
    lng: 8.68,
    distance_km: 5200,
    asn: 36459,
    org_name: 'GitHub',
    bytes_sent: 4096,
    bytes_recv: 16384,
    bps_out: 256,
    bps_in: 1024,
    packets_sent: 10,
    packets_recv: 20,
    first_seen: 1000,
    last_seen: 1005,
    last_activity_at: 1005,
    is_active: true,
    is_encrypted: true,
    ...overrides,
  };
}

describe('Astronomical Solar Terminator & Day/Night Geometry', () => {
  it('computes accurate seasonal subsolar declinations and zenith/antipode elevations', () => {
    const juneSolstice = getSubsolarPoint(new Date('2026-06-21T12:00:00Z'));
    const decSolstice = getSubsolarPoint(new Date('2026-12-21T12:00:00Z'));
    const marchEquinox = getSubsolarPoint(new Date('2026-03-20T12:00:00Z'));

    expect(juneSolstice.lat).toBeGreaterThan(22.5);
    expect(juneSolstice.lat).toBeLessThan(24.0);
    expect(decSolstice.lat).toBeLessThan(-22.5);
    expect(decSolstice.lat).toBeGreaterThan(-24.0);
    expect(Math.abs(marchEquinox.lat)).toBeLessThan(1.5);

    // At the subsolar point elevation is +90 deg; at its antipode it is -90 deg
    expect(solarElevationDeg(juneSolstice.lat, juneSolstice.lng, juneSolstice)).toBeCloseTo(90, 1);
    const antiLng = juneSolstice.lng >= 0 ? juneSolstice.lng - 180 : juneSolstice.lng + 180;
    expect(solarElevationDeg(-juneSolstice.lat, antiLng, juneSolstice)).toBeCloseTo(-90, 1);
  });

  it('builds a bounded global terminator LineString from -180 to +180 longitude', () => {
    const geo = buildSolarTerminatorGeoJSON(new Date('2026-06-21T12:00:00Z'));
    expect(geo.features).toHaveLength(1);
    const geom = geo.features[0].geometry;
    expect(geom.type).toBe('LineString');
    if (geom.type === 'LineString') {
      expect(geom.coordinates[0][0]).toBe(-180);
      expect(geom.coordinates[geom.coordinates.length - 1][0]).toBe(180);
      for (const [, lat] of geom.coordinates) {
        expect(lat).toBeGreaterThanOrEqual(-85);
        expect(lat).toBeLessThanOrEqual(85);
      }
    }
  });
});

describe('Replay Analytics & Display Formatting Utilities', () => {
  it('computes replay privacy breakdown and bounded 40-frame bandwidth history', () => {
    const emptyPrivacy = computeReplayPrivacy([]);
    expect(emptyPrivacy.overall_score).toBe(100);
    expect(emptyPrivacy.overall_grade).toBe('A+');

    const report = computeReplayPrivacy([
      makeFlow({ flow_id: 'f1', category: 'normal', is_encrypted: true }),
      makeFlow({
        flow_id: 'f2',
        app_name: 'Chrome',
        domain: 'doubleclick.net',
        category: 'tracker',
        tracker_group: 'Advertising',
        is_encrypted: false,
      }),
    ]);
    expect(report.total_flows).toBe(2);
    expect(report.tracker_flows).toBe(1);
    expect(report.unencrypted_flows).toBe(1);
    expect(report.overall_score).toBeLessThan(100);
    expect(report.apps[0].app_name).toBe('Chrome');

    // Empty frames -> zero bandwidth
    expect(computeReplayBwHistory([], 0)).toEqual({
      current: { bps_in: 0, bps_out: 0 },
      history: [],
    });

    // 55 frames -> history window clamped to 40 most recent up to replayIndex
    const frames: ReplayFrame[] = Array.from({ length: 55 }, (_, i) => ({
      id: i + 1,
      timestamp: 1000 + i,
      flow_count: 1,
      tracker_count: 0,
      flows: [makeFlow({ bps_in: (i + 1) * 100, bps_out: (i + 1) * 50 })],
    }));
    const bw = computeReplayBwHistory(frames, 54);
    expect(bw.history).toHaveLength(40);
    expect(bw.current.bps_in).toBe(5500);
    expect(bw.current.bps_out).toBe(2750);
  });

  it('formats flags, durations, distances, grades, and category badges accurately', () => {
    expect(countryFlag('PK')).toBe('🇵🇰');
    expect(countryFlag('XX')).toBe('🌐');
    expect(formatDuration(125)).toBe('02:05');
    expect(formatDistance(0)).toBe('Local');
    expect(formatDistance(420)).toBe('420 km');
    expect(formatDistance(1550)).toBe('1.6k km');
    expect(formatBytes(-5)).toBe('0 B');
    expect(formatBps(0)).toBe('0 B/s');
    expect(gradeColor('A+')).toContain('emerald');
    expect(gradeColor('F')).toContain('rose');
    expect(categoryBadgeStyle('tracker').label).toBe('Tracker / Ad');
    expect(categoryBadgeStyle('cdn').label).toBe('CDN / Edge');
    expect(categoryBadgeStyle('normal').label).toBe('Normal');
  });
});
