"""
BodyPlan is the person: the names of the joints, how long each limb is,
and how thick.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

SIDES = ('left', 'right')
TIPS = ('leftThumb', 'leftIndex', 'leftMiddle', 'leftRing', 'leftLittle')

#  Every joint a posture returns.
JOINTS = (
  'pelvis', 'chest', 'neck', 'head', 'eyes',
  'leftShoulder', 'leftElbow', 'leftWrist', 'leftHand',
  'rightShoulder', 'rightElbow', 'rightWrist', 'rightHand',
  'leftHip', 'leftKnee', 'leftAnkle', 'leftHeel', 'leftToe',
  'rightHip', 'rightKnee', 'rightAnkle', 'rightHeel', 'rightToe',
  *TIPS, 'bridge', 'tip', 'butt')

#  The foot standing flat, its sole on the floor: the ankle over it, how
#  far back the heel is and how far ahead the toe, and how thick both.
ANKLE_UP, HEEL_BACK, TOE_AHEAD, SOLE = 95.0, 55.0, 150.0, 30.0
#  The skull's half axes: across, up, and the way the face looks.
SKULL = (78.0, 112.0, 98.0)

_HALF = {
  'Hip': ('pelvis', 90.0), 'Knee': ('Hip', 420.0),
  'Ankle': ('Knee', 415.0),
  'Heel': ('Ankle', math.hypot(HEEL_BACK, ANKLE_UP - SOLE)),
  'Toe': ('Ankle', math.hypot(TOE_AHEAD, ANKLE_UP - SOLE)),
  'Elbow': ('Shoulder', 305.0), 'Wrist': ('Elbow', 260.0),
  'Hand': ('Wrist', 85.0),
}


class BodyPlan:
  """
  BodyPlan is a grown person of about 1.75 m in shoes, right-handed,
  neutral, in mm. The lengths are the common shares of the height
  (Drillis and Contini: upper arm 0.186, forearm 0.146, thigh 0.245,
  shank 0.246), rounded: A CHOICE, as every number here is.

  THE JOINTS ('JOINTS'), each a middle: 'pelvis' half way between the
  hips; 'chest' the middle of the ribs; 'neck' its root, between the
  shoulders; 'head' the skull's middle; 'eyes' the point between the
  eyes, on the face, so that 'eyes' - 'head' is the way the face looks;
  shoulders, elbows, wrists; 'leftHand' the middle of the knuckles;
  'rightHand' the middle of the closed fist, on the stick's middle line
  while it holds the stick; hips, knees, ankles, heels and toes; the
  five fingertips of the left hand; 'bridge', the place in the left
  hand the stick lies in, touching the stick from below or beside it;
  and the stick's own ends, 'tip' and 'butt', wherever he carries it.

  'bones': pairs whose distance never changes, and what it is. 'ranges':
  pairs that give a little, the least and the most: the shoulders on the
  chest, the fingers bending. 'shapes': what is drawn and what may touch
  nothing: (name, joint, joint, radius at the first, radius at the
  second), a rounded tapering bar each.
  """

  __slots__ = ()

  def bones(self, ) -> dict:
    """The 'bones' method returns the pairs of joints a constant way
    apart, by name, each (joint, joint, mm)."""
    out = {'loin': ('pelvis', 'chest', 280.0),
           'back': ('chest', 'neck', 210.0),
           'nape': ('neck', 'head', 215.0),
           'face': ('head', 'eyes', 95.0),
           'stick': ('tip', 'butt', 1450.0)}
    for side in SIDES:
      for end, (start, long) in _HALF.items():
        first = start if start == 'pelvis' else side + start
        out[side + end] = (first, side + end, long)
      out[side + 'Sole'] = (side + 'Heel', side + 'Toe',
                            HEEL_BACK + TOE_AHEAD)
    return out

  def ranges(self, ) -> dict:
    """The 'ranges' method returns the pairs of joints that give, by
    name, each (joint, joint, least mm, most mm)."""
    out = {'shoulders': ('leftShoulder', 'rightShoulder', 280.0, 400.0),
           'hips': ('leftHip', 'rightHip', 179.0, 181.0),
           'bridge': ('leftHand', 'bridge', 0.0, 95.0)}
    for side in SIDES:
      out[side + 'Girdle'] = ('neck', side + 'Shoulder', 130.0, 230.0)
    for tip in TIPS:
      out[tip] = ('leftHand', tip, 30.0, 110.0)
    return out

  def shapes(self, ) -> tuple:
    """The 'shapes' method returns the rounded bars the body is drawn
    with, each (name, joint, joint, radius, radius); the skull, a ball
    here, is better drawn as the ellipsoid 'SKULL' about 'head'."""
    out = [('skull', 'head', 'head', 92.0, 92.0),
           ('nape', 'neck', 'head', 58.0, 58.0),
           ('shoulders', 'leftShoulder', 'rightShoulder', 58.0, 58.0),
           ('ribs', 'chest', 'neck', 125.0, 80.0),
           ('waist', 'pelvis', 'chest', 112.0, 125.0),
           ('hips', 'leftHip', 'rightHip', 100.0, 100.0)]
    for side in SIDES:
      out += [
        (side + 'UpperArm', side + 'Shoulder', side + 'Elbow', 50.0, 42.0),
        (side + 'Forearm', side + 'Elbow', side + 'Wrist', 41.0, 28.0),
        (side + 'Thigh', side + 'Hip', side + 'Knee', 82.0, 56.0),
        (side + 'Shank', side + 'Knee', side + 'Ankle', 54.0, 40.0),
        (side + 'Instep', side + 'Ankle', side + 'Toe', 40.0, SOLE),
        (side + 'Sole', side + 'Heel', side + 'Toe', SOLE, SOLE)]
    out += [('leftPalm', 'leftWrist', 'leftHand', 26.0, 20.0),
            ('rightFist', 'rightWrist', 'rightHand', 28.0, 36.0)]
    out += [(tip, 'leftHand', tip, 13.0, 9.0) for tip in TIPS]
    return tuple(out)

  def standing(self, ) -> dict:
    """The 'standing' method returns the heights over the floor of the
    joints of one standing upright, legs straight, by name: a place to
    start from."""
    hip = ANKLE_UP + _HALF['Ankle'][1] + _HALF['Knee'][1]
    return {'ankle': ANKLE_UP, 'knee': ANKLE_UP + _HALF['Ankle'][1],
            'pelvis': hip, 'chest': hip + 280.0, 'neck': hip + 490.0,
            'head': hip + 705.0, 'crown': hip + 705.0 + SKULL[1]}
