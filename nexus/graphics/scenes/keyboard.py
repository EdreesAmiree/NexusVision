"""Virtual keyboard assembled from keycaps and controlled by pinch selection."""
from __future__ import annotations
import math
from ..scene_base import SceneBase, SceneFrame

class VirtualKeyboardScene(SceneBase):
    scene_id="keyboard"; title="VIRTUAL KEYBOARD"; subtitle="Point to hover · index-thumb pinch selects a key"
    accent=(.22,.84,1.)
    def build(self, elapsed: float, interaction=None) -> SceneFrame:
        self.begin(); interaction=interaction or {}; selected=interaction.get("selected_key")
        # The vertical holographic panel faces the camera; every key is a real
        # shallow box mesh, not a drawn keyboard image.
        self.add("box",(0,0,0),(5.8,2.72,.20),(.035,.055,.085),emissive=.12)
        rows=[("QWERTYUIOP",-.63,0.40),("ASDFGHJKL",0.0,0.36),("ZXCVBNM",.63,.32)]
        for row_index,(letters,y,offset) in enumerate(rows):
            for col,ch in enumerate(letters):
                x=(col-(len(letters)-1)*.5)*.42+offset
                hover=selected==ch
                pulse=.5+.5*math.sin(elapsed*2+col*.8+row_index)
                color=(.10,.74,1.) if hover else (.07+.10*pulse,.25+.28*pulse,.42+.38*pulse)
                scale=(.33,.30,.22) if not hover else (.37,.34,.26)
                self.add("box",(x,y,.19),scale,color,emissive=.42 if not hover else .95)
                self.add("box",(x,y,.32),(.24,.055,.045),(.22,.78,1.) if hover else (.10,.42,.62),emissive=.65 if hover else .30)
        for label,x,width in (("SHIFT",-1.85,.82),("SPACE",0.0,1.85),("BACKSPACE",2.05,1.05)):
            hover=selected==label
            self.add("box",(x,-1.0,.19),(width,.30,.22),(.22,.64,.90) if hover else (.10,.22,.32),emissive=.65 if hover else .18)
        self.line([(-2.75,-1.27,.18),(2.75,-1.27,.18)],(.12,.46,.66),1.0,.46)
        for i in range(6):
            a=elapsed*.6+i*math.tau/6
            self.point((3.3*math.cos(a),.45*math.sin(a),1.6*math.sin(a)),(.35,.82,1.),4)
        if selected:self.frame.subtitle=f"Selected key: {selected} · pinch a key to enter it in the local field"
        return self.frame
