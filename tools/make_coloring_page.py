"""Crayons & Covenants (feature name chosen by Adam 2026-10-29): weekly printable coloring page (letter size) for the Ward Links 'Print & Color' page.
Usage: make_coloring_page.py DATE DATA_JSON ART_IMAGE [--title T] [--ref R]
ART_IMAGE = one black-and-white line-art scene for that week's Come, Follow Me lesson / Scripture Hero (generated line art is OK
for this extra page). Title/ref default to data kids_coloring_page {title, ref}, then kids_hero {name, ref}.
Writes color/coloring-DATE.png (300 dpi) + color/coloring-DATE.pdf and rebuilds color/index.html for that week."""
import sys, json, argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
ap = argparse.ArgumentParser(); ap.add_argument("date"); ap.add_argument("data"); ap.add_argument("art"); ap.add_argument("--title"); ap.add_argument("--ref")
a = ap.parse_args(); D = json.loads(Path(a.data).read_text()); ROOT = Path(__file__).resolve().parents[1]; OUT = ROOT / "color"; OUT.mkdir(exist_ok=True)
cp, hero = D.get("kids_coloring_page") or {}, D.get("kids_hero") or {}
title = a.title or cp.get("title") or hero.get("name") or "Color and Remember Jesus"; ref = a.ref or cp.get("ref") or hero.get("ref", "")
for b in ("justin huff", "cody sorenson"): assert b not in (title + ref).lower()
W, H, M = 2550, 3300, 150
pg = Image.new("L", (W, H), 255); d = ImageDraw.Draw(pg)
SER = "/usr/share/fonts/truetype/sand-box/google/Noto Serif/NotoSerif-VariableFont_wdth,wght.ttf"; SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
ft = ImageFont.truetype(SER, 112); ft.set_variation_by_name("Bold") if hasattr(ft, "set_variation_by_name") else None
fr = ImageFont.truetype(SER, 62); fs = ImageFont.truetype(SANS, 40)
def ctr(y, t, f): w = d.textlength(t, font=f); d.text(((W - w) / 2, y), t, font=f, fill=0)
ctr(M, title, ft); ctr(M + 150, ref, fr)
d.line([(M + 500, M + 245), (W - M - 500, M + 245)], fill=0, width=4)
art = ImageOps.grayscale(Image.open(a.art)); art = art.point(lambda v: 0 if v < 150 else 255)      # pure black outlines, no gray fill
box_t, box_b = M + 300, H - M - 140; aw, ah = W - 2 * M, box_b - box_t; s = min(aw / art.width, ah / art.height)
art = art.resize((int(art.width * s), int(art.height * s)), Image.LANCZOS).point(lambda v: 0 if v < 160 else 255)
x0 = (W - art.width) // 2; pg.paste(art, (x0, box_t)); d.rounded_rectangle([x0 - 14, box_t - 14, x0 + art.width + 14, box_t + art.height + 14], 30, outline=0, width=6)
ctr(H - M - 80, "Farmington Bay 6th Ward  ·  Little Disciples  ·  Color and remember Jesus Christ", fs)
png = OUT / f"coloring-{a.date}.png"; pdf = OUT / f"coloring-{a.date}.pdf"
pg.save(png, dpi=(300, 300)); pg.convert("RGB").save(pdf, "PDF", resolution=300)
thumb = pg.copy(); thumb.thumbnail((900, 1200)); thumb.save(OUT / f"coloring-{a.date}-preview.png")
import importlib.util
_spec = importlib.util.spec_from_file_location("refresh_dated_downloads", Path(__file__).resolve().parent / "refresh_dated_downloads.py")
_refresh = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_refresh)
_refresh.save_week_meta(a.date, title, ref)
week = _refresh.current_week()
use = title if week and week["date"] == a.date else None
(OUT / "index.html").write_text(_refresh.build(title=use, ref=ref if use else None))
print(png, pdf)
