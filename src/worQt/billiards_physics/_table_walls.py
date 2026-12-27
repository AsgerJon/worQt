"""
TableWalls is what no ball gets through whatever its table has learned.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch

from ._geometry import gapOf, middleOf, overlapOf, overlapsOf, pairsOf
from ._geometry import toEach
from ._heights import BALL, heightOf, reachOf
from ._measures import CLOSEST, DEEPEST, LENGTH, SUNK, WIDTH
from ._parts import lengthOf

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor

#  How many times the balls' places are put right in a step at the
#  most, and how little overlap is left alone, in metres.
_PASSES = 16
_AMISS = 1e-6


class TableWalls:
  """
  TableWalls is what no ball gets through whatever its table has learned:
  the walls behind the springs. A ball sinks into a cushion no deeper than
  'DEEPEST' past the place where it first touches it, at its height; into
  the cloth no deeper than 'SUNK'; and two balls into each other no deeper
  than 'CLOSEST'. One found deeper is put there, its speed left as it is.

  The springs of the cushions, of the slate and of the balls keep them far
  short of that, and on a sound table the walls never move a ball: a hard
  rule has them watched ('hardRules'). They are there so that a table that
  has learned something wild still holds its balls while that is found out.
  """

  def kept(self, balls: Tensor, off: Tensor | None) -> Tensor:
    """The 'kept' method returns 'balls' with none past a wall, those 'off'
    the table left as they are. Moving two apart may push one of them too
    deep, and putting it back brings them together again by half as much: so
    both are done again, at most '_PASSES' times, until less than '_AMISS'
    is left."""
    balls = self._inside(balls, off)
    if balls.shape[-2] == 1:
      return balls
    for _ in range(_PASSES):
      deepest = float(overlapsOf(balls, off).detach().max())
      if deepest - CLOSEST < _AMISS:
        break
      balls = self._inside(self._apart(balls, off), off)
    return balls

  @staticmethod
  def _inside(balls: Tensor, off: Tensor | None) -> Tensor:
    """Returns 'balls' with none too deep in a cushion or in the cloth. A
    ball higher than the nose goes over it, and one 'off' the table has no
    wall."""
    height, least = heightOf(balls, BALL), reachOf(balls, off) - DEEPEST
    x = balls[..., 0].clamp(least, WIDTH - least)
    y = balls[..., 1].clamp(least, LENGTH - least)
    placed = (x.unsqueeze(-1), y.unsqueeze(-1), balls[..., 2:7])
    if height is None:
      return torch.cat(placed, -1)
    return torch.cat((*placed, height.clamp_min(-SUNK).unsqueeze(-1),
                      balls[..., 8:9]), -1)

  @staticmethod
  def _apart(balls: Tensor, off: Tensor | None) -> Tensor:
    """Returns 'balls' with any two too deep in each other moved apart
    along the line of their middles, each as far, every two from where they
    were found. One 'off' the table stays where it is and is in no other's
    way."""
    i, j = pairsOf(balls)
    gap = gapOf(balls, i, j)
    short = (overlapOf(gap, off, i, j) - CLOSEST).clamp_min(0.0) * 0.5
    push = gap * (short / lengthOf(gap)).unsqueeze(-1)
    places = middleOf(balls) + toEach(balls, i, j, -push, push)
    return torch.cat((places[..., 0:2], balls[..., 2:7], places[..., 2:],
                      balls[..., 8:]), -1)
