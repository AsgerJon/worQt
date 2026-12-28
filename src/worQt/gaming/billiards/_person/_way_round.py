"""
WayRound is where a walk leaves the shortest way over the floor.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from ._vectors import softened


class WayRound:
  """
  WayRound is told of a 'WalkRoute' that is not to go the shortest way:
  'other', whether it goes round the table by its longer side; and a bow
  in it, 'off' mm, (x, z), out of the way at 'middle', a share of the way,
  begun 'before' it and done 'after' it, shares of the way too. 'aside'
  returns how far out of its way it is, (x, z), at a share of it.
  """

  __slots__ = ('other', 'middle', 'before', 'after', 'off')

  def __init__(self, other: bool, middle: float = 0.5, before: float = 0.5,
               after: float = 0.5, off: tuple = (0.0, 0.0)) -> None:
    """The '__init__' method keeps what it is given."""
    self.other = True if other else False
    self.middle, self.before, self.after = middle, before, after
    self.off = off

  def aside(self, part: float) -> tuple[float, float]:
    """The 'aside' method returns how far out of the way it is at the share
    'part' of it, (x, z)."""
    gone = part - self.middle
    share = softened(1.0 + gone / self.before if gone < 0.0
                     else 1.0 - gone / self.after)
    return share * self.off[0], share * self.off[1]
