"""
Neighbourhood is the fixed set of neighbours a candidate is rated on.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import random
from statistics import NormalDist
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._skill import Skill

#  How many neighbours each block holds: a round of rating is played on
#  one of them, the few first, so a candidate that stays in has been
#  played at their sum.
BLOCKS = (4, 8, 16, 32)
_SEED = 20261225


class Neighbourhood:
  """
  Neighbourhood is a fixed list of neighbours of a stroke, the same for
  every candidate (so two candidates are compared on the same slips of
  the hand): each a slip in aim, pace, top and side, counted in the
  hand's own standard deviations. The list comes in blocks of
  'BLOCKS' neighbours; within a block every one of the four slips is
  spread evenly over its bell curve (a Latin hypercube: each takes each
  of the block's equal shares of the curve once, in an order drawn once
  from a fixed seed), so the share of a block that scores is an honest
  first guess of how often the stroke scores as executed by a hand with
  those deviations, even from four neighbours.

  'offsetsOf(skill)' returns the slips in degrees, share and radii for
  a hand of that 'Skill'; 'block(k)' the places in the list of block
  'k'.
  """

  def __init__(self, ) -> None:
    """The '__init__' method draws the list, the same every time."""
    rng = random.Random(_SEED)
    normal = NormalDist()
    self.slips = []
    self.blocks = []
    for size in BLOCKS:
      columns = []
      for _ in range(4):
        column = [normal.inv_cdf((k + 0.5) / size) for k in range(size)]
        rng.shuffle(column)
        columns.append(column)
      begin = len(self.slips)
      for k in range(size):
        self.slips.append(tuple(column[k] for column in columns))
      self.blocks.append((begin, begin + size))

  def block(self, index: int) -> tuple:
    """The 'block' method returns where block 'index' begins and
    ends in the list."""
    return self.blocks[index]

  def offsetsOf(self, skill: Skill) -> list:
    """The 'offsetsOf' method returns every neighbour as the slips of a
    hand of 'skill': aim in degrees, pace as a share, top and side in
    radii."""
    aim, pace, tip = skill.aim, skill.pace, skill.tip
    return [(z[0] * aim, z[1] * pace, z[2] * tip, z[3] * tip)
            for z in self.slips]
