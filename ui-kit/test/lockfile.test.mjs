import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';

// Gemini's review, S-6 (2026-12-01): package.json's caret ranges, with no
// lockfile, let each install take whatever the registry had that day. The
// lockfile pins every package; install with `npm ci`.
test('a lockfile pins every dependency package.json names', () => {
  const root = join(import.meta.dirname, '..');
  const lockPath = join(root, 'package-lock.json');
  assert.ok(existsSync(lockPath), 'package-lock.json is committed');
  const lock = JSON.parse(readFileSync(lockPath, 'utf8'));
  const pkg = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));
  for (const name of Object.keys({ ...pkg.dependencies, ...pkg.devDependencies })) {
    assert.match(lock.packages?.[`node_modules/${name}`]?.version ?? '', /^\d+\.\d+\.\d+/, name);
  }
});
