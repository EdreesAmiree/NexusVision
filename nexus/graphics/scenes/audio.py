"""3D audio-spectrum environment; procedural by default and microphone-free."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class AudioVisualizerScene(SceneBase):
    scene_id="audio"; title="AUDIO VISUALIZER"; subtitle="Procedural spectrum · no microphone is accessed"
    accent=(.35,.50,1.)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); hands=(interaction or {}).get("hands",())
        energy=.35
        if hands:
            energy=min(1.0,.25+sum(abs(h.velocity[0])+abs(h.velocity[1]) for h in hands)*.18)
        for i in range(44):
            x=-4.1+i*.19
            wave=.5+.5*math.sin(elapsed*2.1+i*.31)+.25*math.sin(elapsed*1.4+i*.77)
            height=.18+energy*(.45+abs(wave)*1.6)
            hue=.45+.42*math.sin(i*.11+elapsed*.2)
            color=(.18+.25*hue,.30+.30*(1-hue),.78+.20*hue)
            self.add("box",(x,height*.5,0),(.105,height,.16),color,emissive=.45)
            for layer in range(2):
                z=-.55-layer*.45
                self.add("box",(x,.08+height*(.24+layer*.23),z),(.07,.05,.05),(.25,.73,1.),emissive=.8)
        for ring in range(3):
            r=1.25+ring*.55+.16*math.sin(elapsed*2+ring)
            self.line([(r*math.cos(a*math.tau/100),.05*math.sin(a*math.tau/100),r*math.sin(a*math.tau/100)) for a in range(101)],(.25,.45,1.),1.0,.26)
        return self.frame
