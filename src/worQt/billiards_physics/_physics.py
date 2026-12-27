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
from ._contact_follower import ContactFollower
from ._cushion_law import CushionLaw
from ._geometry import backFrom, between, gapOf, nosesOf, offAny, overlapOf
from ._geometry import overlapsOf, pairsOf, roomOf, seenAlong, toEach
from ._geometry import turnedBack
from ._heights import BALL, SEEN, heightOf, lineOf, tilted, widened
from ._lookahead import ballsAhead, cushionsAhead, halfWay, landingAhead
from ._measures import CUSHIONS, FINE, FINEST, GRAVITY, INERTIA, MASS
from ._measures import RADIUS, STEP, SUNK
from ._parts import lengthOf
from ._slate_law import SlateLaw
from ._table_walls import TableWalls

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from typing import Callable

  from torch import Tensor

#  How little time left of a play is not played, in seconds.
_DONE = 1e-9
#  A ball this near a cushion or another ball, in metres, may touch it now
#  at any speed a ball has: whether it does is then looked at.
_AT_HAND = 1e-5
#  The slip under a ball below which the cloth does not pull it, in m/s:
#  it rolls, or lies. A choice.
_SLIPS = 1e-4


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
  learned: 'slate' is how the slate bears a ball ('SlateLaw'), and
  'walls' what no ball gets through ('TableWalls').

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
  it may touch a cushion within a step or is in one, or two may meet
  within a step; and 'finest' seconds at a time while two of its balls
  are together or may be within a fine step. A step that would go past
  a touch ends just before it. Nothing is done at a moment any more.

  WITHIN A STEP every force is reckoned from the balls as they are at the
  step's beginning, at the cushions and between the balls alike, and what
  they do to a ball is summed: it makes no difference in which order the
  balls or the cushions are named, and a ball nothing touches is touched
  by nothing. A contact is taken as deep as the balls' speeds bring it
  half-way through the step ('halfWay'), then the cloth rubs the ball
  under what presses it, and the ball moves on at the mean of its speeds
  at the step's beginning and at its end. So a spring gives back what it
  took however the steps change on the way, as they do when two balls meet
  while a third is in a cushion; and on open cloth a ball goes just as a
  steady friction slows it.

  A PLACE is told to a few ten-millionths of a metre at the table's far
  end, and a slow ball goes less than that in a fine step: what rounding
  takes from a ball's place is kept beside it through a play and counted
  in every gap. Two balls touch 'HAIR' nearer than two radii, and a ball
  a cushion as much deeper, so that balls laid touching lie still.

  Balls are (x, y, vx, vy, wx, wy, wz) along the last axis, in metres,
  m/s and rad/s, 'x' across the table from the left cushion's nose and
  'y' along it from the foot's; any axes before it are as many tables
  played at once, the one before the last the balls of one table. A
  ball may be told by two numbers more, at the END: 'z', the height of
  its lowest point over where that is as it lies at rest on the cloth,
  and 'vz', its speed up; a law sees such a ball with the same two at
  the end. Balls told without them lie on the bed. What comes back is
  told as what was handed in: whoever plays a table a little at a time
  hands its balls on with their heights, or a hop is forgotten where one
  play ends and the next begins. A ball that lies in a cushion as a play
  begins, told without its height, is taken as deep in the cloth as it is
  pressed.

  'rolledOn' moves balls on over the cloth alone; 'played' plays a
  table forward; 'energyOf' is the balls' energy, with what the
  cushions, the slate and the balls pressed together hold of it.
  'kickOf', 'kicksOf' and 'borne' are what a step of a cushion's forces,
  of two balls' and of the slate and the cloth does to a ball.

  ONE CONTACT ALONE is followed from its first touch to its last by
  'ContactFollower', and asked for here. 'struck' plays balls seen from a
  cushion through it until they part, 'impulsesOf' and 'worksOf' tell what
  the contacts gave them on the way and 'staysOf' how long they were in it
  and how deep; 'bounced' is 'struck' for balls on the table. 'parted'
  plays two balls seen along the line of their middles through their
  meeting until they part, 'metLineOf' how that line has turned by then,
  'metImpulsesOf' and 'metWorksOf' what they gave each other and took from
  the slate; 'collided' is 'parted' for balls on the table. 'landed' plays
  balls that come down on the cloth until they leave it again or lie,
  'landImpulsesOf' and 'landWorksOf' tell what the slate and the cloth
  gave them.

  UP AND DOWN: a cushion's nose and another ball press a ball down or
  lift it, and 'SlateLaw' ('slate') says what the slate makes of that:
  it holds a ball lying on the bed that nothing else presses or lifts by
  more than its weight, and takes any other on its spring, or lets it go.
  The cloth rubs a ball as hard as the slate pushes it, and one in the air
  not at all. A table is carried without heights as long as every ball on
  it is held, and with them from the step in which one no longer is: what
  is played until then is the flat table, at its price. A ball in the air
  flies the parabola exactly at any step, and a table is played 'step' at
  a time meanwhile, until just before the ball lands or may touch
  something.

  OFF THE TABLE ('offOf') is a ball whose middle is more than 'BACK',
  50 mm, past a nose line: it touches the wood of the rail there, which
  the rules call off. It lies still where it went, its height told as
  nought, and touches nothing any more; its place alone tells it.
  Between the nose line and there a ball is over the cushion's top,
  for which the model has no law: it takes the top as a slope running
  on up from the nose, 8 mm in the 50, with the nose's own spring and
  grips. So a ball that comes down there rolls or bounces back on to
  the table, or goes on over. A real top is rubber near the nose and
  wood under the cloth behind it.

  Left out, and said: the rail and what a ball does on it or beyond;
  a nose that a ball riding over it would push DOWN (this one gives
  only backwards, so a ball that arrives high in the air is thrown up
  higher than a real cushion would throw it); a shot begins as a ball
  already moving (no cue).
  """

  def __init__(self, ) -> None:
    """The '__init__' method makes the three laws, each as its plain
    law until taught, the slate's, which is not learned, and the walls."""
    nn.Module.__init__(self)
    self.cloth = ClothLaw()
    self.cushion = CushionLaw()
    self.collision = CollisionLaw()
    self.slate = SlateLaw()
    self.walls = TableWalls()

  def size(self, ) -> int:
    """The 'size' method returns how many numbers are learned."""
    return sum(each.numel() for each in self.parameters())

  def energyOf(self, balls: Tensor) -> Tensor:
    """The 'energyOf' method returns the energy of 'balls', summed
    over the balls of each table: of their motion, of their spin, of
    their height, and what the springs hold: the cushions' of balls
    pressed into them, the slate's, and those between balls pressed
    together. A ball off the table counts for nothing."""
    height, off = heightOf(balls, BALL), offAny(balls)
    moving = (balls[..., 2:4] ** 2).sum(-1)
    spinning = (balls[..., 4:7] ** 2).sum(-1)
    energy = 0.5 * MASS * moving + 0.5 * INERTIA * spinning
    if height is not None:
      energy = energy + 0.5 * MASS * balls[..., 8] ** 2 + (
        self.slate.storedIn(height))
    if off is not None:
      energy = torch.where(off, 0.0, energy)
    energy = energy.sum(-1)
    depth = -roomOf(balls, off)
    if bool((depth > 0.0).any()):
      energy = energy + self.cushion.storedIn(depth).sum(-1).sum(0)
    if balls.shape[-2] == 1:
      return energy
    overlap = overlapsOf(balls, off)
    if bool((overlap > 0.0).any()):
      energy = energy + self.collision.storedIn(overlap).sum(-1)
    return energy

  def rolledOn(self, balls: Tensor, seconds: float, step: float) -> Tensor:
    """The 'rolledOn' method returns 'balls' after 'seconds' on the
    cloth alone, no cushion and no other ball in their way, taken
    'step' seconds at a time. A ball off the bed does not roll:
    handed one it raises, and 'played' is what plays it."""
    if heightOf(balls, BALL) is not None:
      if bool((balls[..., 7:9] != 0.0).any()):
        raise ValueError('a ball off the bed does not roll on the cloth')
      return widened(self.rolledOn(balls[..., 0:7], seconds, step), BALL)
    for _ in range(max(int(round(seconds / step)), 1)):
      rubbed = self.cloth.rubbed(balls, step)
      balls = torch.cat((balls[..., 0:2] + _meanOf(balls, rubbed) * step,
                         rubbed[..., 2:7]), -1)
    return balls

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  ONE CONTACT ALONE  # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def struck(self, inward: Tensor, fine: float = FINE) -> Tensor:
    """The 'struck' method returns the balls 'inward', seen from a
    cushion as 'CushionLaw' sees them and just touching it, as they
    part from it again: played through it 'fine' seconds at a time,
    the cushion pushing and rubbing them and the cloth rubbing them
    under its press. A ball not moving into the cushion is left as it
    is."""
    return ContactFollower(self).throughCushion(inward, fine)[0]

  def impulsesOf(self, inward: Tensor, fine: float = FINE) -> Tensor:
    """The 'impulsesOf' method returns what the balls 'inward' take on
    their way through a cushion ('struck'), six impulses along the
    last axis, in N s: the nose's press along the line to the ball's
    middle, its friction up the nose and along the cushion, the
    slate's push, and the slate's friction towards the table and along
    the cushion. Of balls told with their heights five more follow,
    the line to the nose turning as a ball rises: the nose's impulse
    off the cushion along the cloth, its impulse up, its friction along
    the cushion by the line's sine and by its cosine, which turn the
    ball, and what the ball's weight took."""
    return ContactFollower(self).throughCushion(inward, fine, True)[2]

  def worksOf(self, inward: Tensor, fine: float = FINE) -> Tensor:
    """The 'worksOf' method returns the work done on the balls
    'inward' on their way through a cushion ('struck'), three along
    the last axis, in joules: by the nose's push, by its friction on
    the slip at the nose, and by the slate's friction on the slip
    under the ball. Of balls told with their heights one more follows,
    by the slate's push."""
    return ContactFollower(self).throughCushion(inward, fine, True)[3]

  def staysOf(self, inward: Tensor, fine: float = FINE) -> Tensor:
    """The 'staysOf' method returns how long each of the balls 'inward'
    is in a cushion on its way through it ('struck'), in seconds, and how
    deep it gets, in metres, two along the last axis; one that is not out
    after a twentieth of a second is followed no longer
    ('ContactFollower')."""
    return ContactFollower(self).throughCushion(inward, fine)[1]

  def bounced(self, balls: Tensor, cushion: int) -> Tensor:
    """The 'bounced' method returns 'balls' sent back by the cushion
    numbered 'cushion' in 'CUSHIONS', each taken as just touching it
    ('struck'), where it lies; a ball not moving into it is left as it
    is."""
    nx, ny = (balls.new_tensor(each) for each in CUSHIONS[cushion][1])
    seen = seenAlong(balls[..., 2:], nx, ny)
    return backFrom(balls, self.struck(seen), nx, ny)

  def parted(self, one: Tensor, other: Tensor,
             finest: float = FINEST) -> tuple[Tensor, Tensor]:
    """The 'parted' method returns the balls 'one' and 'other', seen
    along the line of their middles as 'CollisionLaw' sees them and
    just touching, as they part again: played through their meeting
    'finest' seconds at a time, pushing and rubbing each other along the
    line of their middles as it turns, the cloth rubbing each under its
    load; and seen along the line they were handed along. Two not closing
    are left as they are. Balls told with their heights are seen along the
    LEVEL line under that of their middles."""
    return ContactFollower(self).throughMeeting(one, other, finest)[0:2]

  def metLineOf(self, one: Tensor, other: Tensor,
                finest: float = FINEST) -> Tensor:
    """The 'metLineOf' method returns the level line of the middles of the
    balls 'one' and 'other' as they part ('parted'), by how far it goes
    across the line they were handed along and how far along it, two along
    the last axis: the line turns as the two go past each other."""
    return ContactFollower(self).throughMeeting(one, other, finest)[2]

  def metImpulsesOf(self, one: Tensor, other: Tensor,
                    finest: float = FINEST) -> Tensor:
    """The 'metImpulsesOf' method returns what the balls 'one' and
    'other' take on their way through a meeting ('parted'), nine
    impulses along the last axis, in N s: on the second ball from the
    first, across the line of middles as it turns, along it and up (the
    first takes the opposite); the slate's friction on the first, across
    and along the line the balls were handed along; the slate's friction
    on the second, so too; and the slate's push on the first and on the
    second. Of balls told with their heights seven more follow, the line
    of the middles turning and leaning: what the second got along the
    cloth, across and along the line they were handed along, and up; what
    turned the two at the place where they touch, about those two lines
    and about the upright, each as an impulse a radius from the middle;
    and what a ball's weight took."""
    return ContactFollower(self).throughMeeting(one, other, finest,
                                                True)[3]

  def metWorksOf(self, one: Tensor, other: Tensor,
                 finest: float = FINEST) -> Tensor:
    """The 'metWorksOf' method returns the work done on the balls
    'one' and 'other' together on their way through a meeting
    ('parted'), two along the last axis, in joules: by their push on
    each other, and by their friction on the slip between them. Of
    balls told with their heights one more follows, by the slate's push
    under the two."""
    return ContactFollower(self).throughMeeting(one, other, finest,
                                                True)[4]

  def collided(self, one: Tensor, other: Tensor,
               finest: float = FINEST) -> tuple[Tensor, Tensor]:
    """The 'collided' method returns the balls 'one' and 'other' on
    the table, taken as just touching, as they part again ('parted'),
    where they lie; two not closing are left as they are."""
    gap = other[..., 0:2] - one[..., 0:2]
    apart = lengthOf(gap)
    nx, ny = gap[..., 0] / apart, gap[..., 1] / apart
    first, second = self.parted(seenAlong(one[..., 2:], nx, ny),
                                seenAlong(other[..., 2:], nx, ny), finest)
    return backFrom(one, first, nx, ny), backFrom(other, second, nx, ny)

  def landed(self, balls: Tensor, fine: float = FINE) -> Tensor:
    """The 'landed' method returns 'balls' on the table, told with
    their heights and coming down on the cloth just under them, as they
    leave it again, or as they come to lie on it: played through the
    landing 'fine' seconds at a time, the slate pushing them and the
    cloth rubbing them as hard. A ball not coming down is left as it
    is; one that is still in the air on its way down raises: 'played'
    brings it to the cloth."""
    return ContactFollower(self).throughLanding(balls, fine)[0]

  def landImpulsesOf(self, balls: Tensor, fine: float = FINE) -> Tensor:
    """The 'landImpulsesOf' method returns what 'balls' take on their
    way through a landing ('landed'), three impulses along the last
    axis, in N s: the slate's push, and the cloth's friction across the
    table and along it."""
    return ContactFollower(self).throughLanding(balls, fine)[1]

  def landWorksOf(self, balls: Tensor, fine: float = FINE) -> Tensor:
    """The 'landWorksOf' method returns the work done on 'balls' on
    their way through a landing ('landed'), two along the last axis, in
    joules: by the slate's push, and by the cloth's friction on the
    slip under the ball."""
    return ContactFollower(self).throughLanding(balls, fine)[2]

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  A TABLE PLAYED # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def played(self, balls: Tensor, seconds: float, step: float = STEP,
             fine: float = FINE, finest: float = FINEST,
             watched: Callable = None) -> Tensor:
    """The 'played' method returns the tables 'balls' played forward
    'seconds', each a step of time after a step of time: 'step'
    seconds while nothing is about to happen on it; 'fine' seconds while
    one of its balls may touch a cushion within a step or is in one, is
    landing or on the slate's spring, or two may meet within a step;
    'finest' seconds while two of its balls are together or may be
    within a fine step; and less where a ball touches a cushion, the
    cloth or another ball within that, so that the step ends just
    before. Every ball's place, speed and spin go from one step into the
    next, and with its place what rounding took from it, which the end
    of the play drops; so does the time left with what rounding took from
    that, or a long play at the finest steps would never end. 'watched',
    where it is handed, is shown the tables before and after every step,
    each table with its own clock, and tells which of them are over: those
    are played no further. A ball deeper under the bed than the cloth gives
    raises, and so does one told by a number that is none, handed or come
    of the play."""
    width, height = balls.shape[-1], heightOf(balls, BALL)
    if not bool(torch.isfinite(balls).all()):
      raise ValueError('a ball to play is told by a number that is none')
    if height is not None and bool((height < -SUNK).any()):
      raise ValueError('a ball lies %.4f m under where it lies at rest'
                       % -float(height.detach().min()))
    balls = _laidOff(balls)
    balls = balls if width > BALL else self._pressedIn(balls)
    owed = torch.zeros_like(balls[..., 0:2])
    left = torch.full_like(balls[..., 0, 0], seconds)
    behind = torch.zeros_like(left)
    while bool((left > _DONE).any()):
      before = _narrowed(balls)
      span = self._spanOf(before, owed, step, fine, finest)
      span = torch.where(left > _DONE, torch.minimum(span, left),
                         torch.zeros_like(left))
      balls, owed = self._stepped(before, owed, span)
      left, behind = _movedOn(left, -span, behind)
      if watched is not None:
        left = torch.where(watched(before, balls), 0.0, left)
    if not bool(torch.isfinite(balls).all()):
      raise ArithmeticError('a ball lost a number as the table was played')
    return balls[..., :width] if width == BALL else widened(balls, BALL)

  def _pressedIn(self, balls: Tensor) -> Tensor:
    """Returns 'balls', told without heights, as they are where none is in
    a cushion that presses it by more than the slate holds it under
    ('SlateLaw.holds'); else with heights, such a ball as deep in the cloth
    as what presses it would press the slate's spring in time. Nobody told
    how deep it is, and at the bed's own height the slate would not bear it:
    so a play cut short with a ball in a cushion, and its height dropped,
    goes on nearly as it would have."""
    depth = -roomOf(balls, offAny(balls))
    if not bool((depth > 0.0).any()):
      return balls
    nx, ny = nosesOf(balls)
    load = 1.0 + (self.cushion.loadOf(self.cushion.forces(seenAlong(
      balls[..., 2:].expand(*depth.shape, BALL - 2), nx, ny), depth)) - 1.0
                  ).sum(0)
    if bool(self.slate.holds(load).all()):
      return balls
    deep = torch.where(load > 2.0, (1.0 - load) * self.slate.sink, 0.0)
    return torch.cat((balls, deep.unsqueeze(-1), torch.zeros_like(
      balls[..., 0:1])), -1)

  def _spanOf(self, balls: Tensor, owed: Tensor, step: float, fine: float,
              finest: float) -> Tensor:
    """Returns how long a step each table is played next, its balls'
    places told with what rounding 'owed' them: 'finest' where two of its
    balls are together or may be within 'fine' seconds; else 'fine' where
    a ball is on the slate's spring or lands now, one is in a cushion or
    may touch one within 'step' seconds, or two may meet within 'step'
    seconds; else 'step'. What may touch within a time is what is no
    further apart than the two close in it at their speeds and than they
    may be pulled together in it ('_pullOf'), a ball in a cushion pushed
    by the cushion's springs as well. And no step goes past the first
    touch foreseen in it, on the slate, at a cushion or between two
    balls, the balls going straight on and falling: it ends just
    before."""
    balls, owed = balls.detach(), owed.detach()
    off, pull = offAny(balls), self._pullOf(balls)
    room = roomOf(balls, off, owed)
    lands, touch = landingAhead(balls, self.slate.sink, step)
    soon, brief, first = cushionsAhead(balls, room, pull, step, fine)
    soon, touch = soon | lands, torch.minimum(touch, first)
    span = torch.full_like(touch, step)
    if balls.shape[-2] == 1:
      return torch.minimum(torch.where(soon, brief, span), touch)
    pull = pull + self.cushion.mostOf(-room.amin(0)) / MASS
    meets, now, first = ballsAhead(balls, owed, off, pull, step, fine)
    span = torch.where(soon | meets, brief, span)
    return torch.minimum(torch.where(now, finest, span),
                         torch.minimum(touch, first))

  def _pullOf(self, balls: Tensor) -> Tensor:
    """Returns how hard each of 'balls' may be pulled along where nothing
    but the cloth and its weight act on it, in m/s a second: not at all
    where it rolls, turns in place or lies still, however it spins; as
    hard as the cloth ever grips where the ball slips over it, under the
    ball's weight or, on the slate's spring, under what the slate may
    come to push; and one in the air falls."""
    slips = torch.hypot(balls[..., 2] - RADIUS * balls[..., 5],
                        balls[..., 3] + RADIUS * balls[..., 4]) > _SLIPS
    grip = ClothLaw.GRIP * ClothLaw.GRIP_SPAN
    pull = torch.where(slips, grip * GRAVITY, 0.0)
    height = heightOf(balls, BALL)
    if height is None:
      return pull
    turn, rising = self.slate.turn, balls[..., 8]
    sprung = slips & (height < self.slate.sink)
    pull = pull + torch.where(sprung, grip * turn * torch.hypot(
      rising, turn * height), 0.0)
    return torch.where((height != 0.0) | (rising != 0.0), pull + GRAVITY,
                       pull)

  def _stepped(self, balls: Tensor, owed: Tensor,
               span: Tensor) -> tuple[Tensor, Tensor]:
    """Returns the tables 'balls' each its own 'span' seconds on, and
    what rounding owes their places then, 'owed' being what it owed them
    before: the cushions' forces on the balls pressing into them and the
    forces between balls pressed together, all reckoned from the balls as
    the step begins, change speed and spin, each ball by the sum of what
    acts on it; the slate bears what presses each ball down, holds it, lets
    it go or takes it on its spring, and the cloth rubs it as hard as the
    slate pushes; and every ball moves on at the mean of its speed as the
    step begins and as it ends. A ball off the table takes no part. Balls
    handed without heights come back without them unless the slate no longer
    holds one ('SlateLaw.holds')."""
    began, each = balls, span.unsqueeze(-1)
    height, off = heightOf(balls, BALL), offAny(balls)
    change = torch.zeros_like(balls[..., 2:])
    load = torch.zeros_like(balls[..., 0])
    depth = -roomOf(balls, off, owed)
    if bool((depth > -_AT_HAND).any()):
      nx, ny = nosesOf(balls)
      kick, forces = self.kickOf(seenAlong(balls[..., 2:].expand(
        len(CUSHIONS), *change.shape), nx, ny), depth, each)
      change = change + turnedBack(kick, nx, ny).sum(0)
      load = load + (self.cushion.loadOf(forces, height) - 1.0).sum(0)
    if balls.shape[-2] > 1:
      i, j = pairsOf(balls)
      gap = gapOf(balls, i, j, owed)
      overlap = overlapOf(gap, off, i, j)
      if bool((overlap > -_AT_HAND).any()):
        (nx, ny), lean = between(gap)
        one, other, forces = self.kicksOf(
          seenAlong(balls[..., i, 2:], nx, ny),
          seenAlong(balls[..., j, 2:], nx, ny), overlap, each, lean)
        down, lifted = self.collision.loadsOf(forces, lean)
        #  What the other balls do to each is summed by itself first: of
        #  three balls the sum is then the same to the last digit
        #  whichever is named first.
        change = change + toEach(balls, i, j, turnedBack(one, nx, ny),
                                 turnedBack(other, nx, ny))
        load = load + toEach(balls, i, j, (down - 1.0).unsqueeze(-1),
                             (lifted - 1.0).unsqueeze(-1)).squeeze(-1)
    load = 1.0 + load
    balls = torch.cat((balls[..., 0:2], balls[..., 2:] + change), -1)
    if height is None and not bool(self.slate.holds(load).all()):
      balls, began = widened(balls, BALL), widened(began, BALL)
    borne = self.borne(balls, load, each)[0]
    place, owes = _movedOn(
      balls[..., 0:2], _meanOf(began, borne) * each.unsqueeze(-1), owed)
    moved = self.walls.kept(torch.cat((place, borne[..., 2:]), -1), off)
    #  Only a ball that is lifted gets past a cushion's wall.
    moved = moved if heightOf(moved, BALL) is None else _laidOff(moved)
    live = (span > 0.0).unsqueeze(-1).unsqueeze(-1)
    return torch.where(live, moved, began), torch.where(live, owes, owed)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  WHAT A STEP DOES # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def borne(self, balls: Tensor, load: Tensor,
            seconds: float | Tensor) -> tuple[Tensor, Tensor, Tensor]:
    """The 'borne' method returns 'balls' 'seconds' later as the slate and
    the cloth leave them, their places on the bed untouched, their heights
    moved on; how hard the slate pushed each, as a multiple of its weight;
    and the work of that push. 'load' is what there is for it to bear
    ('SlateLaw.carried'). Balls told without heights lie on the bed, and
    the slate bears the load."""
    if heightOf(balls, BALL) is None:
      return (self.cloth.rubbed(balls, seconds, load), load,
              torch.zeros_like(load))
    push, height, rising, work = self.slate.carried(
      balls[..., 7], balls[..., 8], load, seconds)
    rubbed = self.cloth.rubbed(balls[..., 0:7], seconds, push)
    return torch.cat((rubbed, height.unsqueeze(-1), rising.unsqueeze(-1)),
                     -1), push, work

  def kicksOf(self, one: Tensor, other: Tensor, overlap: Tensor,
              seconds: float | Tensor, lean: tuple = None) -> tuple:
    """The 'kicksOf' method returns what 'seconds' of the forces between
    the balls 'one' and 'other', seen along the level line under that of
    their middles and 'overlap' into each other as the seconds begin,
    change of the speed and the spin of the first and of the second, each
    touched where the balls touch; and those forces on the second ball
    ('CollisionLaw.forces'), as the overlap has them half-way ('halfWay').
    What one gets of speed the other loses; both are turned the same way, as
    two gears; two that do not touch get nothing. 'lean' is how the line of
    the middles leans up from the first to the second, a sine and a
    cosine; none, it is level. What the forces do up and down is the
    slate's to answer ('CollisionLaw.loadsOf')."""
    a, b = tilted(one, lean), tilted(other, lean)
    forces = self.collision.forces(a, b, halfWay(
      overlap, a[..., 1] - b[..., 1], seconds))
    across, push, up = forces.unbind(-1)
    reach = RADIUS / INERTIA
    nothing = torch.zeros_like(up)
    level, upright, askew = push, reach * across, nothing
    if lean is not None:
      sine, cosine = lean
      level = cosine * push - sine * up
      upright, askew = upright * cosine, -upright * sine
    tail = [nothing] * (one.shape[-1] - SEEN)
    turn = torch.stack((nothing, nothing, -reach * up, askew, upright,
                        *tail), -1) * _last(seconds)
    move = torch.stack((across, level, nothing, nothing, nothing, *tail),
                       -1) / MASS * _last(seconds)
    return turn - move, turn + move, forces

  def kickOf(self, seen: Tensor, depth: Tensor,
             seconds: float | Tensor) -> tuple[Tensor, Tensor]:
    """The 'kickOf' method returns what 'seconds' of a cushion's forces
    change of the speed and the spin of balls 'seen' from it that are
    'depth' in it as they begin, each touched where it touches a rigid
    sphere; and those forces ('CushionLaw.forces'), as the depth has them
    half-way ('halfWay'). A ball not in the cushion gets nothing. What the
    forces do up and down is the slate's to answer
    ('CushionLaw.loadOf')."""
    height = heightOf(seen, SEEN)
    sine, cosine, tangent, _ = lineOf(height)
    into = -seen[..., 1]
    into = into if height is None else tangent * seen[..., 6] + into
    forces = self.cushion.forces(seen, halfWay(depth, into, seconds))
    push, up, along = forces.unbind(-1)
    nothing = torch.zeros_like(up)
    reach = RADIUS / INERTIA
    return torch.stack((
      along / MASS * seconds,
      (push + sine * up) / MASS * seconds,
      -reach * up * seconds,
      reach * sine * along * seconds,
      reach * cosine * along * seconds,
      *[nothing] * (seen.shape[-1] - SEEN)), -1), forces


def _last(seconds: float | Tensor) -> float | Tensor:
  """Returns 'seconds' ready to multiply numbers along a last axis: a
  time to each table gets that axis."""
  return seconds.unsqueeze(-1) if torch.is_tensor(seconds) else seconds


def _narrowed(balls: Tensor) -> Tensor:
  """Returns 'balls' without their heights and speeds up where every
  one of them lies on the bed, and as they are otherwise."""
  if heightOf(balls, BALL) is None or bool((balls[..., 7:9] != 0.0).any()):
    return balls
  return balls[..., 0:7]


def _movedOn(place: Tensor, way: Tensor, owed: Tensor) -> tuple:
  """Returns 'place' moved on by 'way' and by what rounding 'owed' it,
  and what rounding owes it now."""
  way = way + owed
  after = place + way
  return after, way - (after - place)


def _meanOf(balls: Tensor, after: Tensor) -> Tensor:
  """Returns the mean of the speeds along the table 'balls' have as a
  step begins and as they are 'after' it."""
  return 0.5 * (balls[..., 2:4] + after[..., 2:4])


def _laidOff(balls: Tensor) -> Tensor:
  """Returns 'balls', those off the table ('offOf') lying still where
  they are, without speed, spin or height."""
  off = offAny(balls)
  if off is None:
    return balls
  still = torch.cat((balls[..., 0:2], torch.zeros_like(balls[..., 2:])), -1)
  return torch.where(off.unsqueeze(-1), still, balls)
