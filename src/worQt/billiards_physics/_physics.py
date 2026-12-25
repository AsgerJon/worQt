"""
Physics is the learned table: the three laws, and balls played forward
by them.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch
from torch import nn

from ._cloth_law import ClothLaw
from ._collision_law import CollisionLaw
from ._cushion_law import CushionLaw
from ._measures import CUSHIONS, INERTIA, MASS, RADIUS, REACH
from ._parts import lengthOf

#  How many times the balls' places are put right in a step at the
#  most, and how little overlap is left alone, in metres.
_PASSES = 16
_AMISS = 1e-6

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor


class Physics(nn.Module):
  """
  Physics is the learned table (the user: "A neural network sort of
  thing that computes billards physics ... with enough parameters to be
  useful, but not enough to be heavy to run"): a rigid-body table whose
  contact laws are small nets, some three thousand numbers in all.
  'cloth' is how the cloth acts on a ball ('ClothLaw'), 'cushion' how a
  cushion sends one back ('CushionLaw'), 'collision' how two part
  ('CollisionLaw'). Everything else is the plain mechanics of rigid
  spheres on a flat bed, written out, not learned.

  Balls are (x, y, vx, vy, wx, wy, wz) along the last axis, in metres,
  m/s and rad/s, 'x' across the table from the left cushion's nose and
  'y' along it from the foot's; any axes before it are as many tables
  played at once, the one before the last the balls of one table.
  'rolledOn' moves balls on over the cloth alone; 'bounced' sends
  balls off one cushion; 'collided' parts two; 'played' plays a table
  forward, cushions and meetings as they come; 'energyOf' is the balls'
  energy.

  Left out, and said: the balls stay on the bed (no jump, no hop); a
  shot begins as a ball already moving (no cue); balls lying against
  each other or wedged are parted as if they had just met.
  """

  def __init__(self, ) -> None:
    """The '__init__' method makes the three laws, each as its plain
    law until taught."""
    nn.Module.__init__(self)
    self.cloth = ClothLaw()
    self.cushion = CushionLaw()
    self.collision = CollisionLaw()

  def size(self, ) -> int:
    """The 'size' method returns how many numbers are learned."""
    return sum(each.numel() for each in self.parameters())

  @staticmethod
  def energyOf(balls: Tensor) -> Tensor:
    """The 'energyOf' method returns the energy of 'balls', of their
    motion and their spin, summed over the balls of each table."""
    moving = (balls[..., 2:4] ** 2).sum(-1)
    spinning = (balls[..., 4:7] ** 2).sum(-1)
    return (0.5 * MASS * moving + 0.5 * INERTIA * spinning).sum(-1)

  def rolledOn(self, balls: Tensor, seconds: float, step: float) -> Tensor:
    """The 'rolledOn' method returns 'balls' after 'seconds' on the
    cloth alone, no cushion and no other ball in their way, taken
    'step' seconds at a time."""
    for _ in range(max(int(round(seconds / step)), 1)):
      balls = self.cloth.rubbed(balls, step)
      balls = torch.cat((balls[..., 0:2] + balls[..., 2:4] * step,
                         balls[..., 2:7]), -1)
    return balls

  def bounced(self, balls: Tensor, cushion: int) -> Tensor:
    """The 'bounced' method returns 'balls' sent back by the cushion
    numbered 'cushion' in 'CUSHIONS', each as it comes at it; a ball
    not moving into it is left as it is."""
    nx, ny = CUSHIONS[cushion][1]
    seen = _seenAlong(balls, balls.new_tensor(nx), balls.new_tensor(ny))
    left = self.cushion.struck(seen)
    return _backFrom(balls, left, balls.new_tensor(nx),
                     balls.new_tensor(ny))

  def collided(self, one: Tensor, other: Tensor) -> tuple[Tensor, Tensor]:
    """The 'collided' method returns the balls 'one' and 'other' parted
    as they meet where they lie; two not closing are left as they
    are."""
    gap = other[..., 0:2] - one[..., 0:2]
    apart = lengthOf(gap)
    nx, ny = gap[..., 0] / apart, gap[..., 1] / apart
    first, second = self.collision.parted(_seenAlong(one, nx, ny),
                                          _seenAlong(other, nx, ny))
    return _backFrom(one, first, nx, ny), _backFrom(other, second, nx, ny)

  def played(self, balls: Tensor, seconds: float, step: float) -> Tensor:
    """The 'played' method returns the tables 'balls' played forward
    'seconds', 'step' seconds at a time: the cloth acting on each ball,
    balls parted as they meet and sent back as they reach a cushion,
    each at the moment within the step that it happens. At the end of
    every step no two balls overlap and none lies past a cushion: what
    the moments missed, two things at once, is put right by place."""
    for _ in range(max(int(round(seconds / step)), 1)):
      balls = self._stepped(balls, step)
    return balls

  def _stepped(self, balls: Tensor, step: float) -> Tensor:
    """Returns the tables 'balls' one 'step' on."""
    balls = self.cloth.rubbed(balls, step)
    count = balls.shape[-2]
    each = [balls[..., k, :] for k in range(count)]
    left = [torch.full_like(balls[..., 0, 0], step) for _ in each]
    for i in range(count):
      for j in range(i + 1, count):
        each[i], each[j], left[i], left[j] = self._met(
          each[i], each[j], left[i], left[j])
    for k in range(count):
      for cushion in range(len(CUSHIONS)):
        each[k], left[k] = self._reached(each[k], left[k], cushion)
      each[k] = _moved(each[k], left[k])
    return _keptRight(torch.stack(each, -2))

  def _met(self, one: Tensor, other: Tensor, oneLeft: Tensor,
           otherLeft: Tensor) -> tuple:
    """Returns two balls and the time each has left in the step, after
    their meeting within it if they meet: both moved to the moment
    their middles are two radii apart, and parted."""
    most = torch.minimum(oneLeft, otherLeft)
    gap = other[..., 0:2] - one[..., 0:2]
    closing = other[..., 2:4] - one[..., 2:4]
    square = (closing * closing).sum(-1)
    cross = (gap * closing).sum(-1)
    room = (gap * gap).sum(-1) - 4.0 * RADIUS * RADIUS
    under = cross * cross - square * room
    when = (-cross - under.clamp_min(0.0).sqrt()) / square.clamp_min(1e-12)
    when = when.clamp_min(0.0)
    meets = (cross < 0.0) & (under >= 0.0) & (when <= most)
    if not bool(meets.any()):
      return one, other, oneLeft, otherLeft
    when = torch.where(meets, when, torch.zeros_like(when))
    first, second = self.collided(_moved(one, when), _moved(other, when))
    mask = meets.unsqueeze(-1)
    return (torch.where(mask, first, one), torch.where(mask, second, other),
            torch.where(meets, oneLeft - when, oneLeft),
            torch.where(meets, otherLeft - when, otherLeft))

  def _reached(self, ball: Tensor, left: Tensor, cushion: int) -> tuple:
    """Returns a ball and the time it has left in the step, after the
    cushion numbered 'cushion' has sent it back if it reaches it within
    that time."""
    _, (nx, ny), along = CUSHIONS[cushion]
    off = ball[..., 0] * nx + ball[..., 1] * ny - along - REACH
    into = -(ball[..., 2] * nx + ball[..., 3] * ny)
    when = (off / into.clamp_min(1e-12)).clamp_min(0.0)
    hits = (into > 0.0) & (when <= left)
    if not bool(hits.any()):
      return ball, left
    when = torch.where(hits, when, torch.zeros_like(when))
    sent = self.bounced(_moved(ball, when), cushion)
    return (torch.where(hits.unsqueeze(-1), sent, ball),
            torch.where(hits, left - when, left))


def _moved(ball: Tensor, seconds: Tensor) -> Tensor:
  """Returns 'ball' moved on 'seconds' at its speed."""
  return torch.cat((ball[..., 0:2] + ball[..., 2:4] * seconds.unsqueeze(-1),
                    ball[..., 2:7]), -1)


def _seenAlong(ball: Tensor, nx: Tensor, ny: Tensor) -> Tensor:
  """Returns 'ball' as a law sees it along the unit line 'nx', 'ny':
  (vt, vn, wt, wn, wz), 'n' along the line and 't' across it, across,
  along and up a right hand's thumb, first and second fingers."""
  tx, ty = ny, -nx
  vx, vy, wx, wy, wz = ball[..., 2:7].unbind(-1)
  return torch.stack((vx * tx + vy * ty, vx * nx + vy * ny,
                      wx * tx + wy * ty, wx * nx + wy * ny, wz), -1)


def _backFrom(ball: Tensor, seen: Tensor, nx: Tensor,
              ny: Tensor) -> Tensor:
  """Returns 'ball' with the speed and spin 'seen' along the unit line
  'nx', 'ny' ('_seenAlong'), where it lies."""
  tx, ty = ny, -nx
  vt, vn, wt, wn, wz = seen.unbind(-1)
  return torch.stack((ball[..., 0], ball[..., 1], vt * tx + vn * nx,
                      vt * ty + vn * ny, wt * tx + wn * nx,
                      wt * ty + wn * ny, wz), -1)


def _keptRight(balls: Tensor) -> Tensor:
  """Returns 'balls' with no two overlapping and none past a cushion.
  Moving two apart may push one of them past a cushion, and putting it
  back brings them together again by half as much: so both are done
  again, at most '_PASSES' times, until less than '_AMISS' is left."""
  for _ in range(_PASSES):
    balls = _keptInside(_keptApart(balls))
    if float(_overlap(balls)) < _AMISS:
      break
  return balls


def _overlap(balls: Tensor) -> Tensor:
  """Returns how far any two of 'balls' overlap at the most, in
  metres; below nought where none do."""
  count = balls.shape[-2]
  worst = None
  for i in range(count):
    for j in range(i + 1, count):
      short = (2.0 * RADIUS - lengthOf(
        balls[..., j, 0:2] - balls[..., i, 0:2])).max()
      worst = short if worst is None else torch.maximum(worst, short)
  return balls.new_tensor(-1.0) if worst is None else worst


def _keptInside(balls: Tensor) -> Tensor:
  """Returns 'balls' with none past a cushion: one found past the place
  where a ball touches the nose is put there."""
  x = balls[..., 0].clamp(REACH, -CUSHIONS[1][2] - REACH)
  y = balls[..., 1].clamp(REACH, -CUSHIONS[3][2] - REACH)
  return torch.cat((x.unsqueeze(-1), y.unsqueeze(-1), balls[..., 2:7]),
                   -1)


def _keptApart(balls: Tensor) -> Tensor:
  """Returns 'balls' with no two overlapping: two found nearer than
  two radii are moved apart along the line of their middles, each as
  far, until they touch."""
  count = balls.shape[-2]
  places = [balls[..., k, 0:2] for k in range(count)]
  for i in range(count):
    for j in range(i + 1, count):
      gap = places[j] - places[i]
      apart = lengthOf(gap)
      short = (2.0 * RADIUS - apart).clamp_min(0.0) * 0.5
      push = gap * (short / apart).unsqueeze(-1)
      places[i], places[j] = places[i] - push, places[j] + push
  return torch.cat((torch.stack(places, -2), balls[..., 2:7]), -1)
