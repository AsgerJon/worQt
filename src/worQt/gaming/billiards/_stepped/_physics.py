"""
The table stepped through time, compiled: the research's 'Physics',
function for function: what the cushions, the other balls and the cloth
do to the balls in one step, how long a step is, and the walls behind
the contacts. '_play' plays tables on by it.

The balls of a table are an array of 'TableBall'; a law's two balls or
one are 'SeenBall'. A ball lying wholly still is passed by, as the
cloth leaves it still anyway; and two going nowhere against each other,
or one against a cushion, pressed so lightly that the cloth holds them
('holds', '_play'), neither push nor rub nor ask for shorter steps,
spinning in place or not: with 'holds' nought this is the research's
table and nothing else.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from . import _cloth_law as clothLaw
from . import _collision_law as collisionLaw
from . import _cushion_law as cushionLaw
from ._cloth_law import ClothLaw
from ._collision_law import CollisionLaw
from ._cushion_law import CushionLaw
from ._measures import TableMeasures, cushionOf
from ._parts import SeenBall, TableBall, lengthOf, real

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})

#  How many times the balls' places are put right in a step at the
#  most, and how little overlap is left alone, in metres.
PASSES = 16
AMISS = 1e-6


@wp.struct
class Physics:
  """The table's laws and the measures it takes as given; and 'holds',
  the push on a ball lying still, in newtons, the cloth holds it
  against."""
  cloth: ClothLaw
  cushion: CushionLaw
  collision: CollisionLaw
  given: TableMeasures
  holds: real


@wp.func
def lies(ball: TableBall) -> bool:
  """Whether 'ball' lies wholly still: no speed and no spin at all."""
  if ball[2] != real(0.0) or ball[3] != real(0.0):
    return False
  return (ball[4] == real(0.0) and ball[5] == real(0.0)
          and ball[6] == real(0.0))


@wp.func
def sits(ball: TableBall) -> bool:
  """Whether 'ball' goes nowhere: no speed and no roll, whether it lies
  still or spins in place. What it rubs against, spinning, it rubs with
  less than that pushes it, so what the cloth holds it against by its
  push it holds it against altogether."""
  if ball[2] != real(0.0) or ball[3] != real(0.0):
    return False
  return ball[4] == real(0.0) and ball[5] == real(0.0)


@wp.func
def depthIn(given: TableMeasures, cushion: wp.vec3d,
            ball: TableBall) -> real:
  """How deep 'ball' is in 'cushion' ('cushionOf'), below nought off
  it."""
  return given.REACH - (ball[0] * cushion[0] + ball[1] * cushion[1]
                        - cushion[2])


@wp.func
def overlapOf(given: TableMeasures, one: TableBall,
              other: TableBall) -> real:
  """How far two balls are into each other, below nought apart."""
  return real(2.0) * given.RADIUS - lengthOf(other[0] - one[0],
                                             other[1] - one[1])


@wp.func
def clearOf(given: TableMeasures, one: TableBall,
            other: TableBall) -> bool:
  """Whether two balls are plainly apart, told without a root: a hair
  more than two radii, middle to middle. Two that are not may still not
  touch: that is 'overlapOf's to say."""
  gapX = other[0] - one[0]
  gapY = other[1] - one[1]
  return gapX * gapX + gapY * gapY > given.RADIUS * given.RADIUS * (
    real(4.0001))


@wp.func
def heldOff(physics: Physics, numbers: wp.array(dtype=real),
            hidden: wp.array(dtype=real), depth: real) -> bool:
  """Whether the cloth holds a ball that 'sits' 'depth' in a cushion
  against the cushion's spring."""
  return cushionLaw.stiffnessOf(physics.cushion, physics.given, numbers,
                                hidden, depth) * depth <= physics.holds


@wp.func
def heldApart(physics: Physics, numbers: wp.array(dtype=real),
              hidden: wp.array(dtype=real), overlap: real) -> bool:
  """Whether the cloth holds two balls that sit ('sits') 'overlap' into
  each other against the spring between them."""
  return collisionLaw.stiffnessOf(physics.collision, physics.given,
                                  numbers, hidden,
                                  overlap) * overlap <= physics.holds


@wp.func
def _seenAlong(ball: TableBall, nx: real, ny: real) -> SeenBall:
  """'ball' as a law sees it along the unit line 'nx', 'ny': (vt, vn,
  wt, wn, wz), 'n' along the line and 't' across it."""
  tx = ny
  ty = -nx
  return SeenBall(ball[2] * tx + ball[3] * ty, ball[2] * nx + ball[3] * ny,
                  ball[4] * tx + ball[5] * ty, ball[4] * nx + ball[5] * ny,
                  ball[6])


@wp.func
def _backFrom(ball: TableBall, seen: SeenBall, nx: real,
              ny: real) -> TableBall:
  """'ball' with the speed and spin 'seen' along the unit line 'nx',
  'ny' ('_seenAlong'), where it lies."""
  tx = ny
  ty = -nx
  return TableBall(ball[0], ball[1], seen[0] * tx + seen[1] * nx,
                   seen[0] * ty + seen[1] * ny, seen[2] * tx + seen[3] * nx,
                   seen[2] * ty + seen[3] * ny, seen[4])


@wp.func
def _kicked(given: TableMeasures, seen: SeenBall, forces: wp.vec3d,
            seconds: real) -> SeenBall:
  """The ball 'seen' from a cushion after the 'forces' of it have acted
  on it 'seconds', each where it touches a rigid sphere."""
  push = forces[0]
  up = forces[1]
  along = forces[2]
  reach = given.RADIUS / given.INERTIA
  return SeenBall(
    seen[0] + along / given.MASS * seconds,
    seen[1] + (push + given.SINE * up) / given.MASS * seconds,
    seen[2] - reach * up * seconds,
    seen[3] + reach * given.SINE * along * seconds,
    seen[4] + reach * given.COSINE * along * seconds)


@wp.func
def _pushedApart(given: TableMeasures, forces: wp.vec3d, way: real,
                 seen: SeenBall, seconds: real) -> SeenBall:
  """A ball 'seen' along the line of two balls' middles after the
  'forces' on the second of them ('forces') have acted 'seconds', each
  where the balls touch: the second for a 'way' of one, the first,
  which feels the opposite, for one below nought. Both are turned the
  same way, as two gears."""
  reach = given.RADIUS / given.INERTIA
  return SeenBall(seen[0] + way * (forces[0] / given.MASS * seconds),
                  seen[1] + way * (forces[1] / given.MASS * seconds),
                  seen[2] + -reach * forces[2] * seconds, seen[3],
                  seen[4] + reach * forces[0] * seconds)


@wp.func
def _meeting(given: TableMeasures, one: TableBall, other: TableBall,
             most: real) -> real:
  """When two balls moving on at their speeds would have their middles
  two radii apart, if they are closing and it is within 'most' seconds
  from now; else a time below nought. HERE THE KERNEL DOES NOT FOLLOW:
  two closing slower than a millionth of a metre a second do not meet
  within a step, and are not said to. The research divides by a square
  kept from nought, so for them its time comes out too short, and two
  balls rolling side by side, or one spinning in place beside one lying
  still, a rounding error between their speeds, are played in the
  finest steps till one of them stops, a million and more."""
  gapX = other[0] - one[0]
  gapY = other[1] - one[1]
  closingX = other[2] - one[2]
  closingY = other[3] - one[3]
  square = closingX * closingX + closingY * closingY
  cross = gapX * closingX + gapY * closingY
  if cross >= real(0.0) or square < real(1e-12):
    return real(-1.0)
  room = gapX * gapX + gapY * gapY - real(4.0) * given.RADIUS * (
    given.RADIUS)
  under = cross * cross - square * room
  if under < real(0.0):
    return real(-1.0)
  when = wp.max((-cross - wp.sqrt(under)) / square, real(0.0))
  if when > most:
    return real(-1.0)
  return when


@wp.func
def _spanOf(physics: Physics, numbers: wp.array(dtype=real),
            hidden: wp.array(dtype=real),
            balls: wp.array(dtype=TableBall)) -> real:
  """How long the next step of a table is ('Physics.played'): 'STEP'
  while nothing is about to happen on it; 'FINE' while one of its balls
  is within a step of touching a cushion or is in one, or two are
  within a step of meeting; 'FINEST' while two are together or within a
  fine step of meeting."""
  given = physics.given
  count = balls.shape[0]
  soon = int(0)
  for i in range(count):
    for j in range(i + 1, count):
      if not clearOf(given, balls[i], balls[j]):
        overlap = overlapOf(given, balls[i], balls[j])
        if overlap > real(0.0):
          if not (sits(balls[i]) and sits(balls[j])
                  and heldApart(physics, numbers, hidden, overlap)):
            return given.FINEST
      when = _meeting(given, balls[i], balls[j], given.STEP)
      if when >= real(0.0):
        if when <= given.FINE:
          return given.FINEST
        soon = 1
  if soon != 0:
    return given.FINE
  for k in range(count):
    ball = balls[k]
    for side in range(4):
      cushion = cushionOf(given, side)
      depth = depthIn(given, cushion, ball)
      into = -(ball[2] * cushion[0] + ball[3] * cushion[1])
      if -depth < wp.max(into, real(0.0)) * given.STEP:
        if not (sits(ball) and heldOff(physics, numbers, hidden, depth)):
          return given.FINE
  return given.STEP


@wp.func
def _stepped(physics: Physics, numbers: wp.array(dtype=real),
             hidden: wp.array(dtype=real), balls: wp.array(dtype=TableBall),
             span: real, after: wp.array(dtype=TableBall),
             loads: wp.array(dtype=real)):
  """Writes to 'after' the table 'balls' 'span' seconds on: the
  cushions' forces on the balls pressing into them and the forces
  between balls pressed together, as they are at the step's beginning,
  change speed and spin; the cloth rubs every ball under its weight and
  what presses it down or lifts it ('loads', room for that); and every
  ball moves on at its speed."""
  given = physics.given
  count = balls.shape[0]
  for k in range(count):
    ball = balls[k]
    load = real(1.0)
    for side in range(4):
      cushion = cushionOf(given, side)
      depth = depthIn(given, cushion, ball)
      if depth <= real(0.0):
        continue
      if sits(ball) and heldOff(physics, numbers, hidden, depth):
        continue
      seen = _seenAlong(ball, cushion[0], cushion[1])
      pushes = cushionLaw.forces(physics.cushion, given, numbers, hidden,
                                 seen, depth)
      ball = _backFrom(ball, _kicked(given, seen, pushes, span),
                       cushion[0], cushion[1])
      load = load + cushionLaw.loadOf(given, pushes) - real(1.0)
    after[k] = ball
    loads[k] = load
  for i in range(count):
    for j in range(i + 1, count):
      if clearOf(given, balls[i], balls[j]):
        continue
      gapX = balls[j][0] - balls[i][0]
      gapY = balls[j][1] - balls[i][1]
      apart = lengthOf(gapX, gapY)
      overlap = real(2.0) * given.RADIUS - apart
      if overlap <= real(0.0):
        continue
      if sits(after[i]) and sits(after[j]) and heldApart(
          physics, numbers, hidden, overlap):
        continue
      nx = gapX / apart
      ny = gapY / apart
      one = _seenAlong(after[i], nx, ny)
      other = _seenAlong(after[j], nx, ny)
      pushes = collisionLaw.forces(physics.collision, given, numbers,
                                   hidden, one, other, overlap)
      after[i] = _backFrom(after[i], _pushedApart(given, pushes, real(-1.0),
                                                  one, span), nx, ny)
      after[j] = _backFrom(after[j], _pushedApart(given, pushes, real(1.0),
                                                  other, span), nx, ny)
      pressed = collisionLaw.loadsOf(given, pushes)
      loads[i] = loads[i] + pressed[0] - real(1.0)
      loads[j] = loads[j] + pressed[1] - real(1.0)
  for k in range(count):
    if lies(after[k]):
      continue
    ball = clothLaw.rubbed(physics.cloth, given, numbers, hidden, after[k],
                           span, wp.max(loads[k], real(0.0)))
    ball[0] = ball[0] + ball[2] * span
    ball[1] = ball[1] + ball[3] * span
    after[k] = ball
  _keptRight(given, after)


@wp.func
def _overlap(given: TableMeasures, balls: wp.array(dtype=TableBall)
             ) -> real:
  """How much nearer than balls may come, 'CLOSEST' short of two radii,
  any two of 'balls' are at the most, in metres; below nought where
  none are."""
  count = balls.shape[0]
  worst = real(-1.0)
  for i in range(count):
    for j in range(i + 1, count):
      if not clearOf(given, balls[i], balls[j]):
        worst = wp.max(worst, overlapOf(given, balls[i], balls[j])
                       - given.CLOSEST)
  return worst


@wp.func
def _keptInside(given: TableMeasures, balls: wp.array(dtype=TableBall)):
  """Leaves none of 'balls' sunk into a cushion deeper than 'DEEPEST'
  past the place where it first touches the nose: one found deeper is
  put there."""
  least = given.REACH - given.DEEPEST
  for k in range(balls.shape[0]):
    ball = balls[k]
    ball[0] = wp.clamp(ball[0], least, given.WIDTH - least)
    ball[1] = wp.clamp(ball[1], least, given.LENGTH - least)
    balls[k] = ball


@wp.func
def _keptApart(given: TableMeasures, balls: wp.array(dtype=TableBall)):
  """Leaves no two of 'balls' nearer than balls may come, 'CLOSEST'
  short of two radii: two found nearer are moved apart along the line
  of their middles, each as far."""
  count = balls.shape[0]
  for i in range(count):
    for j in range(i + 1, count):
      one = balls[i]
      other = balls[j]
      if clearOf(given, one, other):
        continue
      gapX = other[0] - one[0]
      gapY = other[1] - one[1]
      apart = lengthOf(gapX, gapY)
      short = (real(2.0) * given.RADIUS - given.CLOSEST - apart) * (
        real(0.5))
      if short <= real(0.0):
        continue
      share = short / apart
      one[0] = one[0] - gapX * share
      one[1] = one[1] - gapY * share
      other[0] = other[0] + gapX * share
      other[1] = other[1] + gapY * share
      balls[i] = one
      balls[j] = other


@wp.func
def _keptRight(given: TableMeasures, balls: wp.array(dtype=TableBall)):
  """Leaves no two of 'balls' nearer than balls may come and none sunk
  too deep in a cushion: both put right again and again, at most
  'PASSES' times, until less than 'AMISS' is left."""
  for _ in range(PASSES):
    _keptApart(given, balls)
    _keptInside(given, balls)
    if _overlap(given, balls) < real(AMISS):
      break
