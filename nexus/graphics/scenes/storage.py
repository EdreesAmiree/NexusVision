"""Storage explorer with a 3D NVMe drive and volumetric data blocks."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class StorageExplorerScene(SceneBase):
    scene_id="storage"; title="STORAGE EXPLORER"; subtitle="NVMe module · animated read/write data packets"
    accent=(.24,.85,1.)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); spin=elapsed*6
        self.add("box",(0,0,0),(5.0,.25,1.35),(.07,.11,.15),rotation=(0,spin,0),emissive=.13)
        self.add("box",(-1.18,.18,0),(1.25,.15,1.0),(.13,.20,.26),emissive=.10)
        self.add("box",(0,.18,0),(1.52,.15,1.0),(.10,.30,.42),emissive=.20)
        self.add("box",(1.26,.18,0),(1.22,.15,1.0),(.12,.18,.24),emissive=.12)
        self.add("box",(0,.28,0),(.88,.08,.74),(.13,.70,.93),emissive=.62)
        for x in (-2.2,2.18):
            self.add("box",(x,.18,0),(.3,.15,.82),(.65,.68,.69),emissive=.02)
        for row in range(3):
            for col in range(5):
                self.add("box",(-1.45+col*.62,.30,-.42+row*.42),(.35,.10,.26),(.17,.25,.34),emissive=.12)
        for i in range(16):
            u=(elapsed*.30+i/16)%1
            x=-2.35+4.7*u
            self.point((x,.43,.61*math.sin(i*1.7)),(.45,.92,1.),4.5)
        for j in range(4):
            y=-.65+j*.39
            self.line([(-2.3,y,-.8),(2.3,y,-.8)],(.10,.52,.77),.8,.3)
        return self.frame
