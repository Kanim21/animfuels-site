#!/usr/bin/env python3
"""Build both AnimFuels country sites from one set of sources.

    python3 _src/build.py          write the pages
    python3 _src/build.py --check  exit 1 if any built page is out of date

Shared design lives in one place:
  site.css, favicon.svg, img/        styles and images (both sites)
  _src/partials/                     head, header, switcher, footer, script, privacy
  _src/pages/<market>/<page>.html    page content, written separately for each market

Output:
  ./index.html, ./services.html      Canada, served by this repo at animfuels.ca
  ./_us/index.html, services.html    USA, copied to Kanim21/animfuels-us (animfuels.com)
                                     by .github/workflows/sync-us.yml. GitHub Pages
                                     does not publish folders starting with "_".
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "_src"

EMAIL = "kingsleyanim115@gmail.com"  # switch to info@animfuels.ca once Zoho mail works
PHONE_TEL = "+13652934478"
PHONE = "365 293 4478"

MARKETS = {
    "ca": dict(lang="en-CA", domain="animfuels.ca", out=ROOT, country="Canada",
               blurb="Diesel and gasoline delivery for gas bars, fleets, contractors, quarries and farms. Toronto, Ontario.",
               base="AnimFuels. Toronto, Ontario."),
    "us": dict(lang="en-US", domain="animfuels.com", out=ROOT / "_us", country="USA",
               blurb="Gas and diesel delivery for c-stores, fleets, contractors, quarries and ag operations.",
               base="AnimFuels."),
}
SWITCH = [("us", "en-US", "USA", "animfuels.com"), ("ca", "en-CA", "Canada", "animfuels.ca")]

# path on the domain, header nav, footer links (href, label)
PAGES = {
    "index": dict(path="", home="#top", quote="#quote", priv="#privacy", privacy=True,
                  nav=[("#services", "Delivery"), ("#customers", "Who we supply"), ("#fuel", "Fuel"),
                       ("#account", "Billing"), ("#brokers", "Brokers"), ("services.html", "Services")],
                  foot=[("#services", "Delivery"), ("#customers", "Who we supply"), ("#how", "How ordering works"),
                        ("#fuel", "Fuel grades"), ("#account", "Billing"), ("#brokers", "Brokers"),
                        ("services.html", "Services")]),
    "services": dict(path="services.html", home="index.html", quote="index.html#quote",
                     priv="index.html#privacy", privacy=False, current="services.html",
                     nav=[("index.html", "Home"), ("services.html", "Services"), ("index.html#customers", "Who we supply"),
                          ("index.html#fuel", "Fuel grades"), ("index.html#account", "Billing"),
                          ("index.html#brokers", "Brokers")],
                     foot=[("index.html", "Home"), ("services.html", "Services"), ("index.html#customers", "Who we supply"),
                           ("index.html#fuel", "Fuel grades"), ("index.html#brokers", "Brokers"),
                           ("index.html#quote", "Get pricing")]),
}


def part(name):
    return (SRC / "partials" / name).read_text()


def fill(text, values):
    def sub(m):
        key = m.group(1)
        if key not in values:
            raise KeyError(f"no value for {{{{{key}}}}}")
        return values[key]
    return re.sub(r"\{\{(\w+)\}\}", sub, text)


def read_page(market, page):
    raw = (SRC / "pages" / market / f"{page}.html").read_text()
    m = re.match(r"<!--\n(.*?)\n-->\n", raw, re.S)
    meta = dict(line.split(": ", 1) for line in m.group(1).splitlines())
    return meta, raw[m.end():]


def switcher(market, path):
    flags = {"us": part("flag-us.svg").strip(), "ca": part("flag-ca.svg").strip()}
    out = []
    for key, lang, label, domain in SWITCH:
        href = f"https://{domain}/{path}"
        if key == market:
            out.append(f'<a href="{href}" aria-current="true" aria-label="{label} site (current)">{flags[key]}<span>{label}</span></a>')
        else:
            out.append(f'<a href="{href}" hreflang="{lang}" lang="{lang}" aria-label="Switch to {label} site">{flags[key]}<span>{label}</span></a>')
    return '<nav class="country" aria-label="Country site">' + "".join(out) + "</nav>"


def build(market, page):
    mk, pg = MARKETS[market], PAGES[page]
    meta, main = read_page(market, page)
    path = pg["path"]
    current = ' aria-current="page"'
    links = lambda items, cur=None: "".join(
        f'<a href="{h}"{current if h == cur else ""}>{t}</a>' for h, t in items)
    common = dict(email=EMAIL, phone=PHONE, phone_tel=PHONE_TEL, home=pg["home"], quote=pg["quote"],
                  priv=pg["priv"], year="2026")
    header = fill(part("header.html"), dict(common, nav=links(pg["nav"], pg.get("current")),
                                            switcher=switcher(market, path)))
    footer = fill(part("footer.html"), dict(common, blurb=mk["blurb"], base=mk["base"],
                                            footlinks="".join(f'<li><a href="{h}">{t}</a></li>' for h, t in pg["foot"])))
    script = part("script.html")
    if "<form" in main:
        script = script.replace("/*FORM*/", part("form.js").strip())
    script = script.replace("/*FORM*/", "")
    head = fill(part("head.html"), dict(
        lang=mk["lang"], title=meta["title"], description=meta["description"],
        og_image=f'https://{mk["domain"]}/{meta.get("og_image", "img/hero.jpg")}',
        canonical=f'https://{mk["domain"]}/{path}',
        ca=f"https://animfuels.ca/{path}", us=f"https://animfuels.com/{path}"))
    body = fill(main, common)
    html = "\n".join([
        head,
        '<body>\n<a class="skip" href="#main">Skip to content</a>',
        part("svgdefs.html").rstrip(),
        header.rstrip(),
        '\n<main id="main">\n' + body.strip() + "\n</main>\n",
        footer.rstrip(),
        fill(part("callbar.html"), common).rstrip(),
        fill(part("privacy.html"), common).rstrip() if pg["privacy"] else "",
        script.rstrip(),
        "</body>\n</html>\n",
    ])
    return re.sub(r"\n{3,}", "\n\n", html)


def main():
    check = "--check" in sys.argv
    stale = []
    for market, mk in MARKETS.items():
        mk["out"].mkdir(exist_ok=True)
        for page in PAGES:
            target = mk["out"] / f"{page}.html"
            html = build(market, page)
            if check:
                if not target.exists() or target.read_text() != html:
                    stale.append(str(target.relative_to(ROOT)))
            else:
                target.write_text(html)
                print("wrote", target.relative_to(ROOT))
    if stale:
        print("Out of date (run python3 _src/build.py):", *stale, sep="\n  ")
        sys.exit(1)


if __name__ == "__main__":
    main()
