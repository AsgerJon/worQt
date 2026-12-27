"""
The Warp kernel 'KegleLane' moves keglebillard's balls over the cloth
with: exactly, from one event to the next, as 'KegleMotion.glided' and
the 'Motion.glided' it calls have it in plain Python, the same sums in
the same order, so the balls come out the same to the last digit, but
for the dots, which no physics reads and which are let be.

THE CLOTH'S LAWS STAND ONCE among the kernels: a ball's phases, a pair's
meeting and the search for no root are the functions of
'_stroke_kernels', who touches those of '_kegle_kernels', called as they
are. What is written here a second time is what a table with pockets has
besides ('Motion.hitTime' over the slots, 'Motion._neverSunk') and the
way into a pin's zone or a hole ('_kegle_motion._zoneTime'): each
function names its twin, and 'test_kegle_lane' holds them together.

When a ball comes into a zone, over a hole or to a slot's jaw, or two
balls meet, is a root of a quartic, which Python asks LAPACK for. Most
surely have none; for the others the kernel hands back, 'ASKS', the
quartics told, and once the soonest root is told it the glide is begun
again.

Units are mm, s and g; float64 throughout, every number named, as Warp
keeps float64 and float32 apart. Sums are never fused with products
('fuse_fp'), which would round otherwise than Python does where a
processor can.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from ._hits_kernels import HitRules, _away, loggedOf
from ._kegle_kernels import PocketRules, isOpen, kegleContactsOf
from ._stroke_kernels import (HALF, LYING, MINUS, NONE, ONE, ROLLING, SUNK,
                              TOUCH, TWO, ZERO, ClothRules, Quartic, Row,
                              firstRoot, hypotOf, movedOn, phaseOf,
                              phaseTime, quarticOf, quickening, rootless,
                              settledAs, sooner)

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False, 'fuse_fp': False})

real = wp.float64
#  How a run of glides ends: something is to be stepped, a contact or a
#  ball moving near a pin; all rest, or the time is out; a root is asked
#  for; a glide left a ball sunk, a contact missed; red is in a pocket.
BUSY = wp.constant(1)
DONE = wp.constant(2)
ASKS = wp.constant(3)
MISSED = wp.constant(4)
POCKETED = wp.constant(5)
#  The quartics one glide may ask of at the most: each of three balls
#  into five zones, over six holes and to twelve jaws, and three pairs.
MOST_ASKED = 72
#  mm: things this much further off than a ball can get are passed over,
#  far more than the sums round off.
MARGIN = wp.constant(real(1e-3))


@wp.struct
class Balls:
  """The balls of a lane, each as a 'Ball' has it but for its dots:
  'place', 'speed', 'spin' and 'settling'."""
  place: wp.array(dtype=wp.vec2d)
  speed: wp.array(dtype=wp.vec2d)
  spin: wp.array(dtype=wp.vec3d)
  settling: wp.array(dtype=wp.int32)


@wp.struct
class Told:
  """What a run of glides is told: how long it may last, 'left'; the end
  red was put down at in hand, 'home', 1 the head and -1 the foot, nought
  where nobody asks when it comes over the middle line; how many pins
  have a zone, 'pins'; whether the balls glide on though one is near a
  pin, 'anyway', the steps having found nothing to do; and of the
  quartics last asked whether an answer is here, 'known', and the soonest
  'root' of them, below nought for none."""
  left: real
  home: real
  pins: wp.int32
  anyway: wp.int32
  known: wp.int32
  root: real


@wp.func
def rowAt(balls: Balls, k: int) -> Row:
  """Ball 'k'."""
  place = balls.place[k]
  speed = balls.speed[k]
  spin = balls.spin[k]
  return Row(place[0], place[1], speed[0], speed[1], spin[0], spin[1],
             spin[2], real(balls.settling[k]))


@wp.func
def laidAs(balls: Balls, k: int, ball: Row):
  """Makes ball 'k' the ball 'ball'."""
  balls.place[k] = wp.vec2d(ball[0], ball[1])
  balls.speed[k] = wp.vec2d(ball[2], ball[3])
  balls.spin[k] = wp.vec3d(ball[4], ball[5], ball[6])
  balls.settling[k] = int(ball[7])


@wp.func
def nears(balls: Balls, zones: wp.array(dtype=wp.vec3d), pins: int) -> bool:
  """Whether a ball moves in a pin's zone, or on its edge moving in, as
  'KegleMotion.nearing' tells."""
  for k in range(3):
    place = balls.place[k]
    speed = balls.speed[k]
    if wp.sqrt(speed[0] * speed[0] + speed[1] * speed[1]) > ZERO:
      for i in range(pins):
        dx = place[0] - zones[i][0]
        dy = place[1] - zones[i][1]
        off = wp.sqrt(dx * dx + dy * dy) - zones[i][2]
        if off < ZERO or (off < TOUCH and
                          dx * speed[0] + dy * speed[1] < ZERO):
          return True
  return False


@wp.func
def fallRoot(a: real, b: real, c: real) -> real:
  """As '_motion._fallRoot'; 'NONE' if it never falls through nought."""
  time = NONE
  if wp.abs(a) < real(1e-12):
    if b < ZERO:
      time = MINUS * c / b
  else:
    disc = b * b - real(4.0) * a * c
    if disc < ZERO:
      return NONE
    root = wp.sqrt(disc)
    if b >= ZERO:
      time = MINUS * HALF * (b + root) / a
    else:
      time = TWO * c / (root - b)
  if time > ZERO:
    return time
  return NONE


@wp.func
def cushionTime(hits: HitRules, cloth: ClothRules, pockets: PocketRules,
                ball: Row, a: wp.vec2d, span: real) -> real:
  """How long until 'ball', speeding up 'a', reaches a cushion's nose, if
  it does within 'span', the cushions open over the pockets' slots, as
  'Motion.hitTime' has it but for the jaws; 'NONE' if it does not."""
  first = real(-1.0)
  for side in range(4):
    sided = _away(hits, ball[0], ball[1], side)
    gap = sided[0] - cloth.reach
    half = HALF * (sided[1] * a[0] + sided[2] * a[1])
    into = sided[1] * ball[2] + sided[2] * ball[3]
    time = NONE
    if gap > TOUCH:
      time = firstRoot(half, into, gap)
    elif isOpen(hits, pockets, ball[0], ball[1], side) == 1:
      time = fallRoot(half, into, gap)
      if time > ZERO:
        #  As 'Motion._overSlot'.
        x = ball[0] + ball[2] * time + HALF * a[0] * time * time
        y = ball[1] + ball[3] * time + HALF * a[1] * time * time
        if isOpen(hits, pockets, x, y, side) == 1:
          time = NONE
    else:
      time = firstRoot(half, into, wp.max(gap, ZERO) + HALF * TOUCH)
    if time <= span:
      first = sooner(first, time)
  return first


@wp.func
def pointAsked(quartics: wp.array(dtype=Quartic), asked: int, ball: Row,
               a: wp.vec2d, x: real, y: real, size: real, zoned: bool,
               far: real, span: real) -> int:
  """Asks when 'ball', speeding up 'a', comes within 'size' of 'x', 'y',
  as '_motion._pointTime' does, or, 'zoned', as '_kegle_motion._zoneTime'
  does, which asks nothing of a ball inside already: unless it can get no
  further than 'far' in 'span', or surely does not come there. Returns
  how many are asked now."""
  px = ball[0] - x
  py = ball[1] - y
  gap = px * px + py * py - size * size
  near = TWO * size * TOUCH
  if gap > (far + TWO * size) * far + MARGIN:
    return asked
  if zoned and gap < MINUS * near:
    return asked
  #  As '_motion._watched'.
  if gap <= near:
    gap = wp.max(gap, ZERO) + HALF * near
  hx = HALF * a[0]
  hy = HALF * a[1]
  bx = ball[2]
  by = ball[3]
  q = Quartic(hx * hx + hy * hy, TWO * (hx * bx + hy * by),
              bx * bx + by * by + TWO * (hx * px + hy * py),
              TWO * (bx * px + by * py), gap)
  if rootless(q, span):
    return asked
  quartics[asked] = q
  return asked + 1


@wp.func
def rootsAsked(hits: HitRules, cloth: ClothRules, pockets: PocketRules,
               holes: wp.array(dtype=wp.vec2d),
               jaws: wp.array(dtype=wp.vec3d),
               zones: wp.array(dtype=wp.vec3d), pins: int, balls: Balls,
               phases: wp.vec3i, span: real,
               quartics: wp.array(dtype=Quartic)) -> int:
  """Writes the quartics that may have a root within 'span': of each ball
  moving into a pin's zone, over a hole and to a slot's jaw, and of each
  two meeting; returns how many."""
  asked = int(0)
  for k in range(3):
    if phases[k] >= ROLLING:
      ball = rowAt(balls, k)
      a = quickening(hits, cloth, ball, phases[k])
      far = (wp.sqrt(ball[2] * ball[2] + ball[3] * ball[3]) + HALF *
             wp.sqrt(a[0] * a[0] + a[1] * a[1]) * span) * span + MARGIN
      for i in range(pins):
        asked = pointAsked(quartics, asked, ball, a, zones[i][0],
                           zones[i][1], zones[i][2], True, far, span)
      for h in range(holes.shape[0]):
        asked = pointAsked(quartics, asked, ball, a, holes[h][0],
                           holes[h][1], pockets.radius, True, far, span)
      #  The jaws lie on the noses' lines.
      within = far + cloth.reach
      if ball[0] < within or hits.width - ball[0] < within or \
          ball[1] < within or hits.length - ball[1] < within:
        for j in range(jaws.shape[0]):
          asked = pointAsked(quartics, asked, ball, a, jaws[j][0],
                             jaws[j][1], cloth.reach, False, far, span)
  for i in range(3):
    for j in range(i + 1, 3):
      if phases[i] >= ROLLING or phases[j] >= ROLLING:
        q = quarticOf(hits, cloth, rowAt(balls, i), phases[i],
                      rowAt(balls, j), phases[j])
        if not rootless(q, span):
          quartics[asked] = q
          asked += 1
  return asked


@wp.func
def sunkIn(hits: HitRules, cloth: ClothRules, pockets: PocketRules,
           jaws: wp.array(dtype=wp.vec3d), balls: Balls,
           phases: wp.vec3i) -> bool:
  """Whether 'Motion._neverSunk' would raise, the table with pockets."""
  for k in range(3):
    if phases[k] >= ROLLING:
      x = balls.place[k][0]
      y = balls.place[k][1]
      for side in range(4):
        if isOpen(hits, pockets, x, y, side) == 0:
          if cloth.reach - _away(hits, x, y, side)[0] > SUNK:
            return True
      for j in range(jaws.shape[0]):
        dx = x - jaws[j][0]
        dy = y - jaws[j][1]
        away = wp.sqrt(dx * dx + dy * dy)
        if away > ZERO and cloth.reach - away > SUNK:
          return True
      for j in range(3):
        if j != k:
          dx = balls.place[j][0] - x
          dy = balls.place[j][1] - y
          if TWO * hits.radius - wp.sqrt(dx * dx + dy * dy) > SUNK:
            return True
  return False


@wp.func
def cameOver(hits: HitRules, cloth: ClothRules, ball: Row, phase: int,
             home: real, span: real) -> bool:
  """Whether 'ball', in 'phase' for 'span', is anywhere on its way on or
  over the middle line, seen from the end 'home': at its beginning, at
  its end, or, turning round meanwhile, where it turns."""
  middle = HALF * hits.length
  a = quickening(hits, cloth, ball, phase)
  y = ball[1] + ball[3] * span + HALF * a[1] * span * span
  if home * (ball[1] - middle) <= ZERO or home * (y - middle) <= ZERO:
    return True
  if a[1] != ZERO:
    turns = MINUS * ball[3] / a[1]
    if turns > ZERO and turns < span:
      y = ball[1] + HALF * ball[3] * turns
      return home * (y - middle) <= ZERO
  return False


@wp.func
def holeUnder(pockets: PocketRules, holes: wp.array(dtype=wp.vec2d),
              place: wp.vec2d) -> int:
  """The hole the middle of a ball at 'place' is over, as
  'KegleMotion.captured' tells it; below nought for none, and for a ball
  in a pocket already."""
  if place[1] < HALF * pockets.parked:
    return -1
  for h in range(holes.shape[0]):
    if hypotOf(place[0] - holes[h][0], place[1] - holes[h][1]) <= \
        pockets.radius + real(1e-6):
      return h
  return -1


@wp.func
def parkedIn(pockets: PocketRules, hole: int, k: int) -> Row:
  """Ball 'k' gone into 'hole', as 'KegleTable.parkedAt' keeps it."""
  return Row(pockets.parked - pockets.apart * real(hole),
             pockets.parked - pockets.apart * real(k), ZERO, ZERO, ZERO,
             ZERO, ZERO, ZERO)


@wp.kernel
def glideRun(hits: HitRules, cloth: ClothRules, pockets: PocketRules,
             holes: wp.array(dtype=wp.vec2d),
             jaws: wp.array(dtype=wp.vec3d),
             zones: wp.array(dtype=wp.vec3d), balls: Balls,
             going: wp.array(dtype=wp.int32), red: wp.int32,
             told: wp.array(dtype=Told), quartics: wp.array(dtype=Quartic),
             events: wp.array(dtype=wp.vec4i), out: wp.array(dtype=real)):
  """Moves three balls over the cloth, one glide after another, till
  something is to be stepped, all rest, or a root must be asked for, as
  'KegleRecorder.stretches' strings them together: each till a ball's
  phase ends, a ball reaches a cushion, a jaw, a pin's zone or a hole, or
  two meet. A ball over a hole goes into it, kept far off the table, as
  'KegleMotion.captured' has it. Contacts beginning, and those there
  before the first glide, 'going' not telling of them, are written to
  'events' as 'kegleRun' writes them, those of one moment one group,
  'going' holding those now. 'out': the time gone, how it ended, how many
  events, how many 'quartics' are asked of and within how long, and
  whether red came over the middle line, as 'told' asks."""
  passed = real(0.0)
  over = real(0.0)
  logged = int(0)
  group = int(0)
  asked = int(0)
  span = real(0.0)
  ended = int(0)
  known = int(told[0].known)
  anyway = int(told[0].anyway)
  while ended == 0:
    touching = int(0)
    for k in range(3):
      mine = kegleContactsOf(hits, pockets, jaws, balls.place, balls.speed,
                             k)
      logged = loggedOf(events, logged, group, k, mine & (~going[k]), 3)
      going[k] = mine
      touching = touching | mine
    group += 1
    #  A ball over a hole: after a glide only, never as a stroke begins.
    if passed > ZERO:
      for k in range(3):
        hole = holeUnder(pockets, holes, balls.place[k])
        if hole >= 0:
          laidAs(balls, k, parkedIn(pockets, hole, k))
          going[k] = 0
          events[logged] = wp.vec4i(group, 3, k, hole)
          logged += 1
          group += 1
          if k == red:
            ended = int(5)
    if ended != 0:
      break
    phases = wp.vec3i(0, 0, 0)
    ends = wp.vec3d(ZERO, ZERO, ZERO)
    span = told[0].left - passed
    resting = int(1)
    for k in range(3):
      ball = rowAt(balls, k)
      phases[k] = phaseOf(hits, ball)
      ends[k] = phaseTime(hits, cloth, ball, phases[k])
      span = wp.min(span, ends[k])
      if phases[k] != LYING:
        resting = int(0)
    if passed >= told[0].left:
      ended = int(2)
      break
    if anyway == 0:
      if touching != 0 or nears(balls, zones, told[0].pins):
        ended = int(1)
        break
    anyway = int(0)
    if resting != 0:
      ended = int(2)
      break
    event = real(-1.0)
    for k in range(3):
      if phases[k] >= ROLLING:
        ball = rowAt(balls, k)
        event = sooner(event, cushionTime(
          hits, cloth, pockets, ball, quickening(hits, cloth, ball,
                                                 phases[k]), span))
    if event > ZERO:
      span = event
    if known == 0:
      asked = rootsAsked(hits, cloth, pockets, holes, jaws, zones,
                         told[0].pins, balls, phases, span, quartics)
      if asked != 0:
        ended = int(3)
        break
    elif told[0].root > ZERO:
      span = told[0].root
    known = int(0)
    if told[0].home != ZERO:
      if cameOver(hits, cloth, rowAt(balls, red), phases[red],
                  told[0].home, span):
        over = real(1.0)
    for k in range(3):
      ball = rowAt(balls, k)
      after = movedOn(hits, cloth, ball, phases[k], span)
      laidAs(balls, k, settledAs(hits, cloth, ball, after, phases[k],
                                 ends[k], span))
    passed = passed + span
    if sunkIn(hits, cloth, pockets, jaws, balls, phases):
      ended = int(4)
  out[0] = passed
  out[1] = real(ended)
  out[2] = real(logged)
  out[3] = real(asked)
  out[4] = span
  out[5] = over
