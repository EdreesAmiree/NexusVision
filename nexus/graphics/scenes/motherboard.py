"""Motherboard explorer with sockets, DIMM slots, traces and live telemetry."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class MotherboardScene(SceneBase):
    scene_id="motherboard"; title="MOTHERBOARD EXPLORER"; subtitle="Layered PCB · hover/orbit to inspect components"
    accent=(.16,.95,.70)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); self.add("box",(0,0,0),(5.0,.22,3.55),(.025,.12,.095),rotation=(0,elapsed*3,0),emissive=.10)
        self.add("box",(-.25,.18,.15),(1.38,.18,1.25),(.08,.12,.16),rotation=(0,elapsed*3,0),emissive=.16)
        self.add("box",(-.25,.29,.15),(1.08,.08,.96),(.18,.40,.57),emissive=.45)
        self.add("box",(-.25,.35,.15),(.68,.035,.60),(.08,.12,.18),emissive=.24)
        # Memory channels and VRM power stages.
        for z in (-1.08,-.72,-.36):
            self.add("box",(.82,.20,z),(2.08,.10,.19),(.11,.17,.23),emissive=.18)
            for x in [0.0+i*.18 for i in range(11)]: self.add("box",(x,.29,z),(.13,.07,.14),(.10,.65,.62),emissive=.28)
        for row in range(3):
            for col in range(7):
                x=-1.85+col*.42; z=.80+row*.37
                self.add("cylinder",(x,.22,z),(.18,.25,.18),(.18,.26,.32),emissive=.12)
                self.add("box",(x,.36,z),(.13,.04,.13),(.27,.78,.56),emissive=.28)
        for x,z in [(-1.95,-1.2),(1.9,1.25),(1.95,-1.32),(-1.92,1.26)]:
            self.add("cylinder",(x,.18,z),(.22,.08,.22),(.45,.55,.58),emissive=.05)
        # PCB routes, colored data lanes, and pulse markers.
        routes=[ [(-2.2,.13,1.3),(-1.5,.13,1.3),(-1.5,.13,.9),(-.95,.13,.9)],
                 [(.45,.13,.65),(1.5,.13,.65),(1.5,.13,1.35),(2.2,.13,1.35)],
                 [(.45,.13,-1.35),(1.8,.13,-1.35),(1.8,.13,-.8)],
                 [(-.8,.13,-.9),(-1.8,.13,-.9),(-1.8,.13,-1.45)] ]
        for i,route in enumerate(routes):
            self.line(route,(.12,.72,.48) if i%2==0 else (.12,.55,.9),1.8,.8)
        for i in range(20):
            a=elapsed*1.5+i*.314
            self.point((2.2*math.cos(a),.32,1.45*math.sin(a)),(.12,.98,.76),3.5)
        return self.frame
