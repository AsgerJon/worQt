"""
FingerBones lays the ten fingers of the man the opponent looks like.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy

from ._bone_frames import crossed, framesOf, longOf, unitsOf
from ._bone_motion import BoneMotion
from ._finger_joints import ASIDE, reached, wrapped
from ._likeness import Likeness
from ._shot_decision import ShotDecision
from ._vectors import (cross, dot, less, lengthOf, mixed, plus, swung,
                       unit)

#  mm, CHOICES, by eye. From the middle of a finger's bones to what it
#  touches, and of the thumb's; how surely a corner must be a fingertip's
#  own to measure it by, and how far its middle is short of its end.
_FLESH, _THUMB = 8.0, 14.0
#  In a grip the thumb lies on the stick farther along it than the
#  forefinger, to the wrist's side of it, by so much of the way out of
#  the palm: TRIED till neither thumb nor palm was in the stick.
_FARTHER, _OVER = 26.0, -0.7
_OWN, _PAD = 0.6, 6.0
#  The forefinger's tip nearer the stick's middle than the second, and
#  wholly at the first, and so far from the stick's tip at the least: it
#  is the bridge, and closes round the stick.
_LOOPED, _LOOSE, _BEHIND = 18.0, 75.0, 80.0
#  How far, degrees, the thumb's first bone swings on its saddle from
#  where it was as he was made, how far the joint after it bends, back and
#  in, and the last one; ROUND FIGURES of the usual ranges. And how much of
#  a right angle, as a tangent, the first bone rolls about itself.
_SADDLE, _BENT, _TIP, _ROLLS = 36.0, (-8.0, 54.0), 72.0, 0.36


class FingerBones:
  """
  FingerBones lays thumbs and fingers, three bones each. A finger bends in
  one plane, square to the palm, a little aside at the knuckle, as far as
  its joints go ('finger_joints'). In a hand that is shut the fingers
  close round the stick, bone by bone, and the thumb comes over them from
  the other side; in the one that is the bridge the forefinger closes
  round it, the thumb's tip against it, and the others stand where the
  posture has their tips; else each reaches for where its tip is to be.
  """

  __slots__ = ('_bones', '_hands', '_chains', '_knuckles', '_frames',
               '_long', '_thumbs')

  def __init__(self, man: Likeness, hands: numpy.ndarray) -> None:
    """The '__init__' method measures the 'man' as made, 'hands' for either
    hand of his the ways it points, towards its thumb and out of its
    palm."""
    self._bones = numpy.array([[man.of(*('%s Finger%d%s' % (side, k, part)
                                         for part in ('', '1', '2')))
                                for k in range(5)] for side in 'LR'])
    self._hands = numpy.repeat(man.of('L Hand', 'R Hand')[:, None], 5, 1)
    at = man.at[self._bones]
    ends = numpy.array([[self._tipOf(man, bones) for bones in row]
                        for row in self._bones])
    chain = numpy.concatenate((at, ends[:, :, None]), 2)
    self._chains, self._knuckles = at, at[:, :, 0]
    ways = chain[:, :, 1:] - chain[:, :, :-1]
    inward = numpy.repeat(hands[:, 2:], 5, 1)
    inward[:, 0] += 0.012 * (at[:, 2, 0] - at[:, 0, 0])
    self._frames = framesOf(ways, crossed(ways, inward[:, :, None]))
    self._long = longOf(ways)[..., 0]
    #  How the thumbs' first bones lie and hinge, told by the hand's own
    #  three ways.
    self._thumbs = [[tuple(row) for row in (
      self._frames[i, 0, 0, :2] @ hands[i].T).tolist()] for i in range(2)]

  def laid(self, motion: BoneMotion, joints: dict, hands: numpy.ndarray,
           shut: numpy.ndarray, tips: numpy.ndarray) -> None:
    """The 'laid' method lays them in 'motion', the hands laid already:
    'hands' has for either the ways it points, towards its thumb and out
    of its palm, 'shut' how far it is, nought to one, and 'tips' where the
    fingertips are to be, thumb first."""
    base = motion.went(self._hands, self._knuckles)
    stick = tuple(joints['tip'].tolist())
    way = unit(less(tuple(joints['butt'].tolist()), stick))
    ways, hinges = numpy.zeros((2, 5, 3, 3)), numpy.zeros((2, 5, 3, 3))
    for i in range(2):
      frame = [tuple(each) for each in hands[i].tolist()]
      knuckles = [tuple(each) for each in base[i].tolist()]
      ends = [tuple(each) for each in tips[i].tolist()]
      closed, loop = float(shut[i]), self._loopOf(stick, way, ends[1])
      loop *= 1.0 - closed
      for k in range(1, 5):
        holds = max(closed, loop if k == 1 else 0.0)
        ways[i, k], hinges[i, k] = self._fingerOf(
          frame, knuckles[k], ends[k], tuple(self._long[i, k].tolist()),
          stick, way, holds)
      ways[i, 0], hinges[i, 0] = self._thumbOf(
        i, frame, knuckles, ends[0], stick, way, closed, loop)
    steps = self._long[..., None] * ways
    here = base[:, :, None] + numpy.cumsum(steps, 2) - steps
    motion.laid(self._bones, self._chains, self._frames, here, ways, hinges,
                numpy.ones((2, 5, 3, 1)))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @staticmethod
  def _loopOf(stick: tuple, way: tuple, end: tuple) -> float:
    """Returns how far a hand whose forefinger's tip is at 'end' is the
    bridge the stick lies in, nought to one."""
    off = less(end, stick)
    along = dot(off, way)
    apart = lengthOf(plus(off, way, -along))
    return _soft((_LOOSE - apart) / (_LOOSE - _LOOPED)) \
        * _soft((along - _BEHIND) / 40.0)

  @staticmethod
  def _fingerOf(frame: list, knuckle: tuple, end: tuple, bones: tuple,
                stick: tuple, way: tuple, holds: float) -> tuple:
    """Returns the ways a finger's three bones go and their hinges: 'holds'
    of the way from reaching for 'end' to closed round the stick."""
    ahead, aside, palm = frame
    goal = less(end, knuckle)
    x, y, z = dot(goal, ahead), dot(goal, palm), dot(goal, aside)
    most = math.radians(ASIDE)
    spread = min(max(math.atan2(z, max(math.hypot(x, y), 20.0)), -most),
                 most)
    bends = reached(math.hypot(x, z) if x > 0.0 else x, y, bones)
    if holds > 0.0:
      #  Where the stick goes through the plane the finger bends in; one
      #  that lies along that plane, where it is nearest.
      off, along = less(stick, knuckle), dot(way, aside)
      if abs(along) > 0.2:
        near = plus(off, way, -dot(off, aside) / along)
      else:
        near = plus(off, way, -dot(off, way))
      thick = ShotDecision.radiusAt(max(dot(less(plus(
        knuckle, near, 1.0), stick), way), 0.0)) + _FLESH
      around = wrapped(dot(near, ahead), dot(near, palm),
                       thick * (1.0 + 0.25 * (1.0 - min(abs(along), 1.0))),
                       bones)
      bends = [one + holds * (other - one)
               for one, other in zip(bends, around)]
      spread *= 1.0 - holds
    first = plus(plus((0.0, 0.0, 0.0), ahead, math.cos(spread)), aside,
                 math.sin(spread))
    hinge = cross(first, palm)
    out, heading = [], 0.0
    for bend in bends:
      heading += bend
      out.append(plus(plus((0.0, 0.0, 0.0), first, math.cos(heading)), palm,
                      math.sin(heading)))
    return out, [hinge] * 3

  def _thumbOf(self, i: int, frame: list, knuckles: list, end: tuple,
               stick: tuple, way: tuple, closed: float,
               loop: float) -> tuple:
    """Returns the ways the thumb's three bones go and their hinges: its
    tip at 'end', or, in a hand that holds the stick, against it, on the
    side the fingers do not come from, its pad towards it."""
    ahead, aside, palm = frame
    base = knuckles[0]
    holds = max(closed, loop)
    if holds > 0.0:
      along = dot(less(knuckles[1], stick), way)
      #  A little farther out along the stick than the forefinger.
      along += _FARTHER * (1.0 if dot(way, aside) > 0.0 else -1.0) * closed
      across = unit(plus(ahead, way, -dot(ahead, way)))
      out = unit(plus(palm, way, -dot(palm, way)))
      side = plus(plus((0.0, 0.0, 0.0), out, 1.0), across,
                  _OVER * closed - 0.75 * loop)
      side = unit(side)
      thick = ShotDecision.radiusAt(max(along, 0.0)) + _THUMB
      there = plus(plus(stick, way, along), side, thick)
      end = mixed(end, there, holds)
    made, hinged = (plus(plus(plus((0.0, 0.0, 0.0), ahead, x), aside, y),
                         palm, z) for x, y, z in self._thumbs[i])
    first, second, third = self._long[i, 0].tolist()
    #  The saddle: towards 'end', a little to the outside of it, as the two
    #  bones after bend in.
    goal = unit(less(end, base))
    one = _within(plus(plus((0.0, 0.0, 0.0), goal, 0.94),
                       cross(hinged, goal), -0.34), made, _SADDLE)
    hinge = _carried(hinged, made, one)
    #  The hinges after it: about one axis, square to that bone, which may
    #  itself roll a little towards where the tip is to be.
    off, inward = less(end, plus(base, one, first)), cross(hinge, one)
    roll = _ROLLS * math.tanh(dot(off, hinge) / 40.0)
    hinge = unit(plus(hinge, inward, -roll))
    inward = cross(hinge, one)
    x, y = dot(off, one), dot(off, inward)
    far = min(max(math.hypot(x, y), abs(second - third) + 8.0),
              second + third - 0.3)
    opened = (second * second + far * far - third * third) \
        / (2.0 * second * far)
    folded = (second * second + third * third - far * far) \
        / (2.0 * second * third)
    bend = math.atan2(y, x) - math.acos(min(max(opened, -1.0), 1.0))
    bend = min(max(bend, math.radians(_BENT[0])), math.radians(_BENT[1]))
    last = math.pi - math.acos(min(max(folded, -1.0), 1.0))
    last = bend + min(last, math.radians(_TIP))
    out = [one] + [plus(plus((0.0, 0.0, 0.0), one, math.cos(angle)), inward,
                        math.sin(angle)) for angle in (bend, last)]
    return out, [hinge] * 3

  @staticmethod
  def _tipOf(man: Likeness, bones: numpy.ndarray) -> numpy.ndarray:
    """Returns the middle of a fingertip: along its last bone from the
    joint before, as far as the skin that follows it goes, less the
    pad."""
    before, last = man.at[bones[1]], man.at[bones[2]]
    way = unitsOf(last - before)
    skin = man.places[man.weights[:, bones[2]] > _OWN]
    if not len(skin):
      raise ValueError('a finger of his has no tip')
    return last + (float(((skin - last) @ way).max()) - _PAD) * way


def _within(way: tuple, about: tuple, most: float) -> tuple:
  """Returns 'way' or, where that is more than 'most' degrees from
  'about', the way so far from it towards that."""
  way = unit(way)
  angle = math.degrees(math.acos(min(max(dot(way, about), -1.0), 1.0)))
  return way if angle <= most else swung(about, way, most / angle)


def _carried(side: tuple, one: tuple, other: tuple) -> tuple:
  """Returns 'side', square to 'one', turned as 'one' is onto 'other' by
  the shortest way, both of length one."""
  axis, cosine = cross(one, other), dot(one, other)
  turned = cross(axis, side)
  share = dot(axis, side) / max(1.0 + cosine, 1e-6)
  return unit(plus(plus(turned, side, cosine), axis, share))


def _soft(share: float) -> float:
  """Returns 'share', kept from nought to one, eased in and out."""
  share = min(max(share, 0.0), 1.0)
  return share * share * (3.0 - 2.0 * share)
