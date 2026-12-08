"""Writes the visit counts of getfastnet.com as two JSON files for the private
statistics page (a claude.ai dashboard). Same counting rules as tools/stats.py.

    python3 -I tools/stats-export.py <out-dir> [days]

Writes <out-dir>/daily.json (one row per day, plus a row with day "all") and
<out-dir>/breakdown.json (one row per day, kind of list and name, plus "all").
Days are days in this computer's time zone. "People" are counted per day: the
same person on two days counts twice. Reads the D1 database fastnet-stats
through the Cloudflare account wrangler is signed in to; writes nothing there.
"""
import json
import os
import subprocess
import sys
import time

DATABASE = "fastnet-stats"
out_dir = sys.argv[1]
days = int(sys.argv[2]) if len(sys.argv) > 2 else 90
here = os.path.dirname(os.path.abspath(__file__))

off = -time.altzone if time.localtime().tm_isdst > 0 else -time.timezone
now = int(time.time())
start = (now + off) // 86400 * 86400 - off - (days - 1) * 86400

DAY = f"date(ts + {off}, 'unixepoch')"
SINCE = f"ts >= {start} AND target <> 'stats-selftest'"  # a labelled test click, not a visitor
WIN_FILE = "(target LIKE '%.exe' OR target LIKE '%.zip')"
# An installer counts as a download only on a computer that can run it. Half of
# the "Windows downloads" of the first week were fetched on a phone, a tablet,
# a Mac or Linux (2026-12-07); those are counted apart.
FITS = f"((target LIKE '%.pkg' AND os = 'macOS') OR ({WIN_FILE} AND os = 'Windows'))"
# The same visitor opened a page that day. A file or the payment link fetched
# with no page view is a crawler, a link scanner, an update from inside the
# app, or a browser that blocks the page's counter: counted apart.
# A visitor that asked for the payment link and an installer within a second
# of each other is a program requesting every link on the page, not a person
# choosing: nobody clicks both that fast. Some of these run the page's script
# first and so leave a page view; this keeps them apart all the same. (A
# visitor's id lasts one day, so the id alone names the day.)
def pair(bucket):
    return (f"SELECT visitor FROM events WHERE {SINCE} AND kind IN ('checkout', 'download') "
            f"GROUP BY visitor, {bucket} HAVING SUM(kind = 'checkout') > 0 AND SUM(kind = 'download') > 0")


FOLLOWS_LINKS = f"visitor IN ({pair('ts / 2')} UNION {pair('(ts + 1) / 2')})"
SAW_PAGE = (f"((visitor || {DAY}) IN (SELECT visitor || {DAY} FROM events WHERE {SINCE} AND kind = 'view')"
            f" AND NOT {FOLLOWS_LINKS})")
PAY_SITE = f"kind = 'checkout' AND target = 'site' AND {SAW_PAGE}"
PAY_APP = "kind = 'checkout' AND target <> 'site'"


def people(cond):
    return f"COUNT(DISTINCT CASE WHEN {cond} THEN visitor END)"


DAILY = f"""
    SELECT {DAY} AS day,
      {people("kind = 'view'")} AS visitors,
      SUM(kind = 'view') AS views,
      {people(f"kind = 'download' AND {FITS} AND {SAW_PAGE}")} AS dl,
      {people(f"kind = 'download' AND target LIKE '%.pkg' AND os = 'macOS' AND {SAW_PAGE}")} AS mac,
      {people(f"kind = 'download' AND {WIN_FILE} AND os = 'Windows' AND {SAW_PAGE}")} AS win,
      {people(f"kind = 'download' AND NOT {FITS} AND {SAW_PAGE}")} AS dl_other,
      {people("kind = 'click' AND target = 'windows-store'")} AS store,
      {people("kind = 'click' AND target = 'ios-appstore'")} AS iphone,
      {people(f"({PAY_SITE}) OR ({PAY_APP})")} AS pay,
      {people(PAY_SITE)} AS pay_site,
      {people(PAY_APP)} AS pay_app,
      {people(f"(kind = 'download' OR (kind = 'checkout' AND target = 'site')) AND NOT {SAW_PAGE}")} AS direct
    FROM events WHERE {SINCE} GROUP BY day ORDER BY day"""

VIEW = f"FROM events WHERE {SINCE} AND kind = 'view' GROUP BY day, name"
BREAKDOWN = {
    "country": f"SELECT {DAY} AS day, country AS name, COUNT(DISTINCT visitor) AS people, 0 AS direct, COUNT(*) AS times {VIEW}",
    "device": f"SELECT {DAY} AS day, os || ' · ' || device || ' · ' || browser AS name, COUNT(DISTINCT visitor) AS people, 0 AS direct, COUNT(*) AS times {VIEW}",
    "source": f"SELECT {DAY} AS day, CASE WHEN source = '' THEN '(none)' ELSE source END AS name, COUNT(DISTINCT visitor) AS people, 0 AS direct, COUNT(*) AS times {VIEW}",
    "page": f"SELECT {DAY} AS day, path AS name, COUNT(DISTINCT visitor) AS people, 0 AS direct, COUNT(*) AS times {VIEW}",
    "click": f"""SELECT {DAY} AS day, target AS name, COUNT(DISTINCT visitor) AS people, 0 AS direct, COUNT(*) AS times
        FROM events WHERE {SINCE} AND kind = 'click' GROUP BY day, name""",
    "download": f"""SELECT {DAY} AS day, target AS name,
          {people(SAW_PAGE)} AS people, {people(f"NOT {SAW_PAGE}")} AS direct, COUNT(*) AS times
        FROM events WHERE {SINCE} AND kind = 'download' GROUP BY day, name""",
    "checkout": f"""SELECT {DAY} AS day, target || CASE WHEN source = '' THEN '' ELSE ' · ' || source END AS name,
          {people(f"target <> 'site' OR {SAW_PAGE}")} AS people,
          {people(f"target = 'site' AND NOT {SAW_PAGE}")} AS direct, COUNT(*) AS times
        FROM events WHERE {SINCE} AND kind = 'checkout' GROUP BY day, name""",
}


def run(sql):
    sql = " ".join(sql.split())
    cmd = ["npx", "-y", "wrangler@4", "d1", "execute", DATABASE, "--remote", "--json", "--command", sql]
    out = subprocess.run(cmd, capture_output=True, text=True, cwd=os.path.dirname(here))
    if out.returncode != 0:
        sys.exit(f"wrangler failed:\n{(out.stdout + out.stderr).strip()[-800:]}")
    return json.loads(out.stdout)[0]["results"]


def number(value):
    return int(value or 0)


with open(os.path.abspath(__file__), encoding="utf-8") as f:
    code = f.read()
as_of = time.strftime("%Y-%m-%d %H:%M", time.localtime(now))
zone = time.strftime("%Z", time.localtime(now))
meta = [
    {"label": "tools/stats-export.py", "value": code, "type": "code", "lang": "python"},
    {"label": "Input", "value": f"Cloudflare D1 database {DATABASE}, table events"},
    {"label": "Read at", "value": f"{as_of} {zone}"},
]

COUNTS = ["visitors", "views", "dl", "mac", "win", "dl_other", "store", "iphone", "pay", "pay_site", "pay_app", "direct"]
daily = [{"day": r["day"], **{c: number(r[c]) for c in COUNTS}, "as_of": as_of} for r in run(DAILY)]
daily.append({"day": "all", **{c: sum(r[c] for r in daily) for c in COUNTS}, "as_of": as_of})

breakdown = []
for dim, sql in BREAKDOWN.items():
    rows = [{"day": r["day"], "dim": dim, "name": r["name"] or "(none)", "people": number(r["people"]),
             "direct": number(r["direct"]), "times": number(r["times"])} for r in run(sql)]
    totals = {}
    for r in rows:
        t = totals.setdefault(r["name"], {"day": "all", "dim": dim, "name": r["name"], "people": 0, "direct": 0, "times": 0})
        for c in ("people", "direct", "times"):
            t[c] += r[c]
    breakdown += rows + list(totals.values())

os.makedirs(out_dir, exist_ok=True)
for name, rows in (("daily", daily), ("breakdown", breakdown)):
    with open(os.path.join(out_dir, f"{name}.json"), "w", encoding="utf-8") as f:
        json.dump({"rows": rows, "meta": meta}, f, ensure_ascii=False)
    print(f"{name}.json: {len(rows)} rows")
print(f"read at {as_of} {zone}")
