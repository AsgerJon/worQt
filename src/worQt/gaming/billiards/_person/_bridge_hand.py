"""
BridgeHand is the hand the stick lies in, on cloth or rail behind the
ball, told in the frame of the stroke.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._arm_posture import PALM
from ._stroke_frame import StrokeFrame
from ._vectors import less, lengthOf, mixed, plus, unit

#  mm, all CHOICES: the middle of the knuckles behind the loop and to its
#  left; the least height of knuckles and wrist over what they lie on, a
#  hair more than they are thick; where the fingertips rest from the
#  knuckles, (ahead, towards the thumb) as the hand points; and how high a
#  fingertip's middle is.
_BEHIND, _LEFT = 44.0, 41.0
_KNUCKLES, _WRIST = 26.0, 35.0
_SPREAD = ((74.0, 10.0), (71.0, -13.0), (57.0, -36.0))
#  The hand slants across the stick by so many degrees more than the arm
#  comes, up to 'ACROSS': the wrist is straight then, and a finger can
#  close over the stick, the knuckles 'OVER' mm above its middle line.
SLANTED, ACROSS, OVER = 18.0, 46.0, 4.0
_TIP = 9.0
_ROUND = 24.0  # a fingertip no farther off the cushion's nose is laid on it
#  mm from the knuckles to a fingertip: 'BodyPlan' has 30 to 110.
_SHORTEST, _LONGEST = 30.0, 104.0


class BridgeHand:
  """
  BridgeHand is a left hand holding the stick 'along' mm from its tip. Low
  over cloth or wood it is the closed loop: forefinger and thumb close
  round the shaft, the other fingers lie spread ahead and the heel of the
  hand is down. The higher the stick, the higher the knuckles go with it,
  until it stands on its fingertips; behind a raised stick, by the share
  'raised', it stands on them anyway. 'arched' mm lift the wrist besides,
  over a ball close behind.

  In the stroke's frame, (back, side, high): 'bridge', where the stick
  touches it from below; 'hand', the knuckles; 'wrist'; 'point', the way
  from the wrist to the knuckles; 'fingers', the tips, thumb first.
  """

  __slots__ = ('along', 'bridge', 'hand', 'wrist', 'point', 'fingers')

  def __init__(self, frame: StrokeFrame, along: float, shoulder: tuple,
               arched: float, raised: float) -> None:
    """The '__init__' method lays the hand for an arm coming from
    'shoulder'."""
    self.along = along
    axis = frame.stickAt(along)
    thick = frame.radiusAt(along)
    self.bridge = (axis[0] + thick * frame.sine, 0.0,
                   axis[2] - thick * frame.cosine)
    back, side = axis[0] + _BEHIND, -_LEFT
    low = self._under(frame, back, side, 18.0)
    high = max(low + _KNUCKLES + 38.0 * raised, axis[2] + OVER)
    high = min(high, low + 98.0)
    self.wrist = self._wrist(frame, (back, side, high), shoulder, arched)
    span = 0.0  # all of the palm clear of the cushion's edge
    for share in (0.0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0):
      x = back + share * (self.wrist[0] - back)
      y = side + share * (self.wrist[1] - side)
      span = max(span, self._under(frame, x, y, 20.0) + 22.0 + 7.0 * share
                 - high - share * (self.wrist[2] - high))
    self.hand = (back, side, high + span)
    self.wrist = (self.wrist[0], self.wrist[1], self.wrist[2] + span)
    self.point = unit(less(self.hand, self.wrist))
    self.wrist = plus(self.hand, self.point, -PALM)
    self.fingers = self._fingers(frame, axis, thick)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @staticmethod
  def _surface(frame: StrokeFrame, back: float, side: float) -> float:
    """Returns how high what the hand lies on is there: a rail as if
    square to its edge, as the corners are, and past it the hand hangs on
    a little lower."""
    out = frame.outside(back, side)
    if -45.0 < out < 4.0:
      return frame.geometry.table.top
    return max(frame.surfaceAt(back, side), 20.0 if out > 0.0 else 0.0)

  def _under(self, frame: StrokeFrame, back: float, side: float,
             wide: float) -> float:
    """Returns the highest a piece of the hand 'wide' either way lies on
    there: beside a cushion it must clear the cushion too."""
    return max(self._surface(frame, back, side),
               self._surface(frame, back - wide, side),
               self._surface(frame, back + wide, side),
               self._surface(frame, back, side - wide),
               self._surface(frame, back, side + wide))

  def _wrist(self, frame: StrokeFrame, hand: tuple, shoulder: tuple,
             arched: float) -> tuple:
    """Returns the wrist: from the knuckles towards the shoulder, the heel
    of the hand down unless the stick is high or a ball lies there."""
    way = less(shoulder, hand)
    flat = math.hypot(way[0], way[1])
    slant = math.atan2(-way[1], way[0])
    slant = min(slant + math.radians(SLANTED),
                max(slant, math.radians(ACROSS)))
    ways = math.cos(slant), -math.sin(slant)
    lifted = max(hand[2] - self._surface(frame, hand[0], hand[1])
                 - _KNUCKLES, 0.0)
    rest = self._under(frame, hand[0] + PALM * ways[0],
                       hand[1] + PALM * ways[1], 24.0) + _WRIST
    beyond = self._under(frame, hand[0] + 1.5 * PALM * ways[0],
                         hand[1] + 1.5 * PALM * ways[1], 24.0) + _WRIST
    high = max(rest, beyond) + min(1.45 * lifted, 120.0) + arched
    up = min(max(high - hand[2], -0.6 * PALM), 0.75 * PALM)
    across = math.sqrt(PALM * PALM - up * up)
    return (hand[0] + across * ways[0], hand[1] + across * ways[1],
            hand[2] + up)

  def _fingers(self, frame: StrokeFrame, axis: tuple,
               thick: float) -> tuple:
    """Returns the fingertips: thumb and forefinger meet on the far side
    of the stick, the others stand on what is under them."""
    touch = thick + 7.0
    tips = []
    for back, side, high in ((12.0, 0.9 * touch, -0.5 * touch),
                             (-8.0, touch, 0.2 * touch)):
      lies = self._under(frame, axis[0] + back, side, 11.0) + _TIP + 1.0
      tips.append((axis[0] + back, side, max(axis[2] + high, lies)))
    ahead, right = -self.point[0], self.point[1]
    flat = max(math.hypot(ahead, right), 1e-6)
    ahead, right = ahead / flat, right / flat
    for far, aside in _SPREAD:
      tips.append(self._standing(frame, far * ahead - aside * right,
                                 far * right + aside * ahead))
    return tuple(self._held(tip) for tip in tips)

  def _standing(self, frame: StrokeFrame, ahead: float,
                right: float) -> tuple:
    """Returns a fingertip that stands 'ahead' and to the 'right' of the
    knuckles or, where the finger would go through the cushion's nose, on
    the cushion short of it."""
    for share in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2):
      back = self.hand[0] - share * ahead
      side = self.hand[1] + max(share, 0.5) * right
      tip = back, side, self._surface(frame, back, side) + _TIP
      if (_SHORTEST <= math.dist(tip, self.hand) <= _LONGEST
          and self._clears(frame, tip)):
        return tip
    #  Else curled round the cushion's nose, close to the knuckles.
    back, side = self.hand[0] - 0.5 * ahead, self.hand[1] + 0.5 * right
    return back, side, self._under(frame, back, side, _ROUND) + _TIP

  def _clears(self, frame: StrokeFrame, tip: tuple) -> bool:
    """Returns whether a finger from the knuckles to 'tip' goes over the
    cushion, not through it."""
    for part in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.97):
      back, side, high = mixed(self.hand, tip, part)
      if high - 11.0 + 4.0 * part < self._under(frame, back, side, 9.0):
        return False
    return True

  def _held(self, tip: tuple) -> tuple:
    """Returns 'tip' no farther from the knuckles than a finger is
    long."""
    way = less(tip, self.hand)
    long = lengthOf(way)
    if long <= 108.0:
      return tip
    return plus(self.hand, way, 108.0 / long)
