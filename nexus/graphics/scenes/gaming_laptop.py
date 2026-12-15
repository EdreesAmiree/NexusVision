"""Detailed procedural gaming-laptop model with RGB keyboard and twin fans."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class GamingLaptopScene(SceneBase):
    scene_id="gaming_laptop"; title="GAMING LAPTOP"; subtitle="Machined graphite chassis · animated per-key RGB"
    accent=(.35,.75,1.)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); pulse=lambda p:(.45+.5*math.sin(elapsed*2.0+p))
        # Lower deck, beveled-looking edge, palm rest and display lid.
        self.add("box",(0,-.65,.12),(4.7,.20,3.05),(.075,.10,.15),emissive=.12)
        self.add("box",(0,-.53,.12),(4.62,.045,2.98),(.14,.17,.23),emissive=.05)
        self.add("box",(0,.73,-1.34),(4.46,2.82,.16),(.055,.075,.11),rotation=(2,0,0),emissive=.10)
        self.add("box",(0,.77,-1.235),(4.20,2.56,.028),(.02,.08,.14),emissive=.30)
        # Screen glyphs / telemetry bars.
        for row in range(7):
            y=1.65-row*.30
            width=1.0+1.1*((row*7)%9)/9
            self.add("box",(-1.35+width/2,y,-1.208),(width,.045,.014),(.05+.08*(row%3),.62,.95),emissive=.9)
        self.add("box",(0,-.496,.18),(4.05,.012,.025),(.30,.37,.47),emissive=.2)
        # Individual RGB keys give visible depth, not a texture card.
        for row in range(4):
            for col in range(14):
                x=-1.86+col*.286; z=-.65+row*.30
                hue=(col/14+row*.11+elapsed*.10)%1.0
                # smooth RGB wheel approximation
                rgb=(.48+.42*math.sin(hue*math.tau),.48+.42*math.sin(hue*math.tau+2.1),.48+.42*math.sin(hue*math.tau+4.2))
                self.add("box",(x,-.455,z),(.22,.075,.22),tuple(max(.05,v) for v in rgb),emissive=.78)
        self.add("box",(0,-.454,.88),(.82,.07,.24),(.14,.24,.34),emissive=.08)
        # Dual animated fan assemblies and vent rings.
        for x in (-1.38,1.38):
            self.add("cylinder",(x,-.44,1.24),(.66,.10,.66),(.045,.065,.09),emissive=.04)
            self.add("torus",(x,-.375,1.24),(.64,.64,.64),(.06,.72,1.0),emissive=.55)
            for blade in range(8):
                a=elapsed*210+blade*45
                self.add("box",(x+.24*math.cos(math.radians(a)),-.355,1.24+.24*math.sin(math.radians(a))),(.36,.035,.075),(.08,.48,.78),rotation=(0,-a,0),emissive=.35)
        for x in (-2.27,2.27):
            self.add("box",(x,-.64,.1),(.035,.11,2.38),(.16,.70,.95),emissive=.5)
        return self.frame
