// CSS values built from a knob's metadata, made safe to put in a style.
//
// GearKnob put its atlas path into an unquoted url() and its accent straight
// into drop-shadow(). A path with a space or a bracket broke the image, and
// a crafted path or accent ("red) url(https://elsewhere/x)") could close the
// function and load something else (Gemini's review, S-5).

/** `url("…")` for `path`, quoted, with `\`, `"` and line breaks escaped, so
 *  the path can neither break the value nor end it early. */
export function cssUrl(path: string): string {
  const escaped = path.replace(/[\\"\n\r\f]/g, (c) =>
    c === "\\" || c === '"' ? `\\${c}` : `\\${c.charCodeAt(0).toString(16)} `,
  );
  return `url("${escaped}")`;
}

const HEX_COLOR = /^#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$/i;

/** The accent when it is a `#hex` colour (3, 4, 6 or 8 digits); otherwise
 *  `transparent`, so the glow is simply absent. */
export function accentColor(accent: string): string {
  return HEX_COLOR.test(accent) ? accent : "transparent";
}
