#!/usr/bin/env python3
"""Draw the Dec 27, 2026 Little Disciples page: a simple Christmas matching activity."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "this-sunday" / "little-disciples-2026-12-27.png"
W, H = 1275, 1650
INK = (43, 36, 32)
SOFT = (109, 98, 90)
NAVY = (0, 81, 117)
GOLD = (201, 162, 74)
CREAM = (250, 246, 240)
CARD = (255, 255, 255)
LINE = (232, 223, 211)


def font(size, italic=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf" if italic else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf" if italic else "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def box(draw, xy, fill=CARD):
    draw.rounded_rectangle(xy, radius=18, fill=fill, outline=LINE, width=2)


def main():
    img = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, W, 18), fill=NAVY)
    draw.rectangle((0, 18, W, 24), fill=GOLD)
    title = font(54, italic=True)
    sub = font(24, italic=True)
    body = font(28)
    small = font(22)
    draw.text((W / 2, 70), "Little Disciples", font=title, fill=NAVY, anchor="mt")
    draw.text((W / 2, 130), "A page for children  ·  Match each Christmas word", font=sub, fill=SOFT, anchor="mt")

    box(draw, (70, 180, W - 70, 360))
    draw.text((100, 205), "THIS WEEK AT HOME", font=font(22), fill=NAVY)
    draw.text((100, 245), "Read Luke 2:8–14 together. Talk about the angels’ good news:", font=body, fill=INK)
    draw.text((100, 285), "Jesus Christ is born.", font=body, fill=INK)
    draw.text((100, 325), "Scripture to Remember: “Glory to God in the highest.”  Luke 2:14", font=small, fill=SOFT)

    draw.text((W / 2, 400), "Match the Christmas Names", font=font(36, italic=True), fill=NAVY, anchor="mt")
    draw.text((W / 2, 448), "Draw a line from each word on the left to the matching word on the right.", font=sub, fill=SOFT, anchor="mt")

    left = [
        ("1", "A bright star"),
        ("2", "A baby in a manger"),
        ("3", "An angel"),
        ("4", "A shepherd’s staff"),
        ("5", "A gift"),
    ]
    right = [
        ("A", "Jesus"),
        ("B", "The star"),
        ("C", "A gift for Jesus"),
        ("D", "The shepherds"),
        ("E", "The angel"),
    ]
    y = 500
    for num, label in left:
        box(draw, (80, y, 560, y + 150))
        draw.ellipse((110, y + 45, 190, y + 125), outline=NAVY, width=3)
        draw.text((150, y + 85), num, font=font(32), fill=NAVY, anchor="mm")
        draw.text((220, y + 85), label, font=body, fill=INK, anchor="lm")
        y += 175
    y = 500
    for letter, label in right:
        box(draw, (715, y, 1195, y + 150))
        draw.ellipse((745, y + 45, 825, y + 125), outline=GOLD, width=3)
        draw.text((785, y + 85), letter, font=font(32), fill=NAVY, anchor="mm")
        draw.text((855, y + 85), label, font=body, fill=INK, anchor="lm")
        y += 175

    draw.text((W / 2, 1435), "When you finish, talk about why Jesus Christ came to earth.", font=sub, fill=NAVY, anchor="mt")
    draw.rectangle((0, H - 24, W, H - 18), fill=GOLD)
    draw.rectangle((0, H - 18, W, H), fill=NAVY)
    DEST.parent.mkdir(parents=True, exist_ok=True)
    img.save(DEST, "PNG")
    print(f"wrote {DEST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
