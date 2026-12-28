"""
Attention is what he looks at: one ball and then another.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from ._vectors import mixed, softened

DWELL = (1.5, 1.1, 1.3, 0.9)  # s he looks at one before the next, A CHOICE
TURN = 0.38  # s his head takes from one to the next, A CHOICE


class Attention:
  """
  Attention is where he looks while he thinks: at the cue ball, then at
  one of the others, back to the cue ball, the third, and round again.
  'pointAt' returns the point at any moment; 'balls' are the places, the
  cue ball first.
  """

  __slots__ = ('balls',)

  def __init__(self, balls: tuple) -> None:
    """The '__init__' method takes the balls."""
    self.balls = balls

  def pointAt(self, seconds: float) -> tuple:
    """The 'pointAt' method returns what he looks at."""
    order = [self.balls[0]]
    for other in self.balls[1:]:
      order += [other, self.balls[0]]
    order = order[:-1] or [self.balls[0]]
    rounds = max(int(seconds // sum(DWELL)), 0)
    at, left = rounds * len(DWELL), seconds - rounds * sum(DWELL)
    while left >= DWELL[at % len(DWELL)]:
      left -= DWELL[at % len(DWELL)]
      at += 1
    here = order[at % len(order)]
    if at == 0 or left >= TURN:
      return here
    return mixed(order[(at - 1) % len(order)], here, softened(left / TURN))
