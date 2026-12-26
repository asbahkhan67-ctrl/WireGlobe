import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { TimelineBar } from '../components/TimelineBar';
import type { ReplayFrame, SessionRecord } from '../types/network';

const SESSIONS: SessionRecord[] = [
  {
    id: 'sess-demo',
    name: 'Global Traffic Demo',
    started_at: 1700000000,
    ended_at: 1700000120,
    duration_sec: 120,
    home_city: 'Mianwali',
    home_country: 'Pakistan',
    home_country_code: 'PK',
    home_lat: 32.58,
    home_lng: 71.54,
    total_flows: 18,
    tracker_hits: 5,
    event_count: 15,
    is_demo: true,
  },
];

const FRAMES: ReplayFrame[] = [
  { id: 1, timestamp: 1700000000, flow_count: 6, tracker_count: 0, flows: [] },
  { id: 2, timestamp: 1700000005, flow_count: 14, tracker_count: 3, flows: [] },
  { id: 3, timestamp: 1700000010, flow_count: 10, tracker_count: 1, flows: [] },
];

describe('TimelineBar — Recording & SQLite Session Replay Scrubber', () => {
  it('triggers recording start/stop and opens saved SQLite sessions list', () => {
    const onStart = vi.fn();
    const onStop = vi.fn();
    const onLoad = vi.fn();
    const onDelete = vi.fn();

    const { rerender } = render(
      <TimelineBar
        isRecording={false}
        recordingStartedAt={null}
        isReplayMode={false}
        replaySession={null}
        replayFrames={[]}
        replayIndex={0}
        replayPlaying={false}
        replaySpeed={1}
        sessions={SESSIONS}
        onStartRecording={onStart}
        onStopRecording={onStop}
        onLoadSession={onLoad}
        onDeleteSession={onDelete}
        onExitReplay={vi.fn()}
        onSetReplayIndex={vi.fn()}
        onSetReplayPlaying={vi.fn()}
        onSetReplaySpeed={vi.fn()}
      />,
    );

    fireEvent.click(screen.getByRole('button', { name: /Record/i }));
    expect(onStart).toHaveBeenCalledTimes(1);

    // Open sessions popover, inspect SAMPLE badge, and load session
    fireEvent.click(screen.getByRole('button', { name: /Replay \(1\)/i }));
    expect(screen.getByText('Global Traffic Demo')).toBeInTheDocument();
    expect(screen.getByText('SAMPLE')).toBeInTheDocument();

    fireEvent.click(screen.getByTitle('Delete session'));
    expect(onDelete).toHaveBeenCalledWith('sess-demo');

    fireEvent.click(screen.getByText('Global Traffic Demo'));
    expect(onLoad).toHaveBeenCalledWith('sess-demo');

    // Recording active state switches button to stop control
    rerender(
      <TimelineBar
        isRecording={true}
        recordingStartedAt={Date.now() / 1000 - 12}
        isReplayMode={false}
        replaySession={null}
        replayFrames={[]}
        replayIndex={0}
        replayPlaying={false}
        replaySpeed={1}
        sessions={SESSIONS}
        onStartRecording={onStart}
        onStopRecording={onStop}
        onLoadSession={onLoad}
        onDeleteSession={onDelete}
        onExitReplay={vi.fn()}
        onSetReplayIndex={vi.fn()}
        onSetReplayPlaying={vi.fn()}
        onSetReplaySpeed={vi.fn()}
      />,
    );
    fireEvent.click(screen.getByRole('button', { name: /REC /i }));
    expect(onStop).toHaveBeenCalledTimes(1);
  });

  it('controls replay playback, speed cycling, scrubbing, and returning to Live mode', () => {
    const onPlay = vi.fn();
    const onSpeed = vi.fn();
    const onIndex = vi.fn();
    const onExit = vi.fn();

    render(
      <TimelineBar
        isRecording={false}
        recordingStartedAt={null}
        isReplayMode={true}
        replaySession={SESSIONS[0]}
        replayFrames={FRAMES}
        replayIndex={0}
        replayPlaying={false}
        replaySpeed={1}
        sessions={SESSIONS}
        onStartRecording={vi.fn()}
        onStopRecording={vi.fn()}
        onLoadSession={vi.fn()}
        onDeleteSession={vi.fn()}
        onExitReplay={onExit}
        onSetReplayIndex={onIndex}
        onSetReplayPlaying={onPlay}
        onSetReplaySpeed={onSpeed}
      />,
    );

    expect(screen.getByText('(1/3)')).toBeInTheDocument();

    fireEvent.click(screen.getByTitle('Play Replay'));
    expect(onPlay).toHaveBeenCalledWith(true);

    fireEvent.click(screen.getByTitle('Change playback speed'));
    expect(onSpeed).toHaveBeenCalledWith(2);

    const slider = screen.getByRole('slider');
    fireEvent.change(slider, { target: { value: '2' } });
    expect(onIndex).toHaveBeenCalledWith(2);

    fireEvent.click(screen.getByRole('button', { name: /^Live$/i }));
    expect(onExit).toHaveBeenCalledTimes(1);
  });
});
