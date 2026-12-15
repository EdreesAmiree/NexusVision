from __future__ import annotations
from pathlib import Path
import pytest
Image=pytest.importorskip('PIL.Image')
from nexus.drawing.drawing_engine import DrawingEngine
from nexus.drawing.export import export_png


def test_drawing_png_export_writes_a_nonempty_rgba_image(tmp_path:Path):
    engine=DrawingEngine(color="#32e6ff",width=8,neon=True)
    engine.begin_stroke(1,(10,10))
    engine.add_point(1,(80,50))
    engine.end_stroke(1)
    target=export_png(engine.all_strokes(),tmp_path/"drawing.png",120,80)
    with Image.open(target) as image:
        assert image.format=="PNG"
        assert image.size==(120,80)
        assert image.getbbox() is not None
