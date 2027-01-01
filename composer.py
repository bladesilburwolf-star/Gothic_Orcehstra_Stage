"""The low-poly composer."""
from math import sin
from shapes import lathe, cyl, ball, box
from stage import put

COAT, SKIN, HAIR, DARK, WHITE = (.34,.06,.1,1), (.86,.66,.52,1), (.88,.88,.86,1), (.08,.07,.09,1), (.95,.94,.9,1)

class Composer:
    def __init__(self, parent):
        self.node = parent.attachNewNode('composer'); self.body = self.node.attachNewNode('body')
        self.limbs = []
        for side in (-1, 1):
            leg = self.body.attachNewNode('leg'); leg.setPos(side*.22, 1.25, 0)
            put(leg, cyl(.17,.13,1.2,6), DARK, 0,-.6,0); put(leg, box(.26,.16,.48), DARK, 0,-1.17,.1)
            arm = self.body.attachNewNode('arm'); arm.setPos(side*.6, 2.6, 0)
            put(arm, cyl(.14,.11,1.1,6), COAT, side*.07,-.5,0, rz=side*.13); put(arm, ball(6), SKIN, side*.15,-1.1,0, .12,.12,.12)
            self.limbs += [(leg, side), (arm, -side)]
        put(self.body, lathe([(0,1),(.62,1.05),(.38,1.9),(.52,2.65),(.16,2.85),(0,2.85)], 7), COAT, 0,0,0)
        put(self.body, box(.2,.55,.12), WHITE, 0,2.42,.43)
        put(self.body, ball(6), SKIN, 0,3.18,.02, .34,.38,.33)
        put(self.body, ball(6), HAIR, 0,3.34,-.14, .43,.35,.4)
        for side in (-1, 1): put(self.body, ball(6), HAIR, side*.35,3.08,-.08, .17,.28,.2); put(self.body, ball(6), DARK, side*.12,3.2,.33, .045,.05,.03)
        self.step = 0

    def animate(self, dt, walking, heading):
        self.step = self.step + dt*9 if walking else 0
        for limb, side in self.limbs: limb.setP(sin(self.step)*32*side)   # swing forward and back
        self.body.setPos(0, abs(sin(self.step))*.1, 0)
        self.node.setQuat(heading)
