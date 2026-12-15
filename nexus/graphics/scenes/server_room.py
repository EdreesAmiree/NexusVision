"""Server room with rack cabinets, ventilated bays and pulsing status lights."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class ServerRoomScene(SceneBase):
    scene_id="server_room"; title="SERVER ROOM"; subtitle="Rack aisle · status telemetry and cooling airflow"
    accent=(.15,.84,.96)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin()
        for rack,x in enumerate((-2.35,0,2.35)):
            self.add("box",(x,0,0),(1.65,4.5,1.42),(.045,.065,.09),rotation=(0,math.sin(elapsed*.14+rack)*2,0),emissive=.08)
            self.add("box",(x,0,.76),(1.50,4.34,.10),(.085,.12,.17),emissive=.15)
            for row in range(9):
                y=-1.86+row*.46
                self.add("box",(x,y,.84),(1.34,.35,.075),(.10,.15,.20),emissive=.08)
                for k in range(5):
                    self.add("box",(x-.48+k*.23,y,.90),(.14,.18,.035),(.12,.22,.30),emissive=.12)
                pulse=.5+.5*math.sin(elapsed*4+row+rack)
                self.add("sphere",(x+.58,y,.95),(.085,.085,.085),(.10+.12*pulse,.8,.40),emissive=.85)
                self.add("sphere",(x+.39,y,.95),(.055,.055,.055),(.15,.55,.95),emissive=.7)
        for i in range(24):
            u=(elapsed*.38+i/24)%1
            self.point((-3.55+7.1*u,-1.9+.18*math.sin(elapsed*2+i),1.15),(.20,.78,1.),3.8)
        self.line([(-3.7,-2.35,1.05),(3.7,-2.35,1.05)],(.12,.50,.68),1.0,.36)
        return self.frame
