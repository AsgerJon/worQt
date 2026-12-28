"""
SeatedFigure is the person in his chair, on his way down into it and up
again, the stick in the right hand.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._arm_posture import ArmPosture
from ._posture import STICK_LONG, Posture
from ._standing_figure import BREATH, STOOD, StandingFigure
from ._vectors import (UP, eased, less, lengthOf, mixed, plus, softened,
                       swung, unit)
from .._club_chair import BACK, FRONT, LEANS, SEAT

#  ALL CHOICES. mm: his feet stand so far ahead of the seat's front, his
#  calves clear of it; the air left under his seat and behind his back by
#  'BodyPlan's own bars, his back rounding into some 20 of it: the man in
#  his clothes is broader, and sinks a thumb's breadth into the leather.
FEET, AIR, BEHIND = 78.0, 22.0, 42.0
#  mm: he meets the seat, and leaves it, so far ahead of where he leans
#  back; 'BodyPlan's hips and ribs.
SLIDE, HIPS, RIBS = 60.0, 100.0, 125.0
BOWED = math.radians(41.0)  # how far he leans forward as he does
#  Shares of the way down: he straightens up again from here on, has met
#  the seat, and slides back in it.
RIGHTS, MET, LEANT = 0.46, 0.62, 0.64
#  The stick, its butt on the floor where he stood it as he turned his back
#  to the chair, until, seated, he draws it in: so much nearer to him, and
#  over the floor meanwhile; how far it then leans back to him, and out to
#  his side, so that from the table it stands beside his face, not across
#  it; and how high he holds it.
NEARER, LIFTED = 110.0, 20.0
STICK_LEANS, STICK_OUT = math.radians(9.0), 0.06
HELD = 780.0
LOWER = 60.0  # mm lower as he bows, leaning on it
#  The free hand lies this share of the way from hip to knee, so far over
#  the middle of the thigh.
ON_THIGH, OVER_THIGH = 0.72, 98.0
#  Now and then he shifts: s between, s it takes, and how far each time.
STAYS, SHIFTING = 9.0, 1.4
SHIFTS = (0.0, 0.9, 0.3, -0.8, -0.2, 0.6, -0.5)


class SeatedFigure:
  """
  SeatedFigure makes the posture of one sitting in the chair of
  'geometry', his back to it, his feet planted before it: 'posture' takes
  him upright, as 'StandingFigure' has him, the share of the way down he
  is, nought standing before the chair to one leant back in it, and the
  moment, for he breathes and shifts a little now and then.

  Going down he bows first, the hips back and down onto the front of the
  seat, then he slides back and straightens up against the back; getting
  up is the same the other way. 'before' is where he stands for it.
  """

  __slots__ = ('chair', 'floor')

  def __init__(self, geometry: object) -> None:
    """The '__init__' method takes the chair of the table's scene."""
    self.chair, self.floor = geometry.chair, geometry.floor

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def before(self, ) -> tuple:
    """The 'before' method returns where he stands to sit down, (x, z), and
    the way he faces there, in radians."""
    x, _, z = self.chair.at(0.0, 0.0, FRONT + FEET)
    return (x, z), math.radians(self.chair.yaw)

  def posture(self, upright: Posture, share: float,
              seconds: float) -> Posture:
    """The 'posture' method returns him 'share' of the way down."""
    seated = self._seated(upright, seconds)
    back, down = eased(share / 0.54), eased((share - 0.06) / (MET - 0.06))
    leant = eased((share - LEANT) / (1.0 - LEANT))
    whole = eased(share)
    rights = eased((share - RIGHTS) / (1.0 - RIGHTS))
    rests = eased((share - 0.12) / 0.5)  # the free hand on the thigh
    held = eased((share - 0.05) / 0.55)  # the fist down along the stick
    stick = self._stick(upright, seated, leant)
    out = upright.blended(seated, whole, whole,
                          {'left': rests, 'right': held}, stick)
    met = plus(seated.pelvis, self.chair.ahead, SLIDE)
    out.pelvis = mixed(mixed(upright.pelvis, met, back), seated.pelvis,
                       leant)
    high = upright.pelvis[1]
    out.pelvis = (out.pelvis[0], high + down * (seated.pelvis[1] - high),
                  out.pelvis[2])
    bowed = self._way(0.0, math.cos(BOWED), math.sin(BOWED))
    bows = eased(share / 0.58)
    out.trunk = swung(swung(upright.trunk, bowed, bows), seated.trunk,
                      rights)
    out.nape = swung(swung(upright.nape, unit(self._way(0.0, 0.86, 0.5)),
                           bows), seated.nape, rights)
    out.feet = upright.feet
    #  The fist on the stick, the free hand on the thigh as it is now.
    fist = lengthOf(less(upright.arms['right'].hand, upright.tip))
    fist += held * (STICK_LONG - HELD - fist)
    fist += LOWER * bows * (1.0 - leant)
    out.arms['right'].hand = plus(out.tip, out.butt, fist)
    out.arms['left'].hand = mixed(
      upright.arms['left'].hand, self._onThigh(out, seconds), rests)
    return out

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _way(self, across: float, up: float, forth: float) -> tuple:
    """Returns a way told in the chair's own frame."""
    right, ahead = self.chair.right, self.chair.ahead
    return (across * right[0] + forth * ahead[0], up,
            across * right[2] + forth * ahead[2])

  def _seated(self, upright: Posture, seconds: float) -> Posture:
    """Returns him all the way down, the feet where they are."""
    way, chair = self._way, self.chair
    breath = math.sin(2.0 * math.pi * BREATH * seconds)
    shifted = _shiftedAt(seconds)
    high = SEAT + HIPS + AIR
    along = (-BACK - (high - SEAT) * math.tan(LEANS)
             + (RIBS + BEHIND) / math.cos(LEANS))
    pelvis = chair.at(5.0 * shifted, high, along)
    lean = LEANS - 0.006 * breath - 0.02 * abs(shifted)
    trunk = unit(way(0.030 * shifted, math.cos(lean), -math.sin(lean)))
    lifted = -16.0 + 3.0 * breath
    shoulders = {'left': way(-170.0, lifted, 14.0),
                 'right': way(170.0, lifted, 14.0)}
    right, over, ahead = STOOD[1]
    butt = chair.at(right, over, FRONT + FEET + ahead - NEARER)
    leans = STICK_LEANS + 0.02 * shifted
    down = unit(way(-STICK_OUT, -math.cos(leans), math.sin(leans)))
    tip = plus(butt, down, -STICK_LONG)
    arms = {
      'left': ArmPosture(
        pelvis, unit(way(0.10, -0.12, 1.0)), way(-1.0, -0.35, -0.5),
        (way(46.0, -10.0, 28.0), way(27.0, -26.0, 72.0),
         way(9.0, -29.0, 77.0), way(-10.0, -31.0, 71.0),
         way(-28.0, -34.0, 55.0))),
      'right': StandingFigure.fistRound((tip, butt), STICK_LONG - HELD,
                                        way)}
    arms['right'].pole = way(0.55, -1.0, -0.45)  # by his side
    return Posture(pelvis, trunk, 488.6, way(0.0, 0.0, -1.0),
                   chair.right, shoulders, unit(way(0.0, 0.95, 0.31)),
                   chair.ahead, arms, upright.feet, upright.giving, tip,
                   down, upright.bridge, upright.bridging)

  @staticmethod
  def _stick(upright: Posture, seated: Posture, drawn: float) -> tuple:
    """Returns the tip and the way of the stick, 'drawn' of the way in to
    him from how he has it upright to how he has it seated: till then it
    stands on the floor where it was."""
    down = swung(upright.butt, seated.butt, drawn)
    butt = mixed(plus(upright.tip, upright.butt, STICK_LONG),
                 plus(seated.tip, seated.butt, STICK_LONG), drawn)
    butt = plus(butt, UP, LIFTED * math.sin(math.pi * drawn))
    return plus(butt, down, -STICK_LONG), down

  @staticmethod
  def _onThigh(posture: Posture, seconds: float) -> tuple:
    """Returns where the free hand lies on the left thigh."""
    hip, knee = posture.thigh('left')
    along = ON_THIGH + 0.05 * _shiftedAt(seconds)
    return plus(mixed(hip, knee, along), UP, OVER_THIGH)


def _shiftedAt(seconds: float) -> float:
  """Returns how far he has shifted in his seat, about -1 to 1."""
  many = math.floor(seconds / STAYS)
  last, here = (SHIFTS[k % len(SHIFTS)] for k in (many - 1, many))
  return last + softened((seconds - many * STAYS) / SHIFTING) * (
    here - last)
