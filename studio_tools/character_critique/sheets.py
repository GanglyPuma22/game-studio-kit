"""Comparison sheets from a round's stills: labelled cells in a grid, saved as JPEG. Needs Pillow."""
from pathlib import Path

LABEL = 26
PAD = 6


def _pil():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:
        raise RuntimeError("Sheets need Pillow (pip install pillow)") from exc
    return Image, ImageDraw, ImageFont


def grid(cells, out, cell=(512, 640), columns=4, title=""):
    """cells: [(label, image path)]. Each image is fitted inside its cell, never stretched or cropped."""
    Image, ImageDraw, ImageFont = _pil()
    if not cells:
        raise ValueError("A sheet needs at least one image")
    font = ImageFont.load_default()
    columns = min(columns, len(cells))
    rows = -(-len(cells) // columns)
    head = LABEL + PAD if title else 0
    sheet = Image.new("RGB", (columns * (cell[0] + PAD) + PAD, head + rows * (cell[1] + LABEL + PAD) + PAD), (32, 32, 32))
    draw = ImageDraw.Draw(sheet)
    if title:
        draw.text((PAD, PAD), title, fill=(255, 255, 255), font=font)
    for i, (label, path) in enumerate(cells):
        x = PAD + (i % columns) * (cell[0] + PAD)
        y = head + PAD + (i // columns) * (cell[1] + LABEL + PAD)
        draw.text((x + 2, y + 6), label, fill=(255, 220, 120), font=font)
        with Image.open(path) as im:
            im = im.convert("RGB")
            im.thumbnail(cell)
            sheet.paste(im, (x + (cell[0] - im.width) // 2, y + LABEL + (cell[1] - im.height) // 2))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=90)
    return out
