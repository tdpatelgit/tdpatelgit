"""Draws the profile images in assets/ in the style of nst-portfolio-project.

Needs: pip install fonttools brotli uharfbuzz pillow
Run:   python build.py ../nst-portfolio-project
"""
import base64
import io
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from PIL import Image

SITE = Path(sys.argv[1])
OUT = Path(__file__).parent / "assets"
W, CELL, LEFT = 760, 19, 40     # sheet width, dot spacing, left margin

# same colours as the site's style.css
THEMES = {
    "light": dict(bg="#e8dfcc", dot="#2b2b2b", dot_o=.13, surface="#f4eee1", text="#2b2b2b", muted="#5a554c",
                  accent="#a84608", blue="#86e0e8", info="#065c82", hi="#e8741f", border="#2b2b2b", shadow="#2b2b2b"),
    "dark": dict(bg="#2b2b2b", dot="#e8dfcc", dot_o=.11, surface="#353535", text="#e8dfcc", muted="#b1a998",
                 accent="#e8741f", blue="#5f8e93", info="#7fb0b5", hi="#e8741f", border="#e8dfcc", shadow="#5f8e93"),
}


def load(name):
    font = TTFont(SITE / "fonts" / name)
    font.flavor = None
    buf = io.BytesIO()
    font.save(buf)
    return hb.Face(buf.getvalue())


FACES = {"d": load("space-grotesk-latin.woff2"), "b": load("inter-latin.woff2")}


class Sheet:
    def __init__(self, theme):
        self.c, self.body, self.glyphs = THEMES[theme], [], {}

    def add(self, s):
        self.body.append(s)

    def shape(self, s, face, weight):
        font = hb.Font(FACES[face])
        font.set_variations({"wght": weight})
        buf = hb.Buffer()
        buf.add_str(s)
        buf.guess_segment_properties()
        hb.shape(font, buf)
        return font, buf

    def width(self, s, size, face="b", weight=400, track=0):
        _, buf = self.shape(s, face, weight)
        return sum(p.x_advance + track * FACES[face].upem for p in buf.glyph_positions) * size / FACES[face].upem

    def text(self, x, y, s, size, face="b", weight=400, fill="text", anchor="start", track=0):
        font, buf = self.shape(s, face, weight)
        upem = FACES[face].upem
        w = self.width(s, size, face, weight, track)
        x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
        k, pos, uses = size / upem, 0, []
        for info, p in zip(buf.glyph_infos, buf.glyph_positions):
            gid = f"{face}{weight}-{info.codepoint}"
            if gid not in self.glyphs:
                self.glyphs[gid] = outline(font, info.codepoint)
            if self.glyphs[gid]:
                uses.append(f'<use href="#{gid}" x="{pos + p.x_offset:.0f}"/>')
            pos += p.x_advance + track * upem
        self.add(f'<g fill="{self.c.get(fill, fill)}" transform="translate({x:.2f} {y:.2f}) scale({k:.5f} {-k:.5f})">{"".join(uses)}</g>')
        return x + w

    def wrap(self, x, y, runs, size, maxw, lead):
        """runs: [(text, weight)]. Returns the y after the last line."""
        space, cx = self.width(" ", size), x
        for s, weight in runs:
            line = []
            for word in s.split():
                trial = " ".join(line + [word])
                if cx + self.width(trial, size, weight=weight) > x + maxw:
                    if line:
                        self.text(cx, y, " ".join(line), size, weight=weight)
                    y, cx, line = y + lead, x, [word]
                else:
                    line.append(word)
            if line:
                cx = self.text(cx, y, " ".join(line), size, weight=weight) + space
        return y + lead

    def box(self, x, y, w, h, r, fill="surface", shadow=0, sc="shadow"):
        c = self.c
        if shadow:
            self.add(f'<rect x="{x + shadow}" y="{y + shadow}" width="{w}" height="{h}" rx="{r}" fill="{c[sc]}" stroke="{c[sc]}" stroke-width="2"/>')
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c.get(fill, fill)}" stroke="{c["border"]}" stroke-width="2"/>')

    def save(self, name, h, x0=0, w=W):
        assert h % CELL == 0, (name, h)
        c = self.c
        defs = "".join(f'<path id="{k}" d="{v}"/>' for k, v in self.glyphs.items() if v)
        (OUT / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} 0 {w} {h}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice"><defs>{defs}'
            f'<pattern id="dots" width="{CELL}" height="{CELL}" patternUnits="userSpaceOnUse"><circle cx="9.5" cy="9.5" r="1" fill="{c["dot"]}" fill-opacity="{c["dot_o"]}"/></pattern></defs>'
            f'<path fill="{c["bg"]}" d="M-9 -9H{W + 9}V{h + 9}H-9z"/><path fill="url(#dots)" d="M-9 -9H{W + 9}V{h + 9}H-9z"/>{"".join(self.body)}</svg>\n')


def outline(font, gid):
    from fontTools.pens.svgPathPen import SVGPathPen
    pen = SVGPathPen(None, ntos=lambda v: f"{v:.0f}")
    font.draw_glyph_with_pen(gid, pen)
    return pen.getCommands()


def up(v):
    return -(-int(v) // CELL) * CELL


def hero(t):
    s = Sheet(t)
    c = s.c
    s.add(f'<circle cx="112" cy="106" r="88" fill="{c["hi"]}" opacity=".55"/><circle cx="668" cy="180" r="78" fill="{c["blue"]}" opacity=".55"/>')
    s.add('<g transform="rotate(-2 380 72)">')
    s.box(325, 55, 110, 32, 16)
    s.text(381, 76, "PORTFOLIO", 12, "d", 700, anchor="middle", track=.14)
    s.add("</g>")
    size, words = 58, ["Tejas", "Dharmendra", "Patel"]
    ws = [s.width(w, size, "d", 700, -.02) for w in words]
    gap = 17
    x = (W - sum(ws) - 2 * gap) / 2
    for i, (w, ww) in enumerate(zip(words, ws)):
        if i == 1:
            s.add(f'<rect x="{x - 4:.1f}" y="142" width="{ww + 8:.1f}" height="21" fill="{c["hi"]}"/>')
        s.text(x, 158, w, size, "d", 700, track=-.02)
        x += ww + gap
    for y, line in ((206, "I build tools that test ideas honestly: trading research, AI systems"), (234, "and the software that runs real businesses.")):
        s.text(380, y, line, 17.5, fill="muted", anchor="middle")
    s.save(f"hero-{t}.svg", 266)


NAV = ["projects", "log", "certificates", "contact"]


def nav(t):
    labels = ["Projects", "Work log", "Certificates", "Contact"]
    s = Sheet(t)
    x, edges, gap = 133, [133], 14
    ws = [s.width(l, 16, "d", 600) + 38 for l in labels]
    x = (W - sum(ws) - 3 * gap) / 2
    for l, w in zip(labels, ws):
        s.box(round(x, 1), 6, round(w, 1), 42, 21, shadow=3, sc="border")
        s.text(x + w / 2, 32.5, l, 16, "d", 600, anchor="middle")
        x += w + gap
        edges.append(x - gap / 2 + 2)
    # cut into linkable slices; widths in quarter-percent steps so they add up exactly
    step = W / 400
    cuts = [0] + [round(((W - sum(ws) - 3 * gap) / 2 - 6) / step) * step] + [round(e / step) * step for e in edges[1:]] + [W]
    for name, a, b in zip(["left"] + NAV + ["right"], cuts, cuts[1:]):
        s.save(f"nav-{name}-{t}.svg", 76, a, b - a)
    return [(b - a) / W * 100 for a, b in zip(cuts, cuts[1:])]


def heading(t, name, label):
    s = Sheet(t)
    end = s.text(LEFT, 48, label, 31, "d", 700, track=-.01)
    s.add(f'<rect x="{LEFT}" y="60" width="{end - LEFT:.1f}" height="6" rx="3" fill="{s.c["accent"]}" transform="rotate(-1 {(LEFT + end) / 2:.1f} 63)"/>')
    s.save(f"h-{name}-{t}.svg", 76)


def card(t, name, title, tag, paras, meta, stats=(), tilt=0):
    s = Sheet(t)
    cw, pad = W - 2 * LEFT - 6, 26
    inner = cw - 2 * pad
    x, y = LEFT + pad, 82
    draw = s.body
    s.body = []
    s.text(x, 46, title, 22, "d", 700)
    for p in paras:
        y = s.wrap(x, y, p, 15.5, inner, 25) + 9
    if stats:
        bw = (inner - 24) / 3
        for i, (big, small) in enumerate(stats):
            bx = x + i * (bw + 12)
            s.box(round(bx, 1), y - 12, round(bw, 1), 72, 10, fill="bg")
            s.text(bx + bw / 2, y + 20, big, 23, "d", 700, fill="accent", anchor="middle")
            s.text(bx + bw / 2, y + 44, small, 13, fill="muted", anchor="middle")
        y += 92
    s.text(x, y, meta, 14, weight=500, fill="info")
    tw = s.width(tag, 11.5, "d", 700, .06) + 26
    tx = LEFT + cw - pad - tw
    s.add(f'<g transform="rotate(2 {tx + tw / 2:.1f} 39)">')
    s.box(round(tx, 1), 26, round(tw, 1), 27, 13.5, fill="hi")
    s.text(tx + tw / 2 + .3, 43.5, tag, 11.5, "d", 700, fill="#1e1e1e", anchor="middle", track=.06)
    s.add("</g>")
    inside, s.body = s.body, draw
    h = y + 22 - 8
    s.add(f'<g transform="rotate({tilt} 380 {h / 2:.0f})">')
    s.box(LEFT, 8, cw, h, 14, shadow=6)
    s.body += inside
    s.add("</g>")
    s.save(f"card-{name}-{t}.svg", up(h + 8 + 6 + 16))


def certs(t):
    s = Sheet(t)
    items = [("worldquant-gold", "WorldQuant BRAIN Gold", "WorldQuant Challenge"),
             ("coderush-2026", "CodeRush: Winner", "S-Vyasa University, 2026"),
             ("unity-junior-programmer", "Unity Junior Programmer", "Unity certification badge")]
    cw, gap = 210, 22
    for i, (f, title, sub) in enumerate(items):
        x = LEFT + i * (cw + gap)
        s.box(x, 8, cw, 218, 14, shadow=6)
        s.add(f'<path d="M{x + 1} 160V22a13 13 0 0 1 13-13H{x + cw - 14}a13 13 0 0 1 13 13V160z" fill="{s.c["bg"]}"/><path d="M{x} 160H{x + cw}" stroke="{s.c["border"]}" stroke-width="2"/>')
        im = Image.open(SITE / "certificates" / f"{f}.png").convert("RGBA")
        im.thumbnail((560, 400))
        buf = io.BytesIO()
        if f.startswith("unity"):
            im.save(buf, "PNG", optimize=True)
            kind = "png"
        else:
            flat = Image.new("RGB", im.size, "white")
            flat.paste(im, mask=im.getchannel("A"))
            flat.save(buf, "JPEG", quality=84)
            kind = "jpeg"
        s.add(f'<image x="{x + 9}" y="17" width="{cw - 18}" height="135" href="data:image/{kind};base64,{base64.b64encode(buf.getvalue()).decode()}"/>')
        s.text(x + 13, 186, title, 14.5, "d", 700)
        s.text(x + 13, 207, sub, 12.5, fill="muted")
    s.save(f"certs-{t}.svg", 266)


CARDS = [
    dict(name="quantforge", title="QuantForge", tag="ACTIVE", tilt=.4,
         paras=[[("An automated quantitative research pipeline. Several AI agents work together to propose, refine and test signal ideas, with checks for overfitting and correlation before any result is treated as usable.", 400)],
                [("The research runs on local models.", 600), ("Hermes, running on local models, does the day-to-day quant research.", 400)]],
         stats=[("~60%", "local Hermes share"), ("1,720", "local actions"), ("986", "Claude, experiments")],
         meta="Python · Quantitative research · Agent workflows"),
    dict(name="ledger", title="Ledger CRM", tag="ACTIVE",
         paras=[[("A customer-relationship and document system for an export trading business. It tracks buyers, suppliers, exporters and transporters through a sales pipeline, from quotation to export invoice and packing list.", 400)]],
         meta="Python · Flask · SQLite · Layered architecture"),
    dict(name="brain", title="WorldQuant BRAIN Challenge", tag="COMPLETED", tilt=.4,
         paras=[[("Research and competition work on alpha design for the WorldQuant BRAIN platform, focused on robustness across regions and on limiting correlation with existing signals.", 400)]],
         meta="Quantitative finance · Statistics · Research"),
]

URL = "https://tdpatelgit.github.io/nst-portfolio-project/"


def pic(name, alt, width="100%", link=None):
    p = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">'
         f'<img src="assets/{name}-light.svg" width="{width}" align="top" alt="{alt}"></picture>')
    return f'<a href="{link}">{p}</a>' if link else p


OUT.mkdir(exist_ok=True)
for t in THEMES:
    hero(t)
    widths = nav(t)
    heading(t, "projects", "Projects")
    heading(t, "certificates", "Certificates")
    for c in CARDS:
        card(t, **c)
    certs(t)

links = [None, URL + "#projects", URL + "#memory", URL + "#certificates", "mailto:tdpatelmail@gmail.com", None]
alts = ["", "Projects", "Work log", "Certificates", "Contact", ""]
row = "".join(pic(f"nav-{n}", a, f"{w:g}%", l) for n, a, w, l in zip(["left"] + NAV + ["right"], alts, widths, links))
parts = [pic("hero", "Tejas Dharmendra Patel. I build tools that test ideas honestly: trading research, AI systems and the software that runs real businesses.", link=URL),
         row, pic("h-projects", "Projects", link=URL + "#projects")]
for c in CARDS:
    parts.append(pic("card-" + c["name"], f'{c["title"]} ({c["tag"].lower()}). ' + " ".join(r[0] for p in c["paras"] for r in p) + " " + c["meta"], link=URL + "#projects"))
parts += [pic("h-certificates", "Certificates", link=URL + "#certificates"),
          pic("certs", "WorldQuant BRAIN Gold Level, CodeRush 2026 winner, Unity Junior Programmer", link=URL + "#certificates")]
Path(__file__).with_name("README.md").write_text("<p>" + "".join(parts) + "</p>\n")
print("nav widths", widths, sum(widths))
