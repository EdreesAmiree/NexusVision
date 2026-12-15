"""Floating holographic desktop with independently animated glass panels."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class HolographicDesktopScene(SceneBase):
    scene_id="desktop"; title="HOLOGRAPHIC DESKTOP"; subtitle="Spatial workspace · panels respond to hand orbit"
    accent=(.18,.78,1.)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin()
        panels=[(-2.1,.3,0,1.45,2.3,(.04,.42,.70)),(0,.45,-.45,2.35,2.85,(.12,.30,.63)),(2.1,.15,.12,1.45,2.3,(.38,.18,.72))]
        for i,(x,y,z,w,h,c) in enumerate(panels):
            bob=math.sin(elapsed*1.1+i*1.7)*.12
            self.add("box",(x,y+bob,z),(w,h,.07),(.025,.065,.12),rotation=(0,math.sin(elapsed*.28+i)*5,0),emissive=.22)
            self.add("box",(x,y+bob,z+.055),(w-.10,h-.12,.025),(.025,.09,.16),emissive=.18)
            self.add("box",(x,y+h*.38+bob,z+.09),(w-.12,.12,.03),c,emissive=.65)
            for row in range(5):
                length=(w-.25)*(.40+.55*((row*3+i)%7)/7)
                self.add("box",(x-w*.5+.08+length*.5,y+bob+h*.20-row*.23,z+.09),(length,.035,.028),(.22,.62,.83),emissive=.40)
        for i in range(8):
            a=elapsed*.45+i*math.tau/8
            self.point((3.7*math.cos(a),1.4+0.4*math.sin(a*2),3.7*math.sin(a)),(.22,.78,1.),4)
        self.line([(-3.8,-1.75,0),(0,-1.75,0),(3.8,-1.75,0)],(.10,.48,.72),1.2,.35)
        return self.frame
