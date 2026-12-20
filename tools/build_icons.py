"""
Builds the motIFY icon bank: renders curated Lucide icons (ISC licence, free
for commercial use, no attribution required) to white PNGs with a soft shadow
into assets/icons/, and writes assets/icons/bank.json (name -> moods).
Source SVGs: `npm pack lucide-static` -> package/icons/*.svg
Usage: python tools/build_icons.py /path/to/package/icons
"""
import json, os, re, subprocess, sys
from PIL import Image, ImageFilter

SRC = sys.argv[1]
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "icons")
BANK = {
 "energetic": "flame zap rocket trophy dumbbell target mountain medal trending-up timer footprints crown flag swords bike activity battery-charging gem shield star sun sunrise brain lightbulb key compass handshake users circle-check calendar-check infinity coins wallet book-open pen-line anchor wind".split(),
 "sad": "heart-crack cloud-rain moon umbrella feather hourglass sunrise leaf flower sprout heart hand-heart wind waves anchor clock candle cloud-drizzle cloud-moon snowflake bandage".split(),
 "calm": "leaf flower sprout sun sunrise waves wind feather heart smile infinity compass moon star hand-heart sparkles anchor mountain book-open lightbulb".split(),
}
names = sorted({n for v in BANK.values() for n in v})
bank = {}
for n in names:
    p = os.path.join(SRC, n + ".svg")
    if not os.path.exists(p):
        print("skip (not in set):", n); continue
    svg = open(p).read().replace("currentColor", "#ffffff")
    svg = re.sub(r'stroke-width="2"', 'stroke-width="2.4"', svg)
    tmp = f"/tmp/_ic_{n}.svg"; open(tmp, "w").write(svg)
    png = f"/tmp/_ic_{n}.png"
    subprocess.run(["rsvg-convert", "-w", "360", "-h", "360", tmp, "-o", png], check=True)
    ic = Image.open(png).convert("RGBA")
    canvas = Image.new("RGBA", (440, 440), (0, 0, 0, 0))
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sh.paste(ic, (40 + 6, 40 + 8))
    a = sh.split()[3].point(lambda v: int(v * 0.85))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 255)); shadow.putalpha(a)
    shadow = shadow.filter(ImageFilter.GaussianBlur(7))
    canvas = Image.alpha_composite(canvas, shadow)
    canvas.paste(ic, (40, 40), ic)
    canvas.save(os.path.join(OUT, n + ".png"))
    bank[n] = [m for m, v in BANK.items() if n in v]
json.dump(bank, open(os.path.join(OUT, "bank.json"), "w"), indent=1)
print(len(bank), "icons built")
