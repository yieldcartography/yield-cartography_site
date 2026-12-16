#!/usr/bin/env python3
"""LTFX tab go-live, 2026-12-15. Long-term FX forwards (USDPLN, EURPLN)
join the public nav right after LT, reserved for registered users.
(1) Nav sweep on every dist page and the generator templates
    (oracle_build.py, wrap_tr_dashboard_for_site.py): LTFX after LT,
    active on /ltfx/.
(2) Footer dashboards list gains "Long-term FX" after Long-term curve.
(3) access.js: '/ltfx/' added to RESERVED (the ltfx page loads it as
    ?v=5 so no stale cached copy can skip the wall).
(4) Landing card after the LT card, labelled "registered".
(5) sitemap gains /ltfx/.
(6) yc-alerts/worker.js: '/ltfx/' added to HIT_PATHS (needs wrangler deploy).
Idempotent: the nav guard matches the active variant too."""
from __future__ import annotations

import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent
DIST = SITE / "dist"
YIELDS = Path("/sessions/kind-dreamy-heisenberg/mnt/YIELDS")
if not YIELDS.exists():
    YIELDS = Path.home() / "YIELDS"

TIP = "Long-term FX forwards for the zloty: USDPLN and EURPLN to 10 years, with and without term premia"
LINK = f'<a href="/ltfx/" data-tip="{TIP}">LTFX</a>'
LT_RE = re.compile(r'(\n[ \t]*)(<a href="/lt/"(?: class="active")? data-tip="[^"]*">LT</a>)')
FOOT_OLD = '<li><a href="/lt/">Long-term curve</a></li>'
FOOT_NEW = FOOT_OLD + '<li><a href="/ltfx/">Long-term FX</a></li>'
CARD = """<a class="card" href="/ltfx/">
        <div class="card-head">
          <div class="card-label">Dashboard &middot; registered</div>
          <svg class="card-icon" viewBox="0 0 40 40" width="40" height="40" aria-hidden="true">
            <line x1="4" y1="34" x2="36" y2="34" stroke="#d8d8d8" stroke-width="1"/>
            <line x1="4" y1="24" x2="36" y2="24" stroke="#888" stroke-width="0.9" stroke-dasharray="2,2"/>
            <path d="M 4 24 L 36 9" fill="none" stroke="#1f4e79" stroke-width="2" stroke-linecap="round"/>
            <path d="M 4 24 L 36 17" fill="none" stroke="#c2522d" stroke-width="1.6" stroke-dasharray="3,2.5" stroke-linecap="round"/>
          </svg>
        </div>
        <h3>LTFX &mdash; long-term FX forwards</h3>
        <p>USDPLN and EURPLN forwards from 1 to 10 years from the government zero curves, with and without term premia, as swap points, levels and forward-to-spot ratios, with a backtest since 2005.</p>
      </a>
      """


def sweep(s: str, active: bool) -> str | None:
    if re.search(r'<a href="/ltfx/"[^>]*>LTFX</a>', s.split("</nav>")[0]):
        return None
    m = LT_RE.search(s)
    if not m:
        return None
    link = LINK.replace('href="/ltfx/"', 'href="/ltfx/" class="active"') if active else LINK
    s = s[:m.end()] + m.group(1) + link + s[m.end():]
    if FOOT_OLD in s and "Long-term FX" not in s:
        s = s.replace(FOOT_OLD, FOOT_NEW)
    return s


def main() -> int:
    changed = 0
    for p in sorted(DIST.rglob("index.html")):
        rel = str(p.relative_to(DIST))
        out = sweep(p.read_text(), rel.startswith("ltfx/"))
        if out:
            p.write_text(out)
            changed += 1
    print(f"nav swept on {changed} pages")

    acc = DIST / "assets" / "access.js"
    s = acc.read_text()
    if "'/ltfx/'" not in s:
        old = "var RESERVED = ['/vols/', '/oracle/', '/lt/', '/debt/', '/des/'];"
        assert old in s, "RESERVED line not found"
        s = s.replace(old, "var RESERVED = ['/vols/', '/oracle/', '/lt/', '/ltfx/', '/debt/', '/des/'];")
        acc.write_text(s)
        print("access.js: /ltfx/ reserved")

    land = DIST / "index.html"
    s = land.read_text()
    if 'href="/ltfx/"' not in s.split('<a class="card"', 1)[-1]:
        i = s.find('<a class="card" href="/lt/">')
        j = s.find("</a>", i) + len("</a>")
        assert i > 0
        k = j
        while s[k] in " \n\t":
            k += 1
        s = s[:k] + CARD + s[k:]
        land.write_text(s)
        print("landing: LTFX card added after LT")

    sm = DIST / "sitemap.xml"
    s = sm.read_text()
    if "/ltfx/</loc>" not in s:
        anchor = "<url><loc>https://yieldcartography.com/lt/</loc>"
        s = s.replace(anchor,
                      "<url><loc>https://yieldcartography.com/ltfx/</loc><lastmod>2026-12-15</lastmod>"
                      "<changefreq>daily</changefreq><priority>0.8</priority></url>\n  " + anchor, 1)
        sm.write_text(s)
        print("sitemap: /ltfx/ added")

    wk = SITE / "yc-alerts" / "worker.js"
    s = wk.read_text()
    if '"/ltfx/"' not in s:
        s = s.replace('"/lt/", "/debt/",', '"/lt/", "/ltfx/", "/debt/",', 1)
        assert '"/ltfx/"' in s
        wk.write_text(s)
        print("worker.js: /ltfx/ in HIT_PATHS")

    for gen in (YIELDS / "oracle_build.py", YIELDS / "wrap_tr_dashboard_for_site.py"):
        s = gen.read_text()
        out = sweep(s, False)
        if out:
            gen.write_text(out)
            print(f"{gen.name}: nav template updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
