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
from ._measures import CLOSEST, COSINE, CUSHIONS, DEEPEST, FINE, FINEST
from ._measures import GRAVITY, INERTIA, MASS, RADIUS, REACH, SINE, STEP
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
  'collision' how two balls push and rub each other while they are
  pressed together ('CollisionLaw'). Everything else is the plain
  mechanics of rigid spheres on a flat bed, written out, not
  learned.

  It is a simulation in steps of time (the user: "a proper physics
  simulation that steps through time increments such that spin, speed
  and etc. are preserved from step to step. Then have step size shrink
  when near a cushion. The step size should be in term of time"). A
  ball's place, speed and spin are carried from each step into the
  next, and within a step only forces change them: the cushions' push
  and friction on a ball pressing into one, two balls' push and
  friction on each other while they are together, the cloth's under
  every ball. A table is played 'step' seconds at a time while nothing
  is about to happen on it; 'fine' seconds at a time while a ball of
  it is within a step of touching a cushion or is in one, or two are
  within a step of meeting; and 'finest' seconds at a time while two
  of its balls are together or within a fine step of meeting. Nothing
  is done at a moment any more.

  Balls are (x, y, vx, vy, wx, wy, wz) along the last axis, in metres,
  m/s and rad/s, 'x' across the table from the left cushion's nose and
  'y' along it from the foot's; any axes before it are as many tables
  played at once, the one before the last the balls of one table.
  'rolledOn' moves balls on over the cloth alone; 'played' plays a
  table forward; 'energyOf' is the balls' energy, with what the
  cushions and the balls pressed together hold of it. 'struck' plays
  balls seen from a cushion through it, from the first touch until
  they part, and 'impulsesOf' and 'worksOf' tell what the contacts
  gave them on the way; 'bounced' is 'struck' for balls on the table.
  'parted' plays two balls seen along the line of their middles
  through their meeting, from the first touch until they part,
  'metImpulsesOf' and 'metWorksOf' tell what they gave each other and
  took from the slate; 'collided' is 'parted' for balls on the
  table.

  Left out, and said: the balls stay on the bed (no jump, no hop); a
  shot begins as a ball already moving (no cue).
  """

  #  The longest a ball is followed through a cushion, and two balls
  #  through their meeting, in seconds.
  LONGEST = 0.05
  LONGEST_TOGETHER = 0.002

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
    what the springs hold: the cushions' of balls pressed into them,
    and those between balls pressed together."""
    moving = (balls[..., 2:4] ** 2).sum(-1)
    spinning = (balls[..., 4:7] ** 2).sum(-1)
    energy = 0.5 * MASS * moving + 0.5 * INERTIA * spinning
    for _, (nx, ny), along in CUSHIONS:
      depth = REACH - (balls[..., 0] * nx + balls[..., 1] * ny - along)
      if bool((depth > 0.0).any()):
        energy = energy + self.cushion.storedIn(depth)
    energy = energy.sum(-1)
    count = balls.shape[-2]
    for i in range(count):
      for j in range(i + 1, count):
        overlap = 2.0 * RADIUS - lengthOf(
          balls[..., j, 0:2] - balls[..., i, 0:2])
        if bool((overlap > 0.0).any()):
          energy = energy + self.collision.storedIn(overlap)
    return energy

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

  def parted(self, one: Tensor, other: Tensor,
             finest: float = FINEST) -> tuple[Tensor, Tensor]:
    """The 'parted' method returns the balls 'one' and 'other', seen
    along the line of their middles as 'CollisionLaw' sees them and
    just touching, as they part again: played through their meeting
    'finest' seconds at a time, pushing and rubbing each other, the
    cloth rubbing each under its load. Two not closing are left as
    they are."""
    return self._together(one, other, finest)[0:2]

  def metImpulsesOf(self, one: Tensor, other: Tensor,
                    finest: float = FINEST) -> Tensor:
    """The 'metImpulsesOf' method returns what the balls 'one' and
    'other' take on their way through a meeting ('parted'), nine
    impulses along the last axis, in N s: on the second ball from the
    first, across the line of middles, along it and up (the first
    takes the opposite); the slate's friction on the first, across
    and along; the slate's friction on the second, across and along;
    and the slate's push on the first and on the second."""
    return self._together(one, other, finest)[2]

  def metWorksOf(self, one: Tensor, other: Tensor,
                 finest: float = FINEST) -> Tensor:
    """The 'metWorksOf' method returns the work done on the balls
    'one' and 'other' together on their way through a meeting
    ('parted'), two along the last axis, in joules: by their push on
    each other, and by their friction on the slip between them."""
    return self._together(one, other, finest)[3]

  def collided(self, one: Tensor, other: Tensor,
               finest: float = FINEST) -> tuple[Tensor, Tensor]:
    """The 'collided' method returns the balls 'one' and 'other' on
    the table, taken as just touching, as they part again ('parted'),
    where they lie; two not closing are left as they are."""
    gap = other[..., 0:2] - one[..., 0:2]
    apart = lengthOf(gap)
    nx, ny = gap[..., 0] / apart, gap[..., 1] / apart
    first, second = self.parted(_seenAlong(one, nx, ny),
                                _seenAlong(other, nx, ny), finest)
    return _backFrom(one, first, nx, ny), _backFrom(other, second, nx, ny)

  def played(self, balls: Tensor, seconds: float, step: float = STEP,
             fine: float = FINE, finest: float = FINEST) -> Tensor:
    """The 'played' method returns the tables 'balls' played forward
    'seconds', each a step of time after a step of time: 'step'
    seconds while nothing is about to happen on it; 'fine' seconds
    while one of its balls is within a step of touching a cushion or
    is in one, or two are within a step of meeting; 'finest' seconds
    while two of its balls are together or within a fine step of
    meeting. Every ball's place, speed and spin go from one step into
    the next."""
    left = torch.full_like(balls[..., 0, 0], seconds)
    while bool((left > _DONE).any()):
      soon, now = self._soon(balls, step, fine)
      span = torch.where(soon, torch.full_like(left, fine),
                         torch.full_like(left, step))
      span = torch.where(now, torch.full_like(left, finest), span)
      span = torch.where(left > _DONE, torch.minimum(span, left),
                         torch.zeros_like(left))
      balls = self._stepped(balls, span)
      left = left - span
    return balls

  def _soon(self, balls: Tensor, step: float,
            fine: float) -> tuple[Tensor, Tensor]:
    """Tells of each table whether something is about to happen on it,
    a ball in a cushion or within 'step' seconds of touching one or
    two balls within 'step' seconds of meeting; and whether two of its
    balls are together or within 'fine' seconds of meeting."""
    soon = None
    for _, (nx, ny), along in CUSHIONS:
      gap = balls[..., 0] * nx + balls[..., 1] * ny - along - REACH
      into = -(balls[..., 2] * nx + balls[..., 3] * ny)
      close = (gap < into.clamp_min(0.0) * step).any(-1)
      soon = close if soon is None else soon | close
    now = torch.zeros_like(soon)
    count = balls.shape[-2]
    for i in range(count):
      for j in range(i + 1, count):
        one, other = balls[..., i, :], balls[..., j, :]
        when, meets = _meeting(one, other, torch.full_like(
          balls[..., 0, 0], step))
        soon = soon | meets
        touching = lengthOf(other[..., 0:2] - one[..., 0:2]) < 2.0 * RADIUS
        now = now | touching | (meets & (when <= fine))
    return soon, now

  def _stepped(self, balls: Tensor, span: Tensor) -> Tensor:
    """Returns the tables 'balls' each its own 'span' seconds on: the
    cushions' forces on the balls pressing into them and the forces
    between balls pressed together, as they are at the step's
    beginning, change speed and spin; the cloth rubs every ball under
    its weight and what presses it down or lifts it; and every ball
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
    count = balls.shape[-2]
    ball = [balls[..., k, :] for k in range(count)]
    loads = [load[..., k] for k in range(count)]
    for i in range(count):
      for j in range(i + 1, count):
        gap = ball[j][..., 0:2] - ball[i][..., 0:2]
        apart = lengthOf(gap)
        overlap = 2.0 * RADIUS - apart
        if not bool((overlap > 0.0).any()):
          continue
        nx, ny = gap[..., 0] / apart, gap[..., 1] / apart
        one, other, forces = self._pushedApart(
          _seenAlong(ball[i], nx, ny), _seenAlong(ball[j], nx, ny),
          overlap, span)
        ball[i] = _backFrom(ball[i], one, nx, ny)
        ball[j] = _backFrom(ball[j], other, nx, ny)
        down, lifted = self.collision.loadsOf(forces)
        loads[i] = loads[i] + down - 1.0
        loads[j] = loads[j] + lifted - 1.0
    balls = self.cloth.rubbed(torch.stack(ball, -2), each,
                              torch.stack(loads, -1).clamp_min(0.0))
    moved = torch.cat((
      balls[..., 0:2] + balls[..., 2:4] * each.unsqueeze(-1),
      balls[..., 2:7]), -1)
    return torch.where((span > 0.0).unsqueeze(-1).unsqueeze(-1),
                       _keptRight(moved), began)

  def _pushedApart(self, one: Tensor, other: Tensor, overlap: Tensor,
                   seconds: float | Tensor) -> tuple:
    """Returns the balls 'one' and 'other', seen along the line of
    their middles and 'overlap' into each other, after the forces
    between them have acted 'seconds', each where the balls touch; and
    those forces on the second ball ('CollisionLaw.forces'). What one
    gets of speed the other loses; both are turned the same way, as
    two gears."""
    forces = self.collision.forces(one, other, overlap)
    across, push, up = forces.unbind(-1)
    reach = RADIUS / INERTIA
    nothing = torch.zeros_like(up)
    turn = torch.stack((nothing, nothing, -reach * up, nothing,
                        reach * across), -1) * _last(seconds)
    move = torch.stack((across, push, nothing, nothing, nothing),
                       -1) / MASS * _last(seconds)
    return one - move + turn, other + move + turn, forces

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

  def _together(self, one: Tensor, other: Tensor, finest: float) -> tuple:
    """Returns the balls 'one' and 'other' as they part from the
    meeting they are seen in, just touching; the nine impulses of it
    ('metImpulsesOf'); and the two works ('metWorksOf'): the two
    followed 'finest' seconds at a time until they are apart again,
    'LONGEST_TOGETHER' at the most."""
    first, second = one, other
    overlap = torch.zeros_like(one[..., 0])
    out = one[..., 1] - other[..., 1] <= 0.0
    impulses = one.new_zeros(*one.shape[:-1], 9)
    works = one.new_zeros(*one.shape[:-1], 2)
    nothing = torch.zeros_like(overlap)
    still = torch.stack((nothing, nothing), -1)
    for _ in range(max(int(round(self.LONGEST_TOGETHER / finest)), 1)):
      if bool(out.all()):
        break
      a, b, forces = self._pushedApart(first, second, overlap, finest)
      down, lifted = self.collision.loadsOf(forces)
      ra = self.cloth.rubbed(torch.cat((still, a), -1), finest, down
                             )[..., 2:7]
      rb = self.cloth.rubbed(torch.cat((still, b), -1), finest, lifted
                             )[..., 2:7]
      across, push, up = forces.unbind(-1)
      took = torch.cat((
        forces * finest, MASS * (ra[..., 0:2] - a[..., 0:2]),
        MASS * (rb[..., 0:2] - b[..., 0:2]),
        torch.stack((down, lifted), -1) * MASS * GRAVITY * finest), -1)
      #  The work of a force over the step: the force times the way
      #  the two touching points go past or towards each other, at the
      #  mean of their speeds before and after.
      ma, mb = 0.5 * (first + ra), 0.5 * (second + rb)
      slid = ma[..., 0] - mb[..., 0] - RADIUS * (ma[..., 4] + mb[..., 4])
      rose = RADIUS * (ma[..., 2] + mb[..., 2])
      did = torch.stack((-push * (ma[..., 1] - mb[..., 1]),
                         -(across * slid + up * rose)), -1) * finest
      keep = out.unsqueeze(-1)
      impulses = impulses + torch.where(keep, torch.zeros_like(took), took)
      works = works + torch.where(keep, torch.zeros_like(did), did)
      sunk = overlap + (ra[..., 1] - rb[..., 1]) * finest
      first = torch.where(keep, first, ra)
      second = torch.where(keep, second, rb)
      overlap = torch.where(out, overlap, sunk)
      out = out | (sunk < 0.0)
    return first, second, impulses, works


def _last(seconds: float | Tensor) -> float | Tensor:
  """Returns 'seconds' ready to multiply numbers along a last axis: a
  time to each table gets that axis."""
  return seconds.unsqueeze(-1) if torch.is_tensor(seconds) else seconds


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
  """Returns 'balls' with no two nearer than balls may come and none
  sunk too deep in a cushion. Moving two apart may push one of them
  too deep, and putting it back brings them together again by half as
  much: so both are done again, at most '_PASSES' times, until less
  than '_AMISS' is left."""
  for _ in range(_PASSES):
    balls = _keptInside(_keptApart(balls))
    if float(_overlap(balls)) < _AMISS:
      break
  return balls


def _overlap(balls: Tensor) -> Tensor:
  """Returns how much nearer than balls may come, 'CLOSEST' short of
  two radii, any two of 'balls' are at the most, in metres; below
  nought where none are."""
  count = balls.shape[-2]
  worst = None
  for i in range(count):
    for j in range(i + 1, count):
      short = (2.0 * RADIUS - CLOSEST - lengthOf(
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
  """Returns 'balls' with no two nearer than balls may come, 'CLOSEST'
  short of two radii: two found nearer are moved apart along the line
  of their middles, each as far. The balls' own push keeps them far
  short of that; this is the wall behind it."""
  count = balls.shape[-2]
  places = [balls[..., k, 0:2] for k in range(count)]
  for i in range(count):
    for j in range(i + 1, count):
      gap = places[j] - places[i]
      apart = lengthOf(gap)
      short = (2.0 * RADIUS - CLOSEST - apart).clamp_min(0.0) * 0.5
      push = gap * (short / apart).unsqueeze(-1)
      places[i], places[j] = places[i] - push, places[j] + push
  return torch.cat((torch.stack(places, -2), balls[..., 2:7]), -1)
