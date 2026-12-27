"""
The Warp kernel 'played' plays tables on through time by '_physics',
as the research's 'Physics.played' does: a span of time to a table,
its step, then the next. Every table of a launch is played by itself,
in its own steps, so one alone and one among hundreds come out the
same.

What the game needs besides is here, and is the game's own, not the
research's:

- REST. In the research a roll ends by fading, a little less than a
  third of the speed gone each step, and never quite. Here a ball
  slower than 'still', its roll too, on which nothing pushes harder
  than the cloth holds ('Physics.holds'), lies still, spinning in place
  for as long as the cloth lets it; a table whose balls all lie wholly
  still has ended. Both nought, it is never done but to a ball with no
  speed at all.
- SAMPLES, 'rate' of them a second, in the game's numbers ('STATE' a
  ball, mm and mm/s): each between the beginning and the end of the
  step it falls in, in a straight line, which is how a ball goes
  through a step; its turn carried by its spin half way through the
  step. No step is ever cut for one, so they do not change the shot.
- TOUCHES, each told once as it begins: a ball closing on a cushion or
  another ball, faster than 'CLOSING', that is within 'TOUCH' of it or
  in it, timed where between the step's ends the two met; it goes on
  while they press by more than 'PRESS'. So a ball lying in a cushion
  by a hair has not touched it, and one struck into it has, at nought.
  The three hairs are the game's own ('_motion'), in metres.

A launch hands a table back when it has ended, when its samples fill
'states', or when 'events' might not hold another step's touches; the
next launch goes on from there, the same as if it had never stopped: a
step whose samples do not all fit is not taken, and is reckoned again,
to the last digit, by the next.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from .._hits_kernels import turned
from .._motion import _CLOSING, _PRESS, _TOUCH
from ._measures import cushionOf
from ._parts import TableBall, real
from ._physics import Physics, _spanOf, _stepped, clearOf, depthIn
from ._physics import heldApart, heldOff, lies, overlapOf

wp.config.log_level = wp.LOG_WARNING
#  Warp's own flags bid the compiler draw far more functions into one
#  another than it would: 6 s to compile for 3.7 without, and shots no
#  more than a twentieth quicker (2026-12-26).
wp.set_module_options({'enable_backward': False,
                       'cpu_compiler_flags': '-march=native'})

#  mm in a metre.
MILLI = 1000.0
TOUCH = _TOUCH / MILLI
PRESS = _PRESS / MILLI
CLOSING = _CLOSING / MILLI
#  How little time left of a play is not played, in seconds; and a
#  sample due this little after a step's end is taken in it.
DONE = 1e-9
#  How a table came to be handed back for good ('ended').
RESTED = 1
LONGEST = 2
#  The touches going on in a table not yet begun ('goings').
UNSEEN = -1


@wp.struct
class PlayRules:
  """How tables are played: 'longest' seconds at the most, the last
  step 'cut' to end there or not; 'rate' samples a second, nought for
  none; and the speed a ball is 'still' under, m/s ('REST')."""
  longest: real
  rate: real
  still: real
  cut: wp.int32


@wp.func
def pushed(physics: Physics, numbers: wp.array(dtype=real),
           hidden: wp.array(dtype=real), balls: wp.array(dtype=TableBall),
           k: int) -> bool:
  """Whether a cushion or another ball pushes ball 'k' harder than the
  cloth holds a ball lying still against."""
  given = physics.given
  ball = balls[k]
  for side in range(4):
    depth = depthIn(given, cushionOf(given, side), ball)
    if depth > real(0.0) and not heldOff(physics, numbers, hidden, depth):
      return True
  for j in range(balls.shape[0]):
    if j != k and not clearOf(given, ball, balls[j]):
      overlap = overlapOf(given, ball, balls[j])
      if overlap > real(0.0) and not heldApart(physics, numbers, hidden,
                                               overlap):
        return True
  return False


@wp.func
def settled(physics: Physics, numbers: wp.array(dtype=real),
            hidden: wp.array(dtype=real), still: real,
            balls: wp.array(dtype=TableBall), k: int) -> int:
  """Lays ball 'k' at rest where it is if it is slower than 'still',
  its roll too, and nothing pushes it harder than the cloth holds,
  spinning about the upright still if its rim is not that slow. Returns
  one if it then lies wholly still, else nought."""
  ball = balls[k]
  most = still / physics.given.RADIUS
  if (ball[2] * ball[2] + ball[3] * ball[3] > still * still
      or ball[4] * ball[4] + ball[5] * ball[5] > most * most
      or pushed(physics, numbers, hidden, balls, k)):
    return 0
  upright = ball[6]
  if wp.abs(upright) <= most:
    upright = real(0.0)
  balls[k] = TableBall(ball[0], ball[1], real(0.0), real(0.0), real(0.0),
                       real(0.0), upright)
  if upright == real(0.0):
    return 1
  return 0


@wp.func
def contactOf(physics: Physics, balls: wp.array(dtype=TableBall), k: int,
              bit: int) -> wp.vec2d:
  """Ball 'k's contact numbered 'bit', a cushion's number or 4 on
  another ball's: how deep it is, below nought off it, and how fast it
  closes, m/s."""
  given = physics.given
  ball = balls[k]
  if bit < 4:
    cushion = cushionOf(given, bit)
    return wp.vec2d(depthIn(given, cushion, ball),
                    -(ball[2] * cushion[0] + ball[3] * cushion[1]))
  other = balls[bit - 4]
  gapX = other[0] - ball[0]
  gapY = other[1] - ball[1]
  overlap = overlapOf(given, ball, other)
  closing = -(gapX * (other[2] - ball[2]) + gapY * (other[3] - ball[3]))
  return wp.vec2d(overlap, closing / (real(2.0) * given.RADIUS - overlap))


@wp.func
def touchesLogged(physics: Physics, balls: wp.array(dtype=TableBall),
                  after: wp.array(dtype=TableBall), begun: real, span: real,
                  longest: real, going: wp.array(dtype=wp.int32),
                  events: wp.array(dtype=wp.vec4d), logged: int) -> int:
  """Writes to 'events' the touches beginning in the step from 'balls'
  at 'begun' to 'after' 'span' seconds later, each (time, kind, first,
  second), kind 0 a cushion, 1 another ball, a pair once; none past
  'longest'. 'going' holds the touches going on, a ball's as bits.
  Returns how many events there are now."""
  count = balls.shape[0]
  out = logged
  for k in range(count):
    now = int(0)
    for bit in range(4 + count):
      if bit - 4 == k:
        continue
      if bit >= 4 and clearOf(physics.given, after[k], after[bit - 4]):
        continue
      met = contactOf(physics, after, k, bit)
      if (going[k] >> bit) & 1 == 1:
        if met[0] > real(PRESS) or (met[0] > real(-TOUCH)
                                    and met[1] > real(CLOSING)):
          now = now | (1 << bit)
        continue
      if met[0] <= real(-TOUCH) or met[1] <= real(CLOSING):
        continue
      now = now | (1 << bit)
      if bit - 4 >= 0 and bit - 4 < k:
        continue
      was = contactOf(physics, balls, k, bit)
      time = begun
      if was[0] < real(0.0):
        time = begun + span
        if met[0] > real(0.0):
          time = begun - span * was[0] / (met[0] - was[0])
      if time > longest:
        continue
      kind = real(0.0)
      second = bit
      if bit >= 4:
        kind = real(1.0)
        second = bit - 4
      events[out] = wp.vec4d(time, kind, real(k), real(second))
      out = out + 1
    going[k] = now
  return out


@wp.func
def between(one: TableBall, other: TableBall, share: real) -> TableBall:
  """The ball 'share' of the way through a step from 'one' to 'other',
  each number in a straight line; 'other' itself at its end."""
  if share >= real(1.0):
    return other
  return one + (other - one) * share


@wp.func
def turnedOn(turn: wp.vec4d, one: TableBall, other: TableBall,
             seconds: real) -> wp.vec4d:
  """'turn', scalar first, 'seconds' into a step from 'one' to 'other',
  by the spin half way through it."""
  if lies(one) and lies(other):
    return turn
  half = real(0.5) * seconds
  return turned(turn, (one[4] + other[4]) * half, (one[5] + other[5]) * half,
                (one[6] + other[6]) * half)


@wp.func
def sampled(ball: TableBall, turn: wp.vec4d,
            row: wp.array(dtype=real)):
  """Writes 'ball', turned 'turn', to 'row' as a sample holds a ball,
  in mm and mm/s."""
  row[0] = ball[0] * real(MILLI)
  row[1] = ball[1] * real(MILLI)
  for k in range(4):
    row[2 + k] = turn[k]
  row[6] = ball[2] * real(MILLI)
  row[7] = ball[3] * real(MILLI)
  row[8] = ball[4]
  row[9] = ball[5]
  row[10] = ball[6]
  row[11] = real(0.0)


@wp.kernel
def played(physics: Physics, rules: PlayRules,
           numbers: wp.array(dtype=real),
           balls: wp.array2d(dtype=TableBall),
           turns: wp.array2d(dtype=wp.vec4d),
           clocks: wp.array(dtype=real), goings: wp.array2d(dtype=wp.int32),
           taken: wp.array(dtype=wp.int32), ended: wp.array(dtype=wp.int32),
           afters: wp.array2d(dtype=TableBall),
           loads: wp.array2d(dtype=real), hiddens: wp.array2d(dtype=real),
           states: wp.array4d(dtype=real), filled: wp.array(dtype=wp.int32),
           events: wp.array2d(dtype=wp.vec4d),
           logs: wp.array(dtype=wp.int32),
           steps: wp.array2d(dtype=wp.int32)):
  """Plays each table of 'balls' on, turned 'turns', from its time in
  'clocks', until it has 'ended', or its 'states' or its 'events' are
  full: 'filled' samples are written, the first the 'taken'th of the
  shot, and 'logs' touches; 'goings' are the touches going on,
  'afters', 'loads' and 'hiddens' room to reckon in. 'steps' counts
  the steps taken in all: long, fine and finest. A table begins
  with its clock at nought and its touches 'UNSEEN'."""
  table = wp.tid()
  mine = balls[table]
  turn = turns[table]
  going = goings[table]
  after = afters[table]
  load = loads[table]
  hidden = hiddens[table]
  event = events[table]
  count = mine.shape[0]
  fresh = 4 * count + count * count
  room = states.shape[1]
  clock = clocks[table]
  number = taken[table]
  written = int(0)
  logged = int(0)
  every = real(0.0)
  if rules.rate > real(0.0):
    every = real(1.0) / rules.rate
  if going[0] == UNSEEN:
    #  What a ball is struck into as the shot begins, it touches then.
    for k in range(count):
      going[k] = 0
    logged = touchesLogged(physics, mine, mine, clock, real(0.0),
                           rules.longest, going, event, logged)
  while ended[table] == 0:
    if logged + fresh > event.shape[0]:
      break
    if rules.rate > real(0.0) and written >= room:
      break
    still = int(0)
    for k in range(count):
      still = still + settled(physics, numbers, hidden, rules.still, mine, k)
    if still == count:
      ended[table] = RESTED
    elif rules.longest - clock <= real(DONE):
      ended[table] = LONGEST
    if ended[table] != 0:
      if rules.rate > real(0.0):
        for k in range(count):
          sampled(mine[k], turn[k], states[table][written][k])
        written = written + 1
        number = number + 1
      break
    span = _spanOf(physics, numbers, hidden, mine)
    pace = int(0)
    if span == physics.given.FINE:
      pace = 1
    elif span == physics.given.FINEST:
      pace = 2
    if rules.cut != 0:
      span = wp.min(span, rules.longest - clock)
    _stepped(physics, numbers, hidden, mine, span, after, load)
    until = clock + span
    logged = touchesLogged(physics, mine, after, clock, span,
                           rules.longest, going, event, logged)
    if rules.rate > real(0.0):
      last = wp.min(until, rules.longest) + real(DONE)
      while real(number) * every <= last and written < room:
        since = real(number) * every - clock
        share = since / span
        for k in range(count):
          sampled(between(mine[k], after[k], share),
                  turnedOn(turn[k], mine[k], after[k], since),
                  states[table][written][k])
        written = written + 1
        number = number + 1
      if real(number) * every <= last:
        break
    share = real(1.0)
    if until > rules.longest + real(DONE):
      until = rules.longest
      share = (until - clock) / span
    for k in range(count):
      turn[k] = turnedOn(turn[k], mine[k], after[k], until - clock)
      mine[k] = between(mine[k], after[k], share)
    clock = until
    steps[table][pace] = steps[table][pace] + 1
  clocks[table] = clock
  taken[table] = number
  filled[table] = written
  logs[table] = logged
