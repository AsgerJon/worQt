"""
The balls of the stepped table among cushions in pieces and over holes
('_slots'), compiled: what '_physics' has of a step, and '_play' of the
touches, written again for them, each function here the one of that name
there, by the same laws, step for step. '_physics' and '_play' stay the
research's and three-cushion's own; that the two agree to the last digit
where the cushions are whole is held by the test 'test_kegle_play', which
fails the moment one of them is changed alone.

What is new is a ball over a hole, which no slate bears: it falls; and
that a step takes what the pins do to each ball besides ('stepped').
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from . import _cushion_law as cushionLaw
from ._geometry import NEVER, gapOf, seenAlong, within
from ._heights import flies, offOf
from ._lookahead import ballsAhead, landingAhead
from ._measures import TableMeasures
from ._parts import BallChange, TableBall, real
from ._physics import (AT_HAND, Physics, _changed, _laidOff, _pullOf, among,
                       borne, kickOf, kicksOf)
from ._play import (BALL, CLOSING, CUSHION, GONE, OFF, PRESS, TOUCH,
                    contactOf, leftAt)
from ._slots import (END, NOSE, SlotMeasures, clearOf, deepOf, edgeOf,
                     edgesAhead, holesAhead, overHole)
from ._table_walls import AMISS, PASSES, _apart, _deepest

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False})


#  ----- how long a step is ------------------------------------------------

@wp.func
def spanOf(physics: Physics, slots: SlotMeasures,
           balls: wp.array(dtype=TableBall), owed: wp.array(dtype=wp.vec2d),
           held: int, pulls: wp.array(dtype=real)) -> real:
  """'_physics._spanOf' with the cushions in pieces; and never past the
  moment a ball's middle comes over a hole. Leaves in 'pulls' how hard
  each ball may be pulled within the step, m/s a second."""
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
    pull = _pullOf(physics, ball)
    pulls[k] = pull
    #  As far as the ball may come nearer in a step and a hair more: any
    #  further from the cushions, on the bed, nothing is coming; and
    #  further than that and a radius from every nose line it need not be
    #  asked how far it is from the pieces.
    quick = (wp.abs(ball[2]) + wp.abs(ball[3]) + pull * given.STEP) * (
      real(1.001) * given.STEP)
    far = given.RADIUS + quick
    if not flies(ball) and ball[0] > far and ball[1] > far and (
        ball[0] < given.WIDTH - far and ball[1] < given.LENGTH - far):
      continue
    touch = wp.min(touch, holesAhead(given, slots, ball))
    room = -deepOf(given, slots, ball, owed[k])
    if not flies(ball) and room > quick:
      continue
    seen = landingAhead(given, physics.slate.sink, ball)
    soon = soon | seen.soon
    touch = wp.min(touch, seen.touch)
    seen = edgesAhead(given, slots, ball, owed[k], pull)
    soon = soon | seen.soon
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


#  ----- a step ------------------------------------------------------------

@wp.func
def kicked(physics: Physics, slots: SlotMeasures,
           numbers: wp.array(dtype=real), hidden: wp.array(dtype=real),
           balls: wp.array(dtype=TableBall), owed: wp.array(dtype=wp.vec2d),
           passed: int, span: real, kicks: wp.array(dtype=BallChange),
           loads: wp.array(dtype=real)):
  """'_physics._kicked' with the cushions in pieces: a ball is pushed by
  every piece it is in. Where a piece pushes steeper than a nose
  ('CushionEdge.steep') it takes so much more of the ball's way to press it
  as deep, and gives as much more of a push along it."""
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
    if among(passed, k) or offOf(given, ball) or clearOf(given, ball):
      continue
    change = BallChange()
    load = real(0.0)
    for piece in range(slots.pieces):
      edge = edgeOf(given, slots, piece, ball, owed[k])
      if edge.deep > real(-AT_HAND):
        kick = kickOf(physics, numbers, hidden, ball, edge.line,
                      wp.vec2d(edge.x, edge.y), edge.deep,
                      span * edge.steep)
        change = change + kick.change
        if edge.part == END:
          load = load + (kick.load - real(1.0)) * edge.steep
        else:
          load = load + kick.load - real(1.0)
    kicks[k] = change + kicks[k]
    loads[k] = load + loads[k]


@wp.func
def stepped(physics: Physics, slots: SlotMeasures,
            numbers: wp.array(dtype=real), hidden: wp.array(dtype=real),
            balls: wp.array(dtype=TableBall), owed: wp.array(dtype=wp.vec2d),
            held: int, span: real, pushes: wp.array(dtype=BallChange),
            lifts: wp.array(dtype=real), after: wp.array(dtype=TableBall),
            owes: wp.array(dtype=wp.vec2d),
            kicks: wp.array(dtype=BallChange),
            loads: wp.array(dtype=real)):
  """'_physics._stepped' with the cushions in pieces, 'pushes' what the
  pins change of each ball's speed and spin in the step and 'lifts' what
  they press it down with, below nought where they lift it, as a multiple
  of its weight. A ball over a hole falls, the slate gone from under it;
  what cushions, balls and pins do to it there they still do."""
  given = physics.given
  count = balls.shape[0]
  if span < given.STEP:
    kicked(physics, slots, numbers, hidden, balls, owed, held, span, kicks,
           loads)
  else:
    for k in range(count):
      kicks[k] = BallChange()
      loads[k] = real(0.0)
  for k in range(count):
    ball = balls[k]
    after[k] = ball
    owes[k] = owed[k]
    if offOf(given, ball):
      continue
    change = kicks[k] + pushes[k]
    load = real(1.0) + loads[k] + lifts[k]
    if among(held, k):
      change = BallChange(real(0.0), real(0.0), real(0.0), real(0.0),
                          change[4])
      load = real(1.0)
    moved = _changed(ball, change)
    if overHole(given, slots, ball) >= 0:
      falls = moved[8] - given.GRAVITY * load * span
      moved[7] = moved[7] + real(0.5) * (moved[8] + falls) * span
      moved[8] = falls
    else:
      moved = borne(physics, numbers, hidden, moved, load, span)
    wayX = real(0.5) * (ball[2] + moved[2]) * span + owed[k][0]
    wayY = real(0.5) * (ball[3] + moved[3]) * span + owed[k][1]
    moved[0] = ball[0] + wayX
    moved[1] = ball[1] + wayY
    after[k] = moved
    owes[k] = wp.vec2d(wayX - (moved[0] - ball[0]),
                       wayY - (moved[1] - ball[1]))
  keptIn(given, slots, balls, after, kicks)
  for k in range(count):
    if flies(after[k]):
      after[k] = _laidOff(given, after[k])


@wp.func
def _inside(given: TableMeasures, slots: SlotMeasures,
            before: wp.array(dtype=TableBall),
            balls: wp.array(dtype=TableBall)):
  """'_table_walls._inside' with the cushions in pieces: a ball too deep
  in one is put back along the way off it."""
  for k in range(balls.shape[0]):
    if offOf(given, before[k]):
      continue
    ball = balls[k]
    pieces = slots.pieces
    if clearOf(given, ball):
      pieces = 0
    for piece in range(pieces):
      edge = edgeOf(given, slots, piece, ball, wp.vec2d())
      if edge.deep <= given.DEEPEST:
        continue
      if edge.part == NOSE:
        least = edge.line.reach - given.HAIR - given.DEEPEST
        if edge.side == 0:
          ball[0] = least
        elif edge.side == 1:
          ball[0] = given.WIDTH - least
        elif edge.side == 2:
          ball[1] = least
        else:
          ball[1] = given.LENGTH - least
      else:
        short = (edge.deep - given.DEEPEST) / edge.steep
        ball[0] = ball[0] + edge.x * short
        ball[1] = ball[1] + edge.y * short
    ball[7] = wp.max(ball[7], -given.SUNK)
    balls[k] = ball


@wp.func
def keptIn(given: TableMeasures, slots: SlotMeasures,
           before: wp.array(dtype=TableBall),
           balls: wp.array(dtype=TableBall),
           pushes: wp.array(dtype=BallChange)):
  """'_table_walls.kept' with the cushions in pieces."""
  _inside(given, slots, before, balls)
  for _ in range(PASSES):
    if _deepest(given, before, balls) - given.CLOSEST < real(AMISS):
      break
    _apart(given, before, balls, pushes)
    _inside(given, slots, before, balls)


@wp.func
def pressedIn(physics: Physics, slots: SlotMeasures,
              numbers: wp.array(dtype=real), hidden: wp.array(dtype=real),
              balls: wp.array(dtype=TableBall)):
  """'_physics._pressedIn' with the cushions in pieces."""
  given = physics.given
  for k in range(balls.shape[0]):
    if flies(balls[k]):
      return
  for k in range(balls.shape[0]):
    ball = balls[k]
    if offOf(given, ball) or clearOf(given, ball):
      continue
    load = real(0.0)
    for piece in range(slots.pieces):
      edge = edgeOf(given, slots, piece, ball, wp.vec2d())
      if edge.deep > real(0.0):
        forces = cushionLaw.forces(
          physics.cushion, given, numbers, hidden,
          seenAlong(ball, edge.x, edge.y), edge.line, edge.deep)
        load = load + (cushionLaw.loadOf(given, forces, edge.line)
                       - real(1.0)) * edge.steep
    if load > real(1.0):
      ball[7] = -load * physics.slate.sink
      balls[k] = ball


#  ----- the touches -------------------------------------------------------

@wp.func
def sideOf(given: TableMeasures, slots: SlotMeasures, side: int,
           ball: TableBall) -> wp.vec3d:
  """The contact of 'ball' and the cushion 'side', by the piece of it the
  ball is the deepest in: how deep, below nought off it, how fast it
  closes, m/s, and how far its middle is from where it meets it."""
  best = wp.vec3d(real(-NEVER), real(0.0), real(NEVER))
  for piece in range(slots.pieces):
    edge = edgeOf(given, slots, piece, ball, wp.vec2d())
    if edge.side == side and edge.deep > best[0]:
      best = wp.vec3d(edge.deep, edge.line.tangent * ball[8] - (
        ball[2] * edge.x + ball[3] * edge.y), edge.room)
  return best


@wp.func
def touchesLogged(physics: Physics, slots: SlotMeasures,
                  balls: wp.array(dtype=TableBall),
                  after: wp.array(dtype=TableBall), begun: real, span: real,
                  longest: real, going: wp.array(dtype=wp.int32),
                  events: wp.array(dtype=wp.vec4d), logged: int) -> int:
  """'_play.touchesLogged' with the cushions in pieces: the ends of a
  slot count as the cushion they are of."""
  given = physics.given
  count = balls.shape[0]
  out = logged
  for k in range(count):
    now = int(0)
    if offOf(given, after[k]):
      share = leftAt(given, balls[k], after[k])
      time = begun + span * share
      if share <= real(1.0) and time <= longest and going[k] != GONE:
        events[out] = wp.vec4d(time, real(OFF), real(k), real(-1.0))
        out = out + 1
      going[k] = GONE
      continue
    first = int(0)
    if going[k] & 15 == 0:
      if clearOf(given, after[k]):
        first = 4
      elif deepOf(given, slots, after[k], wp.vec2d()) <= real(-TOUCH):
        first = 4
    for bit in range(first, 4 + count):
      if bit - 4 == k:
        continue
      over = bool(False)
      met = wp.vec2d()
      if bit >= 4:
        if not within(given, gapOf(after[k], after[bit - 4], wp.vec2d(),
                                   wp.vec2d()), real(TOUCH)):
          continue
        if offOf(given, after[bit - 4]):
          continue
        met = contactOf(physics, after, k, bit)
      else:
        seen = sideOf(given, slots, bit, after[k])
        met = wp.vec2d(seen[0], seen[1])
        over = flies(after[k]) and seen[2] < given.RADIUS - given.HAIR
      if (going[k] >> bit) & 1 == 1:
        if met[0] > real(PRESS) or (met[0] > real(-TOUCH)
                                    and met[1] > real(CLOSING)):
          now = now | (1 << bit)
        elif over:
          now = now | (1 << bit)
        continue
      if met[0] <= real(-TOUCH) or met[1] <= real(CLOSING):
        continue
      now = now | (1 << bit)
      if bit - 4 >= 0 and bit - 4 < k:
        continue
      was = real(0.0)
      if bit >= 4:
        was = contactOf(physics, balls, k, bit)[0]
      else:
        was = sideOf(given, slots, bit, balls[k])[0]
      time = begun
      if was < real(0.0):
        time = begun + span
        if met[0] > real(0.0):
          time = begun - span * was / (met[0] - was)
      if time > longest:
        continue
      kind = real(CUSHION)
      second = bit
      if bit >= 4:
        kind = real(BALL)
        second = bit - 4
      events[out] = wp.vec4d(time, kind, real(k), real(second))
      out = out + 1
    going[k] = now
  return out
