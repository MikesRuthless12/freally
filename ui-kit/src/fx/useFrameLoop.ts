import { useEffect, useRef } from 'react';

/** True when the OS asks for less motion (Freally already honours this in GenFx). */
export function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches === true;
}

/**
 * requestAnimationFrame loop with the plugin-UI manners built in:
 *  - `dt` in seconds, clamped (a tab that was hidden does not jump),
 *  - stops while the document is hidden (editor minimised / occluded),
 *  - the callback may return `false` to say "nothing is moving": the loop then
 *    idles at ~4 fps instead of 60, which is what keeps 20 plugin instances
 *    from heating a laptop.
 */
export function useFrameLoop(cb: (dt: number, now: number) => boolean | void, deps: unknown[] = []) {
  const saved = useRef(cb);
  saved.current = cb;
  useEffect(() => {
    let raf = 0;
    let timer = 0;
    let last = performance.now();
    const frame = (now: number) => {
      const dt = Math.min(0.1, (now - last) / 1000);
      last = now;
      const busy = saved.current(dt, now) !== false;
      if (document.hidden) return; // resumed by visibilitychange
      if (busy) raf = requestAnimationFrame(frame);
      else timer = window.setTimeout(() => (raf = requestAnimationFrame(frame)), 250);
    };
    const vis = () => {
      if (!document.hidden) {
        last = performance.now();
        cancelAnimationFrame(raf);
        raf = requestAnimationFrame(frame);
      }
    };
    raf = requestAnimationFrame(frame);
    document.addEventListener('visibilitychange', vis);
    return () => {
      cancelAnimationFrame(raf);
      window.clearTimeout(timer);
      document.removeEventListener('visibilitychange', vis);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
}

/** Frame-rate independent exponential smoothing toward a target. */
export function approach(current: number, target: number, dt: number, speed = 12): number {
  return current + (target - current) * (1 - Math.exp(-dt * speed));
}
