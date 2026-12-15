"""Processor package with layered die, pin field and animated heat halo."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class CPUExplorerScene(SceneBase):
    scene_id="cpu"; title="CPU EXPLORER"; subtitle="Package, substrate and die · rotating thermal envelope"
    accent=(.26,.86,1.)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); spin=elapsed*12
        self.add("box",(0,0,0),(3.1,.50,3.1),(.10,.13,.18),rotation=(10,spin,0),emissive=.14)
        self.add("box",(0,.29,0),(2.78,.16,2.78),(.55,.60,.63),rotation=(10,spin,0),emissive=.05)
        self.add("box",(0,.395,0),(1.92,.08,1.92),(.16,.36,.52),rotation=(10,spin,0),emissive=.35)
        self.add("box",(0,.45,0),(1.42,.05,1.42),(.13,.72,.95),rotation=(10,spin,0),emissive=.62)
        self.add("box",(0,.485,0),(.66,.025,.66),(.20,.28,.38),rotation=(10,spin,0),emissive=.28)
        # A compact pin-grid gives recognizable package depth.
        for x in range(-6,7):
            for z in range(-6,7):
                if abs(x) < 3 and abs(z) < 3: continue
                self.add("cylinder",(x*.195,-.30,z*.195),(.055,.20,.055),(.68,.69,.72),rotation=(0,0,0),emissive=.02)
        temp=.5+.5*math.sin(elapsed*1.7)
        for ring in range(3):
            r=1.85+ring*.35
            pts=[(r*math.cos(i*math.tau/80),.1*math.sin(i*math.tau/80+elapsed),r*math.sin(i*math.tau/80)) for i in range(81)]
            self.line(pts,(.15+.70*temp,.25,.95-.55*temp),1.2,.48)
        return self.frame
