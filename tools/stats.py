"""Prints the visit counts. Run through tools/stats.sh."""
import glob
import json
import os
import subprocess
import sys
import time

DATABASE = "fastnet-stats"
days = int(sys.argv[1])
where = sys.argv[2:]  # --remote or --local

# Local days: shift the stored UTC seconds by this computer's offset.
off = -time.altzone if time.localtime().tm_isdst > 0 else -time.timezone
now = int(time.time())
start = (now + off) // 86400 * 86400 - off - (days - 1) * 86400  # local midnight, days-1 days ago

DAY = f"date(ts + {off}, 'unixepoch')"
SINCE = f"ts >= {start}"
WIN_FILE = "(target LIKE '%.exe' OR target LIKE '%.zip')"


def people(cond):
    return f"COUNT(DISTINCT CASE WHEN {cond} THEN visitor END)"


QUERIES = {
    "daily": f"""
        SELECT {DAY} AS day,
          {people("kind = 'view'")} AS visitors,
          SUM(kind = 'view') AS views,
          {people("kind = 'download' AND target LIKE '%.pkg'")} AS mac,
          {people(f"kind = 'download' AND {WIN_FILE}")} AS win,
          {people("kind = 'click' AND target = 'windows-store'")} AS store,
          {people("kind = 'click' AND target = 'ios-appstore'")} AS iphone,
          {people("kind = 'checkout' AND target = 'site'")} AS pay_site,
          {people("kind = 'checkout' AND target <> 'site'")} AS pay_app
        FROM events WHERE {SINCE} GROUP BY day ORDER BY day""",
    "total": f"""
        SELECT COUNT(DISTINCT CASE WHEN kind = 'view' THEN visitor || {DAY} END) AS visitors,
          SUM(kind = 'view') AS views FROM events WHERE {SINCE}""",
    "country": f"""
        SELECT country AS name, COUNT(DISTINCT visitor || {DAY}) AS people
        FROM events WHERE {SINCE} AND kind = 'view' GROUP BY country ORDER BY people DESC LIMIT 15""",
    "device": f"""
        SELECT os || ' · ' || device || ' · ' || browser AS name, COUNT(DISTINCT visitor || {DAY}) AS people
        FROM events WHERE {SINCE} AND kind = 'view' GROUP BY name ORDER BY people DESC LIMIT 15""",
    "source": f"""
        SELECT CASE WHEN source = '' THEN '(none)' ELSE source END AS name, COUNT(DISTINCT visitor || {DAY}) AS people
        FROM events WHERE {SINCE} AND kind = 'view' GROUP BY name ORDER BY people DESC LIMIT 15""",
    "page": f"""
        SELECT path AS name, COUNT(DISTINCT visitor || {DAY}) AS people, COUNT(*) AS views
        FROM events WHERE {SINCE} AND kind = 'view' GROUP BY path ORDER BY people DESC LIMIT 20""",
    "download": f"""
        SELECT target AS name, COUNT(DISTINCT visitor || {DAY}) AS people, COUNT(*) AS times,
          GROUP_CONCAT(DISTINCT country) AS countries
        FROM events WHERE {SINCE} AND kind = 'download' GROUP BY target ORDER BY people DESC""",
    "click": f"""
        SELECT target AS name, COUNT(DISTINCT visitor || {DAY}) AS people, COUNT(*) AS times
        FROM events WHERE {SINCE} AND kind = 'click' GROUP BY target ORDER BY people DESC""",
    "checkout": f"""
        SELECT target || '  ' || source AS name, COUNT(DISTINCT visitor || {DAY}) AS people, COUNT(*) AS times,
          GROUP_CONCAT(DISTINCT country) AS countries
        FROM events WHERE {SINCE} AND kind = 'checkout' GROUP BY name ORDER BY people DESC LIMIT 20""",
}


def local_database():
    # The database a local `wrangler pages dev dist --d1 STATS=fastnet-stats` run wrote.
    files = [f for f in glob.glob(".wrangler/state/v3/d1/*/*.sqlite") if not f.endswith("metadata.sqlite")]
    if not files:
        sys.exit("no local database under .wrangler/state")
    return max(files, key=os.path.getmtime)


def run(sql):
    sql = " ".join(sql.split())
    if where == ["--local"]:
        out = subprocess.run(["sqlite3", "-json", local_database(), sql], capture_output=True, text=True)
        if out.returncode != 0:
            sys.exit(f"sqlite3 failed:\n{out.stderr.strip()}")
        return json.loads(out.stdout or "[]")
    cmd = ["npx", "-y", "wrangler@4", "d1", "execute", DATABASE, "--remote", "--json", "--command", sql]
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0:
        text = out.stdout + out.stderr
        if "no such table" in text:
            return []
        sys.exit(f"wrangler failed:\n{text.strip()[-800:]}")
    return json.loads(out.stdout)[0]["results"]


def table(title, rows, columns):
    print(f"\n{title}")
    if not rows:
        print("  (nothing yet)")
        return
    widths = [max(len(head), *(len(str(r.get(key) if r.get(key) is not None else 0)) for r in rows)) for key, head in columns]
    print("  " + "  ".join(head.ljust(w) if i == 0 else head.rjust(w) for i, ((_, head), w) in enumerate(zip(columns, widths))))
    for r in rows:
        cells = [str(r.get(key) if r.get(key) is not None else 0) for key, _ in columns]
        print("  " + "  ".join(c.ljust(w) if i == 0 else c.rjust(w) for i, (c, w) in enumerate(zip(cells, widths))))


results = {name: run(sql) for name, sql in QUERIES.items()}
total = (results["total"] or [{}])[0]
span = "today" if days == 1 else f"the last {days} days"
print(f"getfastnet.com, {span}: {total.get('visitors') or 0} visitors, {total.get('views') or 0} page views")

table("By day (people)", results["daily"], [
    ("day", "day"), ("visitors", "visitors"), ("views", "views"),
    ("mac", "Mac download"), ("win", "Windows download"), ("store", "MS Store click"),
    ("iphone", "App Store click"), ("pay_site", "payment page (site)"), ("pay_app", "payment page (from app)"),
])
NAME_PEOPLE = [("name", ""), ("people", "people")]
table("Countries", results["country"], NAME_PEOPLE)
table("Devices", results["device"], NAME_PEOPLE)
table("Where they came from", results["source"], NAME_PEOPLE)
table("Pages", results["page"], [("name", ""), ("people", "people"), ("views", "views")])
table("Installer files fetched", results["download"], [("name", ""), ("people", "people"), ("times", "times"), ("countries", "countries")])
table("Buttons clicked", results["click"], [("name", ""), ("people", "people"), ("times", "times")])
table("Reached the payment page", results["checkout"], [("name", ""), ("people", "people"), ("times", "times"), ("countries", "countries")])
print("\nPayments themselves are in Stripe; each sale carries the same source label.")
