#!/usr/bin/env python3
"""Writes the hotspot allowances as data: hotspot-limits/data.json and data.csv.

    python3 -I tools/hotspot-limits/make_dataset.py <site folder> <carriers.json>

The figures are the ones on the pages (carriers_data.py builds carriers.json);
the source links are read from the carrier pages themselves, so the data file
names the same sources a reader of the page sees. Run it after
make_hotspot_pages.py whenever the figures are checked again, and change
CHECKED in both.
"""
import csv
import html
import io
import json
import re
import sys
from pathlib import Path

SITE = Path(sys.argv[1])
DATA = json.loads(Path(sys.argv[2]).read_text())
CHECKED = "2026-12-04"
BASE = "https://getfastnet.com/hotspot-limits/"
ORDER = ["verizon", "att", "t-mobile", "visible", "cricket", "metro", "google-fi"]
OUR_OWN = ("getfastnet.com", "apps.apple.com", "fonts.googleapis.com", "help.netflix.com", "creativecommons.org")

text = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def gigabytes(included):
    """A number only where the page states one plainly; None where it does not."""
    m = re.match(r"(\d+) GB a month", included)
    if m:
        return int(m.group(1))
    if included.startswith("None") and "listed" not in included:
        return 0
    return None


def sources(slug):
    page = (SITE / "hotspot-limits" / f"{slug}.html").read_text()
    seen, out = set(), []
    for url, label in re.findall(r'<a href="(https?://[^"]+)"[^>]*>([^<]+)</a>', page):
        if any(own in url for own in OUR_OWN) or url in seen:
            continue
        seen.add(url)
        out.append({"title": text(label), "url": url})
    return out


carriers = []
for c in sorted(DATA["carriers"], key=lambda c: ORDER.index(c["slug"])):
    plans = []
    for plan, included, after in c["summary"]:
        included, after = text(included), text(after)
        row = {"plan": text(plan), "hotspot_included": included, "hotspot_gb_per_month": gigabytes(included),
               "after_allowance": "" if after == "—" else after}
        if included.startswith("Unlimited"):
            row["unlimited_hotspot_data"] = True
        plans.append(row)
    carriers.append({"carrier": text(c["name"]), "details": BASE + c["slug"], "sources": sources(c["slug"]), "plans": plans})

out = {
    "title": "Hotspot data allowances on US phone plans",
    "checked_on": CHECKED,
    "page": BASE,
    "license": "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
    "credit": "FastNet, " + BASE,
    "method": "Every figure was read from the carrier's own pages on the date above. Where a carrier's pages "
              "disagree or say nothing, the entry says so instead of picking a number. hotspot_gb_per_month is "
              "filled only where the page states a monthly figure; null means unlimited, unstated or not a "
              "monthly allowance, as hotspot_included explains.",
    "not_covered": ["Mint Mobile", "US Mobile"],
    "carriers": carriers,
}
folder = SITE / "hotspot-limits"
(folder / "data.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")

buf = io.StringIO()
w = csv.writer(buf, lineterminator="\n")
w.writerow(["carrier", "plan", "hotspot_included", "hotspot_gb_per_month", "after_allowance", "checked_on", "details"])
for c in carriers:
    for p in c["plans"]:
        gb = "" if p["hotspot_gb_per_month"] is None else p["hotspot_gb_per_month"]
        w.writerow([c["carrier"], p["plan"], p["hotspot_included"], gb, p["after_allowance"], CHECKED, c["details"]])
(folder / "data.csv").write_text(buf.getvalue())
print(len(carriers), "carriers,", sum(len(c["plans"]) for c in carriers), "plans written")
