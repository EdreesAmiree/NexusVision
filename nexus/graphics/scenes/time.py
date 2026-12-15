"""Time Control scene with a real wall-clock dial and interactive timeline."""
from __future__ import annotations
from datetime import datetime
import math
from ..scene_base import SceneBase, SceneFrame

class TimeControlScene(SceneBase):
    scene_id="time"; title="TIME CONTROL"; subtitle="Local system clock · hand motion scrubs the spatial timeline"
    accent=(.30,.78,1.)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); now=datetime.now()
        self.add("cylinder",(0,0,0),(3.45,.26,3.45),(.04,.09,.15),emissive=.12)
        self.add("torus",(0,.18,0),(3.42,3.42,3.42),(.13,.63,.94),emissive=.40)
        for i in range(60):
            a=i*math.tau/60; major=i%5==0
            r=1.48 if major else 1.57
            p0=(r*math.sin(a),.22,r*math.cos(a)); p1=((r+(.18 if major else .08))*math.sin(a),.22,(r+(.18 if major else .08))*math.cos(a))
            self.line([p0,p1],(.46,.84,1.) if major else (.19,.40,.58),2.0 if major else 1.0,.85)
        seconds=now.second+now.microsecond/1e6; minute=now.minute+seconds/60; hour=(now.hour%12)+minute/60
        for angle,length,width,color in [(seconds/60*math.tau,1.22,(.045,.045,.045),(.16,.88,1.)),(minute/60*math.tau,.96,(.075,.075,.075),(.77,.88,.96)),(hour/12*math.tau,.65,(.11,.11,.11),(.82,.48,1.))]:
            self.line([(0,.27,0),(length*math.sin(angle),.27,length*math.cos(angle))],color,3.0,.95)
        self.add("sphere",(0,.30,0),(.14,.14,.14),(.76,.9,1.),emissive=.55)
        for i in range(5):
            x=-3.7+i*1.85
            self.add("box",(x,-1.85,0),(.035,.20,.035),(.22,.72,.94),emissive=.45)
            self.add("sphere",(x,-1.85,0),(.13,.13,.13),(.28,.82,1.),emissive=.75)
        cursor=-3.7+(now.second/60)*7.4
        self.line([(cursor,-1.45,0),(cursor,-2.25,0)],(1.,.45,.28),2.2,.9)
        return self.frame
