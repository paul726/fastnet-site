// node tests/buy.test.mjs — the way from a Buy button to Stripe, including for
// a browser that removes tracking parameters from every link it opens.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { onRequest as buy } from '../functions/buy.js';
import { onRequest as go } from '../functions/buy/go.js';
import { STRIPE_LINK } from '../functions/_lib/checkout.js';
import { serverEvent } from '../functions/_lib/stats.js';

const ORIGIN = 'https://getfastnet.com';
const page = readFileSync(new URL('../app-buy.html', import.meta.url), 'utf8');

// What /app-buy does in a browser: read client_reference_id, continue.
function appBuyPage(url) {
  const next = page.match(/var url = '([^']+)'/)[1];
  const src = (new URL(url).searchParams.get('client_reference_id') || '').replace(/[^a-zA-Z0-9_-]/g, '');
  return ORIGIN + next + (src ? '&client_reference_id=' + encodeURIComponent(src) : '');
}

// Follows a Buy link the way a browser would. `rewrite` stands for whatever
// the browser does to an address before opening it.
function follow(start, rewrite = (u) => u) {
  let url = start;
  const visited = [];
  for (let hop = 0; hop < 12; hop++) {
    url = rewrite(url);
    visited.push(url);
    const { pathname, hostname } = new URL(url);
    if (hostname !== 'getfastnet.com') return { end: url, visited };
    if (pathname === '/buy') url = buy({ request: new Request(url) }).headers.get('location');
    else if (pathname === '/buy/go') url = go({ request: new Request(url) }).headers.get('location');
    else if (pathname === '/app-buy') url = appBuyPage(url);
    else assert.fail('unexpected page ' + url);
  }
  assert.fail('never reached checkout: ' + visited.join(' -> '));
}

const stripTracking = (u) => {
  const url = new URL(u);
  for (const key of [...url.searchParams.keys()]) if (/^utm_/.test(key)) url.searchParams.delete(key);
  return url.toString();
};
const counted = (visited) => visited.filter((u) => serverEvent(new Request(u))).length;

// A Buy button on the site: straight to Stripe, source kept.
let r = follow(ORIGIN + '/buy?client_reference_id=google__home');
assert.equal(r.end, STRIPE_LINK + '?client_reference_id=google__home');
assert.equal(counted(r.visited), 1);

// No source at all.
assert.equal(follow(ORIGIN + '/buy').end, STRIPE_LINK);

// The Mac and Windows apps: through /app-buy, then Stripe, counted once.
for (const ref of ['app_trial', 'app_trial_low', 'app_trial_ended', 'app_win_trial']) {
  r = follow(ORIGIN + '/buy?client_reference_id=' + ref);
  assert.equal(r.end, STRIPE_LINK + '?utm_medium=app&client_reference_id=' + ref);
  assert.equal(r.visited.length, 4, r.visited.join(' -> '));
  assert.equal(counted(r.visited), 1);

  // The same with tracking parameters removed from every address: this went
  // round forever before /buy/go existed.
  r = follow(ORIGIN + '/buy?client_reference_id=' + ref, stripTracking);
  assert.equal(new URL(r.end).origin + new URL(r.end).pathname, STRIPE_LINK);
  assert.equal(new URL(r.end).searchParams.get('client_reference_id'), ref);
  assert.equal(counted(r.visited), 1);
}

// A copy of the old /app-buy page still comes back to /buy with utm_medium.
assert.equal(follow(ORIGIN + '/buy?utm_medium=app&client_reference_id=app_trial').end,
  STRIPE_LINK + '?utm_medium=app&client_reference_id=app_trial');

// The link the page shows before its script runs goes the same way.
assert.match(page, /<a id="go" href="\/buy\/go\?utm_medium=app">/);

console.log('buy: all checks passed');
