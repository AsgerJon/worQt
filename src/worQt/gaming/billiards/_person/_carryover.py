"""
Carryover is what he was at before, going over into what he does next.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._posture import Posture
from ._standing_figure import HANDED
from ._vectors import less, softened, swung, unit
from ._whereabouts import Whereabouts

#  s, CHOICES: his look goes over in this time, and the hold on his stick;
#  he may walk so long before he is quite up from the table.
SETTLED, HOLDS, SOONER = 0.7, 0.5, 0.35
#  s after he sets off he lets go of the butt over the rail, and has the
#  stick back in his right hand, and down on the floor if he may.
LETS_GO, LATER, LOWERED = 0.25, 0.7, 0.6


class Carryover:
  """
  Carryover is 'stance', a 'TableTurn' or an 'Intermission', as another
  takes over from it at 'since' on its clock. The other's clock begins
  then, at nought, and asks:

  - 'whereabouts': his walk, his steps and his way into the chair, going
    on; 'begins': when he is up from a stroke and may walk, nought if he
    is;
  - 'leant': him upright as the other has him, as far down on the stick as
    he still is;
  - 'carrying', 'gripping', 'chalking' and 'handing': how far he has the
    stick off the floor, up by the butt, chalks it, has it in his left
    hand, the other's wish going over from how he had it: what he has it
    off the floor for he keeps until he is under way, from 'walks' on,
    which the other tells;
  - 'faced': where he looks.

  What he was at goes on under it all the while, so nothing jumps,
  whatever moment it comes at. Once it is 'over' nothing asks for it any
  more, and it may be let go of: 'forgets'. 'up' is when he is quite up,
  'gripped' how far he had the stick up by the butt as it began, 'high'
  how high his hips were.
  """

  __slots__ = ('stance', 'since', 'up', 'begins', 'walks', 'gripped',
               'high')

  def __init__(self, stance: object, since: float) -> None:
    """The '__init__' method takes what he was at and until when."""
    self.stance, self.since = stance, since
    self.up = stance.uprightFrom(since) - since
    self.begins = max(self.up - SOONER, 0.0)
    self.walks = self.begins
    self.gripped = stance.grippingAt(since)
    self.high = stance.at.highAt(since)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def whereabouts(self, ) -> Whereabouts:
    """The 'whereabouts' method returns where he is, on the new clock."""
    return self.stance.at.continued(self.since)

  def over(self, seconds: float) -> bool:
    """The 'over' method tells whether nothing of what he was at is left
    by 'seconds'."""
    return seconds >= max(self.begins + SETTLED + SOONER,
                          self.walks + LATER + HANDED)

  def handedBack(self, ) -> float:
    """The 'handedBack' method returns when the stick is in his right hand
    again, long ago if it was there all the while."""
    if not any(self.stance.handingAt(self.since + off) > 0.0
               for off in (0.0, HOLDS)):
      return -math.inf
    return self.walks + LATER + HANDED

  def forgets(self, ) -> None:
    """The 'forgets' method lets go of what he was at before."""
    self.stance = None

  def leant(self, upright: Posture, seconds: float) -> Posture:
    """The 'leant' method returns him as far down on the stick as he still
    is, 'upright' if he is up."""
    if self.over(seconds):
      return upright
    return self.stance.leantAt(upright, self.since + seconds)

  def faced(self, face: tuple, seconds: float) -> tuple:
    """The 'faced' method returns the way he looks, 'face' what he looks
    at now."""
    share = softened((seconds - self.begins) / SETTLED)
    if share >= 1.0:
      return face
    joints = self.stance.jointsAt(self.since + seconds)
    first = unit(less(joints['eyes'], joints['head']))
    return first if share <= 0.0 else swung(first, face, share)

  def carrying(self, wish: float, seconds: float) -> float:
    """The 'carrying' method returns how far the stick is off the floor,
    the other's 'wish' told."""
    return self._goneOver('carryingAt', wish, seconds, LATER, LOWERED)

  def gripping(self, wish: float, seconds: float) -> float:
    """The 'gripping' method returns how far he has it up by the butt."""
    return self._goneOver('grippingAt', wish, seconds, LETS_GO, LOWERED)

  def chalking(self, wish: float, seconds: float) -> float:
    """The 'chalking' method returns how far he is at chalking it."""
    return self._goneOver('chalkingAt', wish, seconds, -HOLDS, HOLDS)

  def handing(self, wish: float, seconds: float) -> float:
    """The 'handing' method returns how far it is gone over into his left
    hand."""
    return self._goneOver('handingAt', wish, seconds, LATER, HANDED)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _goneOver(self, asked: str, wish: float, seconds: float,
                keeps: float, takes: float) -> float:
    """Returns 'wish' gone over into from what the stance before has, its
    method 'asked': that he lets go of 'keeps' seconds after he sets off,
    and it 'takes' as long."""
    if self.over(seconds):
      return wish
    was = getattr(self.stance, asked)(self.since + seconds)
    since = seconds - self.walks - keeps
    kept = was * (1.0 - softened(since / takes))
    share = softened((seconds - self.begins) / HOLDS)
    return was + share * (kept + (1.0 - kept) * wish - was)
