"""
The height of a ball: how it is told, the line from a ball at any
height to the cushion it touches, and which balls are off the table.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch

from ._measures import BACK, COSINE, CREST, HAIR, LENGTH, NOSE, RADIUS
from ._measures import REACH, SINE, TANGENT, WIDTH

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor

#  How many numbers a ball lying on the bed is: on the table, (x, y, vx,
#  vy, wx, wy, wz), and as a law sees it, (vt, vn, wt, wn, wz). A ball
#  that may leave the bed has two more at the END of either: 'z', the
#  height of its lowest point over where that is as it lies at rest on
#  the cloth, and 'vz', its speed up.
BALL = 7
SEEN = 5
#  How steeply down on a cushion a ball ever presses, as a sine: square
#  to the cushion's top, which slopes up from the nose to 'CREST' over
#  'BACK'.
STEEPEST = BACK / math.hypot(BACK, CREST - NOSE)
#  The reach of a ball off the table: no cushion touches it.
_AWAY = -10.0


def heightOf(ball: Tensor, least: int) -> Tensor | None:
  """The 'heightOf' function returns how high each ball is over the
  bed, or None where the balls are told by 'least' numbers only ('BALL'
  or 'SEEN'): every one of them lies on the bed. A ball of any other
  count of numbers raises."""
  width = ball.shape[-1]
  if width == least:
    return None
  if width != least + 2:
    raise ValueError('a ball is %d numbers, or %d with its height and '
                     'its speed up, not %d' % (least, least + 2, width))
  return ball[..., least]


def widened(ball: Tensor, least: int) -> Tensor:
  """The 'widened' function returns 'ball' with its height and its
  speed up at the end, both nought where it was told by 'least' numbers
  only."""
  if heightOf(ball, least) is not None:
    return ball
  return torch.cat((ball, torch.zeros_like(ball[..., 0:2])), -1)


def offOf(balls: Tensor) -> Tensor:
  """The 'offOf' function tells which of 'balls' on the table are off
  it: their middle more than 'BACK' past a nose line, where the
  cushion's cloth ends and the wood begins. The place alone says it,
  and no ball in play is ever there."""
  x, y = balls[..., 0], balls[..., 1]
  return (x < -BACK) | (x > WIDTH + BACK) | (y < -BACK) | (
    y > LENGTH + BACK)


def lineOf(height: Tensor | None) -> tuple:
  """The 'lineOf' function returns the line from the middle of a ball
  at 'height' to the cushion it touches, by the sine it leans up from
  the middle, its cosine and its tangent, and the ball's reach: how
  near the nose line its middle is as it first touches. A ball above
  the nose is pressed UP, its sine and tangent below nought. The higher
  the ball the steeper the line, until it is square to the cushion's
  top ('STEEPEST'): a ball so high touches the top and no longer the
  nose, and its reach is past the nose line. The reach falls as the
  ball rises by just the tangent, so that a cushion's spring, which
  holds its energy by how far a ball is past its reach, pushes along
  the line and gives back what it took whichever way the ball goes.
  None is the bed: the four are the bed's own."""
  if height is None:
    return SINE, COSINE, TANGENT, REACH
  flat = height == 0.0
  told = SINE - height / RADIUS
  sine = told.clamp_min(-STEEPEST)
  cosine = torch.where(flat, COSINE, torch.sqrt(1.0 - sine * sine))
  tangent = torch.where(flat, TANGENT, sine / cosine)
  reach = RADIUS * (cosine + tangent * (sine - told))
  return sine, cosine, tangent, torch.where(flat, REACH, reach)


def reachOf(balls: Tensor, off: Tensor | None) -> float | Tensor:
  """The 'reachOf' function returns how near the nose line the middle of
  each of 'balls' on the table is as a cushion begins to press it: its
  reach ('lineOf') less 'HAIR', so that a ball laid at a cushion is not
  pressed; so far past the nose line that no cushion touches it for a
  ball that is 'off' the table; None says that none is."""
  height = heightOf(balls, BALL)
  reach = lineOf(height)[3] - HAIR
  if height is not None:
    #  On the bed the same number as without heights, to the last digit.
    reach = torch.where(height == 0.0, REACH - HAIR, reach)
  return reach if off is None else torch.where(off, _AWAY, reach)


def tilted(ball: Tensor, lean: tuple | None) -> Tensor:
  """The 'tilted' function returns 'ball', seen along a level line, as
  it is seen along a line leaning up from it by 'lean', a sine and a
  cosine: its speed and its spin along that line and square to it. None
  is a level line."""
  if lean is None:
    return ball
  sine, cosine = lean
  vt, vn, wt, wn, wz, z, vz = ball.unbind(-1)
  return torch.stack((vt, cosine * vn + sine * vz, wt,
                      cosine * wn + sine * wz, cosine * wz - sine * wn, z,
                      cosine * vz - sine * vn), -1)
