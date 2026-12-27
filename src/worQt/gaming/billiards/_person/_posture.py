"""
Posture is one posture of the person, told by the few places that are free
in it; every joint follows from them.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._arm_posture import ArmPosture
from ._body_plan import ANKLE_UP, HEEL_BACK, SOLE, TOE_AHEAD
from ._table_room import pushedOut
from ._vectors import (UP, bentLimb, cross, dot, less, lengthOf, mixed, plus,
                     softened, swung, turnedBy, unit)

#  mm, 'BodyPlan's own.
LOIN, BACK, NAPE, FACE = 280.0, 210.0, 215.0, 95.0
HIP, THIGH, SHANK = 90.0, 420.0, 415.0
STICK_LONG = 1450.0
LEG = 834.7  # mm, the straightest a leg is held, just short of its bones
INSTEP = ANKLE_UP - SOLE  # how high the ankle stands over the toe
_SOLE_LONG = math.hypot(TOE_AHEAD, INSTEP)
_FLAT = math.atan2(INSTEP, TOE_AHEAD)
_HEEL_LONG = math.hypot(HEEL_BACK, INSTEP)
_STOOD = math.atan2(INSTEP, HEEL_BACK)
#  How far the heel is lifted off a planted toe, and the toe off a planted
#  heel, at most. CHOICES.
KNEE = 60.0  # mm a knee's middle stays from the rail's edge. A CHOICE
_HEEL_HIGH, _TOE_HIGH = math.radians(62.0), math.radians(24.0)


class Posture:
  """
  Posture is one posture. What is free, each in the scene's mm or a way of
  length one:

  - 'pelvis'; 'trunk', the way from it to the neck, and 'long', how far:
    a little less than the spine, and the back rounds towards 'arch';
  - 'hipway', from the left hip to the right;
  - 'shoulders', by side, the places of the shoulders from the neck;
  - 'nape', the way from the neck to the head, and 'face', the way the
    face looks;
  - 'arms', by side, an 'ArmPosture';
  - 'feet', by side, (place, way, lift): where the ankle is with the foot
    flat, which way the toes point, and how far the heel is lifted, in
    radians; the heel lifts of itself where the leg would else not reach;
  - 'giving', from how far, hip to ankle, a leg straightens ever less, so
    that no knee snaps as he walks;
  - 'tip' and 'butt', the way from the tip to the butt;
  - 'bridge', the place the stick lies in, from the middle of the knuckles
    of the bridge hand, which is the left at 'bridging' nought, the right
    at one, and goes from one to the other between.

  'joints' returns every joint by name. Limbs are laid by the cosine rule
  between their ends, so no bone ever changes its length.
  """

  __slots__ = ('pelvis', 'trunk', 'long', 'arch', 'hipway', 'shoulders',
               'nape', 'face', 'arms', 'feet', 'giving', 'tip', 'butt',
               'bridge', 'bridging')

  def __init__(self, pelvis: tuple, trunk: tuple, long: float, arch: tuple,
               hipway: tuple, shoulders: dict, nape: tuple, face: tuple,
               arms: dict, feet: dict, giving: float, tip: tuple,
               butt: tuple, bridge: tuple, bridging: float) -> None:
    """The '__init__' method keeps what it is given."""
    self.pelvis, self.trunk, self.long = pelvis, trunk, long
    self.arch, self.hipway, self.shoulders = arch, hipway, shoulders
    self.nape, self.face = nape, face
    self.arms, self.feet, self.giving = arms, feet, giving
    self.tip, self.butt = tip, butt
    self.bridge, self.bridging = bridge, bridging

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @classmethod
  def ofJoints(cls, joints: dict) -> Posture:
    """The 'ofJoints' method returns the posture whose joints these are:
    what was drawn last, to go on from."""
    pelvis, neck = joints['pelvis'], joints['neck']
    way = less(neck, pelvis)
    trunk = unit(way)
    bow = less(joints['chest'], pelvis)
    arch = plus(bow, trunk, -dot(bow, trunk))
    ahead = plus((0.0, 0.0, 0.0), less(joints['leftToe'],
                                       joints['leftHeel']), 1.0)
    arms, feet, shoulders = {}, {}, {}
    for side in ('left', 'right'):
      shoulders[side] = less(joints[side + 'Shoulder'], neck)
      arms[side] = ArmPosture.ofJoints(joints, side)
      heel, toe = joints[side + 'Heel'], joints[side + 'Toe']
      ankle = joints[side + 'Ankle']
      sole = less(toe, heel)
      flat = unit((sole[0], 0.0, sole[2]))
      lift = math.atan2(-sole[1], dot(sole, flat))
      place = plus(plus(toe, flat, -TOE_AHEAD), UP, INSTEP)
      feet[side] = (place, flat, max(lift, 0.0))
      if lengthOf(less(ankle, place)) > 400.0:
        raise ValueError('the %s foot is no foot' % (side,))
    return cls(pelvis, trunk, lengthOf(way),
               arch if lengthOf(arch) > 0.1 else plus(
                 (0.0, 0.0, 0.0), unit(ahead), -1.0),
               unit(less(joints['rightHip'], joints['leftHip'])), shoulders,
               unit(less(joints['head'], neck)),
               unit(less(joints['eyes'], joints['head'])), arms, feet,
               LEG - 0.2, joints['tip'],
               unit(less(joints['butt'], joints['tip'])),
               less(joints['bridge'], joints['leftHand']), 0.0)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def joints(self, geometry: object) -> dict:
    """The 'joints' method returns every joint by its name, the knees kept
    out of the table of 'geometry'."""
    pelvis = self.pelvis
    neck = plus(pelvis, self.trunk, self.long)
    chest, neck = bentLimb(pelvis, neck, LOIN, BACK, self.arch)
    head = plus(neck, self.nape, NAPE)
    out = {'pelvis': pelvis, 'chest': chest, 'neck': neck, 'head': head,
           'eyes': plus(head, self.face, FACE), 'tip': self.tip,
           'butt': plus(self.tip, self.butt, STICK_LONG)}
    for side, sign in (('left', -1.0), ('right', 1.0)):
      shoulder = plus(neck, self.shoulders[side], 1.0)
      hip = plus(pelvis, self.hipway, sign * HIP)
      out[side + 'Shoulder'], out[side + 'Hip'] = shoulder, hip
      self.arms[side].laid(shoulder, side, out)
      self._leg(hip, side, out)
      self._kneeOut(side, geometry, out)
    out['bridge'] = plus(mixed(out['leftHand'], out['rightHand'],
                               self.bridging), self.bridge, 1.0)
    return out

  def turned(self, angle: float, about: tuple, there: tuple) -> Posture:
    """The 'turned' method returns the posture turned 'angle' radians to
    the left about the vertical through 'about', (x, z), and set down at
    'there' instead; the feet and the tip are where they are."""
    cosine, sine = math.cos(angle), math.sin(angle)

    def placed(one: tuple) -> tuple:
      """Returns the place 'one' goes to."""
      x, y, z = turnedBy((one[0] - about[0], one[1], one[2] - about[1]),
                         cosine, sine)
      return x + there[0], y, z + there[1]

    def way(one: tuple) -> tuple:
      """Returns 'one' turned."""
      return turnedBy(one, cosine, sine)

    return Posture(
      placed(self.pelvis), way(self.trunk), self.long, way(self.arch),
      way(self.hipway),
      {side: way(off) for side, off in self.shoulders.items()},
      way(self.nape), way(self.face),
      {side: arm.turned(cosine, sine, placed(arm.hand))
       for side, arm in self.arms.items()},
      self.feet, self.giving, self.tip, way(self.butt), way(self.bridge),
      self.bridging)

  def blended(self, other: Posture, trunk: float, gaze: float,
              arms: dict, stick: tuple) -> Posture:
    """The 'blended' method returns the posture on the way from this one
    to 'other': the trunk, the head and each arm their own share of it,
    'stick' the tip and the way of the stick meanwhile. The feet are
    'other's: feet step, they are never blended."""
    shoulders = {side: swungOff(self.shoulders[side], other.shoulders[side],
                                trunk) for side in self.shoulders}
    return Posture(
      mixed(self.pelvis, other.pelvis, trunk),
      swung(self.trunk, other.trunk, trunk),
      self.long + trunk * (other.long - self.long),
      mixed(self.arch, other.arch, trunk),
      swung(self.hipway, other.hipway, trunk), shoulders,
      swung(self.nape, other.nape, trunk),
      swung(self.face, other.face, gaze),
      {side: self.arms[side].blended(other.arms[side], arms[side])
       for side in self.arms},
      other.feet, self.giving + trunk * (other.giving - self.giving),
      stick[0], stick[1],
      swungOff(self.bridge, other.bridge, trunk),
      self.bridging + trunk * (other.bridging - self.bridging))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _kneeOut(self, side: str, geometry: object, out: dict) -> None:
    """Turns the knee of 'side' in 'out' about the way from hip to ankle,
    out to its own side, where it would be in the rail he stands at."""
    hip, knee, ankle = (out[side + name] for name in ('Hip', 'Knee',
                                                      'Ankle'))
    if knee[1] > geometry.table.top + KNEE:
      return
    offX, offZ = pushedOut(geometry, knee[0], knee[2], KNEE + 25.0)
    short = math.hypot(offX, offZ)
    if short < 0.01:
      return
    away = (offX / short, 0.0, offZ / short)
    #  Gently, begun some mm before it must.
    gone = softened(short / 45.0)
    short = short * short / 100.0 if short < 50.0 else short - 25.0
    axis = unit(less(ankle, hip))
    middle = plus(hip, axis, dot(less(knee, hip), axis))
    bow = less(knee, middle)
    wide = lengthOf(bow)
    off = plus(away, axis, -dot(away, axis))
    lean = lengthOf(off)
    if wide < 1.0 or lean < 0.1:
      return
    off = unit(off)
    beside = cross(axis, off)
    right = self.hipway
    own = plus((-0.8 * right[2], 0.0, 0.8 * right[0]), right,
               -1.0 if side == 'right' else 1.0)
    #  So much of the bow must point away from the table, the rest out to
    #  his own side, or ahead where that is no way out.
    need = min((short + dot(bow, away)) / (wide * lean), 1.0)
    across = math.copysign(math.sqrt(max(1.0 - need * need, 0.0)),
                           -dot(beside, own))
    there = plus(plus((0.0, 0.0, 0.0), off, need), beside, across)
    #  A knee is not wrung right round for some mm of wood.
    gone *= softened((dot(bow, there) / wide + 0.1) / 0.6)
    bow = plus(plus((0.0, 0.0, 0.0), bow, (1.0 - gone) / wide), there, gone)
    if lengthOf(bow) > 0.05:
      out[side + 'Knee'] = plus(middle, unit(bow), wide)

  def _leg(self, hip: tuple, side: str, out: dict) -> None:
    """Lays the leg from 'hip' to its foot and puts knee, ankle, heel and
    toe into 'out'. A foot too far to be reached flat turns: one behind
    him on its toe, the heel lifting, one ahead on its heel, the toe
    up."""
    place, flat, lift = self.feet[side]
    toe = plus(plus(place, flat, TOE_AHEAD), UP, -INSTEP)
    heel = plus(plus(place, flat, -HEEL_BACK), UP, -INSTEP)
    ankle = place
    apart = lengthOf(less(hip, place))
    if apart > self.giving:
      room = LEG - self.giving
      long = LEG - room * math.exp((self.giving - apart) / room)
      ahead = -dot(less(hip, place), flat)
      up = 0.0
      if ahead > 90.0:
        up = min((ahead - 90.0) / 60.0, 1.0) * _toeUpOf(less(hip, heel),
                                                        flat, long)
      else:
        lift = max(lift, min((90.0 - ahead) / 60.0, 1.0) * _liftOf(
          less(hip, toe), flat, long))
      if up > 0.0:
        turned = _STOOD + up
        ankle = plus(plus(heel, flat, _HEEL_LONG * math.cos(turned)), UP,
                     _HEEL_LONG * math.sin(turned))
        toe = plus(plus(heel, flat, (TOE_AHEAD + HEEL_BACK) * math.cos(up)),
                   UP, (TOE_AHEAD + HEEL_BACK) * math.sin(up))
    if lift > 0.0 and ankle is place:
      ankle = _ankleOf(toe, flat, lift)
      long = TOE_AHEAD + HEEL_BACK
      heel = plus(plus(toe, flat, -long * math.cos(lift)), UP,
                  long * math.sin(lift))
    right = self.hipway
    pole = plus(unit((right[2], 0.0, -right[0])), flat, 0.55)
    knee, held = bentLimb(hip, ankle, THIGH, SHANK, pole)
    if held is not ankle:  # out of reach even so: the foot goes along
      off = less(held, ankle)
      toe, heel, ankle = (plus(toe, off, 1.0), plus(heel, off, 1.0), held)
    out[side + 'Knee'], out[side + 'Ankle'] = knee, ankle
    out[side + 'Heel'], out[side + 'Toe'] = heel, toe


def swungOff(one: tuple, other: tuple, share: float) -> tuple:
  """The 'swungOff' function returns the way 'share' of the turn from
  'one' to 'other', its length going evenly from the one's to the
  other's."""
  first, last = lengthOf(one), lengthOf(other)
  way = swung(unit(one), unit(other), share)
  long = first + share * (last - first)
  return long * way[0], long * way[1], long * way[2]


def _ankleOf(toe: tuple, flat: tuple, lift: float) -> tuple:
  """Returns the ankle of a foot on 'toe' pointing along 'flat', its heel
  lifted 'lift' radians."""
  turned = _FLAT + lift
  back = _SOLE_LONG * math.cos(turned)
  return (toe[0] - back * flat[0], toe[1] + _SOLE_LONG * math.sin(turned),
          toe[2] - back * flat[2])


def _liftOf(hip: tuple, flat: tuple, long: float) -> float:
  """Returns how far, in radians, the heel lifts for the ankle to be
  'long' from 'hip', told from the toe: the ankle is on a circle about
  the toe and on one about the hip."""
  ahead, high = dot(hip, flat), hip[1]
  far = dot(hip, hip)
  ask = (far + _SOLE_LONG * _SOLE_LONG - long * long) / (2.0 * _SOLE_LONG)
  reach = math.hypot(high, ahead)
  if ask >= reach:
    return _HEEL_HIGH
  turned = math.atan2(ahead, high) + math.asin(max(ask / reach, -1.0))
  return min(max(turned - _FLAT, 0.0), _HEEL_HIGH)


def _toeUpOf(hip: tuple, flat: tuple, long: float) -> float:
  """Returns how far, in radians, the toe lifts for the ankle to be 'long'
  from 'hip', told from the heel."""
  ahead, high = dot(hip, flat), hip[1]
  far = dot(hip, hip)
  ask = (far + _HEEL_LONG * _HEEL_LONG - long * long) / (2.0 * _HEEL_LONG)
  reach = math.hypot(high, ahead)
  if ask >= reach:
    return _TOE_HIGH
  turned = math.atan2(high, ahead) - math.acos(max(ask / reach, -1.0))
  return min(max(turned - _STOOD, 0.0), _TOE_HIGH)
