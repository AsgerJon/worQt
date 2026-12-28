"""
ArmPosture is one arm of a posture: where its hand is and how it points.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._vectors import (bentLimb, cross, dot, less, lengthOf, mixed, plus,
                       swung, turnedBy, unit)

UPPER, FORE, PALM = 305.0, 260.0, 85.0  # mm, 'BodyPlan's own
FINGERS = ('Thumb', 'Index', 'Middle', 'Ring', 'Little')


class ArmPosture:
  """
  ArmPosture is an arm: 'hand', the place of the knuckles or the closed
  fist; 'point', the way from the wrist to it; 'pole', the way the elbow
  goes, of any length but nought; and 'fingers', the five fingertips told
  from the hand, thumb first.
  """

  __slots__ = ('hand', 'point', 'pole', 'fingers')

  def __init__(self, hand: tuple, point: tuple, pole: tuple,
               fingers: tuple) -> None:
    """The '__init__' method keeps what it is given."""
    self.hand, self.point, self.pole = hand, point, pole
    self.fingers = fingers

  def laid(self, shoulder: tuple, side: str, out: dict) -> None:
    """The 'laid' method puts elbow, wrist, hand and fingertips of the arm
    from 'shoulder' into 'out', by their names. A hand out of reach is
    drawn in towards the shoulder, never a bone longer."""
    wrist = plus(self.hand, self.point, -PALM)
    elbow, held = bentLimb(shoulder, wrist, UPPER, FORE, self.pole)
    hand = self.hand if held is wrist else plus(held, self.point, PALM)
    out[side + 'Elbow'], out[side + 'Wrist'] = elbow, held
    out[side + 'Hand'] = hand
    for name, off in zip(FINGERS, self.fingers):
      out[side + name] = plus(hand, off, 1.0)

  def turned(self, cosine: float, sine: float, hand: tuple) -> ArmPosture:
    """The 'turned' method returns the arm with everything about it turned
    to the left, its hand at 'hand'."""
    return ArmPosture(
      hand, turnedBy(self.point, cosine, sine),
      turnedBy(self.pole, cosine, sine),
      tuple(turnedBy(finger, cosine, sine) for finger in self.fingers))

  def turnedOver(self, middle: tuple, right: tuple) -> ArmPosture:
    """The 'turnedOver' method returns the arm as the other one would hold
    it: in the mirror standing in 'middle', square to 'right', a way of
    length one."""
    off = dot(less(self.hand, middle), right)
    return ArmPosture(
      plus(self.hand, right, -2.0 * off), _over(self.point, right),
      _over(self.pole, right),
      tuple(_over(finger, right) for finger in self.fingers))

  def blended(self, other: ArmPosture, share: float) -> ArmPosture:
    """The 'blended' method returns the arm 'share' of the way to
    'other'."""
    fingers = []
    for one, last in zip(self.fingers, other.fingers):
      first, final = lengthOf(one), lengthOf(last)
      way = swung(unit(one), unit(last), share)
      fingers.append(plus((0.0, 0.0, 0.0), way,
                          first + share * (final - first)))
    return ArmPosture(mixed(self.hand, other.hand, share),
                      swung(self.point, other.point, share),
                      swung(unit(self.pole), unit(other.pole), share),
                      tuple(fingers))


def twistOf(joints: dict, side: str) -> float:
  """The 'twistOf' function returns how far, in radians, the upper arm of
  'side' is twisted about itself in 'joints': the way its elbow bends off
  the way it bends on an arm that hangs, which is ahead of the chest,
  swung with the upper arm to where that is. Nought for an arm all but
  straight, and for one straight up, which has no such way."""
  up = unit(less(joints['neck'], joints['chest']))
  right = less(joints['rightShoulder'], joints['leftShoulder'])
  ahead = cross(up, unit(plus(right, up, -dot(right, up))))
  elbow = joints[side + 'Elbow']
  upper = unit(less(elbow, joints[side + 'Shoulder']))
  lower = unit(less(joints[side + 'Wrist'], elbow))
  hangs = -dot(up, upper)
  if hangs < -0.85 or dot(upper, lower) > 0.97:
    return 0.0
  over = cross(upper, up)
  once = cross(over, ahead)
  bends = plus(plus(ahead, once, 1.0), cross(over, once),
               1.0 / (1.0 + hangs))
  bent = plus(lower, upper, -dot(lower, upper))
  return math.acos(min(max(dot(unit(bends), unit(bent)), -1.0), 1.0))


def _over(way: tuple, right: tuple) -> tuple:
  """Returns 'way' in the mirror square to 'right'."""
  return plus(way, right, -2.0 * dot(way, right))
