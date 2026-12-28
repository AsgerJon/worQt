"""
Lookout is what he looks at while the table is the other player's.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import Callable

from ._attention import Attention
from ._vectors import mixed, plus, softened

#  CHOICES. s: his eyes are on what went on over so long, looked at every
#  'LAPSE'; how long he takes to look at another table's worth of balls.
LAPSE, LAPSES = 0.08, 5
OVER = 0.6
ROLLING = 250.0  # mm/s, a ball so fast is all he looks at
CALM = 2.6  # times slower than at his own turn he goes from ball to ball
MIDDLE = (0.0, 30.0, 0.0)  # where there is no ball


class Lookout:
  """
  Lookout is where he looks from his chair and on his way to it: from one
  ball to another while they lie, and after the fastest while they roll, a
  little behind it as eyes are. 'turns' tells him from a moment on that
  the balls are where 'shown' has them, a function of the seconds on his
  clock that returns every ball's place by name, a little back in time
  too; his look goes over from the one to the other. 'seenAt' returns
  the point, and how much the balls roll.
  """

  __slots__ = ('_told',)

  def __init__(self, ) -> None:
    """The '__init__' method knows of no balls."""
    self._told = []

  def turns(self, seconds: float, shown: Callable[[float], dict]) -> None:
    """The 'turns' method has the balls where 'shown' has them from
    'seconds' on; the first he is told of were there all the while."""
    if not self._told:
      self._told.append((-math.inf, shown))
      return
    self._told = [one for k, one in enumerate(self._told)
                  if k + 1 == len(self._told)
                  or self._told[k + 1][0] > seconds - OVER]
    self._told.append((seconds, shown))

  def seenAt(self, seconds: float) -> tuple[tuple, float]:
    """The 'seenAt' method returns what he looks at, and how much the balls
    roll, nought where they lie, one where one of them goes so fast that he
    looks at nothing else."""
    if not self._told:
      return MIDDLE, 0.0
    point, rolls = self._drawnBy(self._told[0][1], seconds)
    for told, shown in self._told[1:]:
      if seconds < told:
        break
      share = softened((seconds - told) / OVER)
      there, more = self._drawnBy(shown, seconds)
      point = mixed(point, there, share)
      rolls += share * (more - rolls)
    return point, rolls

  def _drawnBy(self, shown: Callable[[float], dict],
               seconds: float) -> tuple[tuple, float]:
    """Returns the same of the balls 'shown', over the last moments."""
    frames = [shown(seconds - k * LAPSE) for k in range(LAPSES + 1)]
    point, rolls = (0.0, 0.0, 0.0), 0.0
    for now, before in zip(frames, frames[1:]):
      there, more = self._drawnTo(now, before, seconds)
      point = plus(point, there, 1.0 / LAPSES)
      rolls += more / LAPSES
    return point, rolls

  @staticmethod
  def _drawnTo(now: dict, before: dict,
               seconds: float) -> tuple[tuple, float]:
    """Returns what of the balls 'now' draws his eyes, 'before' the same
    'LAPSE' earlier, and how much they roll."""
    if not now:
      return MIDDLE, 0.0
    calm = Attention(tuple(now.values())).pointAt(
      max(seconds, 0.0) / CALM)
    fast = {name: math.dist(place, before.get(name, place)) / LAPSE
            for name, place in now.items()}
    whole = sum(speed * speed for speed in fast.values())
    if whole < 1.0:
      return calm, 0.0
    point = 0.0, 0.0, 0.0
    for name, place in now.items():
      point = plus(point, place, fast[name] ** 2 / whole)
    rolls = softened(max(fast.values()) / ROLLING)
    return mixed(calm, point, rolls), rolls
