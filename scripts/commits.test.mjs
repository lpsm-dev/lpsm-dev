import test from 'node:test';
import assert from 'node:assert/strict';
import {copyFile, mkdir, mkdtemp, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';

test('count public active repositories only and reject empty samples', async (t) => {
  const directory = await mkdtemp(join(tmpdir(), 'profile-test-'));
  t.after(() => rm(directory, {recursive: true, force: true}));
  await mkdir(join(directory, 'data'));
  await mkdir(join(directory, 'scripts'));
  const code = join(directory, 'scripts', 'commits.mjs');
  await copyFile(new URL('./commits.mjs', import.meta.url), code);
  const original = process.env.GH_TOKEN;
  process.env.GH_TOKEN = 'test';
  t.after(() => {
    if (original === undefined) delete process.env.GH_TOKEN;
    else process.env.GH_TOKEN = original;
  });
  const repo = {owner: {login: 'lpsm-dev'}, name: 'public', private: false};
  const fetch = t.mock.method(globalThis, 'fetch', async (url) => {
    if (url.includes('/users/')) return Response.json([
      repo, {...repo, private: true}, {...repo, archived: true}, {...repo, fork: true},
      {...repo, disabled: true}, {...repo, name: 'second-brain'},
    ]);
    assert.equal(url, 'https://api.github.com/repos/lpsm-dev/public/commits?per_page=100&author=lpsm-dev');
    return Response.json([{commit: {committer: {date: '2026-12-01T15:00:00Z'}}}]);
  });
  await import(pathToFileURL(code));
  assert.equal(fetch.mock.callCount(), 2);
  const data = join(directory, 'data', 'commits.json');
  const before = await readFile(data, 'utf8');
  assert.equal(JSON.parse(before).total, 1);
  fetch.mock.mockImplementation(async () => Response.json([]));
  await assert.rejects(import(pathToFileURL(code) + '?empty'), /No public/);
  assert.equal(await readFile(data, 'utf8'), before);
});
