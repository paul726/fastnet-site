// Visit counting for getfastnet.com, kept in our own D1 database (binding STATS).
// No cookies and no outside analytics service.
//
// One row per event:
//   view      a page was opened                  (sent by ref.js)
//   click     a download or buy button was used  (sent by ref.js)
//   download  an installer file was requested    (seen by the server)
//   checkout  /buy was opened, on to payment     (seen by the server)
//
// A row holds the page, the time, the country Cloudflare worked out, the kind
// of device, and where the visitor came from. To count people rather than
// requests it also holds a hash of (IP address + browser name + a random value
// made new every day). The IP address is not stored, and the day's random
// value is erased the next day, so an old hash cannot be tied back to an
// address. Rows are deleted after KEEP_DAYS.
//
// Read with tools/stats.sh.

export const KEEP_DAYS = 400;
export const DAILY_CAP = 20000; // rows per day; D1's free plan allows 100,000 row writes
export const KINDS = ['view', 'click', 'download', 'checkout'];

export const SCHEMA = [
  `CREATE TABLE IF NOT EXISTS days (day TEXT PRIMARY KEY, salt TEXT NOT NULL, n INTEGER NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS events (
     ts INTEGER NOT NULL, kind TEXT NOT NULL, path TEXT NOT NULL, target TEXT NOT NULL,
     country TEXT NOT NULL, device TEXT NOT NULL, os TEXT NOT NULL, browser TEXT NOT NULL,
     source TEXT NOT NULL, landing TEXT NOT NULL, visitor TEXT NOT NULL)`,
  `CREATE INDEX IF NOT EXISTS events_ts ON events (ts)`,
];

const BOT = /bot|crawl|spider|slurp|preview|scan|monitor|fetch|curl|wget|python|httpclient|okhttp|go-http|java\/|axios|node|headless|lighthouse|pingdom|uptime|facebookexternalhit|whatsapp|telegram|slack|discord|embedly|feed|archive|gptbot|claude|perplexity|bytespider|ahrefs|semrush|mj12|dotbot|petal|yandex|baidu|bingpreview|google-|apis-google|mediapartners/i;

export function isBot(ua) {
  return !ua || ua.length < 20 || BOT.test(ua);
}

// Device, system and browser from the browser's name. `touchMac` is what the
// page reports for an iPad, which calls itself a Mac.
export function classify(ua, touchMac = false) {
  ua = ua || '';
  let os = 'other', device = 'desktop';
  if (/iPhone|iPod/.test(ua)) { os = 'iOS'; device = 'phone'; }
  else if (/iPad/.test(ua) || (touchMac && /Macintosh/.test(ua))) { os = 'iPadOS'; device = 'tablet'; }
  else if (/Android/.test(ua)) { os = 'Android'; device = /Mobile/.test(ua) ? 'phone' : 'tablet'; }
  else if (/Windows/.test(ua)) os = 'Windows';
  else if (/Macintosh|Mac OS X/.test(ua)) os = 'macOS';
  else if (/CrOS/.test(ua)) os = 'ChromeOS';
  else if (/Linux|X11/.test(ua)) os = 'Linux';

  let browser = 'other';
  if (/Edg(e|A|iOS)?\//.test(ua)) browser = 'Edge';
  else if (/OPR\/|Opera/.test(ua)) browser = 'Opera';
  else if (/Firefox\/|FxiOS\//.test(ua)) browser = 'Firefox';
  else if (/SamsungBrowser\//.test(ua)) browser = 'Samsung';
  else if (/Chrome\/|CriOS\//.test(ua)) browser = 'Chrome';
  else if (/Safari\//.test(ua)) browser = 'Safari';
  return { device, os, browser };
}

const hex = (bytes) => [...bytes].map((b) => b.toString(16).padStart(2, '0')).join('');

export async function visitorHash(salt, ip, ua) {
  const data = new TextEncoder().encode(`${salt}|${ip}|${ua}`);
  return hex(new Uint8Array(await crypto.subtle.digest('SHA-256', data))).slice(0, 16);
}

// A short, plain label: letters, digits and a few separators, nothing else.
export function label(value, max) {
  return typeof value === 'string' ? value.replace(/[^a-zA-Z0-9_./-]/g, '_').slice(0, max) : '';
}

async function bump(db, day) {
  const fresh = hex(crypto.getRandomValues(new Uint8Array(16)));
  return db.prepare(
    `INSERT INTO days (day, salt, n) VALUES (?1, ?2, 1)
     ON CONFLICT (day) DO UPDATE SET n = n + 1 RETURNING salt, n`,
  ).bind(day, fresh).first();
}

// Records one event. Never throws: counting must not break the page.
// Returns true when a row was written.
export async function record(env, request, event, now = new Date()) {
  try {
    const db = env && env.STATS;
    if (!db || !KINDS.includes(event.kind)) return false;
    const ua = request.headers.get('user-agent') || '';
    if (isBot(ua)) return false;
    if (new URL(request.url).hostname.endsWith('.pages.dev')) return false; // preview copies of the site

    const day = now.toISOString().slice(0, 10);
    let row;
    try {
      row = await bump(db, day);
    } catch (e) {
      if (!/no such table/i.test(String(e && e.message))) throw e;
      await db.batch(SCHEMA.map((sql) => db.prepare(sql))); // first use: make the tables
      row = await bump(db, day);
    }
    if (!row || row.n > DAILY_CAP) return false;

    if (row.n === 1) {
      // First event of a day: forget earlier days' random values and drop old rows.
      const cutoff = Math.floor(now.getTime() / 1000) - KEEP_DAYS * 86400;
      await db.batch([
        db.prepare(`UPDATE days SET salt = '' WHERE day < ?1 AND salt <> ''`).bind(day),
        db.prepare(`DELETE FROM events WHERE ts < ?1`).bind(cutoff),
      ]);
    }

    const who = classify(ua, !!event.touchMac);
    const ip = request.headers.get('cf-connecting-ip') || '';
    const country = label((request.cf && request.cf.country) || '', 2) || '??';
    await db.prepare(
      `INSERT INTO events (ts, kind, path, target, country, device, os, browser, source, landing, visitor)
       VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11)`,
    ).bind(
      Math.floor(now.getTime() / 1000), event.kind,
      label(event.path, 120) || '/', label(event.target, 60),
      country, who.device, who.os, who.browser,
      label(event.source, 200), label(event.landing, 40),
      await visitorHash(row.salt, ip, ua),
    ).run();
    return true;
  } catch (e) {
    return false;
  }
}

// What the server can see by itself: an installer being fetched, and /buy.
// Returns the event for a request, or null.
export function serverEvent(request) {
  if (request.method !== 'GET') return null;
  const url = new URL(request.url);
  if (url.pathname.startsWith('/downloads/')) {
    // A resumed or chunked download asks for later byte ranges; count the start only.
    const range = request.headers.get('range');
    if (range && !/^bytes=0-/.test(range)) return null;
    const file = url.pathname.slice('/downloads/'.length);
    if (!file || file.includes('/')) return null;
    return { kind: 'download', path: url.pathname, target: file };
  }
  if (url.pathname === '/buy') {
    const ref = url.searchParams.get('client_reference_id') || '';
    // The apps always name the prompt that was clicked (app_trial,
    // app_win_trial_low, …). A bare "app_" or "app_win_" is a program that
    // lifted half an address out of a page, so it is not counted as the app.
    const target = /^app_win_[a-z0-9]/i.test(ref) ? 'app-windows'
      : /^app_(?!win_?$)[a-z0-9]/i.test(ref) ? 'app-mac' : 'site';
    return { kind: 'checkout', path: '/buy', target, source: ref };
  }
  return null;
}
