import { useEffect, useRef } from 'react';
import { VERT, FRAG_PROCEDURAL, FRAG_TEXTURED } from './orbShaders';
import { useParam } from '../useParam';
import { useKnobDrag } from '../useKnobDrag';
import { useFrameLoop, approach, prefersReducedMotion } from '../useFrameLoop';

export interface HeatOrbProps {
  /** Host parameter this orb controls (e.g. "chaos"). */
  paramId: string;
  /** CSS size (square). */
  size?: number;
  /** 'procedural' needs no assets; 'textured' uses the three Blender passes. */
  mode?: 'procedural' | 'textured';
  /** Folder holding orb_color.png, orb_data.png, bezel.png (textured mode). */
  assetsBase?: string;
  /** 0 = fire, 1 = Freally lime/cyan plasma. */
  palette?: number;
  defaultValue?: number;
  /** Screenshot hook: pin heat/value and time. */
  freeze?: { value: number; time: number };
}

function compile(gl: WebGL2RenderingContext, type: number, src: string) {
  const s = gl.createShader(type)!;
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) ?? 'shader error');
  return s;
}

function loadTexture(gl: WebGL2RenderingContext, url: string, unit: number, raw: boolean): Promise<void> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      const t = gl.createTexture();
      gl.activeTexture(gl.TEXTURE0 + unit);
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
      gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, raw ? gl.NONE : gl.BROWSER_DEFAULT_WEBGL);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      resolve();
    };
    img.onerror = reject;
    img.src = url;
  });
}

/**
 * The Scorch-style "chaos" orb: drag it like a knob, it heats up from charred
 * rock to molten core, the arc fills, it flickers and breathes with the audio.
 * One canvas, one draw call per frame.
 */
export function HeatOrb({ paramId, size = 420, mode = 'procedural', assetsBase = '', palette = 0, defaultValue = 0.25, freeze }: HeatOrbProps) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const param = useParam(paramId, defaultValue);
  const gl = useRef<{ ctx: WebGL2RenderingContext; u: Record<string, WebGLUniformLocation | null>; ready: boolean } | null>(null);
  const heat = useRef(defaultValue);
  const shown = useRef(defaultValue);
  const reduced = useRef(prefersReducedMotion());
  useKnobDrag(canvas, param, { defaultValue, pixelsForFullRange: size * 0.9 });

  useEffect(() => {
    const c = canvas.current!;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    c.width = Math.round(size * dpr);
    c.height = Math.round(size * dpr);
    const ctx = c.getContext('webgl2', { premultipliedAlpha: true, alpha: true, antialias: false });
    if (!ctx) return; // no WebGL2: the parent can show a static fallback image
    const prog = ctx.createProgram()!;
    ctx.attachShader(prog, compile(ctx, ctx.VERTEX_SHADER, VERT));
    ctx.attachShader(prog, compile(ctx, ctx.FRAGMENT_SHADER, mode === 'textured' ? FRAG_TEXTURED : FRAG_PROCEDURAL));
    ctx.linkProgram(prog);
    if (!ctx.getProgramParameter(prog, ctx.LINK_STATUS)) throw new Error(ctx.getProgramInfoLog(prog) ?? 'link error');
    ctx.useProgram(prog);
    const buf = ctx.createBuffer();
    ctx.bindBuffer(ctx.ARRAY_BUFFER, buf);
    ctx.bufferData(ctx.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), ctx.STATIC_DRAW); // one big triangle
    const loc = ctx.getAttribLocation(prog, 'aPos');
    ctx.enableVertexAttribArray(loc);
    ctx.vertexAttribPointer(loc, 2, ctx.FLOAT, false, 0, 0);
    const u: Record<string, WebGLUniformLocation | null> = {};
    for (const n of ['uRes', 'uTime', 'uHeat', 'uValue', 'uLevel', 'uPalette', 'uColor', 'uData', 'uBezel']) u[n] = ctx.getUniformLocation(prog, n);
    gl.current = { ctx, u, ready: mode !== 'textured' };
    if (mode === 'textured') {
      ctx.uniform1i(u.uColor, 0);
      ctx.uniform1i(u.uData, 1);
      ctx.uniform1i(u.uBezel, 2);
      Promise.all([
        loadTexture(ctx, `${assetsBase}/orb_color.png`, 0, false),
        loadTexture(ctx, `${assetsBase}/orb_data.png`, 1, true), // data: never colour-convert
        loadTexture(ctx, `${assetsBase}/bezel.png`, 2, false),
      ]).then(() => gl.current && (gl.current.ready = true));
    }
    const lost = (e: Event) => e.preventDefault(); // allow restore instead of a dead canvas
    c.addEventListener('webglcontextlost', lost);
    return () => {
      c.removeEventListener('webglcontextlost', lost);
      ctx.getExtension('WEBGL_lose_context')?.loseContext();
      gl.current = null;
    };
  }, [size, mode, assetsBase]);

  useFrameLoop((dt, now) => {
    const g = gl.current;
    if (!g || !g.ready) return true;
    const target = freeze ? freeze.value : param.modulated.current;
    shown.current = freeze ? freeze.value : approach(shown.current, param.value.current, dt, 18);
    heat.current = freeze ? freeze.value : approach(heat.current, target, dt, 5); // heat lags a little: it is "thermal"
    const { ctx, u } = g;
    ctx.viewport(0, 0, ctx.drawingBufferWidth, ctx.drawingBufferHeight);
    ctx.uniform2f(u.uRes, ctx.drawingBufferWidth, ctx.drawingBufferHeight);
    ctx.uniform1f(u.uTime, freeze ? freeze.time : reduced.current ? 0 : now / 1000);
    ctx.uniform1f(u.uHeat, heat.current);
    ctx.uniform1f(u.uValue, shown.current);
    ctx.uniform1f(u.uLevel, freeze ? 0.3 : param.meter.current);
    ctx.uniform1f(u.uPalette, palette);
    ctx.drawArrays(ctx.TRIANGLES, 0, 3);
    return !reduced.current || Math.abs(heat.current - target) > 0.001; // idle when still (reduced motion)
  });

  return (
    <canvas
      ref={canvas}
      tabIndex={0}
      role="slider"
      aria-label="Chaos"
      aria-valuemin={0}
      aria-valuemax={100}
      style={{ width: size, height: size, cursor: 'ns-resize', touchAction: 'none', display: 'block' }}
      data-testid="heat-orb"
    />
  );
}
