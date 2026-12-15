"""Robot hand made from 3D joint spheres and articulated landmark segments."""
from __future__ import annotations
import numpy as np
from ..scene_base import SceneBase, SceneFrame
from ...core.landmarks import HAND_CONNECTIONS

class RoboticHandScene(SceneBase):
    scene_id="robotic_hand"; title="ROBOTIC HAND"; subtitle="Articulated joint rig mirrors local hand landmarks"
    accent=(.22,.84,1.)
    def _draw_pose(self, points, color):
        mapped=[]
        for p in points:
            mapped.append(((float(p[0])-.5)*7.0,(.5-float(p[1]))*5.8,float(-p[2])*3.2))
        for a,b in HAND_CONNECTIONS:
            self.line([mapped[a],mapped[b]],color,3.0,.92)
        for i,p in enumerate(mapped):
            radius=.16 if i in (0,5,9,13,17) else .105
            self.add("sphere",p,(radius,)*3,(.12,.68,.94) if i not in (4,8,12,16,20) else (.30,.98,1.),emissive=.75)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); hands=(interaction or {}).get("hands",())
        if hands:
            for i,hand in enumerate(hands[:2]):
                color=(.18,.84,1.) if i==0 else (.78,.28,1.)
                self._draw_pose(hand.landmarks,color)
        else:
            # Neutral procedural robot hand in an open pose while awaiting tracking.
            points=np.zeros((21,3),dtype=float); points[:,0]=.5; points[:,1]=.5
            points[0,:2]=(.5,.83); points[5,:2]=(.37,.58); points[9,:2]=(.46,.55); points[13,:2]=(.55,.56); points[17,:2]=(.64,.60)
            for base, pip, dip, tip, x, reach in [(5,6,7,8,.37,.25),(9,10,11,12,.46,.31),(13,14,15,16,.55,.27),(17,18,19,20,.64,.20)]:
                points[base,:2]=(x,.58); points[pip,:2]=(x,.48); points[dip,:2]=(x,.38); points[tip,:2]=(x,.58-reach)
            points[1,:2]=(.34,.71); points[2,:2]=(.28,.66); points[3,:2]=(.24,.59); points[4,:2]=(.20,.53)
            self._draw_pose(points,(.18,.72,.95))
        for i in range(12):
            self.point((3.5*np.cos(elapsed*.32+i*.52),1.6*np.sin(elapsed*.45+i),.7*np.sin(i*1.7)),(.25,.67,.98),3)
        return self.frame
