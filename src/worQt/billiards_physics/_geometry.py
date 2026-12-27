"""
Where the balls of a table lie: how far from the cushions and from each
other, along which lines, and how a ball is seen along such a line.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

import torch

from ._heights import BALL, SEEN, heightOf, offOf, reachOf
from ._measures import CUSHIONS, HAIR, LENGTH, RADIUS, WIDTH
from ._parts import lengthOf

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor


#  ----- the cushions ------------------------------------------------------

@lru_cache(8)
def _lines(kind: torch.dtype, device: torch.device) -> Tensor:
  """Returns the lines square off the cushions into the table, across it
  and along it, a row to a cushion, as numbers of a 'kind' kept on
  'device'."""
  return torch.tensor([way for _, way, _ in CUSHIONS], dtype=kind,
                      device=device)


def nosesOf(balls: Tensor) -> tuple[Tensor, Tensor]:
  """The 'nosesOf' function returns the lines square off the cushions
  into the table, across it and along it: a row to a cushion, to go with a
  number to each of 'balls'."""
  told = _lines(balls.dtype, balls.device)
  return told.reshape(len(CUSHIONS), *[1] * (balls.dim() - 1), 2).unbind(-1)


def fromNoses(balls: Tensor, owed: Tensor = None) -> Tensor:
  """The 'fromNoses' function returns how far the middle of each of
  'balls' is from the nose line of each cushion, on the table's side of it
  above nought, a row to a cushion as 'CUSHIONS' has them; what rounding
  'owed' its place counted in where that is told."""
  x, y = balls[..., 0], balls[..., 1]
  apart = torch.stack((x, WIDTH - x, y, LENGTH - y))
  if owed is None:
    return apart
  x, y = owed[..., 0], owed[..., 1]
  return apart + torch.stack((x, -x, y, -y))


def offAny(balls: Tensor) -> Tensor | None:
  """The 'offAny' function returns which of 'balls' are off the table
  ('offOf'), or None where none is."""
  off = offOf(balls)
  return off if bool(off.any()) else None


def roomOf(balls: Tensor, off: Tensor | None,
           owed: Tensor = None) -> Tensor:
  """The 'roomOf' function returns how far each of 'balls' is from
  touching each cushion, below nought where the cushion presses it, a row
  to a cushion ('fromNoses', 'reachOf'); one 'off' the table is nowhere
  near one."""
  return fromNoses(balls, owed) - reachOf(balls, off)


#  ----- two balls ---------------------------------------------------------

def pairsOf(balls: Tensor) -> tuple[Tensor, Tensor]:
  """The 'pairsOf' function returns the pairs of balls each of the tables
  'balls' has: the number of the first of each, and of the second."""
  return _pairs(balls.shape[-2], balls.device)


@lru_cache(8)
def _pairs(count: int, device: torch.device) -> tuple[Tensor, Tensor]:
  """Returns the pairs there are of 'count' balls, kept on 'device'."""
  return torch.triu_indices(count, count, 1, device=device).unbind(0)


def toEach(balls: Tensor, i: Tensor, j: Tensor, one: Tensor,
           other: Tensor) -> Tensor:
  """The 'toEach' function returns for each ball of the tables 'balls' the
  sum of what it gets as the first of a pair, 'one', and as the second,
  'other': rows of numbers, a row to each of the pairs 'i', 'j'."""
  told = balls.new_zeros(*balls.shape[:-1], one.shape[-1])
  return told.index_add(-2, i, one).index_add(-2, j, other)


def middleOf(ball: Tensor) -> Tensor:
  """The 'middleOf' function returns where a ball's middle is: across and
  along the table, and up where the ball is told with its height."""
  if ball.shape[-1] == BALL:
    return ball[..., 0:2]
  return torch.cat((ball[..., 0:2], ball[..., 7:8]), -1)


def gapOf(balls: Tensor, i: Tensor, j: Tensor,
          owed: Tensor = None) -> Tensor:
  """The 'gapOf' function returns the way from the middle of the balls 'i'
  of each table to those of the balls 'j', each way 'middleOf' has it, what
  rounding 'owed' the places counted in where that is told. A height is
  told from the bed, some sixty times as finely as the table's far end:
  none is owed it."""
  gap = middleOf(balls[..., j, :]) - middleOf(balls[..., i, :])
  if owed is None:
    return gap
  more = owed[..., j, :] - owed[..., i, :]
  if gap.shape[-1] == 2:
    return gap + more
  return torch.cat((gap[..., 0:2] + more, gap[..., 2:]), -1)


def overlapOf(gap: Tensor, off: Tensor | None, i: Tensor,
              j: Tensor) -> Tensor:
  """The 'overlapOf' function returns how far the balls 'i' and 'j' of
  each table, 'gap' apart ('gapOf'), are pressed into each other: how much
  nearer than two radii less 'HAIR' their middles are, below nought where
  they do not touch; a ball 'off' the table touches none."""
  overlap = 2.0 * RADIUS - HAIR - lengthOf(gap)
  if off is None:
    return overlap
  return torch.where(off[..., i] | off[..., j], -1.0, overlap)


def overlapsOf(balls: Tensor, off: Tensor | None) -> Tensor:
  """The 'overlapsOf' function returns how far every two balls of each
  table are pressed into each other ('overlapOf')."""
  i, j = pairsOf(balls)
  return overlapOf(gapOf(balls, i, j), off, i, j)


def between(gap: Tensor) -> tuple:
  """The 'between' function returns the level unit line under the way
  'gap' from one ball's middle to another's; and how that way leans up from
  it, a sine and a cosine, or None where it is told level ('gapOf'). Of two
  straight over each other any level line is as good, and theirs is the one
  across the table."""
  apart = lengthOf(gap)
  if gap.shape[-1] == 2:
    return (gap[..., 0] / apart, gap[..., 1] / apart), None
  level = lengthOf(gap[..., 0:2])
  upright = (gap[..., 0] == 0.0) & (gap[..., 1] == 0.0)
  return (torch.where(upright, 1.0, gap[..., 0] / level),
          gap[..., 1] / level), (gap[..., 2] / apart, level / apart)


def leanOf(first: Tensor, second: Tensor, overlap: Tensor) -> tuple | None:
  """The 'leanOf' function returns how the line of the middles of two
  balls seen along the level line under it, 'overlap' into each other,
  leans up from the first to the second: a sine and a cosine, or None where
  they are told without heights."""
  if heightOf(first, SEEN) is None:
    return None
  sine = ((second[..., 5] - first[..., 5]) / (2.0 * RADIUS - overlap)
          ).clamp(-0.9999, 0.9999)
  return sine, torch.sqrt(1.0 - sine * sine)


def meetingOf(balls: Tensor, owed: Tensor, i: Tensor, j: Tensor) -> tuple:
  """The 'meetingOf' function returns how far the balls 'i' and 'j' of
  each table are from touching, below nought where they do; how fast they
  close, below nought where they part; and in how many seconds they touch,
  both going straight on at their speeds, or without end where they never
  do."""
  gap = gapOf(balls, i, j, owed)
  fast = _paceOf(balls[..., j, :]) - _paceOf(balls[..., i, :])
  apart, touching = lengthOf(gap), 2.0 * RADIUS - HAIR
  room, cross = apart - touching, (gap * fast).sum(-1)
  over = room * (apart + touching)
  under = cross * cross - (fast * fast).sum(-1) * over
  when = over / (under.clamp_min(0.0).sqrt() - cross).clamp_min(1e-12)
  meets = (room > 0.0) & (cross < 0.0) & (under >= 0.0)
  return room, -cross / apart, torch.where(meets, when, torch.inf)


def _paceOf(ball: Tensor) -> Tensor:
  """Returns how fast a ball's middle moves, each way 'middleOf' has it."""
  if ball.shape[-1] == BALL:
    return ball[..., 2:4]
  return torch.cat((ball[..., 2:4], ball[..., 8:9]), -1)


#  ----- a ball seen along a line ------------------------------------------

def seenAlong(moves: Tensor, nx: Tensor, ny: Tensor) -> Tensor:
  """The 'seenAlong' function returns the 'moves' of a ball on the table,
  (vx, vy, wx, wy, wz), as a law sees them along the unit line 'nx', 'ny':
  (vt, vn, wt, wn, wz), 'n' along the line and 't' across it, across, along
  and up a right hand's thumb, first and second fingers; and its height and
  its speed up at the end where it is told with them."""
  tx, ty = ny, -nx
  vx, vy, wx, wy, wz, *tail = moves.unbind(-1)
  return torch.stack((vx * tx + vy * ty, vx * nx + vy * ny,
                      wx * tx + wy * ty, wx * nx + wy * ny, wz, *tail), -1)


def turnedBack(seen: Tensor, nx: Tensor, ny: Tensor) -> Tensor:
  """The 'turnedBack' function returns a speed and a spin 'seen' along the
  unit line 'nx', 'ny' ('seenAlong'), or a change of them, as the table has
  them: (vx, vy, wx, wy, wz), and what is told of the height at the end."""
  tx, ty = ny, -nx
  vt, vn, wt, wn, wz, *tail = seen.unbind(-1)
  return torch.stack((vt * tx + vn * nx, vt * ty + vn * ny,
                      wt * tx + wn * nx, wt * ty + wn * ny, wz, *tail), -1)


def backFrom(ball: Tensor, seen: Tensor, nx: Tensor, ny: Tensor) -> Tensor:
  """The 'backFrom' function returns 'ball' with the speed and spin 'seen'
  along the unit line 'nx', 'ny' ('seenAlong'), where it lies."""
  return torch.cat((ball[..., 0:2], turnedBack(seen, nx, ny)), -1)
