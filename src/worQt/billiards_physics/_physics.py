"""
Physics is the learned table: the three laws, and balls played forward
by them, a step of time after a step of time.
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
from ._measures import COSINE, CUSHIONS, DEEPEST, FINE, GRAVITY, INERTIA
from ._measures import MASS, RADIUS, REACH, SINE, STEP
from ._parts import lengthOf

#  How many times the balls' places are put right in a step at the
#  most, and how little overlap is left alone, in metres.
_PASSES = 16
_AMISS = 1e-6
#  How little time left of a play is not played, in seconds.
_DONE = 1e-9

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor


class Physics(nn.Module):
  """
  Physics is the learned table (the user: "A neural network sort of
  thing that computes billards physics ... with enough parameters to be
  useful, but not enough to be heavy to run"): a rigid-body table whose
  contact laws are small nets, some two thousand numbers in all.
  'cloth' is how the cloth acts on a ball ('ClothLaw'), 'cushion' how a
  cushion pushes and rubs one pressing into it ('CushionLaw'),
  'collision' how two part ('CollisionLaw'). Everything else is the
  plain mechanics of rigid spheres on a flat bed, written out, not
  learned.

  It is a simulation in steps of time (the user: "a proper physics
  simulation that steps through time increments such that spin, speed
  and etc. are preserved from step to step. Then have step size shrink
  when near a cushion. The step size should be in term of time"). A
  ball's place, speed and spin are carried from each step into the
  next, and within a step only forces change them: the cushions' push
  and friction on a ball pressing into one, the cloth's under every
  ball. A table is played 'step' seconds at a time while nothing is
  about to happen, and 'fine' seconds at a time while a ball of it is
  within a step of touching a cushion, is in one, or is about to meet
  another ball. Two balls meeting is the one thing still done at a
  moment: they are together forty times shorter than a ball is on a
  cushion.

  Balls are (x, y, vx, vy, wx, wy, wz) along the last axis, in metres,
  m/s and rad/s, 'x' across the table from the left cushion's nose and
  'y' along it from the foot's; any axes before it are as many tables
  played at once, the one before the last the balls of one table.
  'rolledOn' moves balls on over the cloth alone; 'collided' parts two;
  'played' plays a table forward; 'energyOf' is the balls' energy,
  with what the cushions hold of it.
  'struck' plays balls seen from a cushion through it, from the first
  touch until they part, and 'impulsesOf' and 'worksOf' tell what the
  contacts gave them on the way; 'bounced' is 'struck' for balls on
  the table.

  Left out, and said: the balls stay on the bed (no jump, no hop); a
  shot begins as a ball already moving (no cue); balls lying against
  each other are parted as if they had just met.
  """

  #  The longest a ball is followed through a cushion, in seconds.
  LONGEST = 0.05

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

  def energyOf(self, balls: Tensor) -> Tensor:
    """The 'energyOf' method returns the energy of 'balls', summed
    over the balls of each table: of their motion, of their spin, and
    what the cushions' springs hold of balls pressed into them."""
    moving = (balls[..., 2:4] ** 2).sum(-1)
    spinning = (balls[..., 4:7] ** 2).sum(-1)
    energy = 0.5 * MASS * moving + 0.5 * INERTIA * spinning
    for _, (nx, ny), along in CUSHIONS:
      depth = REACH - (balls[..., 0] * nx + balls[..., 1] * ny - along)
      if bool((depth > 0.0).any()):
        energy = energy + self.cushion.storedIn(depth)
    return energy.sum(-1)

  def rolledOn(self, balls: Tensor, seconds: float, step: float) -> Tensor:
    """The 'rolledOn' method returns 'balls' after 'seconds' on the
    cloth alone, no cushion and no other ball in their way, taken
    'step' seconds at a time."""
    for _ in range(max(int(round(seconds / step)), 1)):
      balls = self.cloth.rubbed(balls, step)
      balls = torch.cat((balls[..., 0:2] + balls[..., 2:4] * step,
                         balls[..., 2:7]), -1)
    return balls

  def struck(self, inward: Tensor, fine: float = FINE) -> Tensor:
    """The 'struck' method returns the balls 'inward', seen from a
    cushion as 'CushionLaw' sees them and just touching it, as they
    part from it again: played through it 'fine' seconds at a time,
    the cushion pushing and rubbing them and the cloth rubbing them
    under its press. A ball not moving into the cushion is left as it
    is."""
    return self._through(inward, fine)[0]

  def impulsesOf(self, inward: Tensor, fine: float = FINE) -> Tensor:
    """The 'impulsesOf' method returns what the balls 'inward' take on
    their way through a cushion ('struck'), six impulses along the
    last axis, in N s: the nose's press along the line to the ball's
    middle, its friction up the nose and along the cushion, the
    slate's push, and the slate's friction towards the table and along
    the cushion."""
    return self._through(inward, fine)[1]

  def worksOf(self, inward: Tensor, fine: float = FINE) -> Tensor:
    """The 'worksOf' method returns the work done on the balls
    'inward' on their way through a cushion ('struck'), three along
    the last axis, in joules: by the nose's push, by its friction on
    the slip at the nose, and by the slate's friction on the slip
    under the ball."""
    return self._through(inward, fine)[2]

  def bounced(self, balls: Tensor, cushion: int) -> Tensor:
    """The 'bounced' method returns 'balls' sent back by the cushion
    numbered 'cushion' in 'CUSHIONS', each taken as just touching it
    ('struck'), where it lies; a ball not moving into it is left as it
    is."""
    nx, ny = CUSHIONS[cushion][1]
    seen = _seenAlong(balls, balls.new_tensor(nx), balls.new_tensor(ny))
    return _backFrom(balls, self.struck(seen), balls.new_tensor(nx),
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

  def played(self, balls: Tensor, seconds: float, step: float = STEP,
             fine: float = FINE) -> Tensor:
    """The 'played' method returns the tables 'balls' played forward
    'seconds', each a step of time after a step of time: 'step'
    seconds while nothing is about to happen on it, 'fine' seconds
    while one of its balls is within a step of touching a cushion, is
    in one, or is within a step of meeting another ball. Every ball's
    place, speed and spin go from one step into the next."""
    left = torch.full_like(balls[..., 0, 0], seconds)
    while bool((left > _DONE).any()):
      soon = self._soon(balls, step)
      span = torch.where(soon, torch.full_like(left, fine),
                         torch.full_like(left, step))
      span = torch.where(left > _DONE, torch.minimum(span, left),
                         torch.zeros_like(left))
      balls = self._stepped(balls, span)
      left = left - span
    return balls

  def _soon(self, balls: Tensor, step: float) -> Tensor:
    """Tells of each table whether something is about to happen on it:
    a ball in a cushion or within 'step' seconds of touching one, or
    two balls within 'step' seconds of meeting."""
    soon = None
    for _, (nx, ny), along in CUSHIONS:
      gap = balls[..., 0] * nx + balls[..., 1] * ny - along - REACH
      into = -(balls[..., 2] * nx + balls[..., 3] * ny)
      close = (gap < into.clamp_min(0.0) * step).any(-1)
      soon = close if soon is None else soon | close
    count = balls.shape[-2]
    for i in range(count):
      for j in range(i + 1, count):
        _, meets = _meeting(balls[..., i, :], balls[..., j, :],
                            torch.full_like(balls[..., 0, 0], step))
        soon = soon | meets
    return soon

  def _stepped(self, balls: Tensor, span: Tensor) -> Tensor:
    """Returns the tables 'balls' each its own 'span' seconds on: the
    cushions' forces on the balls pressing into them, as they are at
    the step's beginning, change speed and spin; the cloth rubs every
    ball under its weight and the cushions' press; balls meeting
    within the step part at the moment they meet; and every ball
    moves on at its speed."""
    began = balls
    each = span.unsqueeze(-1)
    load = torch.ones_like(balls[..., 0])
    for _, (nx, ny), along in CUSHIONS:
      depth = REACH - (balls[..., 0] * nx + balls[..., 1] * ny - along)
      if not bool((depth > 0.0).any()):
        continue
      nx, ny = balls.new_tensor(nx), balls.new_tensor(ny)
      kicked, forces = self._kicked(_seenAlong(balls, nx, ny), depth, each)
      balls = _backFrom(balls, kicked, nx, ny)
      load = load + self.cushion.loadOf(forces) - 1.0
    balls = self.cloth.rubbed(balls, each, load.clamp_min(0.0))
    count = balls.shape[-2]
    ball = [balls[..., k, :] for k in range(count)]
    left = [span for _ in ball]
    for i in range(count):
      for j in range(i + 1, count):
        ball[i], ball[j], left[i], left[j] = self._met(
          ball[i], ball[j], left[i], left[j])
    moved = torch.stack([_moved(ball[k], left[k]) for k in range(count)],
                        -2)
    return torch.where((span > 0.0).unsqueeze(-1).unsqueeze(-1),
                       _keptRight(moved), began)

  def _kicked(self, seen: Tensor, depth: Tensor,
              seconds: float | Tensor) -> tuple[Tensor, Tensor]:
    """Returns balls 'seen' from a cushion they are 'depth' in, after
    its forces have acted on them 'seconds', each where it touches a
    rigid sphere; and those forces ('CushionLaw.forces')."""
    forces = self.cushion.forces(seen, depth)
    push, up, along = forces.unbind(-1)
    vt, vn, wt, wn, wz = seen.unbind(-1)
    reach = RADIUS / INERTIA
    return torch.stack((
      vt + along / MASS * seconds,
      vn + (push + SINE * up) / MASS * seconds,
      wt - reach * up * seconds,
      wn + reach * SINE * along * seconds,
      wz + reach * COSINE * along * seconds), -1), forces

  def _through(self, inward: Tensor, fine: float) -> tuple:
    """Returns the balls 'inward' as they part from the cushion they
    are seen from and just touch, the six impulses each took on the
    way ('impulsesOf') and the three works done on it ('worksOf'):
    each followed 'fine' seconds at a time until it is out of the
    cushion again, 'LONGEST' at the most."""
    ball = inward
    depth = torch.zeros_like(inward[..., 0])
    out = inward[..., 1] >= 0.0
    impulses = inward.new_zeros(*inward.shape[:-1], 6)
    works = inward.new_zeros(*inward.shape[:-1], 3)
    nothing = torch.zeros_like(depth)
    for _ in range(max(int(round(self.LONGEST / fine)), 1)):
      if bool(out.all()):
        break
      kicked, forces = self._kicked(ball, depth, fine)
      load = self.cushion.loadOf(forces)
      whole = torch.cat((torch.stack((nothing, nothing), -1), kicked), -1)
      after = self.cloth.rubbed(whole, fine, load)[..., 2:7]
      slate = MASS * (after[..., 0:2] - kicked[..., 0:2])
      push, up, along = forces.unbind(-1)
      took = torch.stack((push / COSINE * fine, up * fine, along * fine,
                          load * MASS * GRAVITY * fine, slate[..., 1],
                          slate[..., 0]), -1)
      #  The work of a force over the step: the force times the way its
      #  touching point goes, at the mean of its speed before and after.
      vt, vn, wt, wn, wz = (0.5 * (ball + after)).unbind(-1)
      did = torch.stack((
        push * vn * fine,
        (up * (vn * SINE - RADIUS * wt) + along * (
          vt + RADIUS * (wn * SINE + wz * COSINE))) * fine,
        slate[..., 1] * (vn + RADIUS * wt) + slate[..., 0] * (
          vt - RADIUS * wn)), -1)
      keep = out.unsqueeze(-1)
      impulses = impulses + torch.where(keep, torch.zeros_like(took), took)
      works = works + torch.where(keep, torch.zeros_like(did), did)
      sunk = depth - after[..., 1] * fine
      ball = torch.where(keep, ball, after)
      depth = torch.where(out, depth, sunk)
      out = out | (sunk < 0.0)
    return ball, impulses, works

  def _met(self, one: Tensor, other: Tensor, oneLeft: Tensor,
           otherLeft: Tensor) -> tuple:
    """Returns two balls and the time each has left in the step, after
    their meeting within it if they meet: both moved to the moment
    their middles are two radii apart, and parted."""
    when, meets = _meeting(one, other, torch.minimum(oneLeft, otherLeft))
    if not bool(meets.any()):
      return one, other, oneLeft, otherLeft
    when = torch.where(meets, when, torch.zeros_like(when))
    first, second = self.collided(_moved(one, when), _moved(other, when))
    mask = meets.unsqueeze(-1)
    return (torch.where(mask, first, one), torch.where(mask, second, other),
            torch.where(meets, oneLeft - when, oneLeft),
            torch.where(meets, otherLeft - when, otherLeft))


def _meeting(one: Tensor, other: Tensor, most: Tensor) -> tuple:
  """Returns when two balls moving on at their speeds would have their
  middles two radii apart, and whether that is within 'most' seconds
  from now, the two closing."""
  gap = other[..., 0:2] - one[..., 0:2]
  closing = other[..., 2:4] - one[..., 2:4]
  square = (closing * closing).sum(-1)
  cross = (gap * closing).sum(-1)
  room = (gap * gap).sum(-1) - 4.0 * RADIUS * RADIUS
  under = cross * cross - square * room
  when = (-cross - under.clamp_min(0.0).sqrt()) / square.clamp_min(1e-12)
  when = when.clamp_min(0.0)
  return when, (cross < 0.0) & (under >= 0.0) & (when <= most)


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
  """Returns 'balls' with no two overlapping and none sunk too deep in
  a cushion. Moving two apart may push one of them too deep, and
  putting it back brings them together again by half as much: so both
  are done again, at most '_PASSES' times, until less than '_AMISS'
  is left."""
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
  """Returns 'balls' with none sunk into a cushion deeper than
  'DEEPEST' past the place where it first touches the nose: one found
  deeper is put there. The cushions' own push keeps a ball far short
  of that; this is the wall behind them."""
  least = REACH - DEEPEST
  x = balls[..., 0].clamp(least, -CUSHIONS[1][2] - least)
  y = balls[..., 1].clamp(least, -CUSHIONS[3][2] - least)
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
