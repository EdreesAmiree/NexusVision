"""Molecular explorer with animated 3D atoms and bond geometry."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class MolecularExplorerScene(SceneBase):
    scene_id="molecules"; title="MOLECULAR EXPLORER"; subtitle="Procedural molecular structures · rotate and inspect bonds"
    accent=(.28,.84,1.)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); atoms=[(0,0,0,1.0),(-1.25,.35,0,.58),(1.25,.35,0,.58),(0,1.28,.25,.55),(0,-1.25,-.25,.55),(-.55,-.65,1.0,.45),(.65,-.65,-1.0,.45)]
        angle=elapsed*9; c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle))
        positions=[]
        for x,y,z,r in atoms:
            px=x*c-z*s; pz=x*s+z*c; positions.append((px,y,pz,r))
        bonds=[(0,1),(0,2),(0,3),(0,4),(0,5),(0,6),(1,3),(2,3),(4,5),(4,6)]
        for a,b in bonds:
            p,q=positions[a],positions[b]
            self.line([(p[0],p[1],p[2]),(q[0],q[1],q[2])],(.50,.76,.92),2.3,.75)
            mid=tuple((p[i]+q[i])*.5 for i in range(3))
            self.add("cylinder",mid,(.12,math.dist(p[:3],q[:3]),.12),(.34,.60,.78),rotation=(0,0,90),emissive=.12)
        colors=[(.20,.53,.95),(.91,.23,.28),(.96,.83,.25),(.95,.95,.98),(.20,.82,.62),(.72,.31,.96),(.24,.88,.91)]
        for i,(x,y,z,r) in enumerate(positions):
            self.add("sphere",(x,y,z),(r,r,r),colors[i],emissive=.27)
            self.add("sphere",(x,y,z),(r*1.18,r*1.18,r*1.18),colors[i],alpha=.10,emissive=.28)
        for i in range(8):
            a=elapsed*.34+i*math.tau/8
            self.point((2.5*math.cos(a),1.5*math.sin(a*1.4),2.5*math.sin(a)),(.32,.84,1.),3.5)
        return self.frame
