"""Code Universe: layered 3D source panels, syntax streams and orbiting glyphs."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class CodeUniverseScene(SceneBase):
    scene_id="code_universe"; title="CODE UNIVERSE"; subtitle="Floating source panels · animated syntax streams"
    accent=(.27,.96,.72)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin()
        for panel,(cx,cy,cz,tilt) in enumerate([(-1.65,.2,-.4,-10),(1.4,.25,-.8,8),(0,.1,1.15,0)]):
            self.add("box",(cx,cy,cz),(2.55,3.15,.08),(.025,.055,.09),rotation=(0,tilt,0),emissive=.15)
            self.add("box",(cx,cy+1.33,cz+.07),(2.38,.20,.025),(.08,.28,.40),emissive=.48)
            for row in range(11):
                indent=((row*7+panel*3)%5)*.13
                length=.45+((row*11+panel*5)%10)*.13
                col=[(.25,.83,.96),(.45,.88,.64),(.87,.58,.98),(.86,.72,.34)][(row+panel)%4]
                y=cy+.98-row*.23
                self.add("box",(cx-1.08+indent+length*.5,y,cz+.10),(length,.035,.025),col,emissive=.55)
                if row%3==0: self.add("box",(cx+0.72,y,cz+.10),(.35,.035,.025),(.22,.45,.62),emissive=.34)
        for i in range(18):
            a=elapsed*.28+i*math.tau/18
            self.point((3.2*math.cos(a),1.7*math.sin(a*1.4),2.5*math.sin(a)),(.35,.9,.72),3.8)
        return self.frame
