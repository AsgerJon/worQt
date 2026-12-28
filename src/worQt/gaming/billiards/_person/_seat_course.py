"""
SeatCourse is how far down in his chair he is, at any moment.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._vectors import softened

#  s, CHOICES: from standing before the chair to leant back in it, and up
#  again; and how long he takes to turn about half way.
DOWN, UP = 1.9, 1.25
AGAIN = 0.35


class SeatCourse:
  """
  SeatCourse is the share of the way down into his chair he has done,
  'shareAt', nought standing before it and one seated, in even time: the
  parts of him ease it each in its own way ('SeatedFigure'). 'sits' and
  'rises' add a way down or up from a moment on, from wherever he then is
  and at the pace he then has, which goes over into the new one: called
  half way down he comes to a stop first, and gets up no faster than from
  the seat.
  """

  __slots__ = ('_parts',)

  def __init__(self, share: float) -> None:
    """The '__init__' method has him at 'share' for good."""
    #  Each from when, from where and at what pace, shares a second, to
    #  where, at what pace, and how long the one goes over into the other.
    self._parts = [(-math.inf, share, 0.0, share, 0.0, 0.0)]

  def shareAt(self, seconds: float) -> float:
    """The 'shareAt' method returns how far down he is."""
    return self._goneAt(seconds)[0]

  def sits(self, seconds: float) -> float:
    """The 'sits' method has him go down from 'seconds' on, and returns
    when he is seated."""
    return self._goes(seconds, 1.0, 1.0 / DOWN)

  def rises(self, seconds: float) -> float:
    """The 'rises' method has him get up from 'seconds' on, and returns
    when he stands."""
    return self._goes(seconds, 0.0, -1.0 / UP)

  def over(self, ) -> float:
    """The 'over' method returns when he is as far down or up as he was
    told to go."""
    told, first, had, last, pace, melts = self._parts[-1]
    if first == last or not pace:
      return told
    takes = (last - first + 0.5 * melts * (pace - had)) / pace
    if takes >= melts:
      return told + takes
    #  There before he has the new pace: between then and now.
    low, high = 0.0, melts
    for _ in range(24):
      middle = 0.5 * (low + high)
      gone, _ = self._partAt(self._parts[-1], told + middle)
      if (gone - last) * pace < 0.0:
        low = middle
      else:
        high = middle
    return told + high

  def continued(self, seconds: float) -> SeatCourse:
    """The 'continued' method returns the same as told on a clock that
    begins at 'seconds' of this one; what was to come then is not."""
    out = SeatCourse(0.0)
    told, *more = [part for part in self._parts if part[0] <= seconds][-1]
    out._parts = [(told - seconds, *more)]
    return out

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _goneAt(self, seconds: float) -> tuple[float, float]:
    """Returns how far down he is and at what pace he goes on down, below
    nought on his way up."""
    part = [each for each in self._parts if each[0] <= seconds][-1]
    _, first, _, last, pace, _ = part
    if first == last or not pace:
      return last, 0.0
    if part is self._parts[-1] and seconds >= self.over():
      return last, 0.0
    share, goes = self._partAt(part, seconds)
    if not 0.0 < share < 1.0:
      return min(max(share, 0.0), 1.0), 0.0
    return share, goes

  @staticmethod
  def _partAt(part: tuple, seconds: float) -> tuple[float, float]:
    """Returns the same of one 'part' alone, no end to it."""
    told, first, had, _, pace, melts = part
    since = seconds - told
    if since >= melts:
      return first + pace * since + 0.5 * melts * (had - pace), pace
    share = since / melts
    gone = melts * share ** 3 * (1.0 - 0.5 * share)
    return (first + had * since + (pace - had) * gone,
            had + softened(share) * (pace - had))

  def _goes(self, seconds: float, last: float, pace: float) -> float:
    """Has him go to the share 'last' from 'seconds' on, at 'pace' shares
    a second once he has turned to it, and returns when he is there."""
    first, had = self._goneAt(seconds)
    self._parts.append((seconds, first, had, last, pace,
                        AGAIN if 0.0 < first < 1.0 else 0.0))
    return self.over()
