"""Check that the site still follows DESIGN.md.

    python3 scripts/check_design.py

The colors, text sizes and scenes are read from the tables in DESIGN.md, so the document is the rule."""
import hashlib
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
rules = (ROOT / "DESIGN.md").read_text()
css = re.sub(r"/\*.*?\*/", "", (SITE / "style.css").read_text(), flags=re.S)
pages = {p: p.read_text() for p in SITE.rglob("*.html") if 'http-equiv="refresh"' not in p.read_text()}
problems = []


def expect(ok, message):
    if not ok:
        problems.append(message)


def block(selector, text=css):
    found = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", text)
    return dict(re.findall(r"(--[\w-]+):\s*([^;]+);", found[1])) if found else {}


def contrast(a, b):
    def light(color):
        parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        parts = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in parts]
        return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]
    high, low = sorted((light(a), light(b)), reverse=True)
    return (high + .05) / (low + .05)


def webp_size(path):
    data = path.read_bytes()[:30]
    if data[12:16] == b"VP8X":
        return tuple(int.from_bytes(data[i:i + 3], "little") + 1 for i in (24, 27))
    return tuple(v & 0x3FFF for v in struct.unpack("<HH", data[26:30]))


# Colors: the tokens match the table, are readable, and nothing else is used
light, dark = block(":root"), block('[data-theme="dark"]')
colors = re.findall(r"\| `(--\w+)` \| `(#\w{6})` \| `(#\w{6})` \|", rules)
expect(len(colors) >= 7, "DESIGN.md: the color table is missing")
for token, day, night in colors:
    expect(light.get(token) == day, f"{token} in light mode is {light.get(token)}, DESIGN.md says {day}")
    expect(dark.get(token) == night, f"{token} in dark mode is {dark.get(token)}, DESIGN.md says {night}")
    if token in ("--ink", "--text", "--muted", "--link", "--name"):
        least = 3 if token == "--name" else 4.5
        for name, theme in (("light", light), ("dark", dark)):
            ratio = contrast(theme[token], theme["--bg"])
            expect(ratio >= least, f"{token} is too faint in {name} mode ({ratio:.1f}, needs {least})")
css = re.sub(r"@font-face\s*\{[^}]*\}", "", css)      # the stand-in while Lora loads
rest = re.sub(r"(:root|\[data-theme=\"dark\"\])\s*\{[^}]*\}", "", css, count=2)
for color in re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)", rest):
    problems.append(f"style.css uses {color} directly; use a color from DESIGN.md")

# Type: one family, four sizes, three weights
phone = css[css.index("@media (max-width: 40rem)"):]
for token, computer, small in re.findall(r"\| `(--\w+)` \| ([\d.]+rem) \| ([\d.]+rem) \|", rules):
    expect(light.get(token) == computer, f"{token} is {light.get(token)}, DESIGN.md says {computer}")
    now = block(":root", phone).get(token, light.get(token))
    expect(now == small, f"{token} on phones is {now}, DESIGN.md says {small}")
for size in re.findall(r"font-size:\s*([^;]+);", rest):
    expect(re.fullmatch(r"var\(--(page|title|body|detail)\)|calc\(var\(--page\) \* 1\.7\)|clamp\(0\.72rem, 3\.4vw, 0\.8125rem\)|clamp\(0\.75rem, 3\.75vw, var\(--detail\)\)|clamp\(1rem, 4\.9vw, var\(--title\)\)|90%|100%", size), f"font-size: {size} is not one of the four sizes (or the hand's, or one that shrinks to fit a phone)")
for weight in re.findall(r"font-weight:\s*([^;]+);", rest):
    expect(weight in ("500", "600"), f"font-weight: {weight} is not in the system")
faces = re.findall(r'@font-face\s*\{\s*font-family:\s*"?([\w -]+)"?;(.*?)\}', (SITE / "style.css").read_text(), re.S)
for font, body in faces:
    expect(font in ("Lora", "Lora stand-in"), f"style.css loads the font {font}")
    expect(font != "Lora" or "font-display: swap" in body, "Lora must use font-display: swap, so words are never hidden while it loads")
main_font = re.search(r'url\("([^"]+)"\)', dict(reversed(faces))["Lora"])[1]
for path, text in pages.items():
    expect(f'rel="preload" href="{main_font}"' in text, f"{path.relative_to(SITE)} does not ask for the font up front")
    expect("fonts.googleapis" not in text, f"{path.relative_to(SITE)} loads a font the old way")

# Pages: same menu, described pictures, no one-off styles
menus = {re.sub(r' aria-current="page"', "", re.search(r"<nav[^>]*>.*?</nav>", t, re.S)[0]) for t in pages.values()}
expect(len(menus) == 1, "the menu is not the same on every page")
for path, text in pages.items():
    name = path.relative_to(SITE)
    expect(' style="' not in text, f"{name} has a one-off style")
    for picture in re.findall(r"<img[^>]*>", text):
        expect(re.search(r'alt="[^"]+"', picture), f"{name} has a picture without a description")

# PDFs: every one linked, or reached through an old address, is hosted here and really is a PDF
for path in SITE.rglob("*.html"):
    for link in re.findall(r'(?:href="|url=)(/pdfs/[^"]+\.pdf)"', path.read_text()):
        file = SITE / link.lstrip("/")
        expect(file.exists() and file.read_bytes()[:5] == b"%PDF-", f"{path.relative_to(SITE)} links to {link}, which is missing or not a PDF")
        expect(not file.exists() or file.stat().st_size < 50e6, f"{link} is over 50 MB, too big for GitHub to host comfortably")

# The background is set in the page itself, before the stylesheet arrives, so dark pages never flash
early = f'<style>html {{ background: {light["--bg"]} }} html[data-theme="dark"] {{ background: {dark["--bg"]} }}</style>'
for path, text in pages.items():
    expect(early in text and text.index(early) < text.index("stylesheet"), f"{path.relative_to(SITE)} does not set its background first")

# Every page opens in light mode unless the visitor chose dark
for path, text in pages.items():
    expect("localStorage.getItem('pref-theme') || 'light'" in text, f"{path.relative_to(SITE)} does not open in light mode by default")

# Tiles: square, one picture for both modes, turned down in dark mode
for tile in sorted({t for text in pages.values() for t in re.findall(r"/img/tiles/([\w-]+)\.webp", text)}):
    file = SITE / "img/tiles" / f"{tile}.webp"
    expect(file.exists() and webp_size(file) == (450, 450), f"the tile {tile} is missing or not 450 x 450")
dim = re.search(r"turned down to (\d+)% \(`--dim`\)", rules)
expect(dim and float(dark.get("--dim", 1)) == int(dim[1]) / 100, f"tiles in dark mode are at {dark.get('--dim')}, DESIGN.md says {dim and dim[1]}%")
for picture in (".tile img", ".wave"):
    expect("opacity: var(--dim)" in re.search(re.escape(picture) + r"\s*\{([^}]*)\}", css)[1], f"{picture} is not turned down in dark mode")

# Scenes: one place per page, both versions the same size, never repeated
seen = {}
for page in re.findall(r"^\| `(\w+)` \|", rules, re.M):
    files = [SITE / "img/mountains" / f"{page}-{theme}.webp" for theme in ("light", "dark")]
    if not all(f.exists() for f in files):
        problems.append(f"the scene for {page} is incomplete")
        continue
    expect(webp_size(files[0]) == webp_size(files[1]), f"the two scenes for {page} do not line up")
    for f in files:
        digest = hashlib.sha1(f.read_bytes()).hexdigest()
        expect(digest not in seen, f"{f.name} repeats {seen.get(digest)}")
        seen[digest] = f.name

print("\n".join(problems) if problems else f"The site follows DESIGN.md ({len(pages)} pages checked).")
sys.exit(bool(problems))
