"""Command center with a central 3D console and modular status pylons."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class CommandCenterScene(SceneBase):
    scene_id="command_center"; title="COMMAND CENTER"; subtitle="Spatial control room · panels pulse with hand activity"
    accent=(.20,.83,1.)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); hands=(interaction or {}).get("hands",()); energy=min(1.,.3+.2*len(hands))
        self.add("cylinder",(0,-1.35,0),(6.8,.22,6.8),(.03,.07,.12),emissive=.10)
        self.add("torus",(0,-1.18,0),(3.3,3.3,3.3),(.10,.52,.77),rotation=(0,0,0),emissive=.45)
        self.add("cylinder",(0,-.72,0),(1.10,1.15,1.10),(.11,.20,.28),emissive=.2)
        self.add("sphere",(0,.05,0),(.58,.58,.58),(.15,.62,.91),emissive=.65)
        for i in range(8):
            a=i*math.tau/8+elapsed*.08; x=2.35*math.cos(a); z=2.35*math.sin(a)
            self.add("box",(x,.35,z),(1.18,1.58,.13),(.035,.10,.18),rotation=(0,-math.degrees(a)+90,0),emissive=.16)
            self.add("box",(x,.48,z+.10),(1.02,.07,.05),(.11,.65+.12*energy,.96),rotation=(0,-math.degrees(a)+90,0),emissive=.72)
            for row in range(3):
                self.add("box",(x,.18-row*.25,z+.11),(.70-.08*row,.035,.03),(.17,.46,.68),rotation=(0,-math.degrees(a)+90,0),emissive=.34)
            self.add("cylinder",(x,-.55,z),(.18,.65,.18),(.12,.26,.36),emissive=.2)
            pulse=.5+.5*math.sin(elapsed*2+i)
            self.add("sphere",(x,1.35,z),(.14,.14,.14),(.18,.72+.20*pulse,1.),emissive=.8)
            self.line([(0,.1,0),(x,1.25,z)],(.12,.49,.76),.85,.34)
        for i in range(32):
            a=elapsed*.3+i*math.tau/32
            self.point((3.65*math.cos(a),-.2+1.3*math.sin(a*1.7),3.65*math.sin(a)),(.25,.78,1.),3.2)
        return self.frame
