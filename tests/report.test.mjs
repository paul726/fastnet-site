// node tests/report.test.mjs — the report endpoints against an in-memory KV.
import assert from 'node:assert/strict';
import * as report from '../functions/api/report.js';

class FakeKV {
  constructor() { this.map = new Map(); }
  async get(key) { return this.map.has(key) ? this.map.get(key).value : null; }
  async put(key, value, opts = {}) { this.map.set(key, { value, opts }); }
  async delete(key) { this.map.delete(key); }
  async list({ prefix = '' } = {}) {
    const keys = [...this.map.keys()].filter((k) => k.startsWith(prefix)).sort()
      .map((name) => ({ name, metadata: this.map.get(name).opts.metadata }));
    return { keys, list_complete: true };
  }
}
const post = (body, env) => report.onRequestPost({
  request: new Request('https://x/api/report', { method: 'POST', body: typeof body === 'string' ? body : JSON.stringify(body) }), env });
const good = { app: 'FastNet Connect (Mac)', version: '1.0 (15)', os: 'macOS 26.2', report: 'FastNet Connect diagnostics\n1. [PASSED] …', note: 'stopped after 30 s', contact: 'someone@example.com' };

const env = { REPORTS: new FakeKV() };

// A good report is stored, with a reference the user can quote.
let res = await post(good, env);
let out = await res.json();
assert.equal(res.status, 200);
assert.match(out.id, /^[A-Z0-9]{8}$/);
const stored = [...env.REPORTS.map.entries()].find(([k]) => k.startsWith('r:'));
assert.ok(stored, 'the report is in the store');
assert.equal(stored[1].opts.expirationTtl, 90 * 86400, 'reports expire after 90 days');
const saved = JSON.parse(stored[1].value);
assert.deepEqual(Object.keys(saved).sort(), ['app', 'at', 'contact', 'id', 'note', 'os', 'report', 'version'], 'only what the user sent is kept');
assert.equal(saved.report, good.report);
assert.equal(stored[1].opts.metadata.contact, true, 'the list says a reply address exists without showing it');

// Bad input is refused and nothing is stored for it.
const before = env.REPORTS.map.size;
assert.equal((await post('not json', env)).status, 400);
assert.equal((await post({ ...good, report: '' }, env)).status, 400);
assert.equal((await post({ ...good, app: 12 }, env)).status, 400);
assert.equal((await post({ ...good, note: 'x'.repeat(2001) }, env)).status, 400);
assert.equal((await post({ ...good, report: 'x'.repeat(70000) }, env)).status, 413);
assert.equal((await post([good], env)).status, 400);
assert.equal(env.REPORTS.map.size, before, 'refused reports leave no trace');

// Note and reply address are optional.
assert.equal((await post({ app: good.app, version: good.version, report: 'r' }, env)).status, 200);

// The daily cap.
const capped = { REPORTS: new FakeKV() };
await capped.REPORTS.put('count:' + new Date().toISOString().slice(0, 10), String(report.DAILY_CAP));
assert.equal((await post(good, capped)).status, 429);

// No storage bound: say so instead of failing oddly.
assert.equal((await post(good, {})).status, 503);
assert.equal((await report.onRequest({ request: new Request('https://x/api/report') })).status, 405);

// There is no endpoint that reads reports back: they are read through the
// Cloudflare account (tools/reports.sh), never over the public site.
console.log('PASS: report endpoints');
