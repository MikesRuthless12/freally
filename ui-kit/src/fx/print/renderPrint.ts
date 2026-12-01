import { type Clip, type MidiClip, type AudioClip, clipBeats, pitchRange, dataLines, noteName } from './clip';
import { drawDotText, dotTextWidth } from './dotFont';

/**
 * Prints a REAL clip onto paper:
 *  - 'dotmatrix': impact-printer look (a MIDI printer's paper) -
 *    every note is a run of ink dots, tractor-feed holes down both edges,
 *    "DRAG MIDI" at the foot.
 *  - 'laser': a photocopier/laser page - crisp toner, grid, velocity lane,
 *    the clip's data printed like a receipt.
 * Notes come from the MIDI itself; waveforms from the audio's own peaks.
 */
export type PrintStyle = 'dotmatrix' | 'laser';

export interface PrintOptions {
  style: PrintStyle;
  ink?: string;
  paper?: string;
  title?: string;
  subtitle?: string;
  footer?: string;
  data?: boolean;
  holes?: boolean;
  seed?: number;
}

function rng(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function paperGrain(ctx: CanvasRenderingContext2D, w: number, h: number, rand: () => number) {
  const tile = document.createElement('canvas');
  tile.width = tile.height = 96;
  const t = tile.getContext('2d')!;
  const img = t.createImageData(96, 96);
  for (let i = 0; i < img.data.length; i += 4) {
    const v = 120 + rand() * 60;
    img.data[i] = img.data[i + 1] = img.data[i + 2] = v;
    img.data[i + 3] = rand() * 22;
  }
  t.putImageData(img, 0, 0);
  ctx.save();
  ctx.fillStyle = ctx.createPattern(tile, 'repeat')!;
  ctx.fillRect(0, 0, w, h);
  ctx.restore();
}

export function renderPrint(canvas: HTMLCanvasElement, clip: Clip, o: PrintOptions) {
  const ctx = canvas.getContext('2d')!;
  const W = canvas.width;
  const H = canvas.height;
  const rand = rng(o.seed ?? 7);
  const dotm = o.style === 'dotmatrix';
  const ink = o.ink ?? (dotm ? '#3a3796' : '#16171b');
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = o.paper ?? (dotm ? '#eceef3' : '#f5f5f1');
  ctx.fillRect(0, 0, W, H);
  paperGrain(ctx, W, H, rand);

  // ---- margins: tractor-feed holes + perforation (continuous-form paper)
  const holes = o.holes ?? dotm;
  const margin = holes ? W * 0.05 : W * 0.035;
  if (holes) {
    const r = W * 0.0055;
    ctx.fillStyle = 'rgba(40,44,60,0.30)';
    for (let y = r * 3; y < H - r; y += W * 0.03) {
      for (const x of [W * 0.022, W - W * 0.022]) {
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    ctx.fillStyle = 'rgba(40,44,60,0.18)';
    for (let y = 0; y < H; y += W * 0.008) {
      ctx.fillRect(W * 0.042, y, W * 0.0012, W * 0.004);
      ctx.fillRect(W - W * 0.043, y, W * 0.0012, W * 0.004);
    }
  }

  // ---- header / data / footer layout
  const unit = W / 400; // one "print dot" at this paper width
  let top = W * 0.03;
  ctx.fillStyle = ink;
  if (o.title) {
    drawDotText(ctx, o.title, margin + unit * 4, top, { dot: unit * 1.2, gap: unit * 0.35, round: dotm, jitter: dotm ? unit * 0.15 : 0 }, rand);
    top += unit * 1.55 * 7 + unit * 3;
    if (o.subtitle) {
      ctx.globalAlpha = 0.75;
      drawDotText(ctx, o.subtitle, margin + unit * 4, top, { dot: unit * 0.6, gap: unit * 0.2, round: dotm }, rand);
      ctx.globalAlpha = 1;
      top += unit * 0.8 * 7 + unit * 3;
    }
    if (!dotm) ctx.fillRect(margin, top, W - 2 * margin, unit * 0.5);
    top += unit * 4;
  }
  const lines = o.data ? dataLines(clip) : [];
  const lineH = unit * 0.8 * 7 + unit * 2.2;
  const footerH = o.footer ? unit * 12 : unit * 3;
  const dataH = lines.length ? Math.ceil(lines.length / 2) * lineH + unit * 5 : 0;
  const plot = { x0: margin + unit * 6, x1: W - margin - unit * 4, y0: top + unit * 6, y1: H - footerH - dataH - unit * 4 };

  if (clip.kind === 'midi') drawNotes(ctx, clip, plot, dotm, ink, unit, rand);
  else drawWave(ctx, clip, plot, dotm, ink, unit, rand);

  if (lines.length) {
    const y = plot.y1 + unit * 6;
    ctx.fillStyle = ink;
    if (!dotm) ctx.fillRect(margin, y - unit * 3, W - 2 * margin, unit * 0.4);
    ctx.globalAlpha = 0.85;
    lines.forEach((line, i) => {
      drawDotText(ctx, line, margin + unit * 4 + (i % 2) * (W / 2 - margin), y + Math.floor(i / 2) * lineH, { dot: unit * 0.6, gap: unit * 0.2, round: dotm }, rand);
    });
    ctx.globalAlpha = 1;
  }
  if (o.footer) {
    const s = { dot: unit * 0.95, gap: unit * 0.3, round: dotm };
    ctx.fillStyle = ink;
    drawDotText(ctx, o.footer, (W - dotTextWidth(o.footer, s)) / 2, H - footerH + unit * 2.5, s, rand);
  }

  if (!dotm) {
    // fused toner: faint speckle, the tell of a real copy
    ctx.fillStyle = 'rgba(20,20,24,0.5)';
    for (let i = 0; i < (W * H) / 9000; i++) ctx.fillRect(rand() * W, rand() * H, unit * 0.35, unit * 0.35);
  }
}

type Plot = { x0: number; x1: number; y0: number; y1: number };

function inkDot(ctx: CanvasRenderingContext2D, x: number, y: number, r: number, rand: () => number) {
  ctx.globalAlpha = 0.72 + rand() * 0.28;
  ctx.beginPath();
  ctx.arc(x + (rand() - 0.5) * r * 0.35, y + (rand() - 0.5) * r * 0.35, r, 0, Math.PI * 2);
  ctx.fill();
}

function drawNotes(ctx: CanvasRenderingContext2D, clip: MidiClip, p: Plot, dotm: boolean, ink: string, unit: number, rand: () => number) {
  const beats = clipBeats(clip);
  const [lo, hi] = pitchRange(clip);
  const rows = hi - lo + 1;
  const vel = dotm ? 0 : unit * 22;             // laser pages get a velocity lane
  const y1 = p.y1 - vel;
  const rowH = (y1 - p.y0) / rows;
  const X = (b: number) => p.x0 + ((p.x1 - p.x0) * b) / beats;
  const Y = (pitch: number) => y1 - (pitch - lo + 0.5) * rowH;
  ctx.fillStyle = ink;
  if (!dotm) {
    for (let b = 0; b <= beats; b++) {
      const bar = b % clip.beatsPerBar === 0;
      ctx.globalAlpha = bar ? 0.5 : 0.14;
      ctx.fillRect(X(b) - (bar ? unit * 0.35 : unit * 0.15), p.y0, bar ? unit * 0.7 : unit * 0.3, p.y1 - p.y0);
      if (bar && b < beats) {
        ctx.globalAlpha = 0.8;
        drawDotText(ctx, String(b / clip.beatsPerBar + 1), X(b) + unit * 1.5, p.y0 - unit * 7, { dot: unit * 0.6, gap: unit * 0.2 });
      }
    }
    for (let pitch = lo; pitch <= hi; pitch++) {
      if (pitch % 12 === 0) {
        ctx.globalAlpha = 0.35;
        ctx.fillRect(p.x0, Y(pitch) + rowH / 2, p.x1 - p.x0, unit * 0.2);
        ctx.globalAlpha = 0.7;
        drawDotText(ctx, noteName(pitch), p.x0 - unit * 14, Y(pitch) - unit * 1.5, { dot: unit * 0.45, gap: unit * 0.15 });
      }
      if ([1, 3, 6, 8, 10].includes(pitch % 12)) {
        ctx.globalAlpha = 0.05;
        ctx.fillRect(p.x0, Y(pitch) - rowH / 2, p.x1 - p.x0, rowH);
      }
    }
    ctx.globalAlpha = 1;
  } else {
    // bar numbers along the top, like a dot-matrix printout's grid
    ctx.globalAlpha = 0.55;
    for (let b = 0; b < beats; b += clip.beatsPerBar) {
      drawDotText(ctx, String(b / clip.beatsPerBar + 1), X(b) + unit, p.y0 - unit * 6, { dot: unit * 0.55, gap: unit * 0.2, round: true }, rand);
    }
    ctx.globalAlpha = 1;
  }
  const noteH = Math.max(unit * 0.9, Math.min(rowH * 0.62, unit * 2.4));
  for (const n of clip.notes) {
    const xa = X(n.start);
    const xb = X(n.start + n.len);
    const y = Y(n.pitch);
    if (dotm) {
      const r = Math.max(unit * 0.8, noteH * 0.5);
      const step = r * 1.55;
      if (xb - xa < step * 2) inkDot(ctx, xa + r, y, r * 1.1, rand);          // short note = one dot
      else for (let x = xa + r; x <= xb - r; x += step) inkDot(ctx, x, y, r, rand);
    } else {
      ctx.globalAlpha = 0.45 + (0.55 * n.vel) / 127;
      ctx.fillRect(xa + unit * 0.2, y - noteH / 2, Math.max(unit, xb - xa - unit * 0.4), noteH);
      // velocity stalk
      const vh = ((vel - unit * 4) * n.vel) / 127;
      ctx.globalAlpha = 0.9;
      ctx.fillRect(xa, p.y1 - vh, unit * 0.5, vh);
      ctx.fillRect(xa - unit * 0.6, p.y1 - vh - unit * 0.6, unit * 1.7, unit * 1.2);
    }
  }
  ctx.globalAlpha = 1;
  if (!dotm) {
    ctx.fillRect(p.x0, y1, p.x1 - p.x0, unit * 0.5);
    ctx.fillRect(p.x0, p.y1, p.x1 - p.x0, unit * 0.4);
    drawDotText(ctx, 'VEL', p.x0 - unit * 14, p.y1 - unit * 12, { dot: unit * 0.45, gap: unit * 0.15 });
  }
}

function drawWave(ctx: CanvasRenderingContext2D, clip: AudioClip, p: Plot, dotm: boolean, ink: string, unit: number, rand: () => number) {
  const cols = clip.min.length;
  const mid = (p.y0 + p.y1) / 2;
  const half = ((p.y1 - p.y0) / 2) * 0.94;
  let peak = 1e-6;
  for (let i = 0; i < cols; i++) peak = Math.max(peak, Math.abs(clip.max[i]), Math.abs(clip.min[i]));
  ctx.fillStyle = ink;
  const at = (x: number) => Math.min(cols - 1, Math.max(0, Math.floor(((x - p.x0) / (p.x1 - p.x0)) * cols)));
  if (clip.bpm) {
    const bars = clip.seconds / ((4 * 60) / clip.bpm);
    for (let b = 0; b <= bars; b++) {
      const x = p.x0 + ((p.x1 - p.x0) * b) / bars;
      ctx.globalAlpha = dotm ? 0.25 : 0.2;
      ctx.fillRect(x, p.y0, unit * 0.25, p.y1 - p.y0);
      if (b < bars) {
        ctx.globalAlpha = 0.7;
        drawDotText(ctx, String(b + 1), x + unit, p.y0 - unit * 6, { dot: unit * 0.55, gap: unit * 0.2, round: dotm }, rand);
      }
    }
    ctx.globalAlpha = 1;
  }
  if (dotm) {
    const r = unit * 0.55;
    const step = r * 2.1;
    for (let x = p.x0; x <= p.x1; x += step) {
      const c = at(x);
      const top = mid - (clip.max[c] / peak) * half;
      const bot = mid - (clip.min[c] / peak) * half;
      const rr = (clip.rms[c] / peak) * half;
      for (let y = top; y <= bot; y += step) inkDot(ctx, x, y, Math.abs(y - mid) <= rr ? r * 1.15 : r * 0.8, rand);
    }
  } else {
    ctx.globalAlpha = 0.4;
    ctx.fillRect(p.x0, mid - unit * 0.15, p.x1 - p.x0, unit * 0.3);
    for (let x = p.x0; x < p.x1; x += 1) {
      const c = at(x);
      ctx.globalAlpha = 0.55;
      const top = mid - (clip.max[c] / peak) * half;
      ctx.fillRect(x, top, 1, mid - (clip.min[c] / peak) * half - top + 1);
      ctx.globalAlpha = 0.95;
      const rr = (clip.rms[c] / peak) * half;
      ctx.fillRect(x, mid - rr, 1, rr * 2 + 1);
    }
  }
  ctx.globalAlpha = 1;
}
