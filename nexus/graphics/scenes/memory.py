"""Memory visualization with dual DIMMs, address lanes and particle streams."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class MemoryVisualizationScene(SceneBase):
    scene_id="memory"; title="MEMORY VISUALIZATION"; subtitle="Dual-channel DIMMs · address and transfer activity"
    accent=(.34,.60,1.)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin()
        for module,x in enumerate((-.92,.92)):
            self.add("box",(x,0,0),(.44,3.6,.34),(.055,.10,.15),rotation=(0,0,math.sin(elapsed*.18+module)*3),emissive=.15)
            self.add("box",(x,.15,.20),(.22,2.65,.06),(.18,.35,.52),emissive=.45)
            for row in range(8):
                y=-1.42+row*.40
                self.add("box",(x,y,.24),(.30,.30,.16),(.13,.29,.44),emissive=.18)
                self.add("box",(x,y,.34),(.20,.20,.05),(.17,.67,.98),emissive=.50)
            self.add("box",(x,-1.90,0),(.42,.14,.45),(.55,.63,.68),emissive=.04)
        self.add("box",(0,.0,-.9),(2.5,.16,.45),(.035,.07,.10),emissive=.12)
        for i in range(48):
            x=-1.65+((elapsed*.48+i*.137)%3.3)
            y=1.75-((elapsed*.70+i*.19)%3.5)
            z=.45+.10*math.sin(i*2.2+elapsed)
            self.point((x,y,z),(.36,.75,1.),3.2)
        for i in range(6):
            self.line([(-1.3+i*.52,-1.85,.08),(0,-.35,.08),(1.3-i*.52,1.82,.08)],(.18,.52,.96),.8,.35)
        return self.frame
