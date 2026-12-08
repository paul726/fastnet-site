#!/usr/bin/env python3
"""Writes the per-carrier hotspot-limit pages and the overview into the site
folder, in the shape of hotspot-limits/visible.html (which was written first,
by hand, and is the model).

    python3 make_hotspot_pages.py /Users/paul/fastnet-site carriers.json

carriers.json holds one object per carrier: every figure in it was read from
the carrier's own site, with the source URL next to it. Nothing is filled in
from memory. A carrier whose figures could not be confirmed is left out.
"""
import html
import json
import re
import sys
from pathlib import Path

SITE = Path(sys.argv[1])
DATA = json.loads(Path(sys.argv[2]).read_text())
MODEL = (SITE / "blog/prepaid-hotspot-limits.html").read_text()
STYLE = re.search(r"<style>.*?</style>", MODEL, re.S).group(0)
ICON = re.search(r'<link rel="icon"[^\n]+', MODEL).group(0)
CHECKED = "December 4, 2026"
esc = lambda s: html.escape(s, quote=True)

CTA = """      <div class="fn-btns">
        <a class="fn-btn" href="/download" data-download="mac">Download for Mac &mdash; free</a>
        <a class="fn-btn alt" href="/windows" data-download="windows">Download for Windows</a>
      </div>
      <p class="fn-fine">Free for your first 2 hours of connected time, no card or email. Then $29 once for Mac and Windows together, with a 30-day refund. Needs a Mac on macOS 13+ or a Windows 10/11 PC, plus the free <a href="https://apps.apple.com/app/id6777330755">ProxyDeck</a> app on your iPhone.</p>"""


def table(head, rows):
    th = "".join(f"<th>{c}</th>" for c in head)
    body = "\n".join("          <tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"""    <div class="table-wrap">
      <table>
        <thead><tr>{th}</tr></thead>
        <tbody>
{body}
        </tbody>
      </table>
    </div>"""


def shell(url, title, desc, og_title, headline, read_min, body, faq):
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": html.unescape(headline), "url": url, "description": desc,
         "datePublished": "2026-12-04", "dateModified": "2026-12-04", "image": "https://getfastnet.com/og.png",
         "mainEntityOfPage": {"@type": "WebPage", "@id": url},
         "author": {"@type": "Organization", "name": "FastNet"},
         "publisher": {"@type": "Organization", "name": "FastNet", "url": "https://getfastnet.com/"}}]}
    if faq:
        ld["@graph"].append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
{ICON}
<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:type" content="article">
<meta property="og:image" content="https://getfastnet.com/og.png">
<meta name="twitter:card" content="summary">
<script type="application/ld+json">
{json.dumps(ld, indent=2, ensure_ascii=False)}
</script>
{STYLE}
</head>
<body>
<script src="/price.js"></script>

<nav>
  <div class="container">
    <a href="/" class="logo">Fast<span>Net</span></a>
    <div class="links">
      <a href="/">Home</a>
      <a href="/hotspot-limits/">Hotspot limits</a>
      <a href="/blog/">Blog</a>
    </div>
  </div>
</nav>

<article>
  <div class="container">
    <div class="meta">Checked {CHECKED} &middot; {read_min} min read</div>
{body}
  </div>
</article>

<footer>
  <div class="container">
    <a href="/">Home</a>
    <a href="/hotspot-limits/">Hotspot limits</a>
    <a href="/blog/">Blog</a>
    <a href="mailto:pjiang726@gmail.com">Contact</a>
  </div>
</footer>

<script src="/ref.js"></script>
<script src="/blog-cta.js"></script>
</body>
</html>
"""


def words(markup):
    return len(re.sub(r"<[^>]+>", " ", markup).split())


def carrier_page(c):
    """c: one carrier object from carriers.json (see the fields used below)."""
    url = f"https://getfastnet.com/hotspot-limits/{c['slug']}"
    faq = [(q, a) for q, a in c["faq"]]
    faq_html = "\n".join(f"    <h3>{esc(q)}</h3>\n    <p>{esc(a)}</p>" for q, a in faq)
    sections = "\n\n".join(
        f"    <h2>{s['h2']}</h2>\n" + "\n".join(
            table(b["head"], b["rows"]) if b.get("rows") else
            ("    <ul>\n" + "\n".join(f"      <li>{li}</li>" for li in b["list"]) + "\n    </ul>") if b.get("list") else
            f"    <p>{b['p']}</p>" for b in s["blocks"])
        for s in c["sections"])
    related = " &middot; ".join(f'<a href="{href}">{text}</a>' for href, text in c["related"])
    body = f"""    <h1>{c['h1']}</h1>
    <aside class="fn-qa" aria-label="The short answer">
      <p class="fn-k">The short answer</p>
      <p class="fn-a">{c['answer']}</p>
      <p class="fn-a">{c['fastnet']}</p>
{CTA}
    </aside>
    <p class="lede">{c['lede']}</p>

{sections}

    <h2>FAQ</h2>
{faq_html}
    <p class="note">Related: {related}.</p>"""
    return shell(url, c["title"], c["description"], c["og_title"], re.sub(r"<[^>]+>", "", c["h1"]),
                 max(2, round(words(body) / 240)), body, faq)


def hub(carriers):
    url = "https://getfastnet.com/hotspot-limits/"
    title = "Hotspot Limits by Carrier and Plan (2026): 7 US Carriers | FastNet"
    desc = ("Hotspot data on each plan and what happens when it runs out, for Verizon, AT&T, T-Mobile, Visible, "
            "Cricket, Metro and Google Fi. Checked December 4, 2026.")
    faq = [
        ("Which phone plan has the most hotspot data?",
         "Among the plans we checked, AT&T Elite 2.0 and T-Mobile T-Mix Loaded include the most high-speed hotspot data, 250 GB a month. Verizon Unlimited Ultimate includes 200 GB."),
        ("Which plans have unlimited hotspot?",
         "None at full speed. Visible's hotspot has no data limit but is capped at 5, 10 or 15 Mbps depending on the plan. T-Mobile T-Mix Standard's hotspot is unlimited at 3G speed. Verizon Unlimited Ultimate is sold with unlimited hotspot and slows after 200 GB a month."),
        ("Which plans have no hotspot at all?",
         "Verizon Unlimited Welcome, Google Fi Unlimited Essentials, and Cricket's Sensible 10GB and multi-month plans include none. Cricket Select Unlimited includes none but can add 10 GB for a fee. Metro's $40 and $25 plans list none."),
        ("Does USB tethering get around a hotspot limit?",
         "No. USB tethering is the phone's hotspot over a cable, and carriers count it the same way as the Wi-Fi hotspot."),
    ]
    blocks = []
    for c in carriers:
        blocks.append(f'    <h2><a href="/hotspot-limits/{c["slug"]}">{c["name"].replace("&", "&amp;")}</a></h2>\n'
                      + table(["Plan", "Hotspot included", "After it runs out"], [list(r) for r in c["summary"]])
                      + f'\n    <p><a href="/hotspot-limits/{c["slug"]}">{c["name"].replace("&", "&amp;")} hotspot limits in detail, with sources</a></p>')
    faq_html = "\n".join(f"    <h3>{esc(q)}</h3>\n    <p>{esc(a)}</p>" for q, a in faq)
    body = f"""    <h1>Hotspot limits by carrier and plan</h1>
    <aside class="fn-qa" aria-label="The short answer">
      <p class="fn-k">The short answer</p>
      <p class="fn-a">Among the plans we checked, the most high-speed hotspot data is 250 GB a month, on AT&amp;T Elite 2.0 and T-Mobile T-Mix Loaded. No plan here has a hotspot that is both unlimited and full speed: Visible&rsquo;s has no data limit but is capped at 5 to 15 Mbps, and T-Mobile T-Mix Standard&rsquo;s is unlimited at 3G speed. Several of the cheapest plans have no hotspot at all.</p>
      <p class="fn-a">If your allowance keeps running out, FastNet puts a Mac or Windows PC online through an app on the iPhone, on the phone&rsquo;s own data. Our speed test was on T-Mobile, so use the free 2 hours to check it on your carrier before paying.</p>
{CTA}
    </aside>
    <p class="lede">Plans say &ldquo;unlimited&rdquo; in large type and describe the hotspot in small type. We read each carrier&rsquo;s own plan pages and terms on {CHECKED} and wrote down what every current plan gives the hotspot. Each carrier&rsquo;s page has the sources and the details. Plans change often, so follow the source links before you switch.</p>

    <h2>Three kinds of hotspot limit</h2>
    <ul>
      <li><strong>A monthly allowance.</strong> The hotspot gets a fixed number of gigabytes at full speed and is slowed after that. Most plans work this way.</li>
      <li><strong>A speed cap.</strong> Hotspot data is unlimited, but it never goes faster than a set speed. Visible and T-Mobile T-Mix Standard work this way.</li>
      <li><strong>No hotspot at all.</strong> The cheapest tier of several carriers leaves it out.</li>
    </ul>

""" + "\n\n".join(blocks) + f"""

    <h2>Use this data</h2>
    <p>The same figures are available as <a href="/hotspot-limits/data.json">JSON</a> and <a href="/hotspot-limits/data.csv">CSV</a>, with the carrier pages each one came from. They are free to use and republish under <a href="https://creativecommons.org/licenses/by/4.0/" rel="license">CC BY 4.0</a>: credit &ldquo;FastNet, getfastnet.com/hotspot-limits/&rdquo; and keep the date they were checked.</p>

    <h2>Not on this page yet</h2>
    <p>Mint Mobile and US Mobile are missing because we could not read their plan pages on {CHECKED}. Figures for US Mobile and Mint from November are in <a href="/blog/prepaid-hotspot-limits">hotspot limits on prepaid plans</a>.</p>

    <h2>FAQ</h2>
{faq_html}
    <p class="note">Related: <a href="/hotspot-limits/calculator">Hotspot data calculator: how long an allowance lasts</a> &middot; <a href="/blog/how-to-check-hotspot-data-usage">How to check how much hotspot data you have left</a> &middot; <a href="/blog/does-usb-tethering-use-hotspot-data">Does USB tethering use hotspot data?</a> &middot; <a href="/blog/make-iphone-hotspot-faster">How to make an iPhone hotspot faster</a> &middot; <a href="/blog/unlimited-data-but-hotspot-slow">Unlimited data but a slow hotspot</a>.</p>"""
    return shell(url, title, desc, "Hotspot limits by carrier and plan", "Hotspot limits by carrier and plan",
                 max(2, round(words(body) / 240)), body, faq)


if __name__ == "__main__":
    out_dir = SITE / "hotspot-limits"
    out_dir.mkdir(exist_ok=True)
    order = ["verizon", "att", "t-mobile", "visible", "cricket", "metro", "google-fi"]
    everyone = sorted(DATA["carriers"], key=lambda c: order.index(c["slug"]))
    (out_dir / "index.html").write_text(hub(everyone))
    print("index written,", len(everyone), "carriers")
    for c in DATA["carriers"]:
        if c.get("summary_only"):
            continue
        page = carrier_page(c)
        (out_dir / f"{c['slug']}.html").write_text(page)
        print(c["slug"], len(page), "bytes | title", len(c["title"]), "| description", len(c["description"]))
