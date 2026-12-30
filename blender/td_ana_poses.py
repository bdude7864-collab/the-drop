"""THE DROP - Ana's three poses and the expressions that go with them (see td_ana_body.py for the space they are in).

pinned is finished as far as the clothes; reach and sitting are first poses of the bare figure, to be dressed and refined: her right
hand doesn't rest on her head yet in sitting, and in reach the arm is as long as it can be.
"""
import math, numpy as np
s, c = lambda a: math.sin(math.radians(a)), lambda a: math.cos(math.radians(a))
def face(roll, pitch):
    """Facing direction of a lying body: roll > 0 turns towards the room (-Y), pitch > 0 tips the front towards the feet (+X)."""
    return (s(pitch), -s(roll) * c(pitch), c(roll) * c(pitch))
REST = (14, 20, 12, 0)
PINNED = dict(
    pelvis=dict(at=(-0.140, 0.030, 0.108), front=face(20, 0), up=(-1, 0.0, 0.0)),
    chest=dict(front=face(14, 4), up=(-1, 0.03, 0.02)),
    head=dict(front=face(30, 12), up=(-1, -0.02, 0.10)),
    spine=(0.12, 0.34, 0.6, 0.85, 1.0), neck=(0.3, 0.62, 1.0),
    arm_r=dict(clavicle=(("front", 16), ("up", 6)), over_eyes=dict(gap=0.044, slope=-0.06, share=(0.42, 0.62), up=0.012), fingers=(-0.10, 0.84, -0.50), palm=(0.10, -0.45, -0.88),
               curl=dict(thumb=(6, 14, 18), index=(20, 28, 18, 3), middle=(26, 36, 24, 0), ring=(30, 42, 28, -2), pinky=(30, 40, 26, -6))),
    arm_l=dict(clavicle=(("front", 2),), wrist=(-0.165, 0.185, 0.245), elbow=(-0.30, 0.30, 0.03), fingers=(0.62, 0.55, 0.05), palm=(0.05, -0.1, -1.0),
               curl=dict(thumb=(10, 24, 30), index=(42, 62, 40, 2), middle=(56, 74, 46, 0), ring=(62, 80, 50, 0), pinky=(66, 80, 50, 0))),
    leg_r=dict(ankle=(0.672, -0.118, 0.046), knee=(0.30, -0.80, 0.04), toes=(0.62, -0.78, 0.04), sole=(0.78, 0.60, 0.0)),
    leg_l=dict(ankle=(0.688, 0.092, 0.052), knee=(0.30, -0.50, 0.12), toes=(0.80, -0.58, 0.14), sole=(0.50, 0.80, -0.3)),
)
REACH = dict(PINNED)
REACH.update(
    chest=dict(front=face(22, 4), up=(-1, 0.06, 0.03)),
    head=dict(front=face(-40, 4), up=(-1, 0.10, 0.06)),
    arm_r=dict(clavicle=(("front", 10), ("up", 22)), wrist=(-0.385, -0.455, 0.44), elbow=(-0.35, -0.55, 0.0), fingers=(0.22, -0.60, 0.74), palm=(-0.42, 0.55, 0.70),
               curl=dict(thumb=(-6, 4, 6), index=(4, 10, 6, 5), middle=(8, 14, 8, 1), ring=(12, 18, 10, -3), pinky=(12, 20, 12, -8))),
)
SITTING = dict(
    pelvis=dict(at=(0.0, 0.190, 0.105), front=(0.0, -0.93, 0.36), up=(0.0, 0.36, 0.93)),
    chest=dict(front=(-0.05, -0.97, -0.22), up=(-0.03, -0.20, 0.97)),
    head=dict(front=(-0.10, -0.72, -0.68), up=(-0.08, -0.66, 0.74)),
    spine=(0.12, 0.36, 0.62, 0.86, 1.0), neck=(0.35, 0.68, 1.0),
    arm_r=dict(clavicle=(("front", 6), ("up", 10)), wrist=(-0.085, -0.205, 0.70), elbow=(-0.30, -0.30, 0.42), fingers=(0.22, 0.55, 0.80), palm=(0.30, 0.75, -0.50),
               curl=dict(thumb=(0, 8, 8), index=(18, 28, 18, 4), middle=(22, 32, 20, 1), ring=(26, 34, 22, -3), pinky=(28, 36, 24, -8))),
    arm_l=dict(clavicle=(("up", 10),), wrist=(-0.02, -0.105, 0.36), elbow=(0.40, 0.10, 0.20), fingers=(-0.95, -0.12, 0.12), palm=(0.08, 0.98, -0.1),
               curl=dict(thumb=(12, 24, 26), index=(48, 62, 40, 2), middle=(54, 68, 44, 0), ring=(58, 72, 46, 0), pinky=(60, 72, 46, 0))),
    leg_r=dict(ankle=(-0.115, -0.330, 0.078), knee=(-0.16, -1.0, 1.2), toes=(-0.14, -0.99, 0.0), sole=(0, 0, -1)),
    leg_l=dict(ankle=(0.105, -0.300, 0.078), knee=(0.12, -1.0, 1.2), toes=(0.16, -0.98, 0.0), sole=(0, 0, -1)),
)
ALL = dict(pinned=PINNED, reach=REACH, sitting=SITTING)

EXPR = dict(
    pinned=dict(eyeBlinkL=1, eyeBlinkR=1, eyeSquintInnerL=.5, eyeSquintInnerR=.65, eyeCheekRaiseL=.35, eyeCheekRaiseR=.5, browDownL=.6, browDownR=.75, browLateralL=.6, browLateralR=.6,
                noseWrinkleUpperL=.15, noseWrinkleUpperR=.2, jawOpen=.085, mouthLowerLipDepressL=.05, mouthLowerLipDepressR=.08, mouthStretchL=.08, mouthStretchR=.12, mouthCornerDepressL=.2, mouthCornerDepressR=.15,
                mouthUpperLipRaiseL=.03, mouthUpperLipRaiseR=.05, noseNasolabialDeepenL=.3, noseNasolabialDeepenR=.3),
    reach=dict(eyeBlinkL=1, eyeBlinkR=1, eyeSquintInnerL=.75, eyeSquintInnerR=.8, eyeCheekRaiseL=.6, eyeCheekRaiseR=.65, browDownL=.85, browDownR=.9, browLateralL=.7, browLateralR=.7,
               noseWrinkleUpperL=.3, noseWrinkleUpperR=.3, jawOpen=.12, mouthStretchL=.25, mouthStretchR=.2, mouthCornerDepressL=.2, mouthCornerDepressR=.2, mouthUpperLipRaiseL=.12, mouthUpperLipRaiseR=.1, noseNasolabialDeepenL=.4, noseNasolabialDeepenR=.4),
    sitting=dict(eyeLookDownL=1, eyeLookDownR=1, eyeBlinkL=.62, eyeBlinkR=.62, browDownL=.3, browDownR=.3, browLateralL=.5, browLateralR=.5, mouthPressUL=.3, mouthPressUR=.3, mouthPressDL=.3, mouthPressDR=.3,
                 mouthCornerDepressL=.25, mouthCornerDepressR=.25, jawClenchL=.5, jawClenchR=.5, noseNasolabialDeepenL=.25, noseNasolabialDeepenR=.25))
