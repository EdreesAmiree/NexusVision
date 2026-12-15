"""Headless integration check for the assembled PySide6 shell."""
from __future__ import annotations
import os
import tempfile
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
os.environ.setdefault("NEXUS_DATA_DIR",tempfile.mkdtemp(prefix="nexus-ui-test-"))

import pytest
pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication
from nexus.config import Settings
from nexus.ui.main_window import MainWindow
from nexus.graphics.renderer import SceneRenderer


def test_main_window_integrates_nine_pages_and_twenty_scenes():
    app=QApplication.instance() or QApplication([])
    window=MainWindow(Settings())
    assert window.stack.count()==9
    assert len(window.scene_page.renderer.scene_names())==20
    assert SceneRenderer._key_at((.37,.43))=="Q"
    assert SceneRenderer._key_at((.50,.62))=="SPACE"
    assert SceneRenderer._key_at((.65,.62))=="BACKSPACE"
    window.gesture_page.custom_fingers["thumb"].setChecked(True)
    window.gesture_page.custom_fingers["index"].setChecked(True)
    window.gesture_page.custom_fingers["ring"].setChecked(True)
    window.gesture_page.custom_action.setCurrentText("toggle_effects")
    window.gesture_page.add_custom_combination()
    assert window.gesture_page.combos["combo_thumb_index_ring"].currentText()=="toggle_effects"
    assert window.mouse_controller.safety.ready is False
    window._set_page(4)
    assert window.stack.currentWidget() is window.drawing_page
    assert window.mouse_controller.safety.ready is False
    window.close()
    app.processEvents()
