"""Graphics card model with shroud, heatsink, animated fans and status LEDs."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class GPUExplorerScene(SceneBase):
    scene_id="gpu"; title="GPU EXPLORER"; subtitle="Dual-fan accelerator · cooling and data path visualization"
    accent=(.38,.78,1.)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); turn=elapsed*95
        self.add("box",(0,0,0),(5.0,.32,1.85),(.08,.11,.17),rotation=(0,math.sin(elapsed*.2)*5,0),emissive=.12)
        self.add("box",(0,.20,0),(4.65,.12,1.55),(.14,.18,.24),emissive=.10)
        self.add("box",(-2.2,.12,0),(.32,.55,1.42),(.58,.64,.68),emissive=.06)
        self.add("box",(0,.29,0),(2.18,.08,1.35),(.075,.09,.14),emissive=.14)
        for x in (-1.05,1.05):
            self.add("cylinder",(x,.39,0),(.84,.16,.84),(.045,.07,.10),emissive=.08)
            self.add("torus",(x,.49,0),(.86,.86,.86),(.09,.68,1.),emissive=.52)
            for blade in range(9):
                a=math.radians(turn+blade*40)
                self.add("box",(x+.29*math.cos(a),.50,.29*math.sin(a)),(.46,.045,.10),(.12,.42,.66),rotation=(0,-turn-blade*40,0),emissive=.30)
        for i in range(16):
            self.add("box",(-.46+i*.061,-.21,.91),(.032,.18,.16),(.73,.75,.77),emissive=.02)
        for i in range(6):
            self.add("box",(-1.0+i*.4,.40,-.72),(.20,.07,.13),(.12,.69,.90),emissive=.62)
        return self.frame
