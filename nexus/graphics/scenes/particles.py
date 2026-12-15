"""Particle Universe: a 3D point cloud deformed by live hand positions."""
from __future__ import annotations
import math
import random
from ..scene_base import SceneBase, SceneFrame

class ParticleUniverseScene(SceneBase):
    scene_id="particles"; title="PARTICLE UNIVERSE"; subtitle="3D field · hands attract, separate and perturb particles"
    accent=(.26,.55,1.)
    def __init__(self):
        super().__init__(); rng=random.Random(21)
        self.cloud=[(rng.uniform(-4,4),rng.uniform(-2.7,2.7),rng.uniform(-3.6,3.6),rng.random()) for _ in range(220)]
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); hands=(interaction or {}).get("hands",())
        attractors=[((h.center[0]-.5)*8,(.5-h.center[1])*5.3,0) for h in hands[:2]]
        for i,(x,y,z,phase) in enumerate(self.cloud):
            px=x+.18*math.sin(elapsed*.7+phase*9); py=y+.22*math.cos(elapsed*.55+phase*12); pz=z+.14*math.sin(elapsed*.8+i)
            for ax,ay,az in attractors:
                dx,dy,dz=ax-px,ay-py,az-pz; dist=max(.5,math.sqrt(dx*dx+dy*dy+dz*dz))
                f=.18/(dist)
                px+=dx*f; py+=dy*f; pz+=dz*f
            color=(.18+.22*(phase),.35+.40*(1-phase),.78+.2*phase)
            self.point((px,py,pz),color,2.5+phase*2.0)
        for i in range(5):
            r=1.2+i*.58
            self.line([(r*math.cos(a*math.tau/96+elapsed*.05),.3*math.sin(a*math.tau/96+i),r*math.sin(a*math.tau/96+elapsed*.05)) for a in range(97)],(.12,.32,.76),.75,.25)
        return self.frame
