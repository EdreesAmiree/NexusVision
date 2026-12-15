"""Antialiased PNG rendering for drawing exports (Pillow only)."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from .drawing_engine import Stroke


def export_png(strokes: Iterable[Stroke], path: str | Path, width: int, height: int,
               *, background: str | None = "#071019", scale: int = 2) -> Path:
    try:
        from PIL import Image, ImageDraw, ImageFilter
    except ImportError as exc:
        raise RuntimeError("Pillow is required to export drawings") from exc
    strokes = tuple(strokes)
    scale = max(1, min(4, int(scale)))
    size = (max(1, int(width)) * scale, max(1, int(height)) * scale)
    base = Image.new("RGBA", size, background if background else (0, 0, 0, 0))
    glow_layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(base, "RGBA")
    glow_draw = ImageDraw.Draw(glow_layer, "RGBA")
    for stroke in strokes:
        if len(stroke.points) == 0:
            continue
        points = [(int(x * scale), int(y * scale)) for x, y in stroke.points]
        width_px = max(1, int(stroke.width * scale))
        if stroke.tool == "eraser":
            continue
        if stroke.glow:
            glow_draw.line(points, fill=stroke.color, width=max(width_px * 3, width_px + 5), joint="curve")
        draw.line(points, fill=stroke.color, width=width_px, joint="curve")
        radius = max(1, width_px // 2)
        for x, y in (points[0], points[-1]):
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=stroke.color)
    if any(stroke.glow for stroke in strokes):
        blurred = glow_layer.filter(ImageFilter.GaussianBlur(max(2, scale * 3)))
        base = Image.alpha_composite(base, blurred)
        # Repaint sharp strokes above the bloom.
        sharp = Image.new("RGBA", size, (0, 0, 0, 0))
        sharp_draw = ImageDraw.Draw(sharp, "RGBA")
        for stroke in strokes:
            if len(stroke.points) < 1 or stroke.tool == "eraser":
                continue
            points = [(int(x * scale), int(y * scale)) for x, y in stroke.points]
            w = max(1, int(stroke.width * scale))
            sharp_draw.line(points, fill=stroke.color, width=w, joint="curve")
        base = Image.alpha_composite(base, sharp)
    base = base.resize((size[0] // scale, size[1] // scale), Image.Resampling.LANCZOS)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    base.save(target, format="PNG")
    return target
