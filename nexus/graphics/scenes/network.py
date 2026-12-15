"""Interactive network universe with 3D nodes and animated route pulses."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class NetworkUniverseScene(SceneBase):
    scene_id="network"; title="NETWORK UNIVERSE"; subtitle="Topology graph · moving packets follow live links"
    accent=(.16,.85,1.)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); nodes=[]
        for i in range(24):
            a=i*math.tau/24; radius=1.5+0.75*math.sin(i*2.37)
            y=1.2*math.sin(i*1.71); p=(radius*math.cos(a),y,radius*math.sin(a))
            nodes.append(p)
            self.add("sphere",p,(.16+.06*(i%3),)*3,(.12+.12*(i%3),.58+.35*((i*7)%5)/5,1.),emissive=.65)
        hubs=[(0,0,0),(2.8,.35,0),(-2.7,-.25,0)]
        for hub in hubs: self.add("sphere",hub,(.45,.45,.45),(.18,.62,.92),emissive=.55)
        for i,p in enumerate(nodes):
            target=hubs[i%len(hubs)]
            self.line([p,target],(.12,.50,.82),1.0,.52)
            self.line([p,nodes[(i+1)%len(nodes)]],(.17,.42,.66),.7,.30)
            u=(elapsed*.34+i*.137)%1
            packet=tuple(p[k]*(1-u)+target[k]*u for k in range(3))
            self.point(packet,(.55,.96,1.),5)
        for i in range(12):
            a=elapsed*.22+i*math.tau/12
            self.point((3.75*math.cos(a),1.6*math.sin(a*1.3),3.75*math.sin(a)),(.28,.72,1.),3)
        return self.frame
