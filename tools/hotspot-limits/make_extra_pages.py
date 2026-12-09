#!/usr/bin/env python3
"""Writes two pages that share the hotspot-limit pages' shell:

  hotspot-limits/calculator.html      how much hotspot data an activity uses
  blog/pairvpn-ipa-dmg-download.html  where PairVPN's downloads went

    python3 make_extra_pages.py /Users/paul/fastnet-site carriers.json

Rates in the calculator are published figures, read on 2026-12-04:
Netflix (help.netflix.com/en/node/87), Microsoft's bandwidth table for Teams
(learn.microsoft.com/en-us/microsoftteams/prepare-network) and Spotify
(support.spotify.com/us/article/audio-quality). PairVPN's status was checked
the same day (App Store page, Apple lookup, pairvpn.com/download, Google Play)
and again on 2026-12-08, when pairvpn.com/install was read too: it sends Mac
users to the App Store listing and still links a Windows installer.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_hotspot_pages as m  # reads sys.argv[1] (site folder) and [2] (carriers.json)

SITE = Path(sys.argv[1])
L = lambda href, text: f'<a href="{href}" rel="nofollow">{text}</a>'

# ---------------------------------------------------------------- calculator
# GB per hour. Video calls: Microsoft's recommended bitrates, up plus down, since both count.
VIDEO = [("Low (Netflix &ldquo;Low&rdquo;)", 0.3), ("Standard definition", 0.7), ("High definition", 3), ("4K", 7)]
CALLS = [("Audio only", 0.05), ("One-to-one video", 1.35), ("Group meeting with video", 2.9)]
MUSIC = [("Normal quality", 0.043), ("High quality", 0.072), ("Very high quality", 0.144)]
ALLOWANCES = [
    (3, 'AT&amp;T Value 2.0'), (8, 'Metro $50 plan'), (10, 'Verizon Simplicity, Metro $35 and $30 plans'),
    (15, 'Cricket Smart Unlimited'), (25, 'Google Fi Unlimited Standard, Metro $60 plan'), (30, 'Verizon Unlimited Plus'),
    (50, 'Cricket Supreme Unlimited, AT&amp;T Extra 2.0, Google Fi Unlimited Premium'), (60, 'T-Mobile T-Mix More'),
    (100, 'AT&amp;T Premium 2.0'), (200, 'Verizon Unlimited Ultimate'), (250, 'AT&amp;T Elite 2.0, T-Mobile T-Mix Loaded')]


def hours(gb, rate):
    h = gb / rate
    return f"{h:.0f} hours" if h >= 10 else f"{h:.1f} hours".replace(".0 hours", " hours")


def options(items, default):
    return "".join(f'<option value="{rate}"{" selected" if i == default else ""}>{name}</option>' for i, (name, rate) in enumerate(items))


def calculator():
    url = "https://getfastnet.com/hotspot-limits/calculator"
    title = "Hotspot Data Calculator: How Long 10, 15, 50 GB Last | FastNet"
    desc = ("Work out how much hotspot data you need in a month and how many days an allowance lasts, from published "
            "figures for video, video calls and music.")
    faq = [
        ("How much hotspot data do I need?",
         "Add up what the laptop will do. An hour of HD video is up to 3 GB, an hour in a group video meeting up to about 2.9 GB, an hour of music under 0.15 GB. Two hours of HD video a day comes to about 180 GB a month; an hour of video meetings a day and no streaming is about 87 GB."),
        ("How long does 10 GB of hotspot data last?",
         "About 3 hours of HD video, 14 hours of standard-definition video, 7 hours of one-to-one video calls, or 3.5 hours of group video meetings. Mail and ordinary browsing use far less."),
        ("How long does 15 GB of hotspot data last?",
         "About 5 hours of HD video, 21 hours of standard-definition video, or 11 hours of one-to-one video calls."),
        ("How long does 50 GB of hotspot data last?",
         "About 17 hours of HD video, 71 hours of standard-definition video, 37 hours of one-to-one video calls, or 17 hours of group video meetings."),
        ("Does a laptop use more hotspot data than a phone?",
         "Usually, yes. A computer treats the hotspot like home Wi-Fi: it plays video at full resolution, syncs cloud folders and downloads system updates. Turning on Low Data Mode for the hotspot network on a Mac, or marking it as a metered connection on Windows, holds much of that back."),
    ]
    per_gb = m.table(["With 10 GB you get about", "With 15 GB", "With 50 GB", "Activity"], [
        [hours(10, r), hours(15, r), hours(50, r), n] for n, r in
        [("HD video", 3), ("Standard-definition video", 0.7), ("Group video meetings", 2.9), ("One-to-one video calls", 1.35),
         ("Music at high quality", 0.072)]])
    rates = m.table(["Activity", "Data per hour", "Source"], [
        ["Video, low quality", "Up to 0.3 GB", "Netflix"], ["Video, standard definition", "Up to 0.7 GB", "Netflix"],
        ["Video, high definition", "Up to 3 GB", "Netflix"], ["Video, 4K", "Up to 7 GB", "Netflix"],
        ["Voice call over an app", "About 0.05 GB", "Microsoft, for Teams"],
        ["One-to-one video call", "Up to about 1.35 GB", "Microsoft, for Teams"],
        ["Group meeting with video", "Up to about 2.9 GB", "Microsoft, for Teams"],
        ["Music, normal to very high quality", "0.04 to 0.14 GB", "Spotify"]])
    plan_rows = "".join(f'<tr data-gb="{gb}"><td>{gb} GB</td><td class="days">&mdash;</td><td>{plans}</td></tr>' for gb, plans in ALLOWANCES)
    faq_html = "\n".join(f"    <h3>{m.esc(q)}</h3>\n    <p>{m.esc(a)}</p>" for q, a in faq)
    body = f"""    <h1>Hotspot data calculator: how much you need, and how long it lasts</h1>
    <aside class="fn-qa" aria-label="The short answer">
      <p class="fn-k">The short answer</p>
      <p class="fn-a">Video decides it. An hour of HD video is up to 3 GB and an hour in a group video meeting up to about 2.9 GB, so 10 GB of hotspot data is roughly three hours of either. Mail, documents and ordinary browsing barely register next to that.</p>
      <p class="fn-a">If the allowance on your plan is too small for how you work, FastNet puts a Mac or Windows PC online through an app on the iPhone, on the phone&rsquo;s own data. Our speed test was on T-Mobile, so use the free 2 hours to check it on your carrier before paying.</p>
{m.CTA}
    </aside>

    <h2>Work out your month</h2>
    <style>
      .calc{{border:1px solid #303030;border-radius:14px;padding:22px;background:#111;margin:18px 0}}
      .calc label{{display:grid;grid-template-columns:1fr 92px 1fr;gap:12px;align-items:center;margin:12px 0;font-size:15px}}
      .calc input,.calc select{{background:#0a0a0a;color:#ededed;border:1px solid #444;border-radius:8px;padding:9px 10px;font-size:15px;width:100%}}
      .calc .result{{margin-top:18px;padding-top:16px;border-top:1px solid #303030;font-size:20px}}
      .calc .result strong{{color:#8ab4ff}}
      @media (max-width:600px){{.calc label{{grid-template-columns:1fr 80px}}.calc label select{{grid-column:1 / -1}}}}
    </style>
    <div class="calc" id="calc">
      <label><span>Video streaming, hours a day</span><input type="number" id="c-video" min="0" max="24" step="0.5" value="2" inputmode="decimal"><select id="c-video-q" aria-label="Video quality">{options(VIDEO, 2)}</select></label>
      <label><span>Calls and meetings, hours a day</span><input type="number" id="c-calls" min="0" max="24" step="0.5" value="1" inputmode="decimal"><select id="c-calls-q" aria-label="Kind of call">{options(CALLS, 2)}</select></label>
      <label><span>Music, hours a day</span><input type="number" id="c-music" min="0" max="24" step="0.5" value="1" inputmode="decimal"><select id="c-music-q" aria-label="Music quality">{options(MUSIC, 1)}</select></label>
      <label><span>Downloads, updates and everything else, GB a month</span><input type="number" id="c-other" min="0" step="1" value="5" inputmode="decimal"><span></span></label>
      <label><span>Days a month on the hotspot</span><input type="number" id="c-days" min="1" max="31" step="1" value="30" inputmode="numeric"><span></span></label>
      <p class="result">About <strong id="c-total">&mdash;</strong> a month, <strong id="c-daily">&mdash;</strong> on a day you use it.</p>
    </div>
    <div class="table-wrap">
      <table id="c-plans">
        <thead><tr><th>Hotspot allowance</th><th>Lasts you about</th><th>Plans that include it</th></tr></thead>
        <tbody>{plan_rows}</tbody>
      </table>
    </div>
    <p>The plans are the ones on our <a href="/hotspot-limits/">hotspot limits by carrier</a> page, checked {m.CHECKED}. The figures are upper bounds from the services themselves, so your real use is often lower.</p>

    <h2>What 10, 15 and 50 GB buy</h2>
{per_gb}

    <h2>The rates behind the numbers</h2>
{rates}
    <p>Sources: Netflix&rsquo;s {L("https://help.netflix.com/en/node/87", "data usage settings")}, Microsoft&rsquo;s {L("https://learn.microsoft.com/en-us/microsoftteams/prepare-network", "bandwidth table for Teams")} (recommended bitrates, sent and received added together, since both count against your data) and Spotify&rsquo;s {L("https://support.spotify.com/us/article/audio-quality/", "audio quality")} page. Zoom and Google Meet will differ somewhat from the Teams figures.</p>

    <h2>Ways to use less</h2>
    <ul>
      <li><strong>Lower the video quality.</strong> Standard definition uses about a quarter of what HD does.</li>
      <li><strong>Tell the computer the connection is limited.</strong> On a Mac, turn on Low Data Mode for the hotspot network. On Windows, set it as a metered connection. Both hold back updates and background syncing.</li>
      <li><strong>Turn your camera off in meetings</strong> when it is not needed. Audio alone is a small fraction of video.</li>
      <li><strong>Download on the phone.</strong> The phone&rsquo;s own data is not part of the hotspot allowance.</li>
    </ul>

    <h2>FAQ</h2>
{faq_html}
    <p class="note">Related: <a href="/hotspot-limits/">Hotspot limits by carrier and plan</a> &middot; <a href="/blog/unlimited-data-but-hotspot-slow">Unlimited data but a slow hotspot</a> &middot; <a href="/blog/make-iphone-hotspot-faster">How to make an iPhone hotspot faster</a>.</p>
    <script>
    (function () {{
      var ids = ['c-video', 'c-video-q', 'c-calls', 'c-calls-q', 'c-music', 'c-music-q', 'c-other', 'c-days'];
      function n(id) {{ var v = parseFloat(document.getElementById(id).value); return isFinite(v) && v > 0 ? v : 0; }}
      function fmt(gb) {{ return gb >= 100 ? Math.round(gb) + ' GB' : gb >= 10 ? gb.toFixed(0) + ' GB' : gb.toFixed(1) + ' GB'; }}
      function run() {{
        var days = Math.min(31, Math.max(1, n('c-days') || 1));
        var daily = n('c-video') * n('c-video-q') + n('c-calls') * n('c-calls-q') + n('c-music') * n('c-music-q');
        var other = n('c-other');
        var total = daily * days + other;
        var perDay = daily + other / days;
        document.getElementById('c-total').textContent = fmt(total);
        document.getElementById('c-daily').textContent = fmt(perDay);
        document.querySelectorAll('#c-plans tbody tr').forEach(function (row) {{
          var gb = parseFloat(row.getAttribute('data-gb')), cell = row.querySelector('.days');
          if (perDay <= 0) {{ cell.textContent = '\\u2014'; return; }}
          var d = gb / perDay;
          cell.textContent = d >= days ? 'The whole month' : d >= 1 ? Math.floor(d) + (Math.floor(d) === 1 ? ' day' : ' days') : 'Less than a day';
        }});
      }}
      ids.forEach(function (id) {{ document.getElementById(id).addEventListener('input', run); }});
      run();
    }})();
    </script>"""
    page = m.shell(url, title, desc, "Hotspot data calculator: how long 10, 15 or 50 GB lasts",
                   "Hotspot data calculator: how much you need, and how long it lasts", 4, body, faq)
    (SITE / "hotspot-limits/calculator.html").write_text(page)
    print("calculator", len(page), "bytes | title", len(title), "| description", len(desc))


# ---------------------------------------------------------------- PairVPN downloads
def pairvpn_downloads():
    url = "https://getfastnet.com/blog/pairvpn-ipa-dmg-download"
    title = "PairVPN IPA and Mac DMG Download: Where They Went | FastNet"
    desc = ("No official PairVPN IPA or Mac download is left: the App Store listing for iPhone and Mac is gone. "
            "The Windows installer is still on pairvpn.com.")
    faq = [
        ("Where can I download the PairVPN IPA?",
         "Nowhere official. Apple does not offer IPA files for download, the App Store listing was removed in October 2026, and we know of no IPA published by the developer. IPA files on third-party sites come from unknown builders."),
        ("Where is the PairVPN Mac download (DMG)?",
         "There is none. PairVPN's install page sends Mac users to the App Store, to the same listing as the iPhone app, and that listing is gone. We found no DMG on the developer's site, and the address pairvpn.com/download returns 404. The Windows installer was still linked from pairvpn.com/install on December 8, 2026."),
        ("Is it safe to install a PairVPN IPA or DMG from a mirror site?",
         "It is a real risk. A VPN app sees all of your traffic, and a file from an unknown builder may have been changed. A dead app with people still searching for it is an easy thing to wrap malware in."),
        ("Does the PairVPN Mac app work without the iPhone app?",
         "Not with an iPhone. PairVPN needs its server app running on the phone, and that app can no longer be installed from the App Store. The Android app is still on Google Play, last updated September 15, 2023."),
        ("Will PairVPN come back?",
         "Unknown. As of December 8, 2026 the developer has announced nothing, and the copyright line on its website ends at 2024."),
    ]
    status = m.table(["Download", "Status on December 8, 2026"], [
        ["iPhone app (App Store)", "Removed. The listing returns &ldquo;not found&rdquo; and Apple&rsquo;s lookup shows nothing in the US, UK or German stores."],
        ["IPA file", "Not offered officially. Apple does not hand out IPA files."],
        ["Mac app", "Removed with the iPhone app: PairVPN&rsquo;s install page sends Mac users to the same App Store listing. We found no DMG on the developer&rsquo;s site, and pairvpn.com/download returns 404."],
        ["Windows client", "Still downloadable: pairvpn.com/install links a Windows installer and the file is there. With an iPhone it needs the phone app, which can no longer be installed."],
        ["Android app (Google Play)", "Still listed, last updated September 15, 2023."]])
    faq_html = "\n".join(f"    <h3>{m.esc(q)}</h3>\n    <p>{m.esc(a)}</p>" for q, a in faq)
    body = f"""    <h1>PairVPN IPA and Mac DMG: where the downloads went</h1>
    <aside class="fn-qa" aria-label="The short answer">
      <p class="fn-k">The short answer</p>
      <p class="fn-a">There is no official download left for an iPhone or a Mac. PairVPN&rsquo;s install page sends both to one App Store listing, and that listing was removed in October 2026. The Windows installer is still on pairvpn.com, but with an iPhone it has nothing to connect to. Files offered on mirror sites are from unknown builders. If PairVPN is still installed on your iPhone or Mac, keep it: it cannot be reinstalled.</p>
      <p class="fn-a">If you used PairVPN to get a Mac or a Windows PC online through your iPhone, FastNet does that job and is maintained. It runs free for your first 2 hours of connected time, so you can check it on your carrier before paying.</p>
{m.CTA}
    </aside>
    <p class="lede">People are still searching for a PairVPN IPA and for the Mac DMG. This page says plainly what exists and what does not, as checked on December 8, 2026.</p>

    <h2>What is still available</h2>
{status}
    <p>Checked against the App Store, Apple&rsquo;s lookup service, pairvpn.com and {L("https://play.google.com/store/apps/details?id=com.pairvpn", "Google Play")}. More on the removal: <a href="/pairvpn-alternative">what happened to PairVPN</a>.</p>

    <h2>If you still have it installed</h2>
    <ul>
      <li><strong>Do not delete it.</strong> An iPhone app that has left the App Store cannot be downloaded again.</li>
      <li><strong>Do not let iOS offload it.</strong> In Settings, under App Store, turn off Offload Unused Apps. An offloaded app has to be downloaded again, and there is nothing to download.</li>
      <li><strong>Keep the Mac app.</strong> Make a copy of PairVPN in your Applications folder somewhere safe, in case the Mac is replaced or erased.</li>
      <li><strong>Expect it to stop one day.</strong> A new iPhone, or an iOS update that breaks it, ends it. It won&rsquo;t connect any more? See <a href="/blog/pairvpn-not-working">PairVPN not working</a>.</li>
    </ul>

    <h2>About IPA and DMG files from other sites</h2>
    <p>A VPN app sees everything your device sends. An IPA or DMG from a mirror site has passed through someone you cannot identify, and you have no way to compare it with the original. That is the risk, and it is larger for this kind of app than for most.</p>
    <p>Sideloading an IPA also has costs of its own. With a free Apple ID the app has to be re-signed every 7 days using a tool such as AltStore or Sideloadly; a paid developer account stretches that to a year. And a Mac client alone does not help: with an iPhone, PairVPN only works when its server app is running on the phone.</p>

    <h2>What does the same job today</h2>
    <p>PairVPN did two things. For remote access to a home network, Tailscale and WireGuard are free and maintained. For putting a computer online through an iPhone&rsquo;s data, FastNet is our own app: ProxyDeck on the iPhone, which is free, and FastNet Connect on a Mac or a Windows PC. A Mac connects over USB or a direct Wi-Fi link with Personal Hotspot off; a Windows PC joins the iPhone&rsquo;s Wi-Fi network. Like PairVPN&rsquo;s server, the iPhone app has to stay open in the foreground. It does not do remote access, Android phones or consoles. Details: <a href="/pairvpn-alternative">FastNet as a PairVPN alternative</a>.</p>

    <h2>FAQ</h2>
{faq_html}
    <p class="note">Written by the FastNet developer. FastNet is not affiliated with or endorsed by PairVPN, which is named here only to identify the product being discussed. Related: <a href="/pairvpn-alternative">PairVPN alternative</a> &middot; <a href="/blog/pairvpn-not-working">PairVPN not working?</a> &middot; <a href="/blog/pairvpn-windows-alternative">PairVPN on Windows with an iPhone</a>.</p>"""
    page = m.shell(url, title, desc, "PairVPN IPA and Mac DMG: where the downloads went",
                   "PairVPN IPA and Mac DMG: where the downloads went", 3, body, faq)
    page = page.replace(f'<div class="meta">Checked {m.CHECKED} &middot; 3 min read</div>',
                        '<div class="meta">December 4, 2026 &middot; updated December 8, 2026 &middot; 3 min read</div>')
    page = page.replace('"dateModified": "2026-12-04"', '"dateModified": "2026-12-08"')
    (SITE / "blog/pairvpn-ipa-dmg-download.html").write_text(page)
    print("pairvpn downloads", len(page), "bytes | title", len(title), "| description", len(desc))


if __name__ == "__main__":
    calculator()
    pairvpn_downloads()
