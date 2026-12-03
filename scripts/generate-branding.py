#!/usr/bin/env python3
"""
Regenerate every Obside branding image from one source logo.

Usage:  python scripts/generate-branding.py [branding-src/obsidelogo.png]

The source is a square image: a white crystal on a dark radial gradient.
Two styles are derived from it, matching how the branding has always been used:

  badge  the gradient + crystal, cropped around the crystal and masked to a circle
         (app icons, .ico/.icns, Windows tiles, installer images)
  mark   the white crystal alone on a transparent background
         (about-logo*.png, about.png and the msix "unplated" assets, shown on dark UI)

Which style a PNG gets is decided by the file it replaces (see STYLE below), so the
look stays the same as before, only with the new logo.
"""
import base64
import io
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "branding-src" / "obsidelogo.png"
OUT = ROOT / "themes" / "browser" / "branding" / "obside"

BADGE_FILL = 0.60  # crystal height as a fraction of the badge diameter
BADGE_FILL_SMALL = 0.80  # tighter crop for icons <= 48 px, so the crystal stays legible
MARK_PAD = 0.04    # transparent padding around the mark

# file -> (style, size). Sizes follow the files they replace; @2x files are doubled.
STYLE = {
    "default16.png": ("badge", (16, 16)),
    "default22.png": ("badge", (22, 22)),
    "default24.png": ("badge", (24, 24)),
    "default32.png": ("badge", (32, 32)),
    "default48.png": ("badge", (48, 48)),
    "default64.png": ("badge", (64, 64)),
    "default128.png": ("badge", (128, 128)),
    "default256.png": ("badge", (256, 256)),
    "content/icon16.png": ("badge", (16, 16)),
    "content/icon32.png": ("badge", (32, 32)),
    "content/icon64.png": ("badge", (64, 64)),
    "content/about-dialog-logo.png": ("badge", (128, 128)),
    "content/about-logo.png": ("mark", (150, 150)),
    "content/about-logo@2x.png": ("mark", (300, 300)),
    "content/about-logo-private.png": ("mark", (128, 128)),
    "content/about-logo-private@2x.png": ("mark", (256, 256)),
    "content/about.png": ("mark", (300, 300)),
    "PrivateBrowsing_70.png": ("badge", (70, 70)),
    "PrivateBrowsing_150.png": ("badge", (150, 150)),
    "VisualElements_70.png": ("badge", (70, 70)),
    "VisualElements_150.png": ("badge", (150, 150)),
    "msix/Assets/Document44x44.png": ("badge", (44, 44)),
    "msix/Assets/LargeTile.scale-200.png": ("badge", (600, 600)),
    "msix/Assets/SmallTile.scale-200.png": ("badge", (142, 142)),
    "msix/Assets/Square150x150Logo.scale-200.png": ("badge", (300, 300)),
    "msix/Assets/Square44x44Logo.scale-200.png": ("badge", (88, 88)),
    "msix/Assets/StoreLogo.scale-200.png": ("badge", (100, 100)),
    "msix/Assets/Square44x44Logo.targetsize-256.png": ("mark", (256, 256)),
    "msix/Assets/Square44x44Logo.altform-unplated_targetsize-256.png": ("mark", (256, 256)),
    "msix/Assets/Square44x44Logo.altform-lightunplated_targetsize-256.png": ("badge", (256, 256)),
    "msix/Assets/Wide310x150Logo.scale-200.png": ("mark", (620, 300)),
}
ICO = ["firefox.ico", "firefox32.ico", "firefox64.ico", "newtab.ico", "newwindow.ico",
       "pbmode.ico", "document.ico", "document_pdf.ico"]
ICO_SIZES = [(16, 16), (20, 20), (24, 24), (32, 32), (40, 40), (48, 48), (64, 64), (128, 128), (256, 256)]
ICNS = ["firefox.icns", "document.icns", "disk.icns"]
BMP = ["wizHeader.bmp", "wizHeaderRTL.bmp", "wizWatermark.bmp"]


def whiteness(img):
    """Alpha mask of the white crystal: 0 on the dark background, 255 on white."""
    r, g, b, _ = img.convert("RGBA").split()
    lo = ImageChops.darker(ImageChops.darker(r, g), b)  # min(R,G,B)
    return lo.point(lambda v: 0 if v < 70 else min(255, int((v - 70) * 255 / 150)))


def crystal_box(img):
    return whiteness(img).point(lambda v: 255 if v > 128 else 0).getbbox()


def make_badge(src, box, size=1024, fill=BADGE_FILL):
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    side = (y1 - y0) / fill
    crop = src.crop((int(cx - side / 2), int(cy - side / 2), int(cx + side / 2), int(cy + side / 2)))
    crop = crop.convert("RGBA").resize((size, size), Image.LANCZOS)
    ss = 4  # supersampled circle mask for a smooth edge
    mask = Image.new("L", (size * ss, size * ss), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * ss - 1, size * ss - 1), fill=255)
    crop.putalpha(mask.resize((size, size), Image.LANCZOS))
    return crop


def make_mark(src, box):
    alpha = whiteness(src).crop(box)
    white = Image.new("RGBA", alpha.size, (255, 255, 255, 0))
    white.putalpha(alpha)
    return white


def fit(img, size, pad=0.0):
    w, h = size
    inner = (int(w * (1 - 2 * pad)), int(h * (1 - 2 * pad)))
    im = img.copy()
    im.thumbnail(inner, Image.LANCZOS)
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    canvas.alpha_composite(im, ((w - im.width) // 2, (h - im.height) // 2))
    return canvas


def render(badge, small, mark, style, size):
    if style == "badge":
        side = min(size)
        b = (small if side <= 48 else badge).resize((side, side), Image.LANCZOS)
        if side <= 32:  # keep tiny icons crisp
            b = b.filter(ImageFilter.UnsharpMask(radius=0.6, percent=60, threshold=0))
        return fit(b, size)
    return fit(mark, size, MARK_PAD)


def main():
    src = Image.open(SRC).convert("RGBA")
    box = crystal_box(src)
    badge = make_badge(src, box)
    small = make_badge(src, box, fill=BADGE_FILL_SMALL)
    mark = make_mark(src, box)

    for rel, (style, size) in STYLE.items():
        render(badge, small, mark, style, size).save(OUT / rel, optimize=True)
        print(f"{style:5} {size[0]}x{size[1]:<4} {rel}")

    for rel in ICO:
        imgs = [render(badge, small, mark, "badge", sz) for sz in ICO_SIZES]
        imgs[-1].save(OUT / rel, format="ICO", sizes=ICO_SIZES, append_images=imgs[:-1])
        print(f"ico   {rel}")

    for rel in ICNS:
        badge.save(OUT / rel)
        print(f"icns  {rel}")

    # Installer bitmaps: keep the existing background, swap the badge in place.
    for rel in BMP:
        old = Image.open(OUT / rel).convert("RGB")
        bg = old.getpixel((0, 0))
        diff = ImageChops.difference(old, Image.new("RGB", old.size, bg)).convert("L")
        bbox = diff.point(lambda v: 255 if v > 30 else 0).getbbox() or (0, 0) + old.size
        new = Image.new("RGB", old.size, bg)  # redraw from the plain background
        side = min(bbox[2] - bbox[0], bbox[3] - bbox[1])
        cx, cy = (bbox[0] + bbox[2]) // 2, (bbox[1] + bbox[3]) // 2
        b = render(badge, small, mark, "badge", (side, side))
        new.paste(b, (cx - side // 2, cy - side // 2), b)
        new.save(OUT / rel)
        print(f"bmp   {rel}")

    # about-logo.svg (was still Firefox's logo): embed the badge
    buf = io.BytesIO()
    badge.resize((512, 512), Image.LANCZOS).save(buf, "PNG", optimize=True)
    data = base64.b64encode(buf.getvalue()).decode()
    (OUT / "content" / "about-logo.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">'
        f'<image width="512" height="512" href="data:image/png;base64,{data}"/></svg>\n',
        encoding="utf-8", newline="\n")
    print("svg   content/about-logo.svg")


if __name__ == "__main__":
    main()
