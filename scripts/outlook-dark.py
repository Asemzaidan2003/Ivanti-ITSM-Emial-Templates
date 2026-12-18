#!/usr/bin/env python
"""Keep a tenant's Spectrum Compact brand colours in Outlook dark mode (no JS, no <style>).

Every Outlook (classic Windows, new Outlook, web, mobile) recolours text and background colours in
dark mode but never touches images. So the three brand pieces become images:
  - header band (white, logo, bottom rule)  -> assets/email/<t>/header.png
  - action button (colour + bilingual label) -> assets/email/<t>/btn-<label>-<hex>.png
  - bottom pattern bar (colour + pattern)    -> assets/email/<t>/bar-<hex>.png
Each cell keeps its background colour and alt text, so it still reads when images are blocked.
Body text, cards and pills still follow the reader's dark mode (that is what keeps them readable).

Usage (from the repo root, after node scripts/make-tenant.js for SSCL/CPC; safe to re-run):
  python -I scripts/outlook-dark.py BIHG|SSCL|CPC
Then commit + push assets/email and the tenant folder, and run node build.js.
"""
import html
import pathlib
import re
import sys

import pymupdf

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = "https://asemzaidan2003.github.io/Ivanti-ITSM-Emial-Templates/assets"
FONTS = pymupdf.Archive("C:/Windows/Fonts")
BTN_CSS = "@font-face{font-family:F;src:url(segoeuib.ttf)} div{font-family:F;font-size:15px;color:#fff;letter-spacing:0.3px;white-space:nowrap}"
ALT_FONT = "'Segoe UI',Tahoma,Arial,sans-serif"
SCALE = pymupdf.Matrix(2, 2)  # 2x for high-DPI screens

# logo file, logo display width (height is 56); pattern file and its tile size in the 600x30 bar
TENANTS = {
    "BIHG": ("group/bihg.png", 208, "bihg-pattern.png", (36, 24)),
    "SSCL": ("sscl-logo.png", 163, "sscl-pattern.png", (600, 30)),
    "CPC": ("cpc-logo.png", 120, "cpc-pattern.png", (600, 30)),
}

HEADER = re.compile(r'(<!-- Logo -->\s*)<tr><td[^>]*>\s*<img src="[^"]*" width="\d+" height="\d+" alt="([^"]*)"[^>]*>\s*</td></tr>')
BUTTON = re.compile(r'<td align="center" style="border-radius:6px; background-color:(#[0-9A-Fa-f]{6});"><a href="([^"]*)" target="_blank" style="[^"]*">(.*?)</a></td>')
BAR = re.compile(r'(<!-- Pattern bar \(bottom\) -->\s*)<tr><td[^>]*?background-color:(#[0-9A-Fa-f]{6})[^>]*>.*?</td></tr>')


def rgb(hexc):
    return tuple(int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))


def header(out, logo, w):
    doc = pymupdf.open()
    pg = doc.new_page(width=600, height=105)
    pg.draw_rect(pg.rect, color=None, fill=(1, 1, 1))
    pg.insert_image(pymupdf.Rect((600 - w) / 2, 26, (600 + w) / 2, 82), filename=str(logo))
    pg.draw_line((0, 104.5), (600, 104.5), color=rgb("#E0E1E2"), width=1)
    pg.get_pixmap(matrix=SCALE).save(out)


def bar(out, hexc, pattern, tile):
    doc = pymupdf.open()
    pg = doc.new_page(width=600, height=30)
    pg.draw_rect(pg.rect, color=None, fill=rgb(hexc))
    tw, th = tile
    for y in range(0, 30, th):
        for x in range(0, 600, tw):
            pg.insert_image(pymupdf.Rect(x, y, x + tw, y + th), filename=str(pattern))
    pg.get_pixmap(matrix=SCALE).save(out)


def button(out, hexc, label):
    """Render the label, size the button to it (36px side padding), return the width."""
    text = f"<div>{label}</div>"
    probe = pymupdf.open().new_page(width=900, height=100)
    probe.insert_htmlbox(pymupdf.Rect(0, 0, 900, 100), text, css=BTN_CSS, archive=FONTS)
    x0, y0, x1, y1 = pymupdf.Rect(*[b["bbox"] for b in probe.get_text("dict")["blocks"]][0])
    w = round(x1 - x0) + 72
    doc = pymupdf.open()
    pg = doc.new_page(width=w, height=47)
    pg.draw_rect(pg.rect, color=None, fill=rgb(hexc), radius=6 / 47)
    # faint light edge: invisible on the white card, keeps dark buttons (CPC black, SSCL navy) visible on a dark-mode card
    pg.draw_rect(pg.rect + (0.5, 0.5, -0.5, -0.5), color=(1, 1, 1), stroke_opacity=0.35, width=1, radius=6 / 46)
    dx, dy = 36 - x0, (47 - (y1 - y0)) / 2 - y0
    pg.insert_htmlbox(pymupdf.Rect(dx, dy, dx + 900, dy + 100), text, css=BTN_CSS, archive=FONTS)
    pg.get_pixmap(matrix=SCALE, alpha=True).save(out)
    return w


def slug(label):
    return re.sub(r"[^a-z0-9]+", "-", html.unescape(label).lower()).strip("-")


def main(name):
    logo, logo_w, pattern, tile = TENANTS[name]
    t = name.lower()
    out = ROOT / "assets" / "email" / t
    out.mkdir(parents=True, exist_ok=True)
    url = f"{PAGES}/email/{t}"
    header(str(out / "header.png"), ROOT / "assets" / logo, logo_w)
    made, widths = set(), {}

    def do_button(m):
        hexc, href, inner = m.group(1).upper(), m.group(2), m.group(3)
        label = re.search(r'alt="([^"]*)"', inner).group(1) if inner.startswith("<img") else inner
        key = f"btn-{slug(label.split('&nbsp;/')[0])}-{hexc[1:]}.png"
        if key not in widths:
            widths[key] = button(str(out / key), hexc, label)
        return (f'<td align="center" style="border-radius:6px; background-color:{hexc};">'
                f'<a href="{href}" target="_blank" style="display:block; border-radius:6px; text-decoration:none;">'
                f'<img src="{url}/{key}" width="{widths[key]}" height="47" alt="{label}" style="display:block; border:0; '
                f'color:#FFFFFF; font-family:{ALT_FONT}; font-size:15px; font-weight:700;"></a></td>')

    def do_bar(m):
        hexc = m.group(2).upper()
        key = f"bar-{hexc[1:]}.png"
        if key not in made:
            bar(str(out / key), hexc, ROOT / "assets" / pattern, tile)
            made.add(key)
        return (f'{m.group(1)}<tr><td height="30" style="height:30px; background-color:{hexc}; font-size:0; line-height:0;">'
                f'<img src="{url}/{key}" width="600" height="30" alt="" style="display:block; border:0; width:600px; height:30px;"></td></tr>')

    files = sorted((ROOT / name).glob("Spectrum-Compact*/**/*.html"))
    for f in files:
        h = f.read_text(encoding="utf-8")
        h, a = HEADER.subn(lambda m: f'{m.group(1)}<tr><td align="center" style="padding:0; background-color:#FFFFFF; font-size:0; line-height:0;">'
                           f'<img src="{url}/header.png" width="600" height="105" alt="{m.group(2)}" style="display:block; border:0; width:600px; height:auto;"></td></tr>', h)
        h, b = BUTTON.subn(do_button, h)
        h, c = BAR.subn(do_bar, h)
        if (a, b, c) != (1, 1, 1):
            sys.exit(f"{f.relative_to(ROOT)}: header/button/bar matched {a}/{b}/{c}, expected 1/1/1")
        f.write_text(h, encoding="utf-8")
    print(f"{name}: {len(files)} emails, {len(widths)} buttons, {len(made)} bars -> assets/email/{t}/")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].upper() not in TENANTS:
        sys.exit(f"usage: python -I scripts/outlook-dark.py {'|'.join(TENANTS)}")
    main(sys.argv[1].upper())
