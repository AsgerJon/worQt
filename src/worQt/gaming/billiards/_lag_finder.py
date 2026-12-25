"""
LagFinder finds the pace of a lag: a search along one line.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._carom_table import Ball
  from ._imagination import Imagination
  from ._skill import Skill

#  The paces looked through first, mm/s, and how often the best
#  stretch between two of them is then narrowed (golden section).
SCAN = tuple(900.0 * (4200.0 / 900.0) ** (k / 13.0) for k in range(14))
NARROWED = 10
#  Where the bell curve of a hand's pace is tried: the middles of five
#  equal shares of it, in standard deviations.
SLIPS = (-1.2816, -0.5244, 0.0, 0.5244, 1.2816)
#  Aiming a little short or long, in standard deviations of the pace.
HEDGES = (-1.0, -0.5, 0.0, 0.5, 1.0)


class LagFinder:
  """
  LagFinder finds how hard to lag: the ball struck straight down the
  table, rolling, no English, to touch the foot cushion once and come
  back as near the head cushion as it can. 'gapOf(ball, speed)' plays
  the ball alone on the engine and returns how far from the head
  cushion it rests, the table's length for a fault (never there, or
  the foot cushion twice). 'found(ball, skill)' looks through 'SCAN',
  narrows the best stretch 'NARROWED' times, then tries the pace a
  little short and long ('HEDGES') and keeps the one whose mean gap
  over the slips of a hand of 'skill' is least: the ball that comes
  back off the head cushion is as good as the one that stops short of
  it, so the hedge is small.
  """

  def __init__(self, imagination: Imagination) -> None:
    """The '__init__' method keeps the 'imagination' the lag is played
    in."""
    self.engine = imagination

  def gapOf(self, ball: Ball, speed: float) -> float:
    """The 'gapOf' method returns how far from the head cushion 'ball'
    rests after a lag at 'speed', the table's length for a fault."""
    table = self.engine.table
    after, touches = self.engine.alone(ball, -0.5 * math.pi, speed, 0.42,
                                       0.0)
    cushions = [touch.second for touch in touches
                if touch.kind == 'cushion']
    if not cushions or cushions[0] != 'foot':
      return table.length
    if cushions.count('foot') > 1:
      return table.length
    if any(name in ('left', 'right') for name in cushions):
      return table.length
    return table.length - after.y - self.engine.reach

  def found(self, ball: Ball, skill: Skill) -> tuple:
    """The 'found' method returns the pace to lag 'ball' at, the gap
    it leaves struck exactly, and the mean gap over the slips of a hand
    of 'skill'."""
    gaps = [self.gapOf(ball, speed) for speed in SCAN]
    best = min(range(len(SCAN)), key=gaps.__getitem__)
    low = SCAN[max(best - 1, 0)]
    high = SCAN[min(best + 1, len(SCAN) - 1)]
    ratio = 0.5 * (math.sqrt(5.0) - 1.0)
    one = high - ratio * (high - low)
    two = low + ratio * (high - low)
    gapOne, gapTwo = self.gapOf(ball, one), self.gapOf(ball, two)
    for _ in range(NARROWED):
      if gapOne < gapTwo:
        high, two, gapTwo = two, one, gapOne
        one = high - ratio * (high - low)
        gapOne = self.gapOf(ball, one)
      else:
        low, one, gapOne = one, two, gapTwo
        two = low + ratio * (high - low)
        gapTwo = self.gapOf(ball, two)
    exact = one if gapOne < gapTwo else two
    pace = skill.pace
    choice = None
    for hedge in HEDGES:
      speed = exact * (1.0 + hedge * pace)
      mean = sum(self.gapOf(ball, speed * (1.0 + slip * pace))
                 for slip in SLIPS) / len(SLIPS)
      if choice is None or mean < choice[2]:
        choice = (speed, self.gapOf(ball, speed), mean)
    return choice
