#!/usr/bin/env python3
"""Builds carriers.json for make_hotspot_pages.py.

Every figure was read from the carrier's own site on 2026-12-04 and checked
against the saved copy in dl/. Where a carrier's pages disagree or say nothing,
the page says so instead of picking a number. Carrier text is paraphrased, not
quoted. Mint Mobile and US Mobile are absent: their sites refused scripted
requests, so nothing could be confirmed.
"""
import json
import sys

L = lambda href, text: f'<a href="{href}" rel="nofollow">{text}</a>'


def fastnet(carrier):
    return (f"If the allowance keeps running out, FastNet puts a Mac or Windows PC online through an app on the iPhone, "
            f"on the phone&rsquo;s own data. Our speed test was on T-Mobile and we have not measured it on {carrier}, so "
            f"use the free 2 hours to check it on your line before paying.")


def tell(slow):
    return {"h2": "How to tell that you have hit the limit", "blocks": [{"p":
        "Run a speed test on the iPhone, on cellular. Then, in the same spot, run it on the laptop through the hotspot. "
        f"If the phone is fast and the laptop is stuck at {slow}, the hotspot allowance is used up and no setting will "
        "change it before the next bill. If both are slow, it is signal: see "
        '<a href="/blog/make-iphone-hotspot-faster">how to make an iPhone hotspot faster</a>.'}]}


def options(first, carrier):
    return {"h2": "If the allowance is not enough", "blocks": [{"list": first + [
        "<strong>Download on the phone.</strong> The phone&rsquo;s own data is not part of the hotspot allowance. For a "
        "large file, download it on the iPhone and move it to the computer by cable, or by AirDrop to a Mac.",
        "<strong>Send the computer&rsquo;s traffic out as the phone&rsquo;s own data.</strong> That is what FastNet does, "
        "for an iPhone with a Mac or a Windows PC. Its limits: the iPhone app has to stay open in the foreground, and "
        + ("our speed figures come from one T-Mobile line." if carrier == "T-Mobile" else
           f"we have measured speeds only on T-Mobile, not on {carrier}.")
        + " It does not change your plan&rsquo;s terms. The first 2 hours of connected time are free, so you can find "
        "out on your own line."]}]}


RELATED = [("/hotspot-limits/", "Hotspot limits on every carrier we have checked"),
           ("/blog/does-usb-tethering-use-hotspot-data", "Does USB tethering use hotspot data?"),
           ("/blog/make-iphone-hotspot-faster", "How to make an iPhone hotspot faster")]

carriers = []

# ---------------------------------------------------------------- Cricket
carriers.append(dict(
    slug="cricket", name="Cricket Wireless",
    title="Cricket Hotspot Limit by Plan: 50 GB, 15 GB or None | FastNet",
    description="Cricket hotspot data by plan: 50 GB on Supreme Unlimited, 15 GB on Smart Unlimited, an add-on on Select, "
                "none on the rest. From Cricket's site, December 4, 2026.",
    og_title="Cricket hotspot limit: 50 GB, 15 GB, an add-on, or none",
    h1="Cricket hotspot limit: 50 GB, 15 GB, an add-on, or none",
    answer="Cricket gives the hotspot a monthly allowance that depends on the plan: 50 GB on Supreme Unlimited and 15 GB on "
           "Smart Unlimited. Select Unlimited includes none but can add 10 GB for $10 a month. Sensible 10GB and the "
           "multi-month plans have no hotspot at all. When the allowance runs out, hotspot speed drops to 128 Kbps until "
           "the bill cycle ends.",
    fastnet=fastnet("Cricket"),
    lede="Cricket runs on AT&amp;T&rsquo;s network. The figures below are from Cricket&rsquo;s plan pages and support "
         "articles as they read on December 4, 2026.",
    summary=[("Supreme Unlimited", "50 GB a month", "128 Kbps"), ("Smart Unlimited", "15 GB a month", "128 Kbps"),
             ("Select Unlimited", "None; 10 GB add-on for $10", "128 Kbps"),
             ("Sensible 10GB, 12-Month and 3-Month Unlimited", "None", "&mdash;")],
    sections=[
        {"h2": "Hotspot data on each Cricket plan", "blocks": [
            {"head": ["Plan", "Hotspot included", "After it runs out", "Hotspot add-on"], "rows": [
                ["Supreme Unlimited", "50 GB a month per line", "128 Kbps for the rest of the bill cycle", "10 GB for $10 (see note)"],
                ["Smart Unlimited", "15 GB a month per line", "128 Kbps for the rest of the bill cycle", "10 GB for $10 (see note)"],
                ["Select Unlimited", "None", "&mdash;", "10 GB for $10 a month"],
                ["Sensible 10GB", "None", "&mdash;", "Not available"],
                ["12-Month Unlimited", "None", "&mdash;", "Not available"],
                ["3-Month Unlimited", "None", "&mdash;", "Not available"]]},
            {"p": "Sources: Cricket&rsquo;s " + L("https://www.cricketwireless.com/plans/phone", "phone plans") + ", "
                  + L("https://www.cricketwireless.com/cell-phone-plans/all-plans", "plan terms") + " and "
                  + L("https://www.cricketwireless.com/plans/features", "add-ons") + " pages. A note on the add-ons page "
                  "names only Select Unlimited and some retired plans, while the add-on&rsquo;s own card also lists "
                  "Supreme and Smart. If you are on one of those two, look in the myCricket app before counting on it."}]},
        {"h2": "What the limit means in practice", "blocks": [{"list": [
            "<strong>It is an allowance per line, per month.</strong> It resets with the bill cycle. Add-on data expires at "
            "the end of the cycle too.",
            "<strong>Until it runs out, the hotspot is as fast as the plan.</strong> Cricket states no separate hotspot speed cap.",
            "<strong>128 Kbps is close to unusable on a laptop.</strong> A 5 MB web page takes about five minutes at that speed.",
            "<strong>A cable counts the same.</strong> Cricket&rsquo;s support page describes up to six devices connected "
            "over Wi-Fi or a USB cable as hotspot use."]}]},
        {"h2": "How to check your hotspot usage", "blocks": [{"p":
            "In the myCricket app, open Usage at the bottom of the screen. On the web, sign in and go to Account, then "
            "Usage. Cricket&rsquo;s " + L("https://www.cricketwireless.com/support/account-management/view-data-usage", "support page")
            + " says hotspot data and phone data are shown separately."}]},
        tell("around 0.1 Mbps"),
        options(["<strong>Buy the add-on.</strong> 10 GB of hotspot data for $10, once or every month.",
                 "<strong>Move up a plan.</strong> Smart Unlimited to Supreme Unlimited takes the hotspot from 15 GB to 50 GB."], "Cricket"),
    ],
    faq=[("Does Cricket have unlimited hotspot?",
          "No. The most hotspot data a current Cricket plan includes is 50 GB a month, on Supreme Unlimited. After the allowance, hotspot speed drops to 128 Kbps."),
         ("Which Cricket plans include hotspot?",
          "Supreme Unlimited includes 50 GB a month and Smart Unlimited includes 15 GB. Select Unlimited includes none but can add 10 GB for $10 a month. Sensible 10GB and the 12-month and 3-month plans have no hotspot option."),
         ("How fast is Cricket's hotspot after the allowance is used?",
          "Cricket's plan terms say hotspot speed is slowed to 128 Kbps for the rest of the bill cycle."),
         ("Does USB tethering count against Cricket's hotspot data?",
          "Yes. Cricket's support page treats devices connected over Wi-Fi or a USB cable the same way.")],
    related=RELATED))

# ---------------------------------------------------------------- Google Fi
carriers.append(dict(
    slug="google-fi", name="Google Fi",
    title="Google Fi Hotspot Limit: 50 GB, 25 GB or None | FastNet",
    description="Google Fi hotspot by plan: 50 GB on Unlimited Premium, 25 GB on Standard, none on Essentials, $10 per "
                "GB on Flexible. From Google's pages, December 4, 2026.",
    og_title="Google Fi hotspot limit: 50 GB, 25 GB, none, or $10 per GB",
    h1="Google Fi hotspot limit: 50 GB, 25 GB, none, or $10 per GB",
    answer="Google Fi gives hotspot tethering a monthly allowance per person: 50 GB on Unlimited Premium and 25 GB on "
           "Unlimited Standard. Unlimited Essentials has no hotspot at all. On the Flexible plan the hotspot has no "
           "allowance of its own and uses plan data at $10 per GB.",
    fastnet=fastnet("Google Fi"),
    lede="The figures below are from Google Fi&rsquo;s plans page and help centre as they read on December 4, 2026.",
    summary=[("Unlimited Premium", "50 GB a month per person", "Not stated by Google"),
             ("Unlimited Standard", "25 GB a month per person", "Not stated by Google"),
             ("Unlimited Essentials", "None", "&mdash;"),
             ("Flexible", "Uses plan data at $10 per GB", "256 kbps after 15 GB unless you pay to continue")],
    sections=[
        {"h2": "Hotspot data on each Google Fi plan", "blocks": [
            {"head": ["Plan", "Hotspot tethering", "The plan&rsquo;s overall data limit"], "rows": [
                ["Unlimited Premium", "50 GB a month per person", "Slows to 256 kbps after 100 GB"],
                ["Unlimited Standard", "25 GB a month per person", "Slows to 256 kbps after 50 GB"],
                ["Unlimited Essentials", "None", "Slows to 256 kbps after 30 GB"],
                ["Flexible", "No separate allowance; uses plan data at $10 per GB", "Slows to 256 kbps after 15 GB unless you pay $10 per GB to continue"]]},
            {"p": "Sources: Google Fi&rsquo;s " + L("https://fi.google.com/about/plans", "plans page") + ", its help article on "
                  + L("https://support.google.com/fi/answer/9462101", "data limits") + " and its help article on "
                  + L("https://support.google.com/fi/answer/6182204", "tethering") + "."}]},
        {"h2": "What the limit means in practice", "blocks": [{"list": [
            "<strong>The hotspot limit is separate from the plan&rsquo;s data limit, and smaller.</strong> Hotspot use also "
            "counts toward the plan&rsquo;s monthly high-speed data.",
            "<strong>Google does not say what happens after 25 GB or 50 GB.</strong> We found no page stating whether the "
            "hotspot stops or slows once its own allowance is used, or whether buying more data extends it.",
            "<strong>Up to 10 devices can connect at once.</strong>",
            "<strong>A cable counts the same.</strong> Google&rsquo;s tethering article covers Wi-Fi, USB and Bluetooth as one feature."]}]},
        {"h2": "How to check your hotspot usage", "blocks": [{"p":
            "Open the Google Fi app, and on the Home tab choose View details. Google says the phone and any tethered "
            "devices are listed separately, and that usage takes about a day to show up."}]},
        tell("a small fraction of the phone&rsquo;s speed"),
        options(["<strong>Move up a plan.</strong> Unlimited Standard to Unlimited Premium takes the hotspot from 25 GB to 50 GB. "
                 "From Unlimited Essentials, any other plan adds a hotspot."], "Google Fi"),
    ],
    faq=[("Does Google Fi Unlimited Essentials include hotspot?",
          "No. Google's plan and help pages say Unlimited Essentials has no hotspot capability."),
         ("How much hotspot data does Google Fi include?",
          "50 GB a month per person on Unlimited Premium and 25 GB on Unlimited Standard. The Flexible plan has no separate hotspot allowance; hotspot use is billed as plan data at $10 per GB."),
         ("What happens after the Google Fi hotspot allowance is used?",
          "Google's pages do not say. They state the 25 GB and 50 GB limits and, separately, that a plan's overall data slows to 256 kbps after its own limit."),
         ("How many devices can use a Google Fi hotspot?",
          "Up to 10 at the same time, according to Google's plans page.")],
    related=RELATED))

# ---------------------------------------------------------------- Verizon
carriers.append(dict(
    slug="verizon", name="Verizon",
    title="Verizon Hotspot Limit by Plan: 10 GB to 200 GB | FastNet",
    description="Verizon hotspot data by plan: 10 GB on Simplicity, 30 GB on Unlimited Plus, 200 GB on Ultimate, none "
                "on Welcome, and the speed after. Checked December 4, 2026.",
    og_title="Verizon hotspot limit: 10 GB to 200 GB, then slowed",
    h1="Verizon hotspot limit: 10 GB to 200 GB, then slowed",
    answer="Verizon&rsquo;s current plans include between 10 GB and 200 GB of hotspot data a month, and Unlimited Welcome "
           "includes none. After the allowance the hotspot keeps working at a reduced speed: 1 Mbps on the Simplicity "
           "Plan, and 600 Kbps on Unlimited Plus unless you are on 5G Ultra Wideband.",
    fastnet=fastnet("Verizon"),
    lede="The figures below are from Verizon&rsquo;s plan terms and support pages as they read on December 4, 2026. "
         "Two of them differ between Verizon&rsquo;s own pages, and both versions are given.",
    summary=[("Simplicity Plan", "10 GB a month", "1 Mbps"),
             ("Unlimited Plus", "30 GB a month", "3 Mbps on 5G Ultra Wideband, 600 Kbps otherwise"),
             ("Unlimited Ultimate", "200 GB a month", "6 Mbps (plan terms) or 4 Mbps (hotspot FAQ)"),
             ("Unlimited Welcome", "None", "&mdash;")],
    sections=[
        {"h2": "Hotspot data on each Verizon plan", "blocks": [
            {"head": ["Plan", "Hotspot included", "After it runs out"], "rows": [
                ["Simplicity Plan", "10 GB a month", "1 Mbps for the rest of the billing month"],
                ["Verizon One (mobile and home bundle)", "10 GB a month", "1 Mbps"],
                ["Unlimited Plus", "30 GB a month", "3 Mbps on 5G Ultra Wideband, 600 Kbps on 5G and 4G LTE"],
                ["Unlimited Ultimate", "200 GB a month, sold as unlimited", "6 Mbps in the plan terms; 4 Mbps in the hotspot FAQ"],
                ["Unlimited Welcome", "None", "&mdash;"]]},
            {"p": "Sources: Verizon&rsquo;s " + L("https://www.verizon.com/support/important-plan-information/", "important plan information")
                  + ", " + L("https://www.verizon.com/support/mobile-hotspot-faqs/", "mobile hotspot FAQs") + " and "
                  + L("https://www.verizon.com/plans/unlimited/myplan", "plans page") + "."}]},
        {"h2": "The hotspot perks", "blocks": [
            {"head": ["Perk", "Hotspot data", "After it runs out", "Price"], "rows": [
                ["100 GB Mobile Hotspot", "100 GB a month", "Up to 3 Mbps on 5G Ultra Wideband, 600 Kbps on 5G and 4G LTE", "$10 a month"],
                ["Unlimited Mobile Hotspot", "200 GB a month", "Up to 4 Mbps on 5G Ultra Wideband, 600 Kbps on 5G and 4G LTE", "$20 a month in the perk FAQ; $15 in the Simplicity terms"]]},
            {"p": "Verizon&rsquo;s " + L("https://www.verizon.com/support/hotspot-perk-faqs/", "hotspot perk FAQs")
                  + " say a perk adds to whatever hotspot data the plan already includes. The perks are offered on "
                  "Simplicity, Unlimited Plus and Unlimited Welcome, and not on Unlimited Ultimate."}]},
        {"h2": "What the limit means in practice", "blocks": [{"list": [
            "<strong>The unlimited part is for the phone.</strong> Verizon&rsquo;s plan terms restrict unlimited data to use on the smartphone itself.",
            "<strong>The hotspot is not cut off.</strong> It slows down, and how much depends on the plan and on whether you are in 5G Ultra Wideband coverage.",
            "<strong>Up to 10 devices can connect at once.</strong>",
            "<strong>Verizon states no speed cap inside the allowance.</strong>"]}]},
        {"h2": "How to check your hotspot usage", "blocks": [{"p":
            "Verizon&rsquo;s perk FAQ says the plan&rsquo;s hotspot allowance is tracked in My Verizon. Its data usage FAQ says "
            "hotspot use on a phone does not show separately on the usage page, so what you see may depend on the plan. "
            "For overall data, Verizon lists calling #DATA."}]},
        tell("about 0.6 to 1 Mbps"),
        options(["<strong>Add a hotspot perk.</strong> 100 GB for $10 a month is the cheapest way to more hotspot data on Verizon.",
                 "<strong>Move up a plan.</strong> Unlimited Plus includes 30 GB and Unlimited Ultimate 200 GB."], "Verizon"),
    ],
    faq=[("Does Verizon have unlimited hotspot?",
          "Not at full speed. Unlimited Ultimate is sold with unlimited hotspot, but Verizon's terms slow it after 200 GB a month, to 6 Mbps in the plan terms and 4 Mbps in the hotspot FAQ. The Unlimited Mobile Hotspot perk works the same way, with 200 GB before it slows."),
         ("Does Verizon Unlimited Welcome include hotspot?",
          "No. Verizon's plans page says mobile hotspot is not included on Unlimited Welcome. A hotspot perk can be added for a monthly fee."),
         ("How fast is Verizon's hotspot after the allowance is used?",
          "1 Mbps on the Simplicity Plan. On Unlimited Plus, 3 Mbps on 5G Ultra Wideband and 600 Kbps on 5G and 4G LTE."),
         ("How much hotspot data does the Verizon Simplicity Plan include?",
          "10 GB a month, then 1 Mbps for the rest of the billing month.")],
    related=RELATED))

# ---------------------------------------------------------------- AT&T
carriers.append(dict(
    slug="att", name="AT&T",
    title="AT&T Hotspot Limit by Plan: 3 GB to 250 GB | FastNet",
    description="AT&T hotspot data by plan: 250 GB on Elite 2.0, 100 GB on Premium 2.0, 50 GB on Extra 2.0, 3 GB on "
                "Value 2.0, then 128 Kbps. From AT&T's site, December 4, 2026.",
    og_title="AT&T hotspot limit: 3 GB to 250 GB, then 128 Kbps",
    h1="AT&amp;T hotspot limit: 3 GB to 250 GB, then 128 Kbps",
    answer="AT&amp;T&rsquo;s unlimited plans include hotspot data per line each month: 250 GB on Elite 2.0, 100 GB on "
           "Premium 2.0, 50 GB on Extra 2.0 and 3 GB on Value 2.0. After that, hotspot speed drops to at most 128 Kbps "
           "until the next bill.",
    fastnet=fastnet("AT&amp;T"),
    lede="The figures below are from AT&amp;T&rsquo;s wireless plans page, each plan&rsquo;s terms and its support "
         "articles as they read on December 4, 2026.",
    summary=[("Elite 2.0", "250 GB a month per line", "128 Kbps"), ("Premium 2.0", "100 GB a month per line", "128 Kbps"),
             ("Extra 2.0", "50 GB a month per line", "128 Kbps"), ("Value 2.0", "3 GB a month per line", "128 Kbps"),
             ("AT&amp;T 55+", "10 GB a month", "128 Kbps")],
    sections=[
        {"h2": "Hotspot data on each AT&amp;T plan", "blocks": [
            {"head": ["Plan", "Hotspot included", "After it runs out", "Hotspot add-on"], "rows": [
                ["Elite 2.0", "250 GB a month per line", "At most 128 Kbps", "10 GB for $15"],
                ["Premium 2.0", "100 GB a month per line", "At most 128 Kbps", "10 GB for $15"],
                ["Extra 2.0", "50 GB a month per line", "At most 128 Kbps", "10 GB for $15"],
                ["Value 2.0", "3 GB a month per line", "At most 128 Kbps", "Not listed as eligible"],
                ["AT&amp;T 55+", "10 GB a month", "At most 128 Kbps", "Not stated"]]},
            {"p": "Sources: AT&amp;T&rsquo;s " + L("https://www.att.com/plans/wireless/", "wireless plans page") + " with each "
                  "plan&rsquo;s terms, and its support article on " + L("https://www.att.com/support/article/wireless/KM1009376/", "using the hotspot")
                  + ". The AT&amp;T 4GB plan lists mobile hotspot as a feature and states no separate hotspot allowance."}]},
        {"h2": "What the limit means in practice", "blocks": [{"list": [
            "<strong>It is an allowance per line, per month.</strong> It resets with the bill.",
            "<strong>128 Kbps is close to unusable on a laptop.</strong> AT&amp;T&rsquo;s own plans page says hotspot use at that "
            "speed is not fully functional. A 5 MB web page takes about five minutes.",
            "<strong>A cable counts the same.</strong> AT&amp;T describes the hotspot as sharing over USB, Bluetooth or Wi-Fi.",
            "<strong>AT&amp;T states no speed cap inside the allowance.</strong>"]}]},
        {"h2": "How to check your hotspot usage", "blocks": [{"p":
            "AT&amp;T&rsquo;s " + L("https://www.att.com/support/article/wireless/KM1090171/", "support article")
            + " says to open the wireless usage centre in your account, pick the number, and look at the Data tab. "
            "Dialling *3282# shows data used since the last bill, which is overall data and not hotspot alone."}]},
        tell("around 0.1 Mbps"),
        options(["<strong>Buy the add-on.</strong> 10 GB of hotspot data for $15, once or every month, on Elite, Premium and Extra 2.0.",
                 "<strong>Move up a plan.</strong> Value 2.0 to Extra 2.0 takes the hotspot from 3 GB to 50 GB."], "AT&amp;T"),
    ],
    faq=[("Does AT&T have unlimited hotspot?",
          "No. The most hotspot data a current AT&T plan includes is 250 GB a month per line, on Elite 2.0. After the allowance, hotspot speed drops to at most 128 Kbps."),
         ("How much hotspot data does AT&T Value 2.0 include?",
          "3 GB a month per line, then at most 128 Kbps. AT&T's support article does not list Value 2.0 among the plans that can buy the 10 GB hotspot add-on."),
         ("How fast is AT&T's hotspot after the allowance is used?",
          "At most 128 Kbps until the next bill, on every current plan that includes hotspot data."),
         ("Does USB tethering count against AT&T's hotspot data?",
          "Yes. AT&T describes the hotspot as sharing your connection over USB, Bluetooth or Wi-Fi.")],
    related=RELATED))

# ---------------------------------------------------------------- T-Mobile
carriers.append(dict(
    slug="t-mobile", name="T-Mobile",
    title="T-Mobile Hotspot Limit: 250 GB, 60 GB or 3G Speed | FastNet",
    description="T-Mobile hotspot data on the T-Mix plans: 250 GB on Loaded, 60 GB on More, unlimited at 3G speed on "
                "Standard. From T-Mobile's site, December 4, 2026.",
    og_title="T-Mobile hotspot limit: 250 GB, 60 GB, or 3G speed",
    h1="T-Mobile hotspot limit: 250 GB, 60 GB, or 3G speed",
    answer="T-Mobile&rsquo;s current T-Mix plans give the hotspot 250 GB of high-speed data a month on Loaded and 60 GB on "
           "More. Standard has no high-speed hotspot data: its hotspot is unlimited at 3G speed. T-Mobile&rsquo;s plans "
           "page says nothing about a hotspot on Saver.",
    fastnet="If the high-speed allowance keeps running out, FastNet puts a Mac or Windows PC online through an app on the "
            "iPhone, on the phone&rsquo;s own data. On our own T-Mobile line the slowed hotspot measured 0.21 Mbps and the "
            "same SIM measured 306 Mbps through FastNet a minute later. Your speeds depend on signal and plan, so use the "
            "free 2 hours to check it on your line before paying.",
    lede="The figures below are from T-Mobile&rsquo;s plans page, its network policy and its support articles as they "
         "read on December 4, 2026. The detailed terms of the T-Mix plans did not load for us, so the speed after the "
         "allowance comes from T-Mobile&rsquo;s general policy and is marked as such.",
    summary=[("T-Mix Loaded", "250 GB a month at high speed", "Up to 600 kbps (general policy)"),
             ("T-Mix More", "60 GB a month at high speed", "Up to 600 kbps (general policy)"),
             ("T-Mix Standard", "None at high speed", "Unlimited at 3G speed"),
             ("T-Mix Saver", "Not stated on the plans page", "&mdash;")],
    sections=[
        {"h2": "Hotspot data on each T-Mobile plan", "blocks": [
            {"head": ["Plan", "High-speed hotspot data", "Otherwise"], "rows": [
                ["T-Mix Loaded", "250 GB a month", "Slowed after the allowance; T-Mobile&rsquo;s general policy gives up to 600 kbps"],
                ["T-Mix More", "60 GB a month", "Slowed after the allowance; T-Mobile&rsquo;s general policy gives up to 600 kbps"],
                ["T-Mix Standard", "None", "Unlimited hotspot at 3G speed"],
                ["T-Mix Saver", "Not stated on the plans page", "&mdash;"]]},
            {"p": "Sources: T-Mobile&rsquo;s " + L("https://www.t-mobile.com/cell-phone-plans", "plans page") + ", its "
                  + L("https://www.t-mobile.com/responsibility/consumer-info/policies/internet-service", "internet service policy")
                  + " and its support article on " + L("https://www.t-mobile.com/support/plans-features/smartphone-mobile-hotspot-wi-fi-sharing--tethering", "mobile hotspot")
                  + ". The policy says that once a plan&rsquo;s tethering allotment is used, tethering continues at a maximum "
                  "of 600 kbps, which it calls 3G speeds."}]},
        {"h2": "What the limit means in practice", "blocks": [{"list": [
            "<strong>The hotspot is not cut off.</strong> It slows down for the rest of the billing cycle.",
            "<strong>600 kbps is a ceiling.</strong> On our own line the slowed hotspot measured 0.21 Mbps.",
            "<strong>The phone comes first.</strong> T-Mobile&rsquo;s policy says data used on the phone is prioritised over tethering data.",
            "<strong>Up to 10 devices can connect at once,</strong> and the hotspot only works in 5G and 4G LTE coverage."]}]},
        {"h2": "How to check your hotspot usage", "blocks": [{"p":
            "Sign in at T-Mobile.com and open Usage, then Data. T-Mobile&rsquo;s support article says that view shows how "
            "much mobile hotspot data you have used. The short code #932# shows overall data, not hotspot alone."}]},
        tell("well under 1 Mbps"),
        options(["<strong>Move up a plan.</strong> T-Mix More to T-Mix Loaded takes the high-speed hotspot from 60 GB to 250 GB.",
                 "<strong>Ask about a hotspot data pass.</strong> T-Mobile&rsquo;s support article describes a 10 GB pass for "
                 "some older plans. It gives no price and does not name the T-Mix plans, so check your account."], "T-Mobile"),
    ],
    faq=[("Does T-Mobile have unlimited hotspot?",
          "Not at full speed. T-Mix Standard's hotspot is unlimited at 3G speed with no high-speed data. Loaded and More include 250 GB and 60 GB of high-speed hotspot data a month and slow down after that."),
         ("How fast is T-Mobile's hotspot after the allowance is used?",
          "T-Mobile's internet service policy says tethering continues at a maximum of 600 kbps, which it describes as 3G speeds. On our own T-Mobile line the slowed hotspot measured 0.21 Mbps."),
         ("How do I check T-Mobile hotspot usage?",
          "Sign in at T-Mobile.com and open Usage, then Data. T-Mobile's support article says that view shows how much mobile hotspot data you have used."),
         ("Does T-Mix Saver include a hotspot?",
          "T-Mobile's plans page does not say. It lists hotspot figures for Standard, More and Loaded only.")],
    related=RELATED))

# ---------------------------------------------------------------- Metro
carriers.append(dict(
    slug="metro", name="Metro by T-Mobile",
    title="Metro by T-Mobile Hotspot Limit: 8, 10 or 25 GB | FastNet",
    description="Metro by T-Mobile hotspot data by plan: 25 GB on the $60 plan, 8 GB on $50, 10 GB on $35 and $30, none "
                "listed on $40 and $25. From Metro's site, December 4, 2026.",
    og_title="Metro by T-Mobile hotspot limit: 8, 10 or 25 GB",
    h1="Metro by T-Mobile hotspot limit: 8, 10 or 25 GB",
    answer="Metro names its plans by price. The $60 plan includes 25 GB of hotspot data a month, the $50 plan 8 GB, and "
           "the $35 and $30 plans 10 GB each. The $40 and $25 plans list no hotspot. After the allowance Metro slows "
           "tethering for the rest of the service cycle, and it does not say to what speed.",
    fastnet=fastnet("Metro"),
    lede="Metro runs on T-Mobile&rsquo;s network. The figures below are from Metro&rsquo;s phone plans page and its "
         "policies as they read on December 4, 2026. Plan prices are the ones on that page for a single line.",
    summary=[("$60 plan", "25 GB a month", "Slowed; speed not stated"), ("$50 plan", "8 GB a month", "Slowed; speed not stated"),
             ("$35 and $30 plans", "10 GB a month", "Slowed; speed not stated"), ("$40 and $25 plans", "None listed", "&mdash;")],
    sections=[
        {"h2": "Hotspot data on each Metro plan", "blocks": [
            {"head": ["Plan (one line)", "Hotspot included"], "rows": [
                ["$60 a month, unlimited premium data", "25 GB a month"],
                ["$50 a month with AutoPay", "8 GB a month"],
                ["$35 a month with AutoPay, Mexico and Canada included", "10 GB a month"],
                ["$30 a month with AutoPay, web exclusive", "10 GB a month"],
                ["$40 a month", "None listed"],
                ["$25 a month with AutoPay, bring your own phone", "None listed"]]},
            {"p": "Sources: Metro&rsquo;s " + L("https://www.metrobyt-mobile.com/phone-plans", "phone plans page") + " and its "
                  + L("https://www.metrobyt-mobile.com/terms-and-conditions/open-internet", "open internet policy")
                  + ". The $40 and $25 plans do not say &ldquo;no hotspot&rdquo;; a hotspot is simply absent from their details."}]},
        {"h2": "Extra data", "blocks": [
            {"head": ["Add-on", "Price"], "rows": [["2 GB extra monthly data", "$5 a month"], ["5 GB extra monthly data", "$10 a month"],
                                                   ["10 GB extra monthly data", "$20 a month"]]},
            {"p": "Metro&rsquo;s " + L("https://www.metrobyt-mobile.com/phone-plans/add-on-services", "add-ons page")
                  + " describes each as extra data for the phone or the hotspot. It does not say which plans can take them."}]},
        {"h2": "What the limit means in practice", "blocks": [{"list": [
            "<strong>The hotspot is slowed, not cut off.</strong> Metro&rsquo;s policy gives no speed for it.",
            "<strong>The unlimited part is for the phone.</strong> The same policy says unlimited high-speed data is for use on the smartphone only.",
            "<strong>The phone comes first.</strong> Use on the phone is prioritised over tethering.",
            "<strong>Metro gives two device limits.</strong> Its policy says up to 10 devices; its how-to page says up to five."]}]},
        {"h2": "How to check your usage", "blocks": [{"p":
            "In the myMetro app, open My Account, then Account History, then Usage History. Metro&rsquo;s "
            + L("https://www.metrobyt-mobile.com/support/account/usage", "support page") + " does not describe a separate hotspot figure."}]},
        tell("a small fraction of the phone&rsquo;s speed"),
        options(["<strong>Add extra monthly data.</strong> 2, 5 or 10 GB, if your plan can take it.",
                 "<strong>Move up a plan.</strong> The $60 plan has the most hotspot data, 25 GB."], "Metro"),
    ],
    faq=[("How much hotspot data does Metro by T-Mobile include?",
          "25 GB a month on the $60 plan, 8 GB on the $50 plan, and 10 GB on the $35 and $30 plans. The $40 and $25 plans list no hotspot."),
         ("Does Metro by T-Mobile have unlimited hotspot?",
          "No. The most hotspot data a current Metro plan includes is 25 GB a month. After the allowance, tethering is slowed for the rest of the service cycle."),
         ("How fast is Metro's hotspot after the allowance is used?",
          "Metro's open internet policy says tethering is slowed for the rest of the service cycle and gives no speed."),
         ("Can I add hotspot data on Metro?",
          "Metro sells extra monthly data in 2 GB, 5 GB and 10 GB sizes for $5, $10 and $20 a month, described as data for the phone or the hotspot. Its page does not say which plans can add them.")],
    related=RELATED))

# Visible's page was written by hand first (hotspot-limits/visible.html); only its summary is needed here.
carriers.append(dict(slug="visible", name="Visible", summary_only=True,
                     summary=[("Visible", "Unlimited data", "Capped at 5 Mbps from the start"),
                              ("Visible+", "Unlimited data", "Capped at 10 Mbps from the start"),
                              ("Visible+ Pro", "Unlimited data", "Capped at 15 Mbps from the start")]))

json.dump({"carriers": carriers}, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print(len(carriers), "carriers written")
