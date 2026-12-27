"""
The Warp kernel 'StrokeLanes' plays whole three-cushion strokes with:
the balls on the cloth, exactly, from one event to the next, and through
their hits step by step, those asleep meanwhile let lie, as
'Motion.played' has it in plain Python and 'hitsRun' together: the same
sums in the same order, so a stroke comes out the same to the last
digit, but for the dots, which no physics reads and which are left as
they lay. A lane is a stroke, three balls played by themselves, many
lanes to a launch.

THE PUSHES STAND ONCE: who touches, how a cushion pushes and how two
balls push each other are the functions of '_hits_kernels', the game's
own, called as they are on the three balls of a lane. What is written
here a second time is the cloth ('Cloth's phases), the search for the
next event ('Motion.glided'), who may sleep ('Hits._doze') and the
slate's step without the dots: each function names its twin, and a
change to one is a change to both. 'test_stroke_lanes' holds them
together.

TWO BALLS MEETING is the one thing not found here: when is a root of a
quartic, which Python asks LAPACK for, and no sums of ours would come out
as its do. Most pairs surely never meet ('rootless'); for another the
lane hands back, 'ASKS', its quartic told, and once the root is put
beside it the glide is begun again.

Python differs from a kernel in three small ways, minded here because
the last digit tells of them: 'math.hypot' is not the root of the
squares added ('hypotOf'); 'sum' carries along what it rounds off
('_stance_kernels.summed'); and minus nought is not nought, where Warp's
own minus makes them the same ('MINUS').

Units are mm, s and g; float64 throughout, every number named, as Warp
keeps float64 and float32 apart. Sums are never fused with products
('fuse_fp'), which would round otherwise than Python does where a
processor can.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from ._cloth import STILL_SPEED
from ._hits_kernels import HitRules, _away, contactsOf, cushionsPushed
from ._hits_kernels import loggedOf, pairPushed, stirs
from ._motion import _DOZE, _HALVED, _SUNK, _TOUCH
from ._stance_kernels import summed

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False, 'fuse_fp': False})

real = wp.float64
ZERO = wp.constant(real(0.0))
ONE = wp.constant(real(1.0))
HALF = wp.constant(real(0.5))
TWO = wp.constant(real(2.0))
ROLL = wp.constant(real(3.5))  # 1 + R²/I, a share
#  Times this a number is minus itself as Python has it.
MINUS = wp.constant(real(-1.0))
#  No time: nothing happens, or, of a ball's waking, it is awake.
NONE = wp.constant(real(-1.0))
ENDLESS = wp.constant(real(1e300))
STILL = wp.constant(real(STILL_SPEED))
TOUCH = wp.constant(real(_TOUCH))
SUNK = wp.constant(real(_SUNK))
DOZE = wp.constant(real(_DOZE))
#  2^27 + 1: a float times this falls into two halves that multiply
#  without rounding.
SPLIT = wp.constant(real(134217729.0))

#  What a ball does on the cloth, as 'Cloth.phaseOf' names it; from
#  'ROLLING' on it moves.
LYING = wp.constant(0)
SPINNING = wp.constant(1)
ROLLING = wp.constant(2)
SLIDING = wp.constant(3)
#  How a lane stands: being played; a root is asked for; played to its
#  end; or not to be played here ('Motion.playedAll' plays it plain).
RUNS = wp.constant(0)
ASKS = wp.constant(1)
DONE = wp.constant(2)
ODD = wp.constant(3)
#  The contacts one step may begin: four cushions a ball, three pairs.
MOST_BEGUN = wp.constant(15)

#  A ball: x, y, vx, vy, wx, wy, wz and one if it is settling.
Row = wp.types.vector(8, real)
#  A quartic, highest first, and the pieces of one still to be looked at:
#  five coefficients and how often it was halved.
Quartic = wp.types.vector(5, real)
Piece = wp.types.vector(6, real)
Pieces = wp.types.matrix((_HALVED + 2, 6), real)


@wp.struct
class ClothRules:
  """What a glide uses beside 'HitRules', each as 'Cloth' and 'Motion'
  work it out: how far a ball touching a cushion is from its nose,
  'reach'; how fast sliding slows a ball, 'push', and seven times that,
  'slides'; how fast a roll slows, 'slow', and a side spin, 'spinDecay';
  the tail of a spin in place, 'spinTail', 'spinStop' and 'knee'; the
  speed the felt pushes a ball back at, 'back'; a cushion's energy for
  its work, 'storing', and the carom's 'swing'; and how fast a slide
  turns a ball, 'turn'."""
  reach: real
  push: real
  slides: real
  slow: real
  spinDecay: real
  spinTail: real
  spinStop: real
  knee: real
  back: real
  storing: real
  swing: real
  turn: real


@wp.struct
class Strokes:
  """The strokes of a launch, a lane each. By lane and ball: 'place',
  'speed', 'spin' and 'settling' as a 'Ball' has them; the push up on it
  within a step, 'lift'; the contacts going on, 'going', as 'contactsOf'
  tells them; when it fell asleep, 'fell', and must wake, 'wakes', below
  nought while awake. By lane and pair of balls, the pair without the
  third ball at two, without the second at one: the 'quartic' of their
  distance and its 'root'. By lane: how long it has been played,
  'passed'; how it stands, 'status'; the pairs whose root is told, bits,
  'known'; the 'span' it is asked within; the contacts begun, 'events'
  (group, kind, first, second), those of one moment one group, how many,
  'logged', and how many 'groups'."""
  place: wp.array2d(dtype=wp.vec2d)
  speed: wp.array2d(dtype=wp.vec2d)
  spin: wp.array2d(dtype=wp.vec3d)
  settling: wp.array2d(dtype=wp.int32)
  lift: wp.array2d(dtype=real)
  going: wp.array2d(dtype=wp.int32)
  fell: wp.array2d(dtype=real)
  wakes: wp.array2d(dtype=real)
  quartic: wp.array2d(dtype=Quartic)
  root: wp.array2d(dtype=real)
  passed: wp.array(dtype=real)
  status: wp.array(dtype=wp.int32)
  known: wp.array(dtype=wp.int32)
  span: wp.array(dtype=real)
  events: wp.array2d(dtype=wp.vec4i)
  logged: wp.array(dtype=wp.int32)
  groups: wp.array(dtype=wp.int32)


#  1. PYTHON'S OWN SUMS


@wp.func
def halvesOf(x: real) -> wp.vec2d:
  """'x' as two floats of half its digits each, high and low."""
  c = SPLIT * x
  high = c - (c - x)
  return wp.vec2d(high, x - high)


@wp.func
def squareAdded(total: wp.vec3d, x: real, sign: real) -> wp.vec3d:
  """'total', a sum and what it rounded off, of the squares and of the
  adding, with the square of 'x' added, times 'sign', one or minus
  one."""
  parts = halvesOf(x)
  high = parts[0]
  low = parts[1]
  square = x * x
  off = ((high * high - square) + TWO * high * low) + low * low
  each = sign * square
  more = total[0] + each
  return wp.vec3d(more, total[1] + sign * off,
                  total[2] + (each - (more - total[0])))


@wp.func
def hypotOf(a: real, b: real) -> real:
  """'math.hypot' of two, as CPython reckons it: scaled to about one by
  a power of two, the squares added with their rounding carried along,
  and the root mended once."""
  most = wp.max(wp.abs(a), wp.abs(b))
  if most == ZERO:
    return ZERO
  raw = (wp.cast(most, wp.int64) >> wp.int64(52)) & wp.int64(2047)
  scale = wp.cast((wp.int64(2045) - raw) << wp.int64(52), real)
  total = wp.vec3d(ONE, ZERO, ZERO)
  total = squareAdded(total, wp.abs(a) * scale, ONE)
  total = squareAdded(total, wp.abs(b) * scale, ONE)
  size = wp.sqrt(total[0] - ONE + (total[1] + total[2]))
  total = squareAdded(total, size, MINUS)
  rest = total[0] - ONE + (total[1] + total[2])
  return (size + rest / (TWO * size)) / scale


@wp.func
def signed(size: real, of: real) -> real:
  """'math.copysign' of a 'size' nought or more."""
  if wp.cast(of, wp.int64) < wp.int64(0):
    return MINUS * size
  return size


#  2. ONE BALL ON THE CLOTH


@wp.func
def rowOf(strokes: Strokes, lane: int, k: int) -> Row:
  """Ball 'k' of 'lane'."""
  place = strokes.place[lane, k]
  speed = strokes.speed[lane, k]
  spin = strokes.spin[lane, k]
  return Row(place[0], place[1], speed[0], speed[1], spin[0], spin[1],
             spin[2], real(strokes.settling[lane, k]))


@wp.func
def laid(strokes: Strokes, lane: int, k: int, ball: Row):
  """Makes ball 'k' of 'lane' the ball 'ball'."""
  strokes.place[lane, k] = wp.vec2d(ball[0], ball[1])
  strokes.speed[lane, k] = wp.vec2d(ball[2], ball[3])
  strokes.spin[lane, k] = wp.vec3d(ball[4], ball[5], ball[6])
  strokes.settling[lane, k] = int(ball[7])


@wp.func
def phaseOf(rules: HitRules, ball: Row) -> int:
  """As 'Cloth.phaseOf'."""
  if hypotOf(ball[2] - rules.radius * ball[5],
             ball[3] + rules.radius * ball[4]) > STILL:
    return SLIDING
  if hypotOf(ball[2], ball[3]) > STILL:
    return ROLLING
  if wp.abs(ball[6]) > STILL / rules.radius:
    return SPINNING
  return LYING


@wp.func
def spinningTime(cloth: ClothRules, spin: real) -> real:
  """As 'Cloth.spinningTime', the decay, tail and stop above nought."""
  if spin <= cloth.spinStop:
    return ZERO
  if spin <= cloth.knee:
    return cloth.spinTail * wp.log(spin / cloth.spinStop)
  return (spin - cloth.knee) / cloth.spinDecay + cloth.spinTail * wp.log(
    cloth.knee / cloth.spinStop)


@wp.func
def spinningAt(cloth: ClothRules, wz: real, time: real) -> real:
  """As 'Cloth.spinningAt'."""
  spin = wp.abs(wz)
  after = time
  if spin > cloth.knee:
    steady = (spin - cloth.knee) / cloth.spinDecay
    if time <= steady:
      return signed(spin - cloth.spinDecay * time, wz)
    after = time - steady
    spin = cloth.knee
  left = spin * wp.exp(MINUS * after / cloth.spinTail)
  if left > cloth.spinStop:
    return signed(left, wz)
  return ZERO


@wp.func
def phaseTime(rules: HitRules, cloth: ClothRules, ball: Row,
              phase: int) -> real:
  """As 'Cloth.phaseTime'."""
  if phase == SLIDING:
    slip = hypotOf(ball[2] - rules.radius * ball[5],
                   ball[3] + rules.radius * ball[4])
    return TWO * slip / cloth.slides
  if phase == ROLLING:
    return hypotOf(ball[2], ball[3]) / cloth.slow
  if phase == SPINNING:
    return spinningTime(cloth, wp.abs(ball[6]))
  return ENDLESS


@wp.func
def quickening(rules: HitRules, cloth: ClothRules, ball: Row,
               phase: int) -> wp.vec2d:
  """As 'Cloth.accelerationOf'."""
  if phase == SLIDING:
    sx = ball[2] - rules.radius * ball[5]
    sy = ball[3] + rules.radius * ball[4]
    slip = hypotOf(sx, sy)
    return wp.vec2d(MINUS * cloth.push * sx / slip,
                    MINUS * cloth.push * sy / slip)
  if phase == ROLLING:
    speed = hypotOf(ball[2], ball[3])
    return wp.vec2d(MINUS * cloth.slow * ball[2] / speed,
                    MINUS * cloth.slow * ball[3] / speed)
  return wp.vec2d(ZERO, ZERO)


@wp.func
def movedOn(rules: HitRules, cloth: ClothRules, ball: Row, phase: int,
            span: real) -> Row:
  """As 'Cloth.moved', the dots left as they are."""
  if phase == SPINNING:
    return Row(ball[0], ball[1], ZERO, ZERO, ZERO, ZERO,
               spinningAt(cloth, ball[6], span), ball[7])
  wz = signed(wp.max(wp.abs(ball[6]) - cloth.spinDecay * span, ZERO),
              ball[6])
  if phase == LYING:
    return Row(ball[0], ball[1], ZERO, ZERO, ZERO, ZERO, wz, ball[7])
  a = quickening(rules, cloth, ball, phase)
  x = ball[0] + ball[2] * span + HALF * a[0] * span * span
  y = ball[1] + ball[3] * span + HALF * a[1] * span * span
  vx = ball[2] + a[0] * span
  vy = ball[3] + a[1] * span
  if phase == SLIDING:
    return Row(x, y, vx, vy, ball[4] + cloth.turn * a[1] * span,
               ball[5] - cloth.turn * a[0] * span, wz, ball[7])
  return Row(x, y, vx, vy, MINUS * vy / rules.radius, vx / rules.radius,
             wz, ball[7])


@wp.func
def settledAs(rules: HitRules, cloth: ClothRules, before: Row, after: Row,
              phase: int, end: real, span: real) -> Row:
  """'after', the ball 'before' 'span' on in 'phase', settled into the
  next phase if this one, lasting 'end', is over: as 'Cloth.phaseEnded',
  'settled' and 'rolledBack' have it."""
  if end > span and (phase != ROLLING
                     or hypotOf(after[2], after[3]) > STILL):
    return after
  if phase == SLIDING:
    return Row(after[0], after[1], after[2], after[3],
               MINUS * after[3] / rules.radius, after[2] / rules.radius,
               after[6], after[7])
  if phase == SPINNING:
    return Row(after[0], after[1], ZERO, ZERO, ZERO, ZERO, ZERO, after[7])
  speed = hypotOf(before[2], before[3])
  if before[7] != ZERO or cloth.back <= ZERO or speed <= STILL:
    return Row(after[0], after[1], ZERO, ZERO, ZERO, ZERO, after[6],
               after[7])
  vx = MINUS * cloth.back * before[2] / speed
  vy = MINUS * cloth.back * before[3] / speed
  return Row(after[0], after[1], vx, vy, MINUS * vy / rules.radius,
             vx / rules.radius, after[6], ONE)


@wp.func
def advancedBy(rules: HitRules, cloth: ClothRules, ball: Row,
               seconds: real) -> Row:
  """As 'Cloth.advanced', the dots left as they are."""
  out = ball
  passed = real(0.0)
  while passed < seconds:
    phase = phaseOf(rules, out)
    end = phaseTime(rules, cloth, out, phase)
    span = wp.min(seconds - passed, end)
    after = movedOn(rules, cloth, out, phase, span)
    out = settledAs(rules, cloth, out, after, phase, end, span)
    passed = passed + span
  return out


#  3. THE NEXT EVENT OF A GLIDE


@wp.func
def sooner(first: real, time: real) -> real:
  """The sooner of two times, 'NONE' being never."""
  if time <= ZERO:
    return first
  if first <= ZERO:
    return time
  return wp.min(first, time)


@wp.func
def firstRoot(a: real, b: real, c: real) -> real:
  """As '_motion._firstRoot'; 'NONE' if it never falls to nought."""
  if wp.abs(a) < real(1e-12):
    if b < ZERO:
      return MINUS * c / b
    return NONE
  disc = b * b - real(4.0) * a * c
  if disc < ZERO:
    return NONE
  q = MINUS * HALF * (b + signed(wp.sqrt(disc), b))
  if q == ZERO:
    return sooner(NONE, q / a)
  return sooner(q / a, c / q)


@wp.func
def hitTime(rules: HitRules, cloth: ClothRules, ball: Row, phase: int,
            span: real) -> real:
  """As 'Motion.hitTime' on a table without pockets; 'NONE' for a ball
  that reaches no cushion within 'span'."""
  if phase < ROLLING:
    return NONE
  a = quickening(rules, cloth, ball, phase)
  first = real(-1.0)
  for side in range(4):
    sided = _away(rules, ball[0], ball[1], side)
    gap = sided[0] - cloth.reach
    if gap <= TOUCH:
      gap = wp.max(gap, ZERO) + HALF * TOUCH
    time = firstRoot(HALF * (sided[1] * a[0] + sided[2] * a[1]),
                     sided[1] * ball[2] + sided[2] * ball[3], gap)
    if time <= span:
      first = sooner(first, time)
  return first


@wp.func
def quarticOf(rules: HitRules, cloth: ClothRules, one: Row, phase: int,
              other: Row, otherPhase: int) -> Quartic:
  """The quartic 'Motion.meetTime' asks the first root of, for two balls
  in 'phase' and 'otherPhase', one of them moving."""
  v = wp.vec2d(ZERO, ZERO)
  if phase >= ROLLING:
    v = wp.vec2d(one[2], one[3])
  w = wp.vec2d(ZERO, ZERO)
  if otherPhase >= ROLLING:
    w = wp.vec2d(other[2], other[3])
  a = quickening(rules, cloth, one, phase)
  b = quickening(rules, cloth, other, otherPhase)
  cx = other[0] - one[0]
  cy = other[1] - one[1]
  bx = w[0] - v[0]
  by = w[1] - v[1]
  ax = HALF * (b[0] - a[0])
  ay = HALF * (b[1] - a[1])
  reach = TWO * rules.radius
  gap = cx * cx + cy * cy - reach * reach
  #  As '_motion._watched'.
  near = TWO * reach * TOUCH
  if gap <= near:
    gap = wp.max(gap, ZERO) + HALF * near
  return Quartic(ax * ax + ay * ay, TWO * (ax * bx + ay * by),
                 bx * bx + by * by + TWO * (ax * cx + ay * cy),
                 TWO * (bx * cx + by * cy), gap)


@wp.func
def rootless(q: Quartic, span: real) -> bool:
  """As '_motion._rootless', its hair as '_motion._hairOf' has it."""
  if span >= real(1e6):
    return False
  square = span * span
  a = q[0] * square * square
  b = q[1] * square * span
  c = q[2] * square
  d = q[3] * span
  e = q[4]
  sums = wp.abs(a) + wp.abs(b) + wp.abs(c) + wp.abs(d) + wp.abs(e)
  bend = real(6.0) * wp.abs(q[0]) * square + \
    real(3.0) * wp.abs(q[1]) * span + wp.abs(q[2])
  off = ONE + span
  hair = real(1e-6) + real(1e-9) * sums + real(4e-12) * off * off * bend
  todo = Pieces()
  todo[0] = Piece(e, e + real(0.25) * d, e + HALF * d + c / real(6.0),
                  e + real(0.75) * d + HALF * c + real(0.25) * b,
                  e + d + c + b + a, ZERO)
  count = int(1)
  while count > 0:
    count = count - 1
    p = todo[count]
    if p[0] > hair and p[1] > hair and p[2] > hair and p[3] > hair and \
        p[4] > hair:
      continue
    if p[0] <= hair or p[4] <= hair or p[5] >= real(_HALVED):
      return False
    q0 = HALF * (p[0] + p[1])
    q1 = HALF * (p[1] + p[2])
    q2 = HALF * (p[2] + p[3])
    q3 = HALF * (p[3] + p[4])
    r0 = HALF * (q0 + q1)
    r1 = HALF * (q1 + q2)
    r2 = HALF * (q2 + q3)
    s0 = HALF * (r0 + r1)
    s1 = HALF * (r1 + r2)
    middle = HALF * (s0 + s1)
    todo[count] = Piece(p[0], q0, r0, s0, middle, p[5] + ONE)
    todo[count + 1] = Piece(middle, s1, r2, q3, p[4], p[5] + ONE)
    count = count + 2
  return True


#  4. WHO TOUCHES


@wp.func
def contactsNow(rules: HitRules, strokes: Strokes, lane: int) -> wp.vec3i:
  """The contacts of each ball of 'lane' that is awake, as 'contactsOf'
  tells them, with the balls awake alone: where one asleep lies in the
  arrays is where it fell asleep, not where it is."""
  place = strokes.place[lane]
  speed = strokes.speed[lane]
  awake = int(15)
  for k in range(3):
    if strokes.wakes[lane, k] < ZERO:
      awake = awake | (1 << (4 + k))
  out = wp.vec3i(0, 0, 0)
  for k in range(3):
    if strokes.wakes[lane, k] < ZERO:
      out[k] = contactsOf(rules, place, speed, k) & awake
  return out


@wp.func
def begunNow(strokes: Strokes, lane: int, now: wp.vec3i):
  """Writes the contacts of 'now' that were not going on, those of one
  moment one group, and has 'now' going on. A lane whose room for them
  may run out is 'ODD'."""
  before = strokes.logged[lane]
  if before + MOST_BEGUN > strokes.events.shape[1]:
    strokes.status[lane] = ODD
    return
  events = strokes.events[lane]
  logged = int(before)
  for k in range(3):
    fresh = now[k] & (~strokes.going[lane, k])
    if fresh != 0:
      logged = loggedOf(events, logged, strokes.groups[lane], k, fresh, 3)
    strokes.going[lane, k] = now[k]
  if logged != before:
    strokes.logged[lane] = logged
    strokes.groups[lane] = strokes.groups[lane] + 1


#  5. THROUGH HITS


@wp.func
def fastestOf(rules: HitRules, cloth: ClothRules, strokes: Strokes,
              lane: int) -> real:
  """As 'Motion._fastestOf', 'Motion.energyOf' within it."""
  stored = real(0.0)
  for k in range(3):
    place = strokes.place[lane, k]
    for side in range(4):
      away = _away(rules, place[0], place[1], side)[0]
      apart = wp.sqrt(away * away + rules.drop * rules.drop)
      if rules.radius - apart > ZERO:
        work = rules.radius * (cloth.reach - away) - HALF * (
          cloth.reach * rules.radius - away * apart)
        if rules.drop != ZERO:
          work = work - HALF * rules.drop * rules.drop * wp.log(
            (cloth.reach + rules.radius) / (away + apart))
        stored = stored + cloth.storing * wp.max(work, ZERO)
  for i in range(3):
    for j in range(i + 1, 3):
      dx = strokes.place[lane, j][0] - strokes.place[lane, i][0]
      dy = strokes.place[lane, j][1] - strokes.place[lane, i][1]
      given = TWO * rules.radius - wp.sqrt(dx * dx + dy * dy)
      if given > ZERO:
        stored = stored + real(0.25) * cloth.swing * cloth.swing * given * \
          given
  moving = wp.vec3d(ZERO, ZERO, ZERO)
  for k in range(3):
    ball = rowOf(strokes, lane, k)
    spin = ball[4] * ball[4] + ball[5] * ball[5] + ball[6] * ball[6]
    moving[k] = real(0.5e-6) * (
      ball[2] * ball[2] + ball[3] * ball[3]
      + real(0.4) * rules.radius * rules.radius * spin)
  energy = real(1e6) * (summed(moving) + real(1e-6) * stored)
  return real(1.05) * wp.sqrt(TWO * energy) + cloth.back + ONE


@wp.func
def dozed(rules: HitRules, cloth: ClothRules, strokes: Strokes, lane: int,
          k: int, now: real, fastest: real):
  """As 'Hits._doze'."""
  ball = rowOf(strokes, lane, k)
  phase = phaseOf(rules, ball)
  if phase >= ROLLING:
    for side in range(4):
      if _away(rules, ball[0], ball[1], side)[0] - cloth.reach <= TOUCH:
        return
  until = phaseTime(rules, cloth, ball, phase)
  hit = hitTime(rules, cloth, ball, phase, until)
  if hit > ZERO:
    until = hit
  until = until + now
  for j in range(3):
    if j != k:
      when = now
      if strokes.wakes[lane, j] >= ZERO:
        when = strokes.fell[lane, j]
      other = strokes.place[lane, j]
      gap = hypotOf(ball[0] - other[0], ball[1] - other[1]) - \
        TWO * rules.radius
      until = wp.min(until, (gap + fastest * (now + when))
                     / (TWO * fastest))
  if until - now > DOZE:
    strokes.fell[lane, k] = now
    strokes.wakes[lane, k] = until


@wp.func
def slatedOn(rules: HitRules, place: wp.array(dtype=wp.vec2d),
             speed: wp.array(dtype=wp.vec2d),
             spin: wp.array(dtype=wp.vec3d),
             settling: wp.array(dtype=wp.int32), k: int, lift: real,
             step: real, plain: bool):
  """As '_hits_kernels.slated', but for the dots, left as they are; and
  in a 'plain' step, one 'Hits' takes in Python, a side spin just gone
  keeps its sign, as '_motion._slate' has it."""
  bearing = wp.max(rules.gravity - lift, ZERO)
  vx = speed[k][0]
  vy = speed[k][1]
  wx = spin[k][0]
  wy = spin[k][1]
  wz = spin[k][2]
  sx = vx - rules.radius * wy
  sy = vy + rules.radius * wx
  slip = wp.sqrt(sx * sx + sy * sy)
  if slip > ZERO:
    size = wp.min(rules.sliding * bearing * step, slip / ROLL) / slip
    jx = -sx * size
    jy = -sy * size
    vx = vx + jx
    vy = vy + jy
    wx = wx + rules.radius * jy / rules.inertia
    wy = wy - rules.radius * jx / rules.inertia
  decay = rules.spinDecay * bearing / rules.gravity * step
  left = wp.max(wp.abs(wz) - decay, ZERO)
  if left > ZERO or plain:
    left = signed(left, wz)
  speed[k] = wp.vec2d(vx, vy)
  spin[k] = wp.vec3d(wx, wy, left)
  place[k] = place[k] + wp.vec2d(vx * step, vy * step)
  if wp.sqrt(vx * vx + vy * vy) > rules.settleSpeed:
    settling[k] = 0


@wp.func
def alone(rules: HitRules, strokes: Strokes, lane: int, k: int, begun: real,
          left: real, wake: real) -> real:
  """Steps ball 'k' of 'lane', the only one awake, off the cushions it
  touches, from 'begun' on, till it touches none, 'left' has passed or
  another must 'wake'; returns when. Most steps of a stroke are such, so
  they are taken here with nothing asked of the balls asleep; they are
  the steps 'throughHits' would take."""
  place = strokes.place[lane][k:k + 1]
  speed = strokes.speed[lane][k:k + 1]
  spin = strokes.spin[lane][k:k + 1]
  settling = strokes.settling[lane][k:k + 1]
  used = real(begun)
  going = int(strokes.going[lane, k])
  while used < left and used < wake:
    now = contactsOf(rules, place, speed, 0)
    if now != going:
      told = wp.vec3i(0, 0, 0)
      told[k] = now
      begunNow(strokes, lane, told)
      going = now
      if now == 0 or strokes.status[lane] == ODD:
        break
    step = wp.min(rules.cushionStep, left - used)
    lift = cushionsPushed(rules, place, speed, spin, 0, step)
    slatedOn(rules, place, speed, spin, settling, 0, lift, step, False)
    used = used + step
  return used


@wp.func
def pushedOn(rules: HitRules, strokes: Strokes, lane: int, now: wp.vec3i,
             step: real):
  """Pushes the balls of 'lane' off what each touches 'now' for 'step',
  as 'hitsRun' does, by the same functions, their lifts told."""
  place = strokes.place[lane]
  speed = strokes.speed[lane]
  spin = strokes.spin[lane]
  lift = strokes.lift[lane]
  for k in range(3):
    lift[k] = ZERO
    if now[k] & 15 != 0:
      lift[k] = cushionsPushed(rules, place, speed, spin, k, step)
  for k in range(3):
    for m in range(k + 1, 3):
      if (now[k] >> (4 + m)) & 1 == 1:
        pairPushed(rules, place, speed, spin, lift, 0, k, m, step)


@wp.func
def throughHits(rules: HitRules, cloth: ClothRules, strokes: Strokes,
                lane: int, left: real) -> real:
  """Steps the balls of 'lane', touching something, through their hits
  till all are clear, or for 'left' seconds, and returns how long it
  took: as 'Hits.run' does, by its kernel or in Python, those that
  cannot touch anything for a while asleep."""
  fastest = fastestOf(rules, cloth, strokes, lane)
  for k in range(3):
    if strokes.going[lane, k] == 0:
      dozed(rules, cloth, strokes, lane, k, ZERO, fastest)
  used = real(0.0)
  while used < left:
    awake = int(0)
    last = int(0)
    wake = real(ENDLESS)
    for k in range(3):
      wakes = strokes.wakes[lane, k]
      if wakes >= ZERO and wakes <= used:
        laid(strokes, lane, k, advancedBy(
          rules, cloth, rowOf(strokes, lane, k),
          used - strokes.fell[lane, k]))
        strokes.wakes[lane, k] = NONE
      if strokes.wakes[lane, k] < ZERO:
        awake = awake + 1
        last = k
      else:
        wake = wp.min(wake, strokes.wakes[lane, k])
    if awake == 1 and strokes.going[lane, last] != 0:
      used = alone(rules, strokes, lane, last, used, left, wake)
      if strokes.going[lane, last] == 0 or strokes.status[lane] == ODD:
        break
      continue
    now = contactsNow(rules, strokes, lane)
    begunNow(strokes, lane, now)
    touching = now[0] | now[1] | now[2]
    if touching == 0 or strokes.status[lane] == ODD:
      break
    #  A ball awake, touching nothing, is the cloth's to move: Python
    #  takes such a step itself.
    loose = int(0)
    for k in range(3):
      if strokes.wakes[lane, k] < ZERO and now[k] == 0:
        if stirs(strokes.speed[lane], strokes.spin[lane], k):
          loose = 1
    step = rules.cushionStep
    if touching >= 16:
      step = rules.caromStep
    step = wp.min(step, left - used)
    pushedOn(rules, strokes, lane, now, step)
    used = used + step
    for k in range(3):
      if now[k] != 0:
        slatedOn(rules, strokes.place[lane], strokes.speed[lane],
                 strokes.spin[lane], strokes.settling[lane], k,
                 strokes.lift[lane, k], step, loose != 0)
      elif strokes.wakes[lane, k] < ZERO:
        if stirs(strokes.speed[lane], strokes.spin[lane], k):
          laid(strokes, lane, k, advancedBy(
            rules, cloth, rowOf(strokes, lane, k), step))
          dozed(rules, cloth, strokes, lane, k, used, fastest)
  for k in range(3):
    if strokes.wakes[lane, k] >= ZERO:
      laid(strokes, lane, k, advancedBy(
        rules, cloth, rowOf(strokes, lane, k),
        used - strokes.fell[lane, k]))
      strokes.wakes[lane, k] = NONE
  return used


#  6. OVER THE CLOTH


@wp.func
def meeting(rules: HitRules, cloth: ClothRules, strokes: Strokes, lane: int,
            phases: wp.vec3i, span: real) -> real:
  """How long until two balls of 'lane' meet, in 'phases', if they do
  within 'span', as 'Motion.meetTime' finds it; 'NONE' if none do. Where
  a root must be asked for the lane 'ASKS'; once told, it counts."""
  first = real(-1.0)
  wanted = int(0)
  for i in range(3):
    for j in range(i + 1, 3):
      pair = i + j - 1
      if (strokes.known[lane] >> pair) & 1 == 1:
        first = sooner(first, strokes.root[lane, pair])
      elif phases[i] >= ROLLING or phases[j] >= ROLLING:
        q = quarticOf(rules, cloth, rowOf(strokes, lane, i), phases[i],
                      rowOf(strokes, lane, j), phases[j])
        if not rootless(q, span):
          strokes.quartic[lane, pair] = q
          wanted = wanted | (1 << pair)
  strokes.known[lane] = wanted
  if wanted != 0:
    strokes.span[lane] = span
    strokes.status[lane] = ASKS
  return first


@wp.func
def sunk(rules: HitRules, cloth: ClothRules, strokes: Strokes, lane: int,
         phases: wp.vec3i) -> bool:
  """Whether 'Motion._neverSunk' would raise."""
  for k in range(3):
    if phases[k] >= ROLLING:
      place = strokes.place[lane, k]
      for side in range(4):
        if cloth.reach - _away(rules, place[0], place[1], side)[0] > SUNK:
          return True
      for j in range(3):
        if j != k:
          dx = strokes.place[lane, j][0] - place[0]
          dy = strokes.place[lane, j][1] - place[1]
          if TWO * rules.radius - wp.sqrt(dx * dx + dy * dy) > SUNK:
            return True
  return False


@wp.func
def glided(rules: HitRules, cloth: ClothRules, strokes: Strokes, lane: int,
           left: real) -> real:
  """Moves the balls of 'lane', touching nothing, over the cloth to the
  next event, or for 'left' seconds, and returns how long it took, as
  'Motion.glided' does, the contacts beginning there written. A lane that
  'ASKS' for a root has not moved; one a glide leaves sunk is 'ODD'."""
  phases = wp.vec3i(0, 0, 0)
  ends = wp.vec3d(ZERO, ZERO, ZERO)
  span = real(left)
  for k in range(3):
    ball = rowOf(strokes, lane, k)
    phases[k] = phaseOf(rules, ball)
    ends[k] = phaseTime(rules, cloth, ball, phases[k])
    span = wp.min(span, ends[k])
  event = meeting(rules, cloth, strokes, lane, phases, span)
  if strokes.status[lane] == ASKS:
    return ZERO
  for k in range(3):
    event = sooner(event, hitTime(rules, cloth, rowOf(strokes, lane, k),
                                  phases[k], span))
  if event > ZERO:
    span = event
  for k in range(3):
    ball = rowOf(strokes, lane, k)
    after = movedOn(rules, cloth, ball, phases[k], span)
    laid(strokes, lane, k, settledAs(rules, cloth, ball, after, phases[k],
                                     ends[k], span))
  if sunk(rules, cloth, strokes, lane, phases):
    strokes.status[lane] = ODD
  begunNow(strokes, lane, contactsNow(rules, strokes, lane))
  return span


@wp.kernel
def strokeRun(rules: HitRules, cloth: ClothRules, seconds: real,
              strokes: Strokes):
  """Plays the stroke of a lane on, its balls struck already, for
  'seconds' in all, as 'Motion.played' does: 'DONE' then; or till it
  'ASKS' for a root, to be launched again once 'root' and 'known' tell
  it, or is found 'ODD'."""
  lane = wp.tid()
  if strokes.status[lane] >= DONE:
    return
  strokes.status[lane] = RUNS
  passed = real(strokes.passed[lane])
  while passed < seconds:
    now = contactsNow(rules, strokes, lane)
    if now[0] | now[1] | now[2] != 0:
      for k in range(3):
        strokes.going[lane, k] = now[k]
      passed = passed + throughHits(rules, cloth, strokes, lane,
                                    seconds - passed)
    else:
      for k in range(3):
        strokes.going[lane, k] = 0
      passed = passed + glided(rules, cloth, strokes, lane,
                               seconds - passed)
    if strokes.status[lane] != RUNS:
      break
  strokes.passed[lane] = passed
  if strokes.status[lane] == RUNS:
    strokes.status[lane] = DONE
