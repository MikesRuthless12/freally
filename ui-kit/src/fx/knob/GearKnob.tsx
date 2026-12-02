import { useRef, type CSSProperties } from 'react';
import { useParam } from '../useParam';
import { useKnobDrag } from '../useKnobDrag';
import { useFrameLoop, approach } from '../useFrameLoop';
import { accentColor, cssUrl } from './knobStyle';

/** gear_knob.json, written by gear_knob.py. */
export interface GearKnobMeta {
  frames: number;
  cols: number;
  rows: number;
  framePx: number;
  periodDeg: number;
  stepDeg: number;
  accent: string;
  files: { atlas: string; pointer: string; shadow: string };
}

export interface GearKnobProps {
  paramId: string;
  meta: GearKnobMeta;
  assetsBase: string;
  size?: number;
  label?: string;
  leftLabel?: string;
  rightLabel?: string;
  defaultValue?: number;
  /** Knob sweep: start angle (deg, 0 = 12 o'clock, clockwise) and total sweep. */
  startDeg?: number;
  sweepDeg?: number;
  /** Screenshot hook. */
  freeze?: number;
}

const abs: CSSProperties = { position: 'absolute', left: 0, top: 0 };

/**
 * The Vanish-style machined gear knob.
 *
 * Lighting never rotates with the knob - that is what makes a rendered knob look
 * real. The rim repeats every `periodDeg`, so the 16 frames of ONE period are
 * every angle it can show: we pick the frame for (angle mod period). The round,
 * radially-brushed cap and ring look the same at any angle; only the pointer is
 * rotated in CSS.
 */
export function GearKnob({ paramId, meta, assetsBase, size = 260, label = 'WASH AMOUNT', leftLabel = 'DRY', rightLabel = 'WASH', defaultValue = 0.5, startDeg = -135, sweepDeg = 270, freeze }: GearKnobProps) {
  const param = useParam(paramId, defaultValue);
  const hit = useRef<HTMLDivElement>(null);
  const body = useRef<HTMLDivElement>(null);
  const pointer = useRef<HTMLImageElement>(null);
  const arcFill = useRef<SVGPathElement>(null);
  const readout = useRef<HTMLDivElement>(null);
  const shown = useRef(defaultValue);
  useKnobDrag(hit, param, { defaultValue });

  const box = size * 1.5; // room for the value arc and labels
  const r = size * 0.62; // arc radius
  const cx = box / 2;
  const cy = box / 2;
  const polar = (deg: number) => [cx + r * Math.sin((deg * Math.PI) / 180), cy - r * Math.cos((deg * Math.PI) / 180)];
  const arcPath = (a0: number, a1: number) => {
    const [x0, y0] = polar(a0);
    const [x1, y1] = polar(a1);
    return `M ${x0} ${y0} A ${r} ${r} 0 ${a1 - a0 > 180 ? 1 : 0} 1 ${x1} ${y1}`;
  };

  useFrameLoop((dt) => {
    const target = freeze ?? param.value.current;
    shown.current = freeze ?? approach(shown.current, target, dt, 20);
    const v = shown.current;
    const angle = startDeg + v * sweepDeg; // where the pointer points
    const period = meta.periodDeg;
    // the render's pointer sits at 12 o'clock, so the pointer image rotates by `angle`;
    // the body turns by the same amount - and its look repeats every `period` degrees
    const k = Math.round((((angle % period) + period) % period) / meta.stepDeg) % meta.frames;
    if (body.current) body.current.style.backgroundPosition = `${-(k % meta.cols) * size}px ${-Math.floor(k / meta.cols) * size}px`;
    if (pointer.current) pointer.current.style.transform = `rotate(${angle}deg)`;
    if (arcFill.current) arcFill.current.setAttribute('d', v > 0.002 ? arcPath(startDeg, angle) : '');
    if (readout.current) readout.current.textContent = String(Math.round(v * 100));
    return Math.abs(shown.current - target) > 0.0005;
  });

  const offset = (box - size) / 2;
  return (
    <div style={{ position: 'relative', width: box, height: box + size * 0.35 }} data-testid="gear-knob">
      <svg width={box} height={box} style={abs}>
        <path d={arcPath(startDeg, startDeg + sweepDeg)} stroke="rgba(0,0,0,0.25)" strokeWidth={size * 0.05} fill="none" strokeLinecap="round" />
        <path ref={arcFill} stroke="#0b0c0e" strokeWidth={size * 0.05} fill="none" strokeLinecap="round" />
        <text x={polar(startDeg - 8)[0]} y={polar(startDeg - 8)[1] + size * 0.1} fontSize={size * 0.065} fontWeight={800} textAnchor="middle" fill="#0b0c0e">{leftLabel}</text>
        <text x={polar(startDeg + sweepDeg + 8)[0]} y={polar(startDeg + sweepDeg + 8)[1] + size * 0.1} fontSize={size * 0.065} fontWeight={800} textAnchor="middle" fill="#0b0c0e">{rightLabel}</text>
      </svg>
      <div ref={hit} tabIndex={0} role="slider" aria-label={label} style={{ position: 'absolute', left: offset, top: offset, width: size, height: size, cursor: 'ns-resize', touchAction: 'none', borderRadius: '50%' }}>
        <img src={`${assetsBase}/${meta.files.shadow}`} alt="" draggable={false} style={{ ...abs, width: size, height: size, pointerEvents: 'none', opacity: 0.8, WebkitMaskImage: 'radial-gradient(circle at 50% 50%, #000 52%, transparent 70%)', maskImage: 'radial-gradient(circle at 50% 50%, #000 52%, transparent 70%)' }} />
        <div ref={body} style={{ ...abs, width: size, height: size, backgroundImage: cssUrl(`${assetsBase}/${meta.files.atlas}`), backgroundSize: `${meta.cols * size}px ${meta.rows * size}px`, pointerEvents: 'none' }} />
        <img ref={pointer} src={`${assetsBase}/${meta.files.pointer}`} alt="" draggable={false} style={{ ...abs, width: size, height: size, pointerEvents: 'none', filter: `drop-shadow(0 0 ${size * 0.02}px ${accentColor(meta.accent)})` }} />
      </div>
      <div style={{ position: 'absolute', left: 0, width: box, top: box - size * 0.05, textAlign: 'center', color: '#0b0c0e', fontFamily: "'Noto Sans', system-ui, sans-serif" }}>
        <div ref={readout} style={{ fontSize: size * 0.16, fontWeight: 900, lineHeight: 1 }}>50</div>
        <div style={{ fontSize: size * 0.055, fontWeight: 800, letterSpacing: size * 0.01 }}>{label}</div>
      </div>
    </div>
  );
}
