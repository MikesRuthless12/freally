/**
 * The one seam between animated controls and the Rust plugin.
 *
 * Same transport as Freally MIDI Master: a POST to `/__rpc` over the custom
 * protocol the page is served from (a window parented into Ableton never gets
 * a frame tick, so wry's one-way IPC cannot answer — see ipc-plugin.ts).
 *
 * Two directions:
 *  - UI -> host: `begin` / `set` / `end` a parameter gesture. `set` is
 *    coalesced to one call per animation frame, so dragging a knob never floods
 *    the bridge.
 *  - host -> UI: one poll (`ui_frame`) at ~30 Hz returns every parameter the
 *    page cares about plus meters. Automation, presets and audio-reactive
 *    visuals all ride this single request.
 *
 * Outside the plugin (vite dev, Playwright) it runs on a local mock, so every
 * component works in a normal browser.
 */

export type ParamId = string;

export interface ParamState {
  /** Where the knob sits (what the user/automation set), 0..1. */
  value: number;
  /** After host modulation (CLAP), 0..1. Drive glow/heat from this one. */
  modulated: number;
}

export interface UiFrame {
  params: Record<ParamId, ParamState>;
  /** Post-FX meters, 0..1 linear peak. */
  meters: Record<string, number>;
}

let seq = 1;

/** True inside the plugin webview (its adapter injects `sendToPlugin`). */
export function isPlugin(): boolean {
  return typeof window !== 'undefined' && typeof (window as unknown as { sendToPlugin?: unknown }).sendToPlugin === 'function';
}

export async function rpc<T>(command: string, args: unknown = {}): Promise<T> {
  // Not a network call: `/__rpc` is served by the plugin binary itself.
  const res = await fetch('/__rpc', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id: seq++, command, args }),
  });
  const json = (await res.json()) as { ok?: T; error?: string };
  if (json.error !== undefined) throw new Error(json.error);
  return json.ok as T;
}

// ------------------------------------------------------------------ browser mock
const mock = new Map<ParamId, number>();
const t0 = typeof performance !== 'undefined' ? performance.now() : 0;
function mockFrame(ids: Iterable<ParamId>): UiFrame {
  const params: UiFrame['params'] = {};
  for (const id of ids) {
    const v = mock.get(id) ?? 0.5;
    params[id] = { value: v, modulated: v };
  }
  // a believable fake meter so audio-reactive visuals move in the browser
  const s = (performance.now() - t0) / 1000;
  const beat = Math.pow(1 - ((s * 2.2) % 1), 3);
  return { params, meters: { out: 0.25 + 0.6 * beat } };
}

// ------------------------------------------------------------------ UI -> host (coalesced)
const pending = new Map<ParamId, number>();
let flushScheduled = false;
function scheduleFlush() {
  if (flushScheduled) return;
  flushScheduled = true;
  requestAnimationFrame(() => {
    flushScheduled = false;
    for (const [id, value] of pending) void rpc('param_set', { id, value }).catch(() => {});
    pending.clear();
  });
}

export const bridge = {
  begin(id: ParamId) {
    if (isPlugin()) void rpc('param_begin', { id }).catch(() => {});
  },
  set(id: ParamId, value: number) {
    const v = Math.min(1, Math.max(0, value));
    if (!isPlugin()) {
      mock.set(id, v);
      return;
    }
    pending.set(id, v);
    scheduleFlush();
  },
  end(id: ParamId) {
    if (!isPlugin()) return;
    // flush the last value before ending the gesture, so automation records it
    const last = pending.get(id);
    pending.delete(id);
    const finish = () => void rpc('param_end', { id }).catch(() => {});
    if (last === undefined) finish();
    else void rpc('param_set', { id, value: last }).finally(finish);
  },
};

// ------------------------------------------------------------------ host -> UI (one poll)
type Listener = (f: UiFrame) => void;
const listeners = new Map<Listener, Set<ParamId>>();
let polling = false;

function wantedIds(): Set<ParamId> {
  const all = new Set<ParamId>();
  for (const ids of listeners.values()) ids.forEach((i) => all.add(i));
  return all;
}

function startPolling() {
  if (polling) return;
  polling = true;
  let inFlight = false;
  let last = 0;
  const tick = (now: number) => {
    if (listeners.size === 0) {
      polling = false;
      return;
    }
    if (!inFlight && now - last >= 33) {
      last = now;
      inFlight = true;
      const ids = [...wantedIds()];
      const get = isPlugin() ? rpc<UiFrame>('ui_frame', { ids }) : Promise.resolve(mockFrame(ids));
      get
        .then((frame) => listeners.forEach((_, l) => l(frame)))
        .catch(() => {})
        .finally(() => {
          inFlight = false;
        });
    }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

/** Subscribe to host frames for the given params. Returns an unsubscribe. */
export function subscribe(ids: ParamId[], listener: Listener): () => void {
  listeners.set(listener, new Set(ids));
  startPolling();
  return () => {
    listeners.delete(listener);
  };
}
