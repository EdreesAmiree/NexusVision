"""Rotating holographic Earth with true sphere geometry and orbital arcs."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class HolographicEarthScene(SceneBase):
    scene_id = "earth"
    title = "HOLOGRAPHIC EARTH"
    subtitle = "Orbital telemetry · hand-driven rotation and scale"
    accent = (0.16, 0.80, 1.0)

    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin()
        spin = elapsed * 18.0
        self.add("sphere", (0,0,0), (3.45,3.45,3.45), (0.04,0.24,0.54), rotation=(12,spin,0), emissive=.12)
        self.add("sphere", (0,0,0), (3.58,3.58,3.58), (0.08,0.60,1.0), rotation=(12,spin,0), alpha=.12, emissive=.16)
        # Procedural stylized continent bands and latitude / longitude guides.
        for i, (x,y,z,sx,sy,sz,c) in enumerate([
            (-.55,.42,.83,.62,.30,.08,(.22,.74,.52)), (.36,.20,.92,.38,.55,.08,(.18,.62,.43)),
            (.05,-.44,.87,.34,.50,.08,(.23,.70,.48)), (-.72,-.22,.51,.26,.33,.07,(.20,.62,.45)),
            (.72,.02,.65,.25,.42,.07,(.20,.62,.45))]):
            self.add("sphere", (x*1.52,y*1.52,z*1.52), (sx,sy,sz), c, rotation=(0,spin,0), emissive=.2)
        for lat in (-.85,-.55,-.25,.05,.35,.65,.88):
            r=1.76*math.sqrt(max(.01,1-lat*lat))
            pts=[(r*math.cos(a*2*math.pi/48),lat*1.76,r*math.sin(a*2*math.pi/48)) for a in range(49)]
            self.line(pts,(.25,.75,1.0),.9,.32)
        for lon in range(0,180,30):
            a=math.radians(lon+spin)
            pts=[]
            for j in range(49):
                p=-math.pi/2+j*math.pi/48
                pts.append((1.76*math.cos(p)*math.cos(a),1.76*math.sin(p),1.76*math.cos(p)*math.sin(a)))
            self.line(pts,(.32,.86,1.0),1.0,.38)
        for i in range(3):
            radius=2.3+i*.28
            pts=[(radius*math.cos(a*2*math.pi/96),.16*math.sin(a*2*math.pi/96+i),radius*math.sin(a*2*math.pi/96)) for a in range(97)]
            self.line(pts,(.42,.64,1.0),1.1,.40)
        for i in range(16):
            a=elapsed*.7+i*math.tau/16
            self.point((2.55*math.cos(a),.16*math.sin(a*1.7),2.55*math.sin(a)),(0.55,.9,1.0),4)
        return self.frame
