// node tests/stats.test.mjs — visit counting against a real SQLite database
// standing in for D1 (same SQL engine).
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import * as stats from '../functions/_lib/stats.js';
import { onRequestPost } from '../functions/api/e.js';

class FakeD1 {
  constructor() { this.db = new DatabaseSync(':memory:'); }
  prepare(sql) {
    const db = this.db;
    const make = (args) => ({
      bind: (...a) => make(a),
      first: async () => db.prepare(sql).get(...args) ?? null,
      run: async () => { db.prepare(sql).run(...args); return { success: true }; },
      all: async () => ({ results: db.prepare(sql).all(...args) }),
    });
    return make([]);
  }
  async batch(list) { const out = []; for (const s of list) out.push(await s.run()); return out; }
  rows(sql, ...args) { return this.db.prepare(sql).all(...args); }
}

const SAFARI = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15';
const EDGE = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0';
const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1';
const ANDROID = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36';
const GOOGLEBOT = 'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)';

function req(path, { ua = SAFARI, ip = '203.0.113.7', country = 'US', method = 'GET', body, headers = {}, host = 'getfastnet.com' } = {}) {
  const r = new Request(`https://${host}${path}`, {
    method, body, headers: { 'user-agent': ua, 'cf-connecting-ip': ip, ...headers },
  });
  Object.defineProperty(r, 'cf', { value: { country } });
  return r;
}

// --- reading the browser's name
assert.deepEqual(stats.classify(SAFARI), { device: 'desktop', os: 'macOS', browser: 'Safari' });
assert.deepEqual(stats.classify(SAFARI, true), { device: 'tablet', os: 'iPadOS', browser: 'Safari' }, 'an iPad calls itself a Mac');
assert.deepEqual(stats.classify(EDGE), { device: 'desktop', os: 'Windows', browser: 'Edge' });
assert.deepEqual(stats.classify(IPHONE), { device: 'phone', os: 'iOS', browser: 'Safari' });
assert.deepEqual(stats.classify(ANDROID), { device: 'phone', os: 'Android', browser: 'Chrome' });
assert.ok(stats.isBot(GOOGLEBOT) && stats.isBot('curl/8.7.1') && stats.isBot(''));
assert.ok(!stats.isBot(SAFARI) && !stats.isBot(EDGE) && !stats.isBot(IPHONE) && !stats.isBot(ANDROID));

// --- what the server sees by itself
assert.deepEqual(stats.serverEvent(req('/downloads/FastNet.pkg')), { kind: 'download', path: '/downloads/FastNet.pkg', target: 'FastNet.pkg' });
assert.equal(stats.serverEvent(req('/downloads/FastNet.pkg', { headers: { range: 'bytes=1048576-' } })), null, 'a later chunk is not another download');
assert.ok(stats.serverEvent(req('/downloads/FastNet.pkg', { headers: { range: 'bytes=0-' } })));
assert.equal(stats.serverEvent(req('/downloads/FastNet.pkg', { method: 'HEAD' })), null);
assert.equal(stats.serverEvent(req('/')), null, 'page views come from the page, not the server');
assert.equal(stats.serverEvent(req('/buy?client_reference_id=linkedin__home')).target, 'site');
assert.equal(stats.serverEvent(req('/buy?client_reference_id=app_trial')).target, 'app-mac');
assert.equal(stats.serverEvent(req('/buy?client_reference_id=app_win_trial')).target, 'app-windows');
assert.equal(stats.serverEvent(req('/buy?client_reference_id=app_')).target, 'site', 'a bare app_ is a scanner, not the Mac app');
assert.equal(stats.serverEvent(req('/buy?client_reference_id=app_win_')).target, 'site', 'a bare app_win_ is a scanner, not the Windows app');
assert.equal(stats.serverEvent(req('/buy?client_reference_id=app_win')).target, 'site', 'nor is app_win');
assert.equal(stats.serverEvent(req('/buy?client_reference_id=app_trial_low')).target, 'app-mac');
assert.equal(stats.serverEvent(req('/buy?client_reference_id=app_win_trial_low')).target, 'app-windows');

// --- recording
const env = { STATS: new FakeD1() };
const day1 = new Date('2026-12-01T10:00:00Z');

// The first event makes the tables.
assert.equal(await stats.record(env, req('/'), { kind: 'view', path: '/', source: 'direct', landing: 'home' }, day1), true);
let rows = env.STATS.rows('SELECT * FROM events');
assert.equal(rows.length, 1);
assert.deepEqual(
  { ...rows[0], visitor: undefined },
  { ts: 1796119200, kind: 'view', path: '/', target: '', country: 'US', device: 'desktop', os: 'macOS', browser: 'Safari', source: 'direct', landing: 'home', visitor: undefined },
);
assert.match(rows[0].visitor, /^[0-9a-f]{16}$/);
assert.ok(!JSON.stringify(rows).includes('203.0.113.7'), 'the IP address is not stored');
assert.ok(!JSON.stringify(rows).includes('Mozilla'), 'the full browser name is not stored');

// Same person, same day: same hash. Another address: another hash.
await stats.record(env, req('/buy?client_reference_id=direct__home'), stats.serverEvent(req('/buy?client_reference_id=direct__home')), day1);
await stats.record(env, req('/', { ip: '198.51.100.9', ua: EDGE, country: 'DE' }), { kind: 'view', path: '/windows' }, day1);
rows = env.STATS.rows('SELECT kind, visitor, country FROM events ORDER BY rowid');
assert.equal(rows[0].visitor, rows[1].visitor);
assert.notEqual(rows[0].visitor, rows[2].visitor);
assert.equal(rows[2].country, 'DE');

// Next day: a new random value, so the same person gets a new hash, and
// yesterday's value is erased (old hashes can no longer be recomputed).
const day2 = new Date('2026-12-02T10:00:00Z');
await stats.record(env, req('/'), { kind: 'view', path: '/' }, day2);
rows = env.STATS.rows('SELECT visitor FROM events ORDER BY rowid');
assert.notEqual(rows[3].visitor, rows[0].visitor);
const days = env.STATS.rows('SELECT * FROM days ORDER BY day');
assert.deepEqual(days.map((d) => [d.day, d.salt === '', d.n]), [['2026-12-01', true, 3], ['2026-12-02', false, 1]]);

// Bots, preview hosts, unknown kinds and a missing database record nothing.
const before = env.STATS.rows('SELECT COUNT(*) c FROM events')[0].c;
assert.equal(await stats.record(env, req('/', { ua: GOOGLEBOT }), { kind: 'view', path: '/' }, day2), false);
assert.equal(await stats.record(env, req('/', { host: 'abc.fastnet-site.pages.dev' }), { kind: 'view', path: '/' }, day2), false);
assert.equal(await stats.record(env, req('/'), { kind: 'paid', path: '/' }, day2), false);
assert.equal(await stats.record({}, req('/'), { kind: 'view', path: '/' }, day2), false);
assert.equal(env.STATS.rows('SELECT COUNT(*) c FROM events')[0].c, before);

// Odd input is cleaned and clipped, not stored as sent.
await stats.record(env, req('/'), { kind: 'click', path: '/x"<script>', target: 'mac', source: 'a b\'c;--', landing: 'x'.repeat(99) }, day2);
const odd = env.STATS.rows('SELECT * FROM events ORDER BY rowid DESC LIMIT 1')[0];
assert.equal(odd.path, '/x__script_');
assert.equal(odd.source, 'a_b_c_--');
assert.equal(odd.landing.length, 40);

// The daily cap stops a flood.
env.STATS.db.prepare('UPDATE days SET n = ? WHERE day = ?').run(stats.DAILY_CAP, '2026-12-02');
assert.equal(await stats.record(env, req('/'), { kind: 'view', path: '/' }, day2), false);

// Rows older than KEEP_DAYS go when a new day starts.
const later = new Date(day1.getTime() + (stats.KEEP_DAYS + 2) * 86400e3);
await stats.record(env, req('/'), { kind: 'view', path: '/' }, later);
assert.equal(env.STATS.rows('SELECT COUNT(*) c FROM events')[0].c, 1, 'only the new row is left');

// --- the endpoint the page reports to
const env2 = { STATS: new FakeD1() };
const post = (body, opts = {}) => onRequestPost({
  request: req('/api/e', { method: 'POST', body: typeof body === 'string' ? body : JSON.stringify(body), ...opts }), env: env2 });
const count = () => { try { return env2.STATS.rows('SELECT COUNT(*) c FROM events')[0].c; } catch { return 0; } };

let res = await post({ k: 'view', p: '/blog/use-iphone-data-on-mac', s: 'ref_google.com', l: 'blog-use-iphone-data-on-mac', m: 0 });
assert.equal(res.status, 204);
assert.equal(count(), 1);
res = await post({ k: 'click', p: '/', t: 'mac', s: 'direct', l: 'home' });
assert.equal(count(), 2);
assert.equal(env2.STATS.rows('SELECT target FROM events WHERE kind = ?', 'click')[0].target, 'mac');

// Refused quietly: other sites, other kinds, clicks with no target, junk, oversize.
for (const [body, opts] of [
  [{ k: 'view', p: '/' }, { headers: { origin: 'https://evil.example' } }],
  [{ k: 'download', p: '/', t: 'FastNet.pkg' }, {}],
  [{ k: 'click', p: '/' }, {}],
  ['not json', {}],
  [[1, 2], {}],
  [{ k: 'view', p: '/' + 'x'.repeat(2000) }, {}],
]) {
  res = await post(body, opts);
  assert.equal(res.status, 204);
}
assert.equal(count(), 2);
// Our own origin is accepted.
await post({ k: 'view', p: '/' }, { headers: { origin: 'https://getfastnet.com' } });
assert.equal(count(), 3);

console.log('stats: all checks passed');
