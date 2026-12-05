"""Generate the profile README's header SVG assets (light + dark) into ./assets.

Adapted from SajjadPSavoji/SajjadPSavoji scripts/build_assets.py, used under the MIT License:

    MIT License

    Copyright (c) 2022 Sajjad P. Savoji

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all
    copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.

Run:  python build_assets.py   (needs Pillow for text measurement; Windows or macOS fonts)
Every visual is a static, self-hosted SVG, so nothing in this header depends on a
third-party stats service. Edit the DATA sections and re-run to update.

Star counts on the open-source rows are a snapshot (2026-12-02). Refresh with
  gh api repos/OWNER/REPO --jq .stargazers_count
Only MERGED pull requests belong in OSS_PRS (source: contributions.json, status "merged").
"""
import base64
import re
import sys
import urllib.request
from html import escape
from pathlib import Path

from PIL import ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "assets"
OUT.mkdir(exist_ok=True)
CACHE = HERE / ".avatar-cache"
CACHE.mkdir(exist_ok=True)

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "dark": dict(card="#151b23", card2="#10161e", border="#2a313c", text="#e6edf3", muted="#9198a1",
                 faint="#363d47", grid="#1f2630", chip="#1b2330", track="#262d37",
                 blue="#7aa2ff", teal="#3fd0c9", amber="#f2b552", coral="#ff8f7a",
                 green="#6fd08c",
                 b1="#6f97ff", b2="#93b2ff", b3="#b9cdff", b4="#dfe8ff", wash="#eef3ff"),
    "light": dict(card="#f6f8fa", card2="#ffffff", border="#d1d9e0", text="#1f2328", muted="#59636e",
                  faint="#c8d1da", grid="#e3e8ee", chip="#ffffff", track="#e3e8ee",
                  blue="#3657d6", teal="#0b8a83", amber="#b26a00", coral="#c4472f",
                  green="#2c8a4b",
                  b1="#2f54d1", b2="#5677e0", b3="#87a0ec", b4="#b3c4f4", wash="#e9effd"),
}

# ---------------------------------------------------------------- helpers
# Text width is measured with every available font and the widest wins, so the
# layout still fits whichever system font GitHub's viewer ends up using.
FONT_FILES = {
    (False, False): ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
                     ("/System/Library/Fonts/Helvetica.ttc", 0)],
    (True, False): ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
                    ("/System/Library/Fonts/Helvetica.ttc", 1)],
    (False, True): ["C:/Windows/Fonts/consola.ttf", ("/System/Library/Fonts/Menlo.ttc", 0)],
}
_FONTS = {}


def _fonts(size, bold, mono):
    key = (size, bold, mono)
    if key not in _FONTS:
        found = []
        for f in FONT_FILES[(False, True) if mono else (bold, False)]:
            path, idx = (f, 0) if isinstance(f, str) else f
            if Path(path).exists():
                found.append(ImageFont.truetype(path, int(size * 4), index=idx))
        if not found:
            sys.exit("no measurement font found; edit FONT_FILES")
        _FONTS[key] = found
    return _FONTS[key]


def tw(text, size, bold=False, mono=False):
    """Approximate rendered width; padded so wider fonts still fit."""
    w = max(f.getlength(text) for f in _fonts(size, bold, mono)) / 4
    return w * (1.10 if mono else 1.06)  # Consolas is narrower than Menlo / SF Mono


def wrap(text, size, width, bold=False):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if tw(trial, size, bold) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>{body}</svg>\n')


def t(x, y, s, size, fill, weight=400, mono=False, anchor="start", ls=None):
    fam = MONO if mono else SANS
    lsp = f' letter-spacing="{ls}"' if ls is not None else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{lsp}>{escape(s)}</text>')


RADIUS = 12  # one radius for every card, tile and panel


def tchip(x, y, label, c, hue, size=12, h=25):
    """The one chip style: neutral fill, outline tinted with the hue, text in the text colour."""
    w = tw(label, size) + 20
    s = (f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{c["chip"]}" '
         f'stroke="{c[hue]}" stroke-opacity="0.5"/>'
         + t(x + w / 2, y + h / 2 + size * 0.36, label, size, c["text"], 500, anchor="middle"))
    return s, w


def write(name, theme, content):
    for bad in ("\u2014", "\u2013"):  # house style: no em or en dashes in any text
        assert bad not in content, (name, bad)
    (OUT / f"{name}-{theme}.svg").write_text(content, encoding="utf-8")


# ---------------------------------------------------------------- banner
# DATA: all from the public profile README / GitHub bio.
NAME = "Arash Mehrabi Parsa"
KICKER = "HI, I'M ARASH 👋  ·  ML ENGINEER  ·  BAY AREA"
ROLE = "LLM agents, RAG and evaluation"
BANNER_TEXT = ("I build machine learning systems, RAG knowledge bases and LLM agents, and evaluate them "
               "carefully enough to trust the numbers.")
BANNER_CHIPS = [("LLM agents & evals", "blue"), ("Clinical ML at UCSF", "coral"), ("Open source", "teal"),
                ("Embedded firmware & PCBs", "amber"), ("Bioinformatics: RNA-seq, single-cell", "green")]
# the right-hand network is labeled with the path in the README: sensors -> data -> models -> evals
LOOP = ["sense", "data", "model", "eval"]


def banner(c, theme):
    W, H = 880, 300
    hues = ["amber", "green", "blue", "teal"]
    b = [f'<defs>'
         f'<linearGradient id="bgg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{c["card"]}"/>'
         f'<stop offset="1" stop-color="{c["card2"]}"/></linearGradient>'
         f'<radialGradient id="glow" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{c["blue"]}" '
         f'stop-opacity="{0.16 if theme == "dark" else 0.08}"/><stop offset="1" stop-color="{c["blue"]}" '
         f'stop-opacity="0"/></radialGradient>'
         f'<clipPath id="clip"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="{RADIUS}"/></clipPath>'
         f'</defs>',
         f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="{RADIUS}" fill="url(#bgg)" stroke="{c["border"]}"/>',
         f'<g clip-path="url(#clip)">']
    for gx in range(580, W, 22):
        for gy in range(22, H, 22):
            b.append(f'<circle cx="{gx}" cy="{gy}" r="1.2" fill="{c["grid"]}"/>')
    b.append(f'<circle cx="725" cy="140" r="170" fill="url(#glow)"/>')
    layers = [[78, 123, 168], [56, 100, 146, 190], [56, 100, 146, 190], [100, 146]]
    xs = [622, 692, 762, 832]
    nodes = [[(xs[i], y) for y in ys] for i, ys in enumerate(layers)]
    for i in range(len(nodes) - 1):
        for (x1, y1) in nodes[i]:
            for (x2, y2) in nodes[i + 1]:
                b.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c["faint"]}" stroke-width="1"/>')
    routes = [[(0, 0), (1, 1), (2, 2), (3, 1)], [(0, 2), (1, 3), (2, 1), (3, 0)], [(0, 1), (1, 0), (2, 3), (3, 1)]]
    for k, r in enumerate(routes):
        pts = [nodes[l][n] for l, n in r]
        d = "M" + " L".join(f"{x},{y}" for x, y in pts)
        hue = ["blue", "coral", "amber"][k]
        b.append(f'<path d="{d}" fill="none" stroke="{c[hue]}" stroke-width="1.6" opacity="0.5"/>')
        dur = 3.2 + k * 0.7
        b.append(f'<circle r="3.2" fill="{c[hue]}"><animateMotion dur="{dur}s" repeatCount="indefinite" '
                 f'begin="{k * 0.9}s" path="{d}"/><animate attributeName="opacity" values="0;1;1;0" '
                 f'dur="{dur}s" begin="{k * 0.9}s" repeatCount="indefinite"/></circle>')
    for li, layer in enumerate(nodes):
        hue = hues[li]
        for ni, (x, y) in enumerate(layer):
            b.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{c["card"]}" stroke="{c[hue]}" stroke-width="1.8"/>')
            b.append(f'<circle cx="{x}" cy="{y}" r="2.6" fill="{c[hue]}"><animate attributeName="opacity" '
                     f'values="0.35;1;0.35" dur="3s" begin="{(li * 0.45 + ni * 0.2) % 3:.2f}s" '
                     f'repeatCount="indefinite"/></circle>')
    ly = 226
    for li, lab in enumerate(LOOP):
        b.append(t(xs[li], ly, lab, 11.5, c[hues[li]], 600, True, "middle"))
    for li in range(3):
        b.append(t((xs[li] + xs[li + 1]) / 2, ly, "\u2192", 11.5, c["muted"], 400, True, "middle"))
    y0, yb = ly + 10, ly + 30
    b.append(f'<path d="M{xs[3]},{y0} V{yb} H{xs[0]} V{y0 + 2}" fill="none" stroke="{c["muted"]}" '
             f'stroke-width="0.6" stroke-linejoin="round"/>')
    b.append(f'<path d="M{xs[0] - 3},{y0 + 6} L{xs[0]},{y0 + 2} L{xs[0] + 3},{y0 + 6}" fill="none" '
             f'stroke="{c["muted"]}" stroke-width="0.6" stroke-linecap="round" stroke-linejoin="round"/>')
    b.append(t((xs[0] + xs[3]) / 2, yb + 16, "feedback", 11.5, c["muted"], 600, True, "middle"))
    b.append('</g>')
    # left text block
    x0, right = 44, 566
    b.append(f'<rect x="{x0}" y="38" width="8" height="8" rx="2" fill="{c["b1"]}"/>')
    b.append(t(x0 + 16, 46, KICKER, 12, c["muted"], 600, True, ls=1.1))
    assert x0 - 2 + tw(NAME, 40, True) - 0.6 * len(NAME) < right, "name too wide"
    b.append(t(x0 - 2, 94, NAME, 40, c["text"], 700, ls=-0.6))
    assert x0 + tw(ROLE, 18, True) < right, "role too wide"
    b.append(t(x0, 126, ROLE, 18, c["blue"], 600))
    lines = wrap(BANNER_TEXT, 15, 490)
    assert len(lines) <= 3, lines
    for i, line in enumerate(lines):
        b.append(t(x0, 160 + i * 22, line, 15, c["muted"]))
    x, y = x0, 160 + len(lines) * 22 + 6
    for i, (lab, hue) in enumerate(BANNER_CHIPS):
        s, w = tchip(x, y, lab, c, hue, size=12, h=26)
        if x + w > 572:  # wrap to the next row
            x, y = x0, y + 34
            s, w = tchip(x, y, lab, c, hue, size=12, h=26)
        b.append(s)
        x += w + 8
        assert x < 580, lab
    assert y + 26 < H - 14, f"banner chips overflow: {y}"
    write("banner", theme, svg(W, H, "".join(b), f"{NAME}, ML engineer: {ROLE}. " + BANNER_TEXT))


# ---------------------------------------------------------------- highlights
# DATA: public facts from the profile README only (no unpublished results, no collaborator names).
HIGHLIGHTS = [
    ("10", "blue", "merged open-source fixes",
     "Silent bugs in the code behind papers, in projects from Stanford, Harvard and NTU labs."),
    ("Veru365", "teal", "LLM agents and evals (fintech)",
     "LLM-as-judge pipelines, red-teaming production financial agents, adversarial eval sets, permission-aware retrieval."),
    ("UCSF", "coral", "clinical ML",
     "Point-in-time clinical trial matching from timestamped notes with a small CPU-trained model; eye-flow image analysis in Ophthalmology."),
    ("2015", "amber", "bio-sensing hardware, UC Berkeley",
     "Embedded firmware (C++, Teensy/Arduino), four-layer PCBs, sensor signal processing, computer vision for sensing."),
    ("2022", "blue", "applied ML at Optelligence",
     "Regression and classification models, CNNs and graph neural networks on experimental data, A/B testing."),
    ("NCU", "green", "biomedical data, Taiwan",
     "Blood Raman spectroscopy for cancer detection; bulk and spatial transcriptomics, RNA-seq, single-cell."),
]


def highlights(c, theme):
    cols, th, gap = 3, 176, 12
    W = 880
    rows = (len(HIGHLIGHTS) + cols - 1) // cols
    H = rows * th + (rows - 1) * gap
    tw_ = (W - gap * (cols - 1)) / cols
    b = []
    for i, (num, hue, head, body) in enumerate(HIGHLIGHTS):
        x = (i % cols) * (tw_ + gap); yt = (i // cols) * (th + gap)
        b.append(f'<rect x="{x + 0.5}" y="{yt + 0.5}" width="{tw_ - 1}" height="{th - 1}" rx="{RADIUS}" fill="{c["card"]}" '
                 f'stroke="{c["border"]}"/>')
        b.append(f'<rect x="{x + 18}" y="{yt + 18}" width="24" height="3" rx="1.5" fill="{c[hue]}"/>')
        assert tw(num, 30, True) < tw_ - 34, num
        b.append(t(x + 18, yt + 56, num, 30, c[hue], 700, ls=-0.5))
        hl = wrap(head, 13, tw_ - 34, bold=True)
        for j, line in enumerate(hl):
            b.append(t(x + 18, yt + 80 + j * 17, line, 13, c["text"], 700))
        y0 = yt + 80 + len(hl) * 17 + 4
        bl = wrap(body, 12, tw_ - 34)
        assert y0 + (len(bl) - 1) * 16 < yt + th - 12, (head, bl)
        for j, line in enumerate(bl):
            b.append(t(x + 18, y0 + j * 16, line, 12, c["muted"]))
    write("highlights", theme, svg(W, H, "".join(b), "Highlights. " + " ".join(
        f"{n} {h}: {d}" for n, _, h, d in HIGHLIGHTS)))


# ---------------------------------------------------------------- open-source rows
# DATA: merged PRs only, from contributions.json (status "merged"); verified merged on GitHub 2026-12-02.
# (owner, repo, PR number, stars snapshot, one-line fix in plain words)
OSS_PRS = [
    ("mims-harvard", "ToolUniverse", 911, 1814,
     "An agent tool returned 4 empty rows instead of 2,965 MedlinePlus genetics pages."),
    ("csinva", "imodels", 340, 1630,
     "Importing imodels failed on fresh installs because of an undeclared dependency."),
    ("MultiQC", "MultiQC", 3767, 1509,
     "ngsderive v4 read-length support of 89.63% showed as 8963."),
    ("ForeverBlue816", "PhysioWave", 4, 288,
     "Installs on Python 3.9 failed with a misleading PyWavelets error."),
    ("ForeverBlue816", "PrismQuant", 6, 158,
     "GPTQ quantization crashed on CPU-only machines after the math had finished."),
    ("HazyResearch", "intelligence-per-watt", 48, 122,
     "The GPQA loader put the correct answer at option A on every question."),
    ("chip-ai-agent", "PCBRouteAgent", 5, 87,
     "Comments after values in the env file crashed the LLM provider."),
    ("StanfordMIMI", "Glyph", 2, 39,
     "Clinical reports were garbled before embedding on Windows."),
]

ICON_STAR = ('<path d="M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.123 2.123 0 0 0 1.595 1.16l5.166.756a.53.53 '
             '0 0 1 .294.904l-3.736 3.638a2.123 2.123 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618'
             '-2.428a2.122 2.122 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.122 2.122 0 0 0'
             '-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.122 2.122 0 0 0 1.597-1.16z"/>')
ICON_MERGE = '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M6 21V9a9 9 0 0 0 9 9"/>'
ICON_PR = ('<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M13 6h3a2 2 0 0 1 2 2v7"/>'
           '<line x1="6" x2="6" y1="9" y2="21"/>')  # Lucide git-pull-request (ISC)


def lucide(paths, x, y, size, colour):
    return (f'<svg x="{x}" y="{y:.1f}" width="{size}" height="{size}" viewBox="0 0 24 24"><g fill="none" '
            f'stroke="{colour}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{paths}</g></svg>')


def avatar(owner):
    """Owner avatar as a data URI (cached), so the SVG has no external requests."""
    f = CACHE / f"{owner}.png"
    if not f.exists():
        req = urllib.request.Request(f"https://github.com/{owner}.png?size=72",
                                     headers={"User-Agent": "profile-asset-builder"})
        with urllib.request.urlopen(req, timeout=30) as r:
            f.write_bytes(r.read())
    data = f.read_bytes()
    mime = "image/jpeg" if data[:3] == b"\xff\xd8\xff" else "image/png"
    return f"data:{mime};base64," + base64.b64encode(data).decode()


def kstars(n):
    return f"{n / 1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(n)


def oss_row(c, theme, i, owner, repo, num, stars, fix):
    W, H = 880, 64
    b = [f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="{RADIUS}" fill="{c["card"]}" stroke="{c["border"]}"/>',
         f'<clipPath id="a"><rect x="16" y="14" width="36" height="36" rx="8"/></clipPath>',
         f'<rect x="16" y="14" width="36" height="36" rx="8" fill="#ffffff" stroke="{c["border"]}"/>',  # transparent logos stay visible in dark mode
         f'<image href="{avatar(owner)}" x="16" y="14" width="36" height="36" clip-path="url(#a)"/>']
    sep = 610
    assert 66 + tw(f"{owner}/{repo}", 14, True) < sep - 16, repo
    assert 66 + tw(fix, 12) < sep - 16, fix
    b.append(f'<text x="66" y="29" font-family="{SANS}" font-size="14" font-weight="400" fill="{c["muted"]}">'
             f'{escape(owner)}/<tspan font-weight="700" fill="{c["text"]}">{escape(repo)}</tspan></text>')
    b.append(t(66, 47, fix, 12, c["muted"]))
    b.append(f'<line x1="{sep}" y1="16" x2="{sep}" y2="48" stroke="{c["border"]}"/>')
    b.append(lucide(ICON_STAR, 632, 25, 14, c["muted"]))
    b.append(t(652, 37, kstars(stars), 13, c["text"], 600))
    b.append(lucide(ICON_MERGE, 714, 25, 14, c["green"]))
    label = f"PR #{num} merged"
    assert 734 + tw(label, 13, True) < W - 12, label
    b.append(t(734, 37, label, 13, c["text"], 600))
    write(f"oss-{i}", theme, svg(W, H, "".join(b),
                                f"{owner}/{repo}: {kstars(stars)} stars, PR #{num} merged. {fix}"))


# ---------------------------------------------------------------- link buttons
# (file, label, icon: file in assets/icons or inline Lucide paths, how to colour it)
ICON_AWARD = '<path d="m15.477 12.89 1.515 8.526a.5.5 0 0 1-.81.47l-3.58-2.687a1 1 0 0 0-1.197 0l-3.586 2.686a.5.5 0 0 1-.81-.469l1.514-8.526"/><circle cx="12" cy="8" r="6"/>'  # Lucide award, ISC
ICON_CHART = '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>'  # Lucide chart-column, ISC

LINKS = [
    ("website", "Website", "ui-globe", "blue"),
    ("linkedin", "LinkedIn", "linkedin", None),
    ("contributions", "Open-source fixes", ICON_PR, "green"),
    ("expertise", "Expertise", ICON_CHART, "teal"),
    ("certificates", "Certificates", ICON_AWARD, "amber"),
]


def icon(name, x, y, size, c, tone):
    if name.startswith("<"):  # inline Lucide paths
        return lucide(name, x, y, size, c[tone])
    src = (OUT / "icons" / f"{name}.svg").read_text(encoding="utf-8")
    vb = re.search(r'viewBox="([^"]+)"', src).group(1)
    inner = re.sub(r"^<svg[^>]*>|</svg>\s*$", "", src.strip())
    colour = f' color="{c[tone]}"' if tone in ("blue", "teal", "amber", "coral", "green") else ""
    return (f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="{vb}"{colour} '
            f'preserveAspectRatio="xMidYMid meet">{inner}</svg>')


def link_button(c, theme, key, label, ic, tone):
    H, pad, isz, gap = 34, 13, 16, 8
    lw = tw(label, 13, True) / 1.06 * 1.02  # buttons need less slack than wrapped text
    W = round(pad + isz + gap + lw + pad)
    b = [f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="8" fill="{c["card"]}" stroke="{c["border"]}"/>',
         icon(ic, pad, (H - isz) / 2, isz, c, tone),
         t(pad + isz + gap, H / 2 + 4.6, label, 13, c["text"], 600)]
    write(f"link-{key}", theme, svg(W, H, "".join(b), label))


if __name__ == "__main__":
    for theme, c in THEMES.items():
        for l in LINKS:
            link_button(c, theme, *l)
        banner(c, theme)
        highlights(c, theme)
        for i, p in enumerate(OSS_PRS, 1):
            oss_row(c, theme, i, *p)
    print("wrote", len(list(OUT.glob("*.svg"))), "svgs to", OUT)
