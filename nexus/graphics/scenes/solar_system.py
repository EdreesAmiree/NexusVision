"""Solar system with orbiting 3D planets, orbital paths and a ringed world."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class SolarSystemScene(SceneBase):
    scene_id="solar_system"; title="SOLAR SYSTEM"; subtitle="Orbital mechanics · gesture-controlled camera and scale"
    accent=(.36,.76,1.)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); self.add("sphere",(0,0,0),(1.12,1.12,1.12),(1.,.48,.12),emissive=.72)
        self.add("sphere",(0,0,0),(1.42,1.42,1.42),(1.,.29,.06),alpha=.12,emissive=.5)
        planets=[(.70,.18,(.65,.62,.55)),(1.18,.30,(.22,.58,.94)),(1.75,.25,(.90,.35,.20)),(2.52,.47,(.82,.61,.38)),(3.42,.39,(.80,.70,.48)),(4.18,.29,(.28,.66,.79))]
        for idx,(radius,size,color) in enumerate(planets):
            angle=elapsed*(.72/(radius**1.2))+idx*.6
            x,z=radius*math.cos(angle),radius*math.sin(angle)
            self.add("sphere",(x,.06*math.sin(angle*2),z),(size,size,size),color,rotation=(0,elapsed*22,0),emissive=.12)
            if idx==4:
                self.add("torus",(x,.07,z),(size*1.65,size*1.65,size*1.65),(.80,.68,.46),rotation=(18,0,0),emissive=.18)
            pts=[(radius*math.cos(a*math.tau/100),0,radius*math.sin(a*math.tau/100)) for a in range(101)]
            self.line(pts,(.18,.40,.61),.8,.34)
        for i in range(36):
            a=i*math.tau/36
            self.point((4.65*math.cos(a),.10*math.sin(i),4.65*math.sin(a)),(.66,.65,.52),2.5)
        return self.frame
