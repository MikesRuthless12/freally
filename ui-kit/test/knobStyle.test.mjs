// Gemini's review, S-5 (2026-12-01): GearKnob put its atlas path into an
// unquoted CSS url() and its accent straight into drop-shadow(). A path with a
// space or a bracket broke the image; a crafted one, or an accent like
// "red) url(https://elsewhere/x)", could close the function and load
// something else.
//
// Run: node --test test/   (npm test; Node strips the module's types itself)

import { test } from "node:test";
import assert from "node:assert/strict";

import { accentColor, cssUrl } from "../src/fx/knob/knobStyle.ts";

test("a url is quoted, so spaces and brackets stay in the path", () => {
  assert.equal(cssUrl("/assets/gear knob (1)/atlas.webp"), 'url("/assets/gear knob (1)/atlas.webp")');
});

test("a url cannot close its quotes or its function", () => {
  const css = cssUrl('x.webp") , url("https://elsewhere.example/y');
  // The whole path inside one pair of quotes: with its escapes set aside,
  // no bare quote is left to end the string (text like "url(" inside a
  // quoted string is only text).
  assert.ok(css.startsWith('url("') && css.endsWith('")'));
  const inside = css.slice(5, -2).replace(/\\./g, "");
  assert.ok(!inside.includes('"'), "no unescaped quote inside");
});

test("a backslash or a line break in a path is escaped", () => {
  assert.equal(cssUrl("a\\b"), 'url("a\\\\b")');
  assert.equal(cssUrl("a\nb"), 'url("a\\a b")');
});

test("an accent is a hex colour or nothing", () => {
  for (const good of ["#fff", "#ffcc00", "#ffcc0080", "#ABCD"]) {
    assert.equal(accentColor(good), good);
  }
  for (const bad of ["red) url(https://elsewhere.example/x)", "#ffcc00; color: red", "", "#12", "rgb(1,2,3)"]) {
    assert.equal(accentColor(bad), "transparent", bad);
  }
});
