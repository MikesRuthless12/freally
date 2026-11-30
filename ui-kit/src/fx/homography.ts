/**
 * Map a flat HTML element onto any 4-corner quad in a render - the trick that
 * puts a live LCD, a printed sheet or a draggable dot EXACTLY on a surface
 * Blender rendered in perspective.
 *
 * Blender exports the quad (TL, TR, BR, BL in image pixels); you give the
 * element a plain CSS size (w x h), `position:absolute; left:0; top:0;
 * transform-origin:0 0`, and set `transform: quadTransform(w, h, quad)`.
 */
export type Pt = [number, number];
export type Quad = [Pt, Pt, Pt, Pt];

/** Solve A x = b (Gaussian elimination with partial pivoting). */
function solve(A: number[][], b: number[]): number[] {
  const n = b.length;
  const M = A.map((row, i) => [...row, b[i]]);
  for (let c = 0; c < n; c++) {
    let p = c;
    for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
    [M[c], M[p]] = [M[p], M[c]];
    const d = M[c][c] || 1e-12;
    for (let r = 0; r < n; r++) {
      if (r === c) continue;
      const f = M[r][c] / d;
      for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k];
    }
  }
  return M.map((row, i) => row[n] / (row[i] || 1e-12));
}

/** 3x3 homography (row-major, h33 = 1) taking the 4 `src` points to the 4 `dst` points. */
export function homography(src: Quad, dst: Quad): number[] {
  const A: number[][] = [];
  const b: number[] = [];
  for (let i = 0; i < 4; i++) {
    const [x, y] = src[i];
    const [u, v] = dst[i];
    A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]);
    b.push(u);
    A.push([0, 0, 0, x, y, 1, -v * x, -v * y]);
    b.push(v);
  }
  return [...solve(A, b), 1];
}

/** CSS `matrix3d(...)` that maps a w x h element onto `quad`. */
export function quadTransform(w: number, h: number, quad: Quad): string {
  const H = homography([[0, 0], [w, 0], [w, h], [0, h]], quad);
  // embed the 2D projective map in a 4x4 (column-major for CSS)
  const m = [H[0], H[3], 0, H[6], H[1], H[4], 0, H[7], 0, 0, 1, 0, H[2], H[5], 0, H[8]];
  return `matrix3d(${m.map((v) => +v.toFixed(10)).join(',')})`;
}

/** Inverse: which point of the w x h plane is under image pixel (px, py)? */
export function unproject(w: number, h: number, quad: Quad, px: number, py: number): Pt {
  const H = homography(quad, [[0, 0], [w, 0], [w, h], [0, h]]);
  const d = H[6] * px + H[7] * py + H[8];
  return [(H[0] * px + H[1] * py + H[2]) / d, (H[3] * px + H[4] * py + H[5]) / d];
}

/** Forward: where does plane point (x, y) land in the image? */
export function project(w: number, h: number, quad: Quad, x: number, y: number): Pt {
  const H = homography([[0, 0], [w, 0], [w, h], [0, h]], quad);
  const d = H[6] * x + H[7] * y + H[8];
  return [(H[0] * x + H[1] * y + H[2]) / d, (H[3] * x + H[4] * y + H[5]) / d];
}

export function asQuad(points: number[][]): Quad {
  return points.map((p) => [p[0], p[1]] as Pt) as Quad;
}
