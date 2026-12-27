"""
The Warp kernel 'played' plays tables on through time by '_physics',
as the research's 'Physics.played' does: a span of time to a table,
its step, then the next. Every table of a launch is played by itself,
in its own steps, so one alone and one among hundreds come out the
same.

What the game needs besides is here, and is the game's own, not the
research's:

- REST. In the research a roll ends by fading, a little less than a
  third of the speed gone each step, and never quite. Here a ball on
  the bed slower than 'still', its roll too, lies still, spinning in
  place for as long as the cloth lets it, if the cloth holds it against
  all that pushes it together ('settled'); one in the air, or pressed
  into the cloth and on its way up again, never does. A table whose
  balls all lie wholly still, or are off it, has ended. With 'still'
  nought a ball lies still only with no speed at all and nothing pushing
  it, which is the research's table.
- SAMPLES, 'rate' of them a second, in the game's numbers ('STATE' a
  ball, mm and mm/s): each between the beginning and the end of the
  step it falls in, in a straight line, which is how a ball goes through
  a step to within a hundredth of a mm, one in the air among them, the
  longest step being two thousandths of a second; its turn carried by
  its spin half way through the step. No step is ever cut for one, so
  they do not change the shot.
- TOUCHES, each told once as it begins: a ball closing on a cushion or
  another ball, faster than 'CLOSING', that is within 'TOUCH' of it or
  in it, timed where between the step's ends the two met; it goes on
  while they press by more than 'PRESS'. So a ball lying in a cushion
  by a hair has not touched it, and one struck into it has, as soon as it
  is through the 'HAIR' the research has a ball lie at a cushion by. The
  three are the game's own ('_motion'), in metres. A ball that flies over
  a cushion or another ball touches neither; that one lands on the cloth
  is no touch. One that has touched a cushion and is off the bed goes on
  touching it while it is over it ('over'): on a cushion's top a ball
  goes in hops, two hundred a second, and that is one cushion, not two
  hundred.
- OFF. A ball whose middle goes past where the cushion's cloth ends
  ('offOf') is off the table: that is told as a touch of its own, timed
  as its middle is there, and the ball laid aside at once where the game
  keeps the balls out of play, each in a place of its own ('parkedAt').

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
from . import _cloth_law as clothLaw
from . import _slate_law as slateLaw
from ._geometry import fromNose, gapOf, meetingOf, within
from ._heights import flies, lineOf, offOf
from ._measures import TableMeasures, cushionOf
from ._parts import BallChange, TableBall, real
from ._physics import AT_HAND, Physics, _depthOf, _kicked, _laidOff
from ._physics import _pressedIn, _spanOf, _stepped, among, lies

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
#  The touches going on in a table not yet begun, and those of a ball told
#  as off the table ('goings').
UNSEEN = -1
GONE = -2
#  The kinds of touch as 'events' has them: a cushion, another ball, and
#  a ball off the table.
CUSHION = 0
BALL = 1
OFF = 2


@wp.struct
class PlayRules:
  """How tables are played: 'longest' seconds at the most, the last
  step 'cut' to end there or not; 'rate' samples a second, nought for
  none; the speed a ball is 'still' under, m/s ('REST'); and where the
  balls off the table are kept, 'parked', and how far 'apart', in metres
  ('parkedAt')."""
  longest: real
  rate: real
  still: real
  parked: real
  apart: real
  cut: wp.int32


@wp.func
def slower(given: TableMeasures, ball: TableBall, most: real) -> bool:
  """Whether 'ball' is on the bed and no faster than 'most' m/s, its roll
  neither."""
  if flies(ball):
    return False
  turn = most / given.RADIUS
  return (ball[2] * ball[2] + ball[3] * ball[3] <= most * most
          and ball[4] * ball[4] + ball[5] * ball[5] <= turn * turn)


@wp.func
def slowOf(given: TableMeasures, balls: wp.array(dtype=TableBall),
           owed: wp.array(dtype=wp.vec2d), most: real) -> wp.vec2i:
  """Which of 'balls' are on the bed and no faster than 'most' ('slower'),
  a bit to each, but for one that a faster one touches: that one is being
  struck, or left, and the research has the say; those off the table are
  among them. And which of these a cushion or another ball is at hand
  of."""
  count = balls.shape[0]
  slow = int(0)
  near = int(0)
  for k in range(count):
    if slower(given, balls[k], most):
      slow = slow | (1 << k)
      if not offOf(given, balls[k]) and _depthOf(given, lineOf(
          given, balls[k][7]), balls[k], owed[k]) > real(-AT_HAND):
        near = near | (1 << k)
  out = int(slow)
  for i in range(count):
    for j in range(i + 1, count):
      if not among(slow, i) and not among(slow, j):
        continue
      if not within(given, gapOf(balls[i], balls[j], owed[i], owed[j]),
                    real(AT_HAND)):
        continue
      if offOf(given, balls[i]) or offOf(given, balls[j]):
        continue
      both = (1 << i) | (1 << j)
      near = near | both
      if not among(slow, i) or not among(slow, j):
        out = out & ~both
  return wp.vec2i(out, out & near)


@wp.func
def settled(physics: Physics, numbers: wp.array(dtype=real),
            hidden: wp.array(dtype=real), still: real,
            balls: wp.array(dtype=TableBall), owed: wp.array(dtype=wp.vec2d),
            kicks: wp.array(dtype=BallChange),
            loads: wp.array(dtype=real)) -> int:
  """Lays at rest, where it is, each of 'balls' that is on the bed and
  slower than 'still', its roll too, if the cloth holds it against all that
  pushes it together ('clothLaw.holds'): a ball in a cushion with another
  against it may be pushed harder by either than the cloth would hold it
  against, and go nowhere for all that. It goes on spinning in place if its
  rim is not that slow. A ball that is pushed counts as slower than 'still'
  where it goes no faster than it creeps besides ('clothLaw.creepOf').
  With 'still' nought the cloth holds no ball that anything pushes. Returns
  the balls held, a bit to each, and with them those off the table. 'kicks'
  and 'loads' are room to reckon in."""
  given = physics.given
  cloth = physics.cloth
  creeps = real(0.0)
  if still > real(0.0):
    #  The fastest any ball creeps that a cloth holds, however taught.
    creeps = clothLaw.creepOf(BallChange(
      cloth.DRAG * cloth.SPAN * given.GRAVITY * given.FINEST, real(0.0),
      real(0.0), real(0.0), real(0.0)))
  slow = slowOf(given, balls, owed, still + creeps)
  held = slow[0]
  if slow[1] != 0:
    _kicked(physics, numbers, hidden, balls, owed, ~slow[1], given.FINEST,
            kicks, loads)
  for k in range(balls.shape[0]):
    ball = balls[k]
    if not among(held, k) or offOf(given, ball):
      continue
    if not among(slow[1], k):
      if lies(ball):
        continue
      stays = slower(given, ball, still)
    else:
      change = kicks[k]
      load = real(1.0) + loads[k]
      stays = slower(given, ball, still + clothLaw.creepOf(change))
      pushed = not (change == BallChange() and load == real(1.0))
      if stays and pushed:
        stays = (still > real(0.0) and slateLaw.holds(load)
                 and clothLaw.holds(cloth, given, numbers, hidden, change,
                                    load, given.FINEST))
    if not stays:
      held = held & ~(1 << k)
      continue
    rested = TableBall()
    rested[0] = ball[0]
    rested[1] = ball[1]
    if wp.abs(ball[6]) > still / given.RADIUS:
      rested[6] = ball[6]
    balls[k] = rested
  return held


@wp.func
def contactOf(physics: Physics, balls: wp.array(dtype=TableBall), k: int,
              bit: int) -> wp.vec2d:
  """Ball 'k's contact numbered 'bit', a cushion's number or 4 on
  another ball's: how deep it is, below nought off it, and how fast it
  closes, m/s."""
  given = physics.given
  ball = balls[k]
  if bit < 4:
    way = cushionOf(bit)
    line = lineOf(given, ball[7])
    return wp.vec2d(
      line.reach - given.HAIR - fromNose(given, bit, ball, wp.vec2d()),
      line.tangent * ball[8] - (ball[2] * way[0] + ball[3] * way[1]))
  other = balls[bit - 4]
  meeting = meetingOf(given, gapOf(ball, other, wp.vec2d(), wp.vec2d()),
                      ball, other)
  return wp.vec2d(-meeting.room, meeting.closing)


@wp.func
def over(given: TableMeasures, side: int, ball: TableBall) -> bool:
  """Whether 'ball' is off the bed and over the cushion 'side', or at it:
  its middle nearer the nose line, or further past it, than a ball touches
  the cushion from at any height, which is a radius, level with the
  nose."""
  return flies(ball) and fromNose(given, side, ball, wp.vec2d()) < (
    given.RADIUS - given.HAIR)


@wp.func
def leftAt(given: TableMeasures, one: TableBall, other: TableBall) -> real:
  """How much of a step from 'one' to 'other' is gone as the ball goes off
  the table, going straight; two where it does not go off in it."""
  if offOf(given, one) or not offOf(given, other):
    return real(2.0)
  share = real(1.0)
  back = given.BACK
  if other[0] < -back:
    share = wp.min(share, (one[0] + back) / (one[0] - other[0]))
  if other[0] > given.WIDTH + back:
    share = wp.min(share, (given.WIDTH + back - one[0]) / (
      other[0] - one[0]))
  if other[1] < -back:
    share = wp.min(share, (one[1] + back) / (one[1] - other[1]))
  if other[1] > given.LENGTH + back:
    share = wp.min(share, (given.LENGTH + back - one[1]) / (
      other[1] - one[1]))
  return share


@wp.func
def touchesLogged(physics: Physics, balls: wp.array(dtype=TableBall),
                  after: wp.array(dtype=TableBall), begun: real, span: real,
                  longest: real, going: wp.array(dtype=wp.int32),
                  events: wp.array(dtype=wp.vec4d), logged: int) -> int:
  """Writes to 'events' the touches beginning in the step from 'balls'
  at 'begun' to 'after' 'span' seconds later, each (time, kind, first,
  second), a pair once, and the balls going off the table in it; none
  past 'longest'. 'going' holds the touches going on, a ball's as bits.
  Returns how many events there are now."""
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
    if going[k] & 15 == 0 and _depthOf(given, lineOf(
        given, after[k][7]), after[k], wp.vec2d()) <= real(-TOUCH):
      #  Off every cushion, and was before.
      first = 4
    for bit in range(first, 4 + count):
      if bit - 4 == k:
        continue
      if bit >= 4:
        if not within(given, gapOf(after[k], after[bit - 4], wp.vec2d(),
                                   wp.vec2d()), real(TOUCH)):
          continue
        if offOf(given, after[bit - 4]):
          continue
      met = contactOf(physics, after, k, bit)
      if (going[k] >> bit) & 1 == 1:
        if met[0] > real(PRESS) or (met[0] > real(-TOUCH)
                                    and met[1] > real(CLOSING)):
          now = now | (1 << bit)
        elif bit < 4 and over(given, bit, after[k]):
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
      kind = real(CUSHION)
      second = bit
      if bit >= 4:
        kind = real(BALL)
        second = bit - 4
      events[out] = wp.vec4d(time, kind, real(k), real(second))
      out = out + 1
    going[k] = now
  return out


@wp.func
def parkedAt(rules: PlayRules, place: int) -> TableBall:
  """A ball laid aside, off the table: still, in the place numbered 'place'
  of those far below the table's foot, where the game takes a ball to be
  out of play ('isParked'), beside those of keglebillard's holes and in
  none of them ('KegleTable.pocketOf')."""
  ball = TableBall()
  ball[0] = rules.parked + rules.apart
  ball[1] = rules.parked - rules.apart * real(place)
  return ball


@wp.func
def between(given: TableMeasures, rules: PlayRules, one: TableBall,
            other: TableBall, share: real, place: int) -> TableBall:
  """A ball 'share' of the way through a step from 'one' to 'other', each
  number in a straight line; 'other' itself at its end. One that goes off
  the table in the step is on its way there as fast, as high and spinning
  as it was, and laid aside from then on, in its 'place' ('parkedAt')."""
  if offOf(given, other) and not offOf(given, one):
    if share >= leftAt(given, one, other):
      return parkedAt(rules, place)
    ball = one
    ball[0] = one[0] + (other[0] - one[0]) * share
    ball[1] = one[1] + (other[1] - one[1]) * share
    return ball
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
  row[12] = ball[7] * real(MILLI)
  row[13] = ball[8] * real(MILLI)


@wp.kernel
def played(physics: Physics, rules: PlayRules,
           numbers: wp.array(dtype=real),
           balls: wp.array2d(dtype=TableBall),
           places: wp.array2d(dtype=wp.int32),
           owed: wp.array2d(dtype=wp.vec2d),
           turns: wp.array2d(dtype=wp.vec4d),
           clocks: wp.array(dtype=real), goings: wp.array2d(dtype=wp.int32),
           taken: wp.array(dtype=wp.int32), ended: wp.array(dtype=wp.int32),
           afters: wp.array2d(dtype=TableBall),
           owes: wp.array2d(dtype=wp.vec2d),
           kicks: wp.array2d(dtype=BallChange),
           loads: wp.array2d(dtype=real), hiddens: wp.array2d(dtype=real),
           states: wp.array4d(dtype=real), filled: wp.array(dtype=wp.int32),
           events: wp.array2d(dtype=wp.vec4d),
           logs: wp.array(dtype=wp.int32),
           steps: wp.array2d(dtype=wp.int32)):
  """Plays each table of 'balls' on, turned 'turns', what rounding owes
  their places in 'owed', and 'places' where each is laid aside if it goes
  off the table, from its time in 'clocks', until it has 'ended', or its
  'states' or its 'events' are full: 'filled' samples are written, the
  first the 'taken'th of the shot, and 'logs' touches; 'goings' are the
  touches going on, 'afters', 'owes', 'kicks', 'loads' and 'hiddens' room
  to reckon in. 'steps' counts the steps taken in all: those as long as two
  fine ones or longer, those longer than a finest one, and the finest. A
  table begins with its clock at nought and its touches 'UNSEEN'."""
  table = wp.tid()
  given = physics.given
  mine = balls[table]
  mineOwed = owed[table]
  turn = turns[table]
  going = goings[table]
  after = afters[table]
  afterOwed = owes[table]
  kick = kicks[table]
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
    for k in range(count):
      mine[k] = _laidOff(given, mine[k])
      going[k] = 0
    _pressedIn(physics, numbers, hidden, mine)
    #  What a ball is struck into as the shot begins, it touches then.
    logged = touchesLogged(physics, mine, mine, clock, real(0.0),
                           rules.longest, going, event, logged)
  while ended[table] == 0:
    if logged + fresh > event.shape[0]:
      break
    if rules.rate > real(0.0) and written >= room:
      break
    held = settled(physics, numbers, hidden, rules.still, mine, mineOwed,
                   kick, load)
    lying = int(0)
    for k in range(count):
      if among(held, k) and lies(mine[k]):
        lying = lying + 1
    if lying == count:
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
    span = _spanOf(physics, mine, mineOwed, held, load)
    pace = int(0)
    if span <= given.FINEST:
      pace = 2
    elif span < real(2.0) * given.FINE:
      pace = 1
    if rules.cut != 0:
      span = wp.min(span, rules.longest - clock)
    _stepped(physics, numbers, hidden, mine, mineOwed, held, span, after,
             afterOwed, kick, load)
    until = clock + span
    logged = touchesLogged(physics, mine, after, clock, span,
                           rules.longest, going, event, logged)
    if rules.rate > real(0.0):
      last = wp.min(until, rules.longest) + real(DONE)
      while real(number) * every <= last and written < room:
        since = real(number) * every - clock
        share = since / span
        for k in range(count):
          sampled(between(given, rules, mine[k], after[k], share,
                          places[table][k]),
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
      mine[k] = between(given, rules, mine[k], after[k], share,
                        places[table][k])
      mineOwed[k] = afterOwed[k]
    clock = until
    steps[table][pace] = steps[table][pace] + 1
  clocks[table] = clock
  taken[table] = number
  filled[table] = written
  logs[table] = logged
