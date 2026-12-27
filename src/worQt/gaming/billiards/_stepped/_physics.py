"""
The table stepped through time, compiled: the research's 'Physics',
function for function: how long a step is, what the cushions, the other
balls, the slate and the cloth do to the balls in one, and where rounding
leaves them. '_play' plays tables on by it.

The balls of a table are an array of 'TableBall', each with its height; a
law's two balls or one are 'SeenBall'. Where the research handles all the
balls of many tables at once, here each ball and each two are gone
through one by one, and what cannot matter is passed by: two balls too
far apart to meet within the step, a ball wholly still, the height of one
that lies on the bed.

ONE THING THE KERNEL ADDS: the balls the cloth holds, 'held' ('settled',
'_play', says which). Such a ball goes nowhere, spinning in place or not,
and what pushes it all together is less than the cloth holds a ball
against, so it stays where it is, and two of them, or one and a cushion,
neither push nor rub each other nor ask for shorter steps. In the research
such balls creep out of each other's reach, the slower the shorter the
steps, and in the finest ones for seconds. As long as none of the 'held' is
pushed at all this is the research's table and nothing else.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from . import _cloth_law as clothLaw
from . import _collision_law as collisionLaw
from . import _cushion_law as cushionLaw
from . import _slate_law as slateLaw
from ._cloth_law import ClothLaw
from ._collision_law import CollisionLaw
from ._cushion_law import CushionLaw
from ._geometry import NEVER, between, fromNose, gapOf, overlapOf
from ._geometry import seenAlong, turnedBack, within
from ._heights import NoseLine, flies, lineOf, offOf, tilted
from ._lookahead import ballsAhead, cushionsAhead, halfWay, landingAhead
from ._measures import TableMeasures, cushionOf
from ._parts import BallChange, TableBall, real
from ._slate_law import SlateLaw
from ._table_walls import kept

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})

#  A ball this near a cushion or another ball, in metres, may touch it now
#  at any speed a ball has; and the slip under a ball below which the cloth
#  does not pull it, in m/s. The research's own numbers both.
AT_HAND = 1e-5
SLIPS = 1e-4


@wp.struct
class Physics:
  """The table's laws and the measures it takes as given."""
  cloth: ClothLaw
  cushion: CushionLaw
  collision: CollisionLaw
  slate: SlateLaw
  given: TableMeasures


@wp.struct
class Kick:
  """What a step of a cushion's forces does to a ball: the 'change' of its
  speed and spin, along the table, and the 'load' the slate would have to
  bear ('CushionLaw.loadOf')."""
  change: BallChange
  load: real


@wp.func
def lies(ball: TableBall) -> bool:
  """Whether 'ball' lies wholly still on the bed: no speed and no spin at
  all."""
  if ball[2] != real(0.0) or ball[3] != real(0.0) or flies(ball):
    return False
  return (ball[4] == real(0.0) and ball[5] == real(0.0)
          and ball[6] == real(0.0))


@wp.func
def among(balls: int, k: int) -> bool:
  """Whether ball 'k' is one of 'balls', a bit to each."""
  return (balls >> k) & 1 == 1


#  ----- how long a step is ------------------------------------------------

@wp.func
def _spanOf(physics: Physics, balls: wp.array(dtype=TableBall),
            owed: wp.array(dtype=wp.vec2d), held: int,
            pulls: wp.array(dtype=real)) -> real:
  """How long the next step of a table is ('Physics.played'): 'FINEST'
  where two of its balls are together or may be within a fine step; else a
  fine one where a ball is on the slate's spring or lands now, one is in a
  cushion or may touch one within a step, or two may meet within a step;
  else 'STEP'; and never past the first touch foreseen in it. Nothing
  comes of the balls 'held' among themselves. 'pulls' is room to reckon
  in."""
  given = physics.given
  count = balls.shape[0]
  touch = given.STEP
  brief = real(NEVER)
  others = int(count)
  soon = int(0)
  now = int(0)
  for k in range(count):
    ball = balls[k]
    pulls[k] = real(0.0)
    if among(held, k) or offOf(given, ball):
      continue
    room = -_depthOf(given, lineOf(given, ball[7]), ball, owed[k])
    pull = _pullOf(physics, ball)
    pulls[k] = pull
    #  As far as the ball may come nearer in a step and a hair more: any
    #  further from the cushions, on the bed, nothing is coming.
    if not flies(ball) and room > (
        wp.abs(ball[2]) + wp.abs(ball[3]) + pull * given.STEP) * (
          real(1.001) * given.STEP):
      continue
    seen = landingAhead(given, physics.slate.sink, ball)
    soon = soon | seen.soon
    touch = wp.min(touch, seen.touch)
    seen = cushionsAhead(given, ball, owed[k], pull)
    soon = soon | seen.soon
    #  A ball a little over the bed in a cushion may ask for a fine step a
    #  hair longer than 'FINE': it gets it where no other ball is.
    brief = wp.min(brief, seen.brief)
    others = others - 1
    touch = wp.min(touch, seen.touch)
    pulls[k] = pull + cushionLaw.mostOf(physics.cushion, given, -room) / (
      given.MASS)
  for i in range(count):
    for j in range(i + 1, count):
      if among(held, i) and among(held, j):
        continue
      one = balls[i]
      other = balls[j]
      gap = gapOf(one, other, owed[i], owed[j])
      drawn = pulls[i] + pulls[j]
      #  As far as the two may come nearer in a step and a hair more: any
      #  further apart, nothing is coming.
      far = (wp.abs(other[2] - one[2]) + wp.abs(other[3] - one[3])
             + wp.abs(other[8] - one[8]) + drawn * given.STEP) * (
        real(1.001) * given.STEP)
      if not within(given, gap, far):
        continue
      if offOf(given, one) or offOf(given, other):
        continue
      seen = ballsAhead(given, gap, one, other, drawn)
      soon = soon | seen.soon
      now = now | seen.now
      touch = wp.min(touch, seen.touch)
  if others > 0:
    brief = wp.min(brief, given.FINE)
  span = given.STEP
  if soon != 0:
    span = brief
  if now != 0:
    span = given.FINEST
  return wp.min(span, touch)


@wp.func
def _depthOf(given: TableMeasures, line: NoseLine, ball: TableBall,
             owed: wp.vec2d) -> real:
  """How deep 'ball' is in the cushion it is the deepest in, or the
  nearest to, 'line' the line to it; below nought off them all."""
  room = wp.min(wp.min(fromNose(given, 0, ball, owed),
                       fromNose(given, 1, ball, owed)),
                wp.min(fromNose(given, 2, ball, owed),
                       fromNose(given, 3, ball, owed)))
  return line.reach - given.HAIR - room


@wp.func
def _pullOf(physics: Physics, ball: TableBall) -> real:
  """How hard 'ball' may be pulled along where nothing but the cloth and
  its weight act on it, in m/s a second: not at all where it rolls, turns
  in place or lies still; as hard as the cloth ever grips where it slips
  over the cloth, under its weight or, on the slate's spring, under what
  the slate may come to push; and one in the air falls."""
  given = physics.given
  slate = physics.slate
  slipX = ball[2] - given.RADIUS * ball[5]
  slipY = ball[3] + given.RADIUS * ball[4]
  slips = slipX * slipX + slipY * slipY > real(SLIPS) * real(SLIPS)
  grip = physics.cloth.GRIP * physics.cloth.GRIP_SPAN
  pull = real(0.0)
  if slips:
    pull = grip * given.GRAVITY
  if not flies(ball):
    return pull
  if slips and ball[7] < slate.sink:
    swing = slate.turn * ball[7]
    pull = pull + grip * slate.turn * wp.sqrt(ball[8] * ball[8]
                                              + swing * swing)
  return pull + given.GRAVITY


#  ----- a step ------------------------------------------------------------

@wp.func
def _stepped(physics: Physics, numbers: wp.array(dtype=real),
             hidden: wp.array(dtype=real), balls: wp.array(dtype=TableBall),
             owed: wp.array(dtype=wp.vec2d), held: int, span: real,
             after: wp.array(dtype=TableBall),
             owes: wp.array(dtype=wp.vec2d),
             kicks: wp.array(dtype=BallChange), loads: wp.array(dtype=real)):
  """Writes to 'after' the table 'balls' 'span' seconds on, and to 'owes'
  what rounding owes their places then, 'owed' being what it owed them
  before: the cushions' forces on the balls pressing into them and the
  forces between balls pressed together, all reckoned from the balls as
  the step begins, change speed and spin, each ball by the sum of what
  acts on it; the slate bears what presses each ball down, holds it, lets
  it go or takes it on its spring, and the cloth rubs it as hard as the
  slate pushes; and every ball moves on at the mean of its speed as the
  step begins and as it ends. A ball off the table takes no part, and one
  of those 'held' takes of all that only what turns it in place. 'kicks'
  and 'loads' are room to reckon in."""
  given = physics.given
  count = balls.shape[0]
  if span < given.STEP:
    _kicked(physics, numbers, hidden, balls, owed, held, span, kicks, loads)
  else:
    #  Where anything touches, or is about to, the step is a shorter one
    #  ('_spanOf'); and most steps of a shot are whole ones.
    for k in range(count):
      kicks[k] = BallChange()
      loads[k] = real(0.0)
  for k in range(count):
    ball = balls[k]
    after[k] = ball
    owes[k] = owed[k]
    if offOf(given, ball):
      continue
    change = kicks[k]
    load = real(1.0) + loads[k]
    if among(held, k):
      change = BallChange(real(0.0), real(0.0), real(0.0), real(0.0),
                          change[4])
      load = real(1.0)
    moved = borne(physics, numbers, hidden, _changed(ball, change), load,
                  span)
    wayX = real(0.5) * (ball[2] + moved[2]) * span + owed[k][0]
    wayY = real(0.5) * (ball[3] + moved[3]) * span + owed[k][1]
    moved[0] = ball[0] + wayX
    moved[1] = ball[1] + wayY
    after[k] = moved
    owes[k] = wp.vec2d(wayX - (moved[0] - ball[0]),
                       wayY - (moved[1] - ball[1]))
  kept(given, balls, after, kicks)
  for k in range(count):
    #  Only a ball that is lifted gets past a cushion's wall.
    if flies(after[k]):
      after[k] = _laidOff(given, after[k])


@wp.func
def _kicked(physics: Physics, numbers: wp.array(dtype=real),
            hidden: wp.array(dtype=real), balls: wp.array(dtype=TableBall),
            owed: wp.array(dtype=wp.vec2d), passed: int, span: real,
            kicks: wp.array(dtype=BallChange), loads: wp.array(dtype=real)):
  """Writes to 'kicks' what 'span' seconds of the cushions' forces on the
  balls pressing into them and of the forces between balls pressed
  together change of the speed and the spin of each of 'balls', 'owed'
  what rounding owes their places, and to 'loads' what they press each
  down with. A ball off the table takes no part; and what two of 'passed',
  a bit to a ball, do to each other, and a cushion to one of them, is not
  reckoned."""
  given = physics.given
  count = balls.shape[0]
  for k in range(count):
    kicks[k] = BallChange()
    loads[k] = real(0.0)
  for i in range(count):
    for j in range(i + 1, count):
      if among(passed, i) and among(passed, j):
        continue
      gap = gapOf(balls[i], balls[j], owed[i], owed[j])
      if not within(given, gap, real(AT_HAND)):
        continue
      if offOf(given, balls[i]) or offOf(given, balls[j]):
        continue
      kicksOf(physics, numbers, hidden, balls, i, j, gap, span, kicks,
              loads)
  for k in range(count):
    ball = balls[k]
    if among(passed, k) or offOf(given, ball):
      continue
    line = lineOf(given, ball[7])
    if _depthOf(given, line, ball, owed[k]) <= real(-AT_HAND):
      continue
    change = BallChange()
    load = real(0.0)
    for side in range(4):
      depth = line.reach - given.HAIR - fromNose(given, side, ball, owed[k])
      if depth > real(-AT_HAND):
        kick = kickOf(physics, numbers, hidden, ball, line, cushionOf(side),
                      depth, span)
        change = change + kick.change
        load = load + kick.load - real(1.0)
    #  What the other balls do to each is summed by itself first: of three
    #  balls the sum is then the same to the last digit whichever is named
    #  first.
    kicks[k] = change + kicks[k]
    loads[k] = load + loads[k]


@wp.func
def borne(physics: Physics, numbers: wp.array(dtype=real),
          hidden: wp.array(dtype=real), ball: TableBall, load: real,
          seconds: real) -> TableBall:
  """'ball' 'seconds' later as the slate and the cloth leave it, its place
  on the bed untouched, its height moved on; 'load' is what there is for
  the slate to bear ('SlateLaw.carried')."""
  if not flies(ball) and slateLaw.holds(load):
    if lies(ball):
      return ball
    return clothLaw.rubbed(physics.cloth, physics.given, numbers, hidden,
                           ball, seconds, load)
  told = slateLaw.carried(physics.slate, physics.given, ball[7], ball[8],
                          load, seconds)
  ball[7] = told[1]
  ball[8] = told[2]
  return clothLaw.rubbed(physics.cloth, physics.given, numbers, hidden,
                         ball, seconds, told[0])


@wp.func
def kicksOf(physics: Physics, numbers: wp.array(dtype=real),
            hidden: wp.array(dtype=real), balls: wp.array(dtype=TableBall),
            i: int, j: int, gap: wp.vec3d, seconds: real,
            kicks: wp.array(dtype=BallChange), loads: wp.array(dtype=real)):
  """Adds to 'kicks' what 'seconds' of the forces between the balls 'i'
  and 'j', 'gap' apart, change of the speed and the spin of either, each
  touched where the balls touch, as the overlap has the forces half-way
  ('halfWay'), and to 'loads' what they press either down with. What one
  gets of speed the other loses; both are turned the same way, as two
  gears; two that do not touch get nothing."""
  given = physics.given
  line = between(gap)
  one = tilted(seenAlong(balls[i], line.nx, line.ny), line.sine, line.cosine)
  other = tilted(seenAlong(balls[j], line.nx, line.ny), line.sine,
                 line.cosine)
  overlap = halfWay(overlapOf(given, gap), one[1] - other[1], seconds)
  if overlap <= real(0.0):
    return
  forces = collisionLaw.forces(physics.collision, given, numbers, hidden,
                               one, other, overlap)
  across = forces[0]
  push = forces[1]
  up = forces[2]
  reach = given.RADIUS / given.INERTIA
  level = line.cosine * push - line.sine * up
  upright = reach * across
  turn = turnedBack(BallChange(
    real(0.0), real(0.0), -reach * up, -upright * line.sine,
    upright * line.cosine) * seconds, line.nx, line.ny)
  move = turnedBack(BallChange(across, level, real(0.0), real(0.0),
                               real(0.0)) / given.MASS * seconds,
                    line.nx, line.ny)
  kicks[i] = kicks[i] + (turn - move)
  kicks[j] = kicks[j] + (turn + move)
  pressed = collisionLaw.loadsOf(given, forces, line.sine, line.cosine)
  loads[i] = loads[i] + (pressed[0] - real(1.0))
  loads[j] = loads[j] + (pressed[1] - real(1.0))


@wp.func
def kickOf(physics: Physics, numbers: wp.array(dtype=real),
           hidden: wp.array(dtype=real), ball: TableBall, line: NoseLine,
           way: wp.vec2d, depth: real, seconds: real) -> Kick:
  """What 'seconds' of a cushion's forces do to 'ball', 'depth' in it as
  they begin, 'way' the way square off the cushion and 'line' the line to
  it: each force touches it where it touches a rigid sphere, as the depth
  has them half-way ('halfWay'). A ball not in the cushion gets nothing."""
  given = physics.given
  seen = seenAlong(ball, way[0], way[1])
  kick = Kick()
  kick.load = real(1.0)
  half = halfWay(depth, line.tangent * seen[6] - seen[1], seconds)
  if half <= real(0.0):
    return kick
  forces = cushionLaw.forces(physics.cushion, given, numbers, hidden, seen,
                             line, half)
  push = forces[0]
  up = forces[1]
  along = forces[2]
  reach = given.RADIUS / given.INERTIA
  kick.change = turnedBack(BallChange(
    along / given.MASS * seconds,
    (push + line.sine * up) / given.MASS * seconds,
    -reach * up * seconds, reach * line.sine * along * seconds,
    reach * line.cosine * along * seconds), way[0], way[1])
  kick.load = cushionLaw.loadOf(given, forces, line)
  return kick


@wp.func
def _changed(ball: TableBall, change: BallChange) -> TableBall:
  """'ball' with its speed and its spin changed by 'change'."""
  return TableBall(ball[0], ball[1], ball[2] + change[0],
                   ball[3] + change[1], ball[4] + change[2],
                   ball[5] + change[3], ball[6] + change[4], ball[7],
                   ball[8])


@wp.func
def _laidOff(given: TableMeasures, ball: TableBall) -> TableBall:
  """'ball', lying still where it is, without speed, spin or height, if it
  is off the table ('offOf'), and as it is otherwise."""
  if not offOf(given, ball):
    return ball
  still = TableBall()
  still[0] = ball[0]
  still[1] = ball[1]
  return still


@wp.func
def _pressedIn(physics: Physics, numbers: wp.array(dtype=real),
               hidden: wp.array(dtype=real),
               balls: wp.array(dtype=TableBall)):
  """Leaves 'balls', where every one is told on the bed, each as deep in
  the cloth as what presses it into a cushion would press the slate's
  spring in time, where that is more than the slate holds it under: nobody
  told how deep such a ball is, and at the bed's own height the slate
  would not bear it."""
  given = physics.given
  for k in range(balls.shape[0]):
    if flies(balls[k]):
      return
  line = lineOf(given, real(0.0))
  for k in range(balls.shape[0]):
    ball = balls[k]
    if offOf(given, ball):
      continue
    load = real(0.0)
    for side in range(4):
      depth = line.reach - given.HAIR - fromNose(given, side, ball,
                                                 wp.vec2d())
      if depth > real(0.0):
        way = cushionOf(side)
        seen = seenAlong(ball, way[0], way[1])
        forces = cushionLaw.forces(physics.cushion, given, numbers, hidden,
                                   seen, line, depth)
        load = load + (cushionLaw.loadOf(given, forces, line) - real(1.0))
    if load > real(1.0):
      ball[7] = -load * physics.slate.sink
      balls[k] = ball
