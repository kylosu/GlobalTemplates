"""Compose a Workshop preview image in the house format (needs Pillow).

Before and after, the default:

    python Steam/workshop-thumbnail.py --title "My Mod" --font RimWordFont.ttf --lowercase-o \
        --before vanilla.png --after modded.png --output About/Preview.png --tile artifacts/preview-tile.png

One full-bleed subject, for a mod with nothing to compare against:

    python Steam/workshop-thumbnail.py --title "My Mod" --font RimWordFont.ttf --hero scene.png --output About/Preview.png

Each input is scaled to cover its panel and centre-cropped. Pass --before-crop, --after-crop or --hero-crop
as x,y,w,h to pick the region of a raw capture first.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFont

INK = (24, 20, 18)
CREAM = (250, 240, 214)
# The browse grid shows the preview at about this size, with the mod's name in text below it.
TILE = (215, 121)
MAX_BYTES = 1_000_000


def cover(path, crop, size):
    im = Image.open(path).convert("RGBA")
    if crop:
        x, y, w, h = crop
        im = im.crop((x, y, x + w, y + h))
    scale = max(size[0] / im.width, size[1] / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    left, top = (im.width - size[0]) // 2, (im.height - size[1]) // 2
    return im.crop((left, top, left + size[0], top + size[1]))


def bottom_shade(im, start, strength):
    w, h = im.size
    shade = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(shade)
    for y in range(start, h):
        d.line((0, y, w, y), fill=int(strength * (y - start) / (h - start)))
    return Image.composite(Image.new("RGBA", (w, h), INK + (255,)), im, shade)


def split_title(words):
    """The two-line split whose lines are closest in length."""
    best = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
    return [" ".join(words[:best]), " ".join(words[best:])]


def draw_title(im, title, font_path, accent, unit, subtitle=None):
    w, h = im.size
    margin, width = round(44 * unit), w - round(88 * unit)
    base = h - round(40 * unit)  # the bottom of the text block
    if subtitle:
        # The subtitle sits under the title in the accent colour, and the title moves up to make room for it.
        sub_size = round(46 * unit)
        f = ImageFont.truetype(font_path, sub_size)
        stroke = max(3, sub_size // 10)
        top = base - sub_size
        d = ImageDraw.Draw(im)
        d.text((margin + stroke, top + stroke + 2), subtitle, font=f, fill=INK, stroke_width=stroke, stroke_fill=INK)
        d.text((margin, top), subtitle, font=f, fill=accent, stroke_width=stroke, stroke_fill=INK)
        base = top - round(18 * unit)

    def fitted(text, cap):
        size = cap
        while ImageFont.truetype(font_path, size).getlength(text) > width and size > 8:
            size -= 2
        return size

    # One line while it stays large enough to read on a browse tile; otherwise two.
    lines, sizes = [title], [fitted(title, round(170 * unit))]
    if sizes[0] < round(100 * unit) and " " in title:
        lines = split_title(title.split())
        sizes = [fitted(line, round(140 * unit)) for line in lines]
    gap = round(10 * unit)
    y = base - sum(sizes) - gap * (len(lines) - 1)
    d = ImageDraw.Draw(im)
    for i, (line, size) in enumerate(zip(lines, sizes)):
        f = ImageFont.truetype(font_path, size)
        stroke = max(4, size // 12)
        fill = accent if len(lines) > 1 and i == len(lines) - 1 and not subtitle else CREAM
        # Hard offset shadow first, then the stroked title over it.
        d.text((margin + stroke, y + stroke + 2), line, font=f, fill=INK, stroke_width=stroke, stroke_fill=INK)
        d.text((margin, y), line, font=f, fill=fill, stroke_width=stroke, stroke_fill=INK)
        y += size + gap
    return base - sum(sizes) - gap * (len(lines) - 1)


def draw_arrow(im, cx, cy, accent, unit):
    d = ImageDraw.Draw(im)
    shape = [(-95, -28), (15, -28), (15, -70), (100, 0), (15, 70), (15, 28), (-95, 28)]
    pts = [(cx + x * unit, cy + y * unit) for x, y in shape]
    d.polygon([(x + 7 * unit, y + 9 * unit) for x, y in pts], fill=INK)
    d.polygon(pts, fill=accent, outline=INK, width=max(3, round(8 * unit)))


def draw_version(im, text, font_path, unit):
    w = im.width
    side = round(150 * unit)
    ImageDraw.Draw(im).polygon([(w - side, 0), (w, 0), (w, side)], fill=INK)
    tag = Image.new("RGBA", (round(120 * unit), round(60 * unit)), (0, 0, 0, 0))
    ImageDraw.Draw(tag).text((tag.width / 2, tag.height / 2), text, font=ImageFont.truetype(font_path, round(40 * unit)),
                             anchor="mm", fill=CREAM)
    tag = tag.rotate(-45, resample=Image.BICUBIC, expand=True)
    im.alpha_composite(tag, (w - round(52 * unit) - tag.width // 2, round(50 * unit) - tag.height // 2))


def crop_arg(value):
    parts = [int(p) for p in value.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("use x,y,w,h")
    return parts


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--title", required=True)
    parser.add_argument("--font", required=True, type=Path, help="TTF or OTF for the title, normally the game's own font")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--before", type=Path, help="Capture without the mod")
    parser.add_argument("--after", type=Path, help="The same view with the mod")
    parser.add_argument("--hero", type=Path, help="One full-bleed image, used instead of --before and --after")
    parser.add_argument("--before-crop", type=crop_arg, metavar="X,Y,W,H")
    parser.add_argument("--after-crop", type=crop_arg, metavar="X,Y,W,H")
    parser.add_argument("--hero-crop", type=crop_arg, metavar="X,Y,W,H")
    parser.add_argument("--accent", default="#ffbe3c", help="The mod's colour, for the arrow and a second title line")
    parser.add_argument("--subtitle", help="Optional short line under the title, in the accent colour")
    parser.add_argument("--version", help="Game version for the corner flag, such as 1.6")
    parser.add_argument("--lowercase-o", action="store_true",
                        help="Draw O with the font's lowercase glyph (the RimWorld font's capital O is decorative)")
    parser.add_argument("--size", default="1280x720", help="Output size, 16:9")
    parser.add_argument("--tile", type=Path, help="Also write the image at browse-tile size for a legibility check")
    args = parser.parse_args()
    if bool(args.hero) == bool(args.before or args.after) or bool(args.before) != bool(args.after):
        parser.error("pass --before and --after together, or --hero alone")

    w, h = (int(v) for v in args.size.lower().split("x"))
    unit = h / 720
    accent = ImageColor.getrgb(args.accent)
    font_path = str(args.font)
    title = args.title.upper()
    if args.lowercase_o:
        title = title.replace("O", "o")

    im = Image.new("RGBA", (w, h), INK)
    if args.hero:
        im.alpha_composite(cover(args.hero, args.hero_crop, (w, h)))
    else:
        half = w // 2
        im.alpha_composite(cover(args.before, args.before_crop, (half, h)), (0, 0))
        im.alpha_composite(cover(args.after, args.after_crop, (w - half, h)), (half, 0))
    im = bottom_shade(im, round(h * 0.6), 200)
    title_top = draw_title(im, title, font_path, accent, unit, args.subtitle)
    if not args.hero:
        bar = max(2, round(3 * unit))
        ImageDraw.Draw(im).rectangle((w // 2 - bar, 0, w // 2 + bar, title_top - round(20 * unit)), fill=CREAM)
        draw_arrow(im, w // 2, title_top - round(95 * unit), accent, unit)
    if args.version:
        draw_version(im, args.version, font_path, unit)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(args.output, optimize=True)
    size = args.output.stat().st_size
    print(f"Created {args.output} ({w}x{h}, {size:,} bytes)")
    if size > MAX_BYTES:
        print("Warning: over 1 MB; the Workshop rejects larger preview images")
    if args.tile:
        args.tile.parent.mkdir(parents=True, exist_ok=True)
        im.convert("RGB").resize(TILE, Image.LANCZOS).save(args.tile)
        print(f"Created {args.tile} ({TILE[0]}x{TILE[1]} browse tile)")


if __name__ == "__main__":
    main()
