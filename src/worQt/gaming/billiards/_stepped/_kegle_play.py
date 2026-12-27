"""
The Warp kernel 'keglePlayed' plays keglebillard tables on through time:
the balls by the stepped table's laws, as '_play.played' plays
three-cushion's, the cushions cut away over six holes ('_slots',
'_slotted_physics'), and the pins by their own ('_pin_contacts',
'_pin_steps'), all on one clock. With no pins and whole cushions it is
three-cushion's kernel to the last digit, its steps, its touches and all.

What keglebillard needs besides is here:

- INTO THE HOLES. A ball whose middle is over a hole and as low as it lies
  on the bed, and one that touches the leather behind a slot, is in the
  hole: that is told as a touch of its own, 'POCKET', and the ball laid
  aside in a place that says which hole and which ball
  ('KegleTable.parkedAt').
- REST. A table has ended as every ball lies still, or is off it, and no
  pin still moving may stand again, is in the air or may reach a ball or a
  pin still standing ('stirring'): only the balls must settle. The pins
  are among what pushes a ball at rest ('settled'). And a ball may come to
  rest up on fallen pins, which no ball does on the bed alone: there it
  creeps, held by their friction, and never lies wholly still. It is taken
  to rest once nothing, neither it nor any pin, has gone faster than a pin
  that falls asleep does, 'still', for as long as a balanced one is given,
  'poise' ('PinContacts'); its height is left as it is.
- FOULS. A stroke the computer plays in its head ends as soon as a foul of
  red's is certain, if asked ('KegleRules.stops'): red in a hole or off
  the table, or a pin of its credit off the table or down for good.
- RED IN HAND must come over the middle line before it meets a white, but
  for one that lies past it (9.4): 'firsts' keeps whether it had, and
  where that white lay, both at the moment they touched.

A launch hands a table back when it has ended, when 'states' might not
hold another step's samples, or 'events' another step's touches; the next
launch goes on from there, the same as if it had never stopped.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import warp as wp

from .._kegle_kernels import (DECIDED, Feet, PinRules, _tilt, feetOf,
                              stirring)
from . import _cloth_law as clothLaw
from . import _slate_law as slateLaw
from ._geometry import gapOf, within
from ._heights import offOf
from ._measures import TableMeasures
from ._parts import BallChange, TableBall, real
from ._physics import AT_HAND, Physics, _laidOff, among, lies
from ._pin_contacts import (ASLEEP, AWAKE, AWAY, FIRM, MILLI, Pins,
                            aroundOf, leaningOn, pinGap, pinPushed)
from ._pin_steps import (ballsOnPins, encounterOf, jointSpan,
                         letGo, pinSampled, pinsLeft, pinsMoved,
                         pinsSampled)
from ._play import (BALL, DONE, GONE, LONGEST, RESTED, UNSEEN, PlayRules,
                    between, sampled, slower, turnedOn)
from ._slots import SlotMeasures, clearOf, deepOf, leatherOf, overHole
from ._slotted_physics import (kicked, pressedIn, spanOf, stepped,
                               touchesLogged)

wp.config.log_level = wp.LOG_WARNING
wp.set_module_options({'enable_backward': False,
                       'cpu_compiler_flags': '-march=native'})

#  The kind of touch a ball gone into a hole is, beside '_play's and 'PIN'.
POCKET = 4
#  A table ended at a foul of red's, beside '_play's ways to end.
FOULED = 3


@wp.struct
class KegleRules:
  """What a keglebillard table is played by besides 'PlayRules': whether
  it 'stops' at a certain foul of red's, one for yes; and how many samples
  a step may take at the 'most', the shot's last among them."""
  stops: wp.int32
  most: wp.int32


@wp.struct
class PinTables:
  """The pins of every table, tables by pins, as 'Pins' has those of
  one."""
  p: wp.array2d(dtype=wp.vec3d)
  v: wp.array2d(dtype=wp.vec3d)
  q: wp.array2d(dtype=wp.quatd)
  w: wp.array2d(dtype=wp.vec3d)
  awake: wp.array2d(dtype=wp.int32)
  credit: wp.array2d(dtype=wp.int32)
  since: wp.array2d(dtype=real)
  mover: wp.array2d(dtype=wp.int32)
  quiet: wp.array2d(dtype=real)
  held: wp.array2d(dtype=wp.int32)
  propped: wp.array2d(dtype=wp.int32)
  wasP: wp.array2d(dtype=wp.vec3d)
  wasQ: wp.array2d(dtype=wp.quatd)


@wp.func
def pinsOf(tables: PinTables, table: int) -> Pins:
  """The pins of 'table'."""
  pins = Pins()
  pins.p = tables.p[table]
  pins.v = tables.v[table]
  pins.q = tables.q[table]
  pins.w = tables.w[table]
  pins.awake = tables.awake[table]
  pins.credit = tables.credit[table]
  pins.since = tables.since[table]
  pins.mover = tables.mover[table]
  pins.quiet = tables.quiet[table]
  pins.held = tables.held[table]
  pins.propped = tables.propped[table]
  pins.wasP = tables.wasP[table]
  pins.wasQ = tables.wasQ[table]
  return pins


#  ----- at rest -----------------------------------------------------------

@wp.func
def slowOf(given: TableMeasures, slots: SlotMeasures, rules: PinRules,
           balls: wp.array(dtype=TableBall), owed: wp.array(dtype=wp.vec2d),
           pinP: wp.array(dtype=wp.vec3d), pinQ: wp.array(dtype=wp.quatd),
           awake: wp.array(dtype=wp.int32), most: real) -> wp.vec3i:
  """'_play.slowOf' with the cushions in pieces and the pins: which of
  'balls' are slower than 'most', which of these anything is at hand of,
  and which of these a pin."""
  count = balls.shape[0]
  slow = int(0)
  near = int(0)
  pinned = int(0)
  for k in range(count):
    if not slower(given, balls[k], most):
      continue
    slow = slow | (1 << k)
    if offOf(given, balls[k]):
      continue
    if not clearOf(given, balls[k]):
      if deepOf(given, slots, balls[k], owed[k]) > real(-AT_HAND):
        near = near | (1 << k)
    for i in range(pinP.shape[0]):
      if awake[i] != AWAY and aroundOf(rules, pinP[i], balls[k], real(0.0)):
        if pinGap(rules, pinP[i], pinQ[i], balls[k]) < (
            real(MILLI) * real(AT_HAND)):
          pinned = pinned | (1 << k)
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
  return wp.vec3i(out, out & (near | pinned), out & pinned)


@wp.func
def settled(physics: Physics, slots: SlotMeasures, rules: PinRules,
            spheres: wp.array(dtype=wp.vec2d), numbers: wp.array(dtype=real),
            hidden: wp.array(dtype=real), still: real,
            balls: wp.array(dtype=TableBall), owed: wp.array(dtype=wp.vec2d),
            pins: Pins, kicks: wp.array(dtype=BallChange),
            loads: wp.array(dtype=real)) -> int:
  """'_play.settled' with the cushions in pieces and what the pins push
  among all that pushes a ball."""
  given = physics.given
  cloth = physics.cloth
  creeps = real(0.0)
  if still > real(0.0):
    creeps = clothLaw.creepOf(BallChange(
      cloth.DRAG * cloth.SPAN * given.GRAVITY * given.FINEST, real(0.0),
      real(0.0), real(0.0), real(0.0)))
  slow = slowOf(given, slots, rules, balls, owed, pins.p, pins.q,
                pins.awake, still + creeps)
  held = slow[0]
  if slow[1] != 0:
    kicked(physics, slots, numbers, hidden, balls, owed, ~slow[1],
           given.FINEST, kicks, loads)
  for k in range(balls.shape[0]):
    ball = balls[k]
    if not among(held, k) or offOf(given, ball):
      continue
    if not among(slow[1], k):
      if lies(ball):
        continue
      stays = slower(given, ball, still)
    else:
      if among(slow[2], k):
        for i in range(pins.p.shape[0]):
          if pins.awake[i] != AWAY and aroundOf(rules, pins.p[i], ball,
                                                real(0.0)):
            told = pinPushed(rules, spheres, pins.p[i], pins.v[i],
                             pins.q[i], pins.w[i], pins.awake[i], ball,
                             given.FINEST)
            kicks[k] = kicks[k] + told.kick
            loads[k] = loads[k] - told.up / (given.GRAVITY * given.FINEST)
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
def allLie(balls: wp.array(dtype=TableBall), held: int) -> bool:
  """Whether every one of 'balls' lies wholly still, 'held'."""
  for k in range(balls.shape[0]):
    if not among(held, k) or not lies(balls[k]):
      return False
  return True


@wp.func
def anyIs(values: wp.array(dtype=wp.int32), value: int) -> bool:
  """Whether any of 'values' is 'value'."""
  for k in range(values.shape[0]):
    if values[k] == value:
      return True
  return False


@wp.func
def pinsDone(rules: PinRules, spheres: wp.array(dtype=wp.vec2d),
             balls: wp.array(dtype=TableBall),
             flats: wp.array(dtype=wp.vec2d), pins: Pins,
             feetAcross: Feet, feetAlong: Feet) -> bool:
  """Whether no pin still moving matters any more, the 'balls' at rest:
  each is down for good and reaches neither a ball nor a pin still
  standing ('_kegle_kernels.stirring'). 'flats' is room to reckon in."""
  for k in range(balls.shape[0]):
    flats[k] = wp.vec2d(balls[k][0] * real(MILLI),
                        balls[k][1] * real(MILLI))
  for i in range(pins.p.shape[0]):
    if pins.awake[i] == AWAKE:
      if stirring(rules, spheres, flats, pins.p, pins.v, pins.q, pins.w,
                  pins.awake, i, feetAcross, feetAlong) != 0:
        return False
  return True


@wp.func
def restsUp(given: TableMeasures, sink: real, rules: PinRules,
            balls: wp.array(dtype=TableBall),
            goings: wp.array(dtype=wp.int32),
            pinV: wp.array(dtype=wp.vec3d), pinW: wp.array(dtype=wp.vec3d),
            awake: wp.array(dtype=wp.int32)) -> bool:
  """Whether a ball is off the bed, higher than 'sink', on a pin, 'goings'
  the pins each touches, and nothing goes faster than 'still': no ball, nor
  its rim, and no pin, nor its end."""
  still = rules.still / real(MILLI)
  borne = bool(False)
  for k in range(balls.shape[0]):
    ball = balls[k]
    if offOf(given, ball):
      continue
    if ball[7] > sink and goings[k] != 0:
      borne = True
    moves = ball[2] * ball[2] + ball[3] * ball[3] + ball[8] * ball[8]
    turns = ball[4] * ball[4] + ball[5] * ball[5] + ball[6] * ball[6]
    if moves > still * still or (turns * given.RADIUS * given.RADIUS
                                 > still * still):
      return False
  if not borne:
    return False
  for i in range(awake.shape[0]):
    if awake[i] == AWAKE:
      if wp.length(pinV[i]) > rules.still or (
          wp.length(pinW[i]) * rules.height > rules.still):
        return False
  return True


@wp.func
def laidStill(given: TableMeasures, balls: wp.array(dtype=TableBall)):
  """Takes the last speed and spin of every one of 'balls', each left where
  it is and as high."""
  for k in range(balls.shape[0]):
    if offOf(given, balls[k]):
      continue
    rested = TableBall()
    rested[0] = balls[k][0]
    rested[1] = balls[k][1]
    rested[7] = wp.max(balls[k][7], real(0.0))
    balls[k] = rested


#  ----- what keglebillard asks --------------------------------------------

@wp.func
def intoHoles(given: TableMeasures, sink: real, slots: SlotMeasures,
              play: PlayRules, places: wp.array(dtype=wp.int32), clock: real,
              balls: wp.array(dtype=TableBall),
              owed: wp.array(dtype=wp.vec2d),
              going: wp.array(dtype=wp.int32),
              pinGoing: wp.array(dtype=wp.int32),
              events: wp.array(dtype=wp.vec4d), logged: int) -> int:
  """Lays aside each of 'balls' that is in a hole now, one over it no
  higher than 'sink', and writes it to 'events'. Returns how many events
  there are."""
  out = logged
  for k in range(balls.shape[0]):
    ball = balls[k]
    if offOf(given, ball) or clearOf(given, ball):
      continue
    hole = leatherOf(given, slots, ball)
    if hole < 0 and ball[7] <= sink:
      hole = overHole(given, slots, ball)
    if hole < 0:
      continue
    events[out] = wp.vec4d(clock, real(POCKET), real(k), real(hole))
    out = out + 1
    gone = TableBall()
    gone[0] = play.parked - play.apart * real(hole)
    gone[1] = play.parked - play.apart * real(places[k])
    balls[k] = gone
    owed[k] = wp.vec2d()
    going[k] = GONE
    pinGoing[k] = 0
  return out


@wp.func
def propsGone(rules: PinRules, spheres: wp.array(dtype=wp.vec2d),
              balls: wp.array(dtype=TableBall),
              none: wp.array(dtype=wp.vec2d), pins: Pins, stirred: bool):
  """Wakes every pin that fell asleep leaning on what is gone: it falls as
  it would, never left hanging. One held by nothing but pins and blocks is
  looked at anew only while a pin moves, 'stirred': 'FIRM', it is as it
  was."""
  for i in range(pins.p.shape[0]):
    if pins.awake[i] != ASLEEP or pins.propped[i] == 0:
      continue
    if pins.propped[i] == FIRM and not stirred:
      continue
    pins.propped[i] = leaningOn(rules, spheres, balls, none, pins, i)
    if pins.propped[i] == 0:
      pins.awake[i] = AWAKE
      pins.quiet[i] = real(0.0)


@wp.func
def redFouled(given: TableMeasures, balls: wp.array(dtype=TableBall),
              pins: Pins, red: int) -> bool:
  """Whether a foul of ball 'red's is certain: it is in a hole (5.7) or
  off the table (11), or a pin of its credit, which it stays, is off the
  table or down for good (5.8). With no 'red', -1, there is none."""
  if red < 0:
    return False
  if offOf(given, balls[red]):
    return True
  for i in range(pins.p.shape[0]):
    if pins.credit[i] == red:
      if pins.awake[i] == AWAY or _tilt(pins.q[i]) > DECIDED:
        return True
  return False


@wp.func
def firstOf(given: TableMeasures, balls: wp.array(dtype=TableBall),
            after: wp.array(dtype=TableBall), begun: real, span: real,
            events: wp.array(dtype=wp.vec4d), start: int, stop: int,
            red: int, home: int, first: wp.vec3d) -> wp.vec3d:
  """'first' brought on by a step from 'balls' at 'begun' to 'after' 'span'
  seconds later, the events from 'start' to 'stop' its touches: whether
  ball 'red', put down in hand at the end 'home', the head for one above
  nought and the foot below, has come over the middle line, one for yes;
  whether it has met a white since; and where along the table that white's
  middle was as they touched, in metres. Once it has met one nothing is
  added."""
  if first[1] != real(0.0) or offOf(given, balls[red]):
    return first
  middle = real(0.5) * given.LENGTH
  white = int(-1)
  when = real(0.0)
  for e in range(start, stop):
    event = events[e]
    if int(event[1]) != BALL:
      continue
    other = int(-1)
    if int(event[2]) == red:
      other = int(event[3])
    elif int(event[3]) == red:
      other = int(event[2])
    if other >= 0 and (white < 0 or event[0] < when):
      white = other
      when = event[0]
  share = real(1.0)
  if white >= 0:
    share = real(0.0)
    if span > real(0.0):
      share = wp.clamp((when - begun) / span, real(0.0), real(1.0))
  out = first
  y = balls[red][1] + (after[red][1] - balls[red][1]) * share
  if real(home) * (y - middle) <= real(0.0):
    out[0] = real(1.0)
  if white >= 0:
    out[1] = real(1.0)
    out[2] = balls[white][1] + (after[white][1] - balls[white][1]) * share
  return out


#  ----- the kernel --------------------------------------------------------

@wp.kernel
def keglePlayed(physics: Physics, slots: SlotMeasures, pinRules: PinRules,
                play: PlayRules, rules: KegleRules,
                numbers: wp.array(dtype=real),
                spheres: wp.array(dtype=wp.vec2d),
                none: wp.array(dtype=wp.vec2d),
                balls: wp.array2d(dtype=TableBall),
                places: wp.array2d(dtype=wp.int32),
                owed: wp.array2d(dtype=wp.vec2d),
                turns: wp.array2d(dtype=wp.vec4d),
                clocks: wp.array(dtype=real),
                goings: wp.array2d(dtype=wp.int32),
                taken: wp.array(dtype=wp.int32),
                ended: wp.array(dtype=wp.int32),
                afters: wp.array2d(dtype=TableBall),
                owes: wp.array2d(dtype=wp.vec2d),
                kicks: wp.array2d(dtype=BallChange),
                loads: wp.array2d(dtype=real),
                hiddens: wp.array2d(dtype=real),
                states: wp.array4d(dtype=real),
                filled: wp.array(dtype=wp.int32),
                events: wp.array2d(dtype=wp.vec4d),
                logs: wp.array(dtype=wp.int32),
                steps: wp.array2d(dtype=wp.int32),
                tables: PinTables, pinStates: wp.array4d(dtype=real),
                pinGoings: wp.array2d(dtype=wp.int32),
                pushes: wp.array2d(dtype=BallChange),
                lifts: wp.array2d(dtype=real),
                flats: wp.array2d(dtype=wp.vec2d),
                idles: wp.array(dtype=real), reds: wp.array(dtype=wp.int32),
                homes: wp.array(dtype=wp.int32),
                firsts: wp.array(dtype=wp.vec3d)):
  """Plays each table of 'balls' on as '_play.played' does, everything of
  that name what it is there, with its pins in 'tables', shaped as the
  'spheres' along their axes and keeping to 'pinRules', the cushions cut as
  'slots' has it. 'pinStates' takes the pins' samples beside 'states';
  'pinGoings' are the pins each ball touches, a bit each; 'idles' how long
  a ball has rested up on pins; 'reds' which ball is red, -1 for none, and
  'homes' the end it was put down in hand at, 1 the head's, -1 the foot's,
  0 where that is not asked, 'firsts' then what came of it ('firstOf').
  'pushes', 'lifts' and 'flats' are room to reckon in, and 'none' an array
  of nothing."""
  table = wp.tid()
  given = physics.given
  sink = physics.slate.sink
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
  pins = pinsOf(tables, table)
  pinGoing = pinGoings[table]
  push = pushes[table]
  lift = lifts[table]
  flat = flats[table]
  red = reds[table]
  home = homes[table]
  count = mine.shape[0]
  #  The most a step may log: three-cushion's touches, a ball at a pin, and
  #  a ball into a hole.
  fresh = 5 * count + count * count + count * pins.p.shape[0]
  room = states.shape[1]
  clock = clocks[table]
  number = taken[table]
  written = int(0)
  logged = int(0)
  every = real(0.0)
  if play.rate > real(0.0):
    every = real(1.0) / play.rate
  feetAcross = feetOf(pinRules.foot, 0)
  feetAlong = feetOf(pinRules.foot, 1)
  if going[0] == UNSEEN:
    for k in range(count):
      mine[k] = _laidOff(given, mine[k])
      going[k] = 0
    pressedIn(physics, slots, numbers, hidden, mine)
    logged = touchesLogged(physics, slots, mine, mine, clock, real(0.0),
                           play.longest, going, event, logged)
    if home != 0:
      firsts[table] = firstOf(given, mine, mine, clock, real(0.0), event, 0,
                              logged, red, home, firsts[table])
  while ended[table] == 0:
    if logged + fresh > event.shape[0]:
      break
    if play.rate > real(0.0) and written + rules.most > room:
      break
    logged = intoHoles(given, sink, slots, play, places[table], clock, mine,
                       mineOwed, going, pinGoing, event, logged)
    moving = anyIs(pins.awake, AWAKE)
    propsGone(pinRules, spheres, mine, none, pins, moving)
    held = settled(physics, slots, pinRules, spheres, numbers, hidden,
                   play.still, mine, mineOwed, pins, kick, load)
    rests = allLie(mine, held)
    if rests and anyIs(pins.awake, AWAKE):
      rests = pinsDone(pinRules, spheres, mine, flat, pins, feetAcross,
                       feetAlong)
    if rests:
      ended[table] = RESTED
    elif idles[table] >= pinRules.poise:
      laidStill(given, mine)
      ended[table] = RESTED
    elif play.longest - clock <= real(DONE):
      ended[table] = LONGEST
    elif rules.stops != 0:
      if redFouled(given, mine, pins, red):
        ended[table] = FOULED
    if ended[table] != 0:
      if play.rate > real(0.0):
        for k in range(count):
          sampled(mine[k], turn[k], states[table][written][k])
        pinsLeft(pins)
        for i in range(pins.p.shape[0]):
          pinSampled(pins, i, real(1.0), pinStates[table][written][i])
        written = written + 1
        number = number + 1
      break
    #  How long: what the balls ask for, then what they and the pins do.
    span = spanOf(physics, slots, mine, mineOwed, held, load)
    seen = encounterOf(given, sink, pinRules, spheres, mine, held, load,
                       pins.p, pins.v, pins.q, pins.w, pins.awake, span)
    if seen.joint != 0:
      span = jointSpan(pinRules, spheres, pins, seen, span)
    else:
      span = wp.min(span, seen.free)
    pace = int(0)
    if span <= given.FINEST:
      pace = 2
    elif span < real(2.0) * given.FINE:
      pace = 1
    if play.cut != 0:
      span = wp.min(span, play.longest - clock)
    #  What balls and pins do to each other, and the pins moved on.
    for k in range(count):
      push[k] = BallChange()
      lift[k] = real(0.0)
    if seen.joint != 0:
      logged = ballsOnPins(given, pinRules, spheres, mine, held, pins, red,
                           clock, span, pinGoing, push, lift, event, logged)
    letGo(pinRules, mine, pins.p, pins.q, pinGoing)
    if anyIs(pins.awake, AWAKE):
      span = pinsMoved(given, pinRules, play, spheres, mine, load, none,
                       pins, seen.joint, clock, span, feetAcross, feetAlong,
                       number, written, pinStates[table])
    elif play.rate > real(0.0):
      pinsLeft(pins)
      pinsSampled(play, pins, clock, clock + span, number, written,
                  pinStates[table])
    #  The balls moved on.
    stepped(physics, slots, numbers, hidden, mine, mineOwed, held, span,
            push, lift, after, afterOwed, kick, load)
    until = clock + span
    if restsUp(given, sink, pinRules, mine, pinGoing, pins.v, pins.w,
               pins.awake):
      idles[table] = idles[table] + span
    else:
      idles[table] = real(0.0)
    before = logged
    logged = touchesLogged(physics, slots, mine, after, clock, span,
                           play.longest, going, event, logged)
    if home != 0:
      firsts[table] = firstOf(given, mine, after, clock, span, event,
                              before, logged, red, home, firsts[table])
    if play.rate > real(0.0):
      last = wp.min(until, play.longest) + real(DONE)
      while real(number) * every <= last:
        since = real(number) * every - clock
        for k in range(count):
          sampled(between(given, play, mine[k], after[k], since / span,
                          places[table][k]),
                  turnedOn(turn[k], mine[k], after[k], since),
                  states[table][written][k])
        written = written + 1
        number = number + 1
    share = real(1.0)
    if until > play.longest + real(DONE):
      until = play.longest
      share = (until - clock) / span
    for k in range(count):
      turn[k] = turnedOn(turn[k], mine[k], after[k], until - clock)
      mine[k] = between(given, play, mine[k], after[k], share,
                        places[table][k])
      mineOwed[k] = afterOwed[k]
    clock = until
    steps[table][pace] = steps[table][pace] + 1
  clocks[table] = clock
  taken[table] = number
  filled[table] = written
  logs[table] = logged
