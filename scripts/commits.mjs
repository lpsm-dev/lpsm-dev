#!/usr/bin/env node
// Buckets my commit timestamps by time of day and writes data/commits.json.
// scripts/render.mjs turns that file into the `$ commits` README section.
// Ported from lpsm-dev/productive-box, which published the same chart to a Gist.
// Run: `GH_TOKEN=... TIMEZONE=America/Sao_Paulo node scripts/commits.mjs`
import {writeFileSync} from 'node:fs';

const root = new URL('..', import.meta.url).pathname;
const token = process.env.GH_TOKEN;
const timezone = process.env.TIMEZONE || 'America/Sao_Paulo';
const BUCKETS = [
  {key: 'morning', range: '6h-12h', from: 6, to: 12},
  {key: 'daytime', range: '12h-18h', from: 12, to: 18},
  {key: 'evening', range: '18h-24h', from: 18, to: 24},
  {key: 'night', range: '0h-6h', from: 0, to: 6},
];

if (!token) {
  console.error('GH_TOKEN is required.');
  process.exit(1);
}

// Count recent public commits by the profile owner on each active default branch.
const owner = 'lpsm-dev';

async function list(path) {
  const res = await fetch('https://api.github.com/' + path, {
    headers: {Authorization: 'Bearer ' + token, Accept: 'application/vnd.github+json'},
    redirect: 'error',
    signal: AbortSignal.timeout(30000),
  });
  if (res.status === 409 && path.includes('/commits?')) return [];
  if (!res.ok) throw new Error('GitHub public activity request failed: HTTP ' + res.status);
  const result = await res.json();
  if (!Array.isArray(result) || result.length > 100) throw new Error('Invalid public activity result');
  return result;
}

async function publicDates() {
  const repos = await list('users/' + owner + '/repos?type=owner&per_page=100');
  if (repos.length === 100) throw new Error('Repository list requires pagination');
  const dates = [];
  for (const repo of repos) {
    if (repo.owner?.login !== owner || repo.private !== false || repo.archived || repo.fork ||
        repo.disabled || repo.name === 'second-brain' || !/^[a-zA-Z0-9_.-]+$/.test(repo.name)) continue;
    const commits = await list('repos/' + owner + '/' + repo.name + '/commits?per_page=100&author=' + owner);
    for (const entry of commits) {
      const date = entry.commit?.committer?.date;
      if (!date || !Number.isFinite(Date.parse(date))) throw new Error('Invalid public commit date');
      dates.push(date);
    }
  }
  if (!dates.length) throw new Error('No public commit timestamps returned');
  return dates;
}

function localHour(committedDate) {
  const time = new Date(committedDate).toLocaleTimeString('en-US', {hour12: false, timeZone: timezone});
  return Number(time.split(':')[0]) % 24;
}

function bucketize(dates) {
  const counts = new Map(BUCKETS.map((bucket) => [bucket.key, 0]));
  for (const date of dates) {
    const hour = localHour(date);
    const bucket = BUCKETS.find((b) => hour >= b.from && hour < b.to);
    if (bucket) counts.set(bucket.key, counts.get(bucket.key) + 1);
  }
  return BUCKETS.map(({key, range}) => ({key, range, commits: counts.get(key)}));
}

const dates = await publicDates();
const buckets = bucketize(dates);
const commits = {
  timezone,
  sample: 'public-default-branches',
  generated: new Date().toISOString().slice(0, 10),
  total: dates.length,
  buckets,
};

writeFileSync(root + 'data/commits.json', JSON.stringify(commits, null, 2) + '\n');
console.log(`wrote data/commits.json: ${dates.length} commits across ${buckets.length} buckets`);
