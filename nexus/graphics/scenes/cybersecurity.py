"""Cybersecurity globe showing simulated encrypted routes and threat signals."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class CybersecurityGlobeScene(SceneBase):
    scene_id="cybersecurity"; title="CYBERSECURITY GLOBE"; subtitle="Simulated encrypted traffic · no network connection is made"
    accent=(.16,.92,.74)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); self.add("sphere",(0,0,0),(3.45,3.45,3.45),(.025,.18,.20),rotation=(0,elapsed*11,0),emissive=.18)
        for lat in (-.7,-.35,0,.35,.7):
            r=1.74*math.sqrt(max(.05,1-lat*lat))
            self.line([(r*math.cos(a*math.tau/64),lat*1.74,r*math.sin(a*math.tau/64)) for a in range(65)],(.10,.68,.58),.8,.42)
        nodes=[]
        for i in range(14):
            a=i*2.399; y=.86*math.sin(i*1.57); r=1.65*math.sqrt(max(0.12,1-(y/1.74)**2))
            p=(r*math.cos(a),y,r*math.sin(a)); nodes.append(p)
            self.add("sphere",p,(.10,.10,.10),(.18,.93,.68),emissive=.9)
        for i in range(8):
            a=(i*7)%len(nodes); b=(i*7+5)%len(nodes); p,q=nodes[a],nodes[b]
            arc=[]
            for j in range(25):
                u=j/24; lift=.55*math.sin(math.pi*u)
                arc.append((p[0]*(1-u)+q[0]*u,p[1]*(1-u)+q[1]*u+lift,p[2]*(1-u)+q[2]*u))
            self.line(arc,(.18,.94,.73),1.1,.66)
            u=(elapsed*.25+i*.19)%1
            self.point(arc[int(u*24)],(1.,.38,.20) if i%4==0 else (.54,1.,.82),5)
        for i in range(5):
            r=2.25+i*.26
            self.line([(r*math.cos(a*math.tau/96),.05*math.sin(a*2+elapsed),r*math.sin(a*math.tau/96)) for a in range(97)],(.08,.52,.48),.8,.28)
        return self.frame
