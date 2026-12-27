"""
TestOutcome covers 'Outcome', from when a shot recorded is settled as a
player at the table sees it: a shot in which nothing moves, or a ball
only rolls off to nowhere, is settled from the start; a ball rolling at
another and stopping short of it holds the outcome open until it has
stopped, and the roll back the felt gives it then holds nothing; a ball
heads at another only while the strip its body sweeps reaches it,
closing on it, and no further than the first cushion's line; a cushion's
touch alone settles nothing later, a ball's, a pin's, a pocket's or one
off the table does; a ball heading at a goal anew, as after a cushion,
puts the outcome after that, and what came before a given time is not
looked at; a ball in a pocket is no goal; in keglebillard a standing pin
is a goal as wide as its body, one lying or gone is none, and the
outcome waits for every pin to count, and to be credited, as it ends,
a look late at most; a ball heads at a pocket when it would come over
the noses' line in the pocket's slot or less than its radius beside it;
the looks a recording is
given, every hundredth of a second, find what every one of them shows
by itself, however the recording is cut into stretches; a pin stands in
a look as the pins' field has it; the engine's own shots, the first
break and red through the pins, are settled after their last touch and
before their end, nothing heading at a goal nor a pin counted otherwise
from then on, and no sooner; a recording not over raises; and twenty
seconds at a thousand samples a second are reckoned in well under a
hundredth of a second.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import time

import numpy

from worQt.gaming.billiards import LOOKS, STILL, Ball, CaromTable, Cloth
from worQt.gaming.billiards import KegleMotion, KegleRecorder, KegleTable
from worQt.gaming.billiards import Motion, Outcome, PinField, Recorder
from worQt.gaming.billiards import STATE, Recording, Touch

from . import BilliardsTest, firstBreak, throughThePins

TABLE = CaromTable()
KEGLE = KegleTable()
RADIUS = TABLE.radius
MOTION = Motion()
CLOTH = MOTION.cloth
REACH = MOTION.reach()
WIDTH, LENGTH = TABLE.width, TABLE.length
CAROM = Outcome(MOTION)
KEGLER = Outcome(MOTION, PinField(KEGLE))
NAMES = ('white', 'yellow', 'red')
#  A look's time, in s, and how far past it a time may be by rounding.
LOOK = 1.0 / LOOKS
HAIR = 1e-9


def rolling(name: str, x: float, y: float, vx: float, vy: float) -> Ball:
  """A ball at 'x', 'y' rolling at 'vx', 'vy' mm/s."""
  return Ball(name, x, y, STILL, vx, vy, -vy / RADIUS, vx / RADIUS, 0.0)


def framesOf(balls: tuple, seconds: float, rate: float) -> list:
  """The samples of 'balls' over 'seconds' at 'rate' a second, each
  ball moved on over the cloth alone, sample to sample, meeting
  nothing."""
  frames = [tuple(balls)]
  for _ in range(int(round(seconds * rate))):
    frames.append(tuple(CLOTH.advanced(ball, 1.0 / rate, RADIUS)
                        for ball in frames[-1]))
  return frames


def rowOf(ball: Ball) -> list:
  """The state of 'ball' as a sample holds it."""
  return [ball.x, ball.y, *ball.turn, ball.vx, ball.vy, ball.wx, ball.wy,
          ball.wz, 1.0 if ball.settling else 0.0, ball.z, ball.vz]


def recordingOf(frames: list, rate: float, touches: tuple = (),
                pins: list = None, sizes: tuple = ()) -> Recording:
  """A recording, over, whose samples are 'frames', the balls sample by
  sample, with 'touches', each its time and its 'Touch', and the pins'
  rows sample by sample, 'pins'; cut into stretches of 'sizes' samples,
  gone round as often as it takes, one stretch if none are given."""
  states = numpy.array([[rowOf(ball) for ball in balls]
                        for balls in frames])
  rows = None if pins is None else numpy.array(pins, float)
  parts, pinParts, starts, start, turn = [], [], [], 0, 0
  while start < len(states):
    size = sizes[turn % len(sizes)] if sizes else len(states)
    parts.append(states[start:start + size])
    if rows is not None:
      pinParts.append(rows[start:start + size])
    starts.append(start)
    start, turn = start + size, turn + 1
  names = tuple(ball.name for ball in frames[0])
  return Recording(names, rate, tuple(parts), tuple(starts),
                   tuple(touches), True, tuple(pinParts))


def pinRows(down: tuple = (), gone: tuple = (), credit: int = -1) -> list:
  """The five pins' rows as a sample holds them: standing on their
  spots, asleep, but those 'down', lying on the cloth where they
  stood, and those 'gone', off the table; those down or gone credited
  to the ball 'credit' is among the names."""
  rows = PinField(KEGLE).rows(NAMES)
  lying = (math.sqrt(0.5), math.sqrt(0.5), 0.0, 0.0)
  for row in rows:
    number = int(row[0])
    if number in down or number in gone:
      row[3], row[4:8] = 10.0, lying
      row[8], row[9] = (2.0 if number in gone else 0.0), float(credit)
  return rows


def looksOf(outcome: Outcome, recording: Recording) -> list:
  """The looks 'recording' is given, found one at a time: every sample
  that falls on a hundredth of a second, or every sample of a coarser
  recording, and the last; each its time and whether, asked by itself,
  a ball of it heads at a goal."""
  count = recording.count()
  stride = max(1, int(recording.rate // LOOKS))
  looks = []
  for number in sorted({*range(0, count, stride), count - 1}):
    when = number / recording.rate
    heads = outcome.headingsOf(recording.ballsAt(when),
                               recording.pinsAt(when))
    looks.append((when, True if heads else False))
  return looks


def lookedAt(looks: list, since: float) -> float:
  """From when no ball heads at a goal in 'looks' ('looksOf'), 'since'
  at the soonest: the time of the look after the last one, at 'since'
  or later, in which one does; 'since' if none does."""
  last = None
  for place, (when, heads) in enumerate(looks):
    if heads and when >= since - 1e-12:
      last = place
  if last is None:
    return since
  return max(since, looks[min(last + 1, len(looks) - 1)][0])


class TestOutcome(BilliardsTest):
  """Tests for 'Outcome'."""

  __time_out__ = 180.0

  def test_nothing_moves(self) -> None:
    """Balls lying still head at nothing, and their shot is settled
    from the start; so is one of no samples."""
    balls = TABLE.opening()
    recording = recordingOf([balls] * 50, 100.0)
    self.assertEqual(CAROM.headingsOf(balls), ())
    self.assertEqual(CAROM.settledAt(recording), 0.0)
    self.assertEqual(CAROM.touchedLast(recording), 0.0)
    self.assertEqual(CAROM.countedFrom(recording), 0.0)
    self.assertEqual(CAROM.headedUntil(recording, 0.25), 0.25)
    none = Recording(NAMES, 100.0, (), (), (), True)
    self.assertEqual(CAROM.settledAt(none), 0.0)
    self.assertEqual(CAROM.headedUntil(none, 0.5), 0.5)

  def test_off_to_nowhere(self) -> None:
    """A ball rolling off across open cloth, at no ball, holds nothing
    up (the user: no ball moving towards a goal): settled from the
    start, though it rolls on for seconds."""
    balls = (rolling('white', 300.0, 2000.0, 300.0, 0.0),
             Ball('yellow', 710.0, 600.0), Ball('red', 1000.0, 1200.0))
    frames = framesOf(balls, 6.0, 200.0)
    self.assertGreater(frames[-1][0].x - frames[0][0].x, 600.0)
    self.assertLess(frames[-1][0].x, WIDTH - REACH)
    recording = recordingOf(frames, 200.0)
    self.assertEqual(CAROM.headingsOf(frames[200]), ())
    self.assertEqual(CAROM.settledAt(recording), 0.0)

  def test_stops_short(self) -> None:
    """A ball rolling straight at another and stopping short of it was
    moving towards a goal until it stopped: the outcome is settled as
    it stops, a look later at most, and before the recording ends, the
    felt's roll back still to come."""
    white = rolling('white', 710.0, 2000.0, 0.0, -300.0)
    balls = (white, Ball('yellow', 200.0, 300.0),
             Ball('red', 710.0, 1000.0))
    frames = framesOf(balls, 6.0, 200.0)
    stops = 300.0 / CLOTH.rollingDecay()
    short = frames[-1][0].y - 1000.0 - 2.0 * RADIUS
    self.assertGreater(short, 250.0)
    recording = recordingOf(frames, 200.0)
    self.assertEqual(CAROM.headingsOf(frames[200]),
                     (Touch('ball', 'white', 'red'),))
    settled = CAROM.settledAt(recording)
    self.assertGreaterEqual(settled, stops)
    self.assertLessEqual(settled, stops + LOOK + HAIR)
    self.assertLess(settled, recording.known() - 1.0)
    self.assertEqual(CAROM.headedUntil(recording, 0.0), settled)

  def test_rolls_back(self) -> None:
    """The mm and a half the felt pushes a ball back as its roll ends
    is towards nothing: a ball rolling away from another, then pushed
    back towards it, never heads at it, though the same ball moving so
    of itself would."""
    white = rolling('white', 710.0, 1500.0, 0.0, 200.0)
    balls = (white, Ball('yellow', 200.0, 300.0),
             Ball('red', 710.0, 1000.0))
    frames = framesOf(balls, 5.0, 200.0)
    back = [balls for balls in frames
            if balls[0].settling and balls[0].vy < 0.0]
    self.assertTrue(back)
    self.assertEqual(CAROM.headingsOf(back[0]), ())
    alike = (Ball(*back[0][0][:9], False), *back[0][1:])
    self.assertEqual(CAROM.headingsOf(alike),
                     (Touch('ball', 'white', 'red'),))
    self.assertEqual(CAROM.settledAt(recordingOf(frames, 200.0)), 0.0)

  def test_strip(self) -> None:
    """A ball heads at another while its middle would come within two
    radii of the other's, the strip a ball wide reaching the ball, and
    only while it closes on it: not past it, not from beside it, not
    away from it."""
    white = rolling('white', 500.0, 500.0, 200.0, 0.0)
    yellow = Ball('yellow', 200.0, 2500.0)
    heads = (Touch('ball', 'white', 'red'),)
    for across, wanted in ((0.0, heads), (61.0, heads), (-61.0, heads),
                           (62.0, ()), (-62.0, ())):
      red = Ball('red', 900.0, 500.0 + across)
      self.assertEqual(CAROM.headingsOf((white, yellow, red)), wanted)
    for x, y in ((300.0, 500.0), (500.0, 561.0), (440.0, 510.0)):
      red = Ball('red', x, y)
      self.assertEqual(CAROM.headingsOf((white, yellow, red)), ())
    both = (white, Ball('yellow', 700.0, 540.0), Ball('red', 1100.0, 470.0))
    self.assertEqual(CAROM.headingsOf(both),
                     (Touch('ball', 'white', 'yellow'),
                      Touch('ball', 'white', 'red')))
    still = (Ball('white', 500.0, 500.0), yellow, Ball('red', 900.0, 500.0))
    self.assertEqual(CAROM.headingsOf(still), ())

  def test_first_cushion(self) -> None:
    """A ball heads at another only as far as the first cushion's line:
    one it would touch only after its middle had come to the cushion is
    not headed at, the same two as far from each other out on the
    cloth are; one lying against the cushion it comes straight at is."""
    slant = 200.0 * math.sqrt(0.5)
    yellow = Ball('yellow', 200.0, 2500.0)
    heads = (Touch('ball', 'white', 'red'),)
    near = (rolling('white', 1300.0, 500.0, slant, slant), yellow,
            Ball('red', 1380.0, 660.0))
    self.assertEqual(CAROM.headingsOf(near), ())
    out = (rolling('white', 1000.0, 500.0, slant, slant), yellow,
           Ball('red', 1080.0, 660.0))
    self.assertEqual(CAROM.headingsOf(out), heads)
    sooner = (rolling('white', 1300.0, 500.0, slant, slant), yellow,
              Ball('red', 1380.0, 640.0))
    self.assertEqual(CAROM.headingsOf(sooner), heads)
    square = (rolling('white', 1000.0, 500.0, 200.0, 0.0), yellow,
              Ball('red', WIDTH - REACH, 550.0))
    self.assertEqual(CAROM.headingsOf(square), heads)

  def test_touches(self) -> None:
    """A cushion's touch alone is no outcome; a ball meeting a ball or
    a pin, going into a pocket or off the table is, and the shot is not
    settled before the last of them."""
    frames = [TABLE.opening()] * 301
    cushion = (2.5, Touch('cushion', 'white', 'left'))
    only = recordingOf(frames, 100.0, (cushion,))
    self.assertEqual(CAROM.touchedLast(only), 0.0)
    self.assertEqual(CAROM.settledAt(only), 0.0)
    for touch in (Touch('ball', 'white', 'red'),
                  Touch('pin', 'red', '2'),
                  Touch('pocket', 'white', 'foot left'),
                  Touch('off', 'yellow', '')):
      touches = ((0.4, Touch('ball', 'white', 'yellow')), (1.234, touch),
                 cushion)
      recording = recordingOf(frames, 100.0, touches)
      self.assertEqual(CAROM.touchedLast(recording), 1.234)
      self.assertEqual(CAROM.settledAt(recording), 1.234)

  def test_heads_anew(self) -> None:
    """A ball that heads at a ball, turns off to nowhere, as off a
    cushion, and then heads at another, settles its shot only after
    the last: from then on to the end nothing heads at a goal; and
    what came before a given time is not looked at."""
    yellow, red = Ball('yellow', 200.0, 1200.0), Ball('red', 1000.0, 1000.0)
    frames = []
    for k in range(401):
      t = k / 100.0
      if t < 1.0:
        white = rolling('white', 400.0 + 200.0 * t, 1000.0, 200.0, 0.0)
      elif t < 2.0:
        white = rolling('white', 600.0, 1000.0 + 200.0 * (t - 1.0), 0.0,
                        200.0)
      elif t < 3.0:
        white = rolling('white', 600.0 - 200.0 * (t - 2.0), 1200.0, -200.0,
                        0.0)
      else:
        white = Ball('white', 400.0, 1200.0)
      frames.append((white, yellow, red))
    recording = recordingOf(frames, 100.0)
    self.assertEqual(CAROM.headingsOf(frames[50]),
                     (Touch('ball', 'white', 'red'),))
    self.assertEqual(CAROM.headingsOf(frames[150]), ())
    self.assertEqual(CAROM.headingsOf(frames[250]),
                     (Touch('ball', 'white', 'yellow'),))
    self.assertAlmostEqual(CAROM.settledAt(recording), 3.0, 9)
    self.assertAlmostEqual(CAROM.headedUntil(recording, 0.0), 3.0, 9)
    self.assertAlmostEqual(CAROM.headedUntil(recording, 3.5), 3.5, 9)
    early = recordingOf(frames[:200], 100.0)
    self.assertAlmostEqual(CAROM.settledAt(early), 1.0, 9)

  def test_pocketed_ball(self) -> None:
    """A ball gone into a pocket, kept far off the table, is no goal
    and heads at nothing; three-cushion has no pockets to head at."""
    slant = -200.0 * math.sqrt(0.5)
    white = rolling('white', 700.0, 700.0, slant, slant)
    gone = Ball('yellow', *KEGLE.parkedAt(0, 1))
    red = Ball('red', 1000.0, 2000.0)
    self.assertEqual(KEGLER.headingsOf((white, gone, red)),
                     (Touch('pocket', 'white', 'foot left'),))
    self.assertEqual(CAROM.headingsOf((white, gone, red)), ())
    there = Ball('yellow', 400.0, 400.0)
    self.assertEqual(KEGLER.headingsOf((white, there, red)),
                     (Touch('ball', 'white', 'yellow'),
                      Touch('pocket', 'white', 'foot left')))
    parked = Ball('yellow', *KEGLE.parkedAt(0, 1), STILL, 0.0, 300.0)
    self.assertEqual(KEGLER.headingsOf((Ball('white', 700.0, 700.0),
                                        parked, red)), ())

  def test_pin_goals(self) -> None:
    """A standing pin is a goal as wide as its body: a ball heads at it
    while its middle would pass within its radius and the pin's widest
    of the pin's middle; a pin lying on the cloth, or gone off the
    table, is none; without the pins' rows there are none."""
    widest = KEGLER.field().widest
    x, y = KEGLE.pinSpots()[0]
    others = (Ball('white', 200.0, 2500.0), Ball('yellow', 1200.0, 300.0))
    column = tuple(Touch('pin', 'red', number) for number in '034')
    self.assertEqual(KEGLER.standsIn(pinRows()), (True,) * 5)
    for beside, wanted in ((0.0, column), (RADIUS + widest - 0.5, column),
                           (RADIUS + widest + 0.5, ())):
      red = rolling('red', x - beside, y - 400.0, 0.0, 150.0)
      self.assertEqual(KEGLER.headingsOf((*others, red), pinRows()),
                       wanted)
    red = rolling('red', x, y - 400.0, 0.0, 150.0)
    rows = pinRows((3,), (4,))
    self.assertEqual(KEGLER.standsIn(rows),
                     (True, True, True, False, False))
    self.assertEqual(KEGLER.headingsOf((*others, red), rows),
                     (Touch('pin', 'red', '0'),))
    self.assertEqual(KEGLER.headingsOf((*others, red)), ())
    with self.assertRaises(ValueError):
      CAROM.headingsOf((*others, red), pinRows())

  def test_pins_counted(self) -> None:
    """The outcome waits for every pin to count as it ends, standing,
    down or gone, and to be credited as it ends: a pin falling, a pin
    leaning past standing and coming back, a pin going off the table
    and a credit given late each put it at the look after; at a
    thousand samples a second that is a look late at most, never
    early."""
    frames = [KEGLE.opening()] * 301
    stand, fell = pinRows(), pinRows((2,), (), 1)
    falls = recordingOf(frames, 100.0, (), [stand] * 120 + [fell] * 181)
    self.assertAlmostEqual(KEGLER.countedFrom(falls), 1.2, 9)
    self.assertAlmostEqual(KEGLER.settledAt(falls), 1.2, 9)
    rocks = recordingOf(frames, 100.0, (),
                        [stand] * 50 + [pinRows((2,))] * 31 + [stand] * 220)
    self.assertAlmostEqual(KEGLER.countedFrom(rocks), 0.81, 9)
    goes = recordingOf(frames, 100.0, (),
                       [stand] * 80 + [fell] * 120
                       + [pinRows((), (2,), 1)] * 101)
    self.assertAlmostEqual(KEGLER.countedFrom(goes), 2.0, 9)
    credited = recordingOf(frames, 100.0, (),
                           [pinRows((2,))] * 150 + [fell] * 151)
    self.assertAlmostEqual(KEGLER.countedFrom(credited), 1.5, 9)
    never = recordingOf(frames, 100.0, (), [stand] * 301)
    self.assertEqual(KEGLER.countedFrom(never), 0.0)
    fine = recordingOf([KEGLE.opening()] * 3001, 1000.0, (),
                       [stand] * 1234 + [fell] * 1767, (50,))
    counted = KEGLER.countedFrom(fine)
    self.assertGreaterEqual(counted, 1.234)
    self.assertLessEqual(counted, 1.234 + LOOK)
    self.assertEqual(KEGLER.settledAt(fine), counted)

  def test_pockets(self) -> None:
    """A ball heads at a pocket when its middle, going straight on,
    would come over a nose's line in the pocket's slot or less than its
    radius beside it: into each corner, into each long cushion's middle
    pocket, and at the cushion less than a radius beside a slot's end;
    not further beside it, nor at a cushion far from any pocket."""
    others = (Ball('white', 710.0, 2000.0), Ball('yellow', 710.0, 1700.0))
    pockets = KEGLE.pockets()
    half, middle = pockets.half, 0.5 * LENGTH
    slant = 200.0 * math.sqrt(0.5)
    cases = (
      ((300.0, 300.0, -slant, -slant), 'foot left'),
      ((WIDTH - 300.0, 300.0, slant, -slant), 'foot right'),
      ((300.0, LENGTH - 300.0, -slant, slant), 'head left'),
      ((WIDTH - 300.0, LENGTH - 300.0, slant, slant), 'head right'),
      ((300.0, middle, -200.0, 0.0), 'left middle'),
      ((WIDTH - 300.0, middle, 200.0, 0.0), 'right middle'),
      ((300.0, middle + half + RADIUS - 1.0, -200.0, 0.0), 'left middle'),
      ((300.0, middle + half + RADIUS + 1.0, -200.0, 0.0), ''),
      ((300.0, pockets.corner + RADIUS - 1.0, -200.0, 0.0), 'foot left'),
      ((300.0, pockets.corner + RADIUS + 1.0, -200.0, 0.0), ''),
      ((pockets.corner + RADIUS + 1.0, 300.0, 0.0, -200.0), ''),
      ((300.0, 700.0, -200.0, 0.0), ''),
      ((700.0, 700.0, 0.0, -200.0), ''),
      ((300.0, 300.0, 200.0, 100.0), ''))
    for (x, y, vx, vy), hole in cases:
      red = rolling('red', x, y, vx, vy)
      wanted = (Touch('pocket', 'red', hole),) if hole else ()
      self.assertEqual(KEGLER.headingsOf((*others, red)), wanted)
      self.assertEqual(CAROM.headingsOf((*others, red)), ())

  def test_looks(self) -> None:
    """The looks a recording is given, every hundredth of a second and
    its last sample, find what each of them shows asked by itself,
    however the recording is cut into stretches, from the start or
    from a given time on; a recording coarser than the looks is looked
    at in every sample."""
    balls = (rolling('white', 300.0, 2000.0, 60.0, -420.0),
             rolling('yellow', 1100.0, 400.0, -150.0, 330.0),
             rolling('red', 500.0, 700.0, 250.0, 90.0))
    for rate, sizes in ((1000.0, (37, 50, 13, 1, 264)), (1000.0, (50,)),
                        (250.0, (7, 31)), (60.0, (11,))):
      frames = framesOf(balls, 6.4, rate)
      pins = [pinRows()] * len(frames)
      plain = recordingOf(frames, rate, (), None, sizes)
      pinned = recordingOf(frames, rate, (), pins, sizes)
      for outcome, recording in ((CAROM, plain), (KEGLER, pinned)):
        looks = looksOf(outcome, recording)
        whole = lookedAt(looks, 0.0)
        self.assertGreater(whole, 1.0)
        for since in (0.0, 0.5 * whole, whole - 0.005, whole, 6.0):
          self.assertAlmostEqual(outcome.headedUntil(recording, since),
                                 lookedAt(looks, since), 9)
        self.assertAlmostEqual(outcome.settledAt(recording), whole, 9)

  def test_stands_as_field(self) -> None:
    """A pin stands in a look as the pins' field has it for that pin,
    in every sample of red's shot through the pins, which fells all
    five."""
    recorder = KegleRecorder(KegleMotion(), 250.0)
    recording = recorder.recorded(throughThePins())
    field, seen = recorder.fieldOf(), set()
    for index in range(recording.count()):
      rows = recording.pinsAt(index / recording.rate)
      field.setRows(rows, recording.names)
      wanted = tuple(field.stands(pin) for pin in field.pins)
      self.assertEqual(KEGLER.standsIn(rows), wanted)
      seen.update(wanted)
    self.assertEqual(seen, {True, False})

  def assertSettled(self, outcome: Outcome, recording: Recording) -> float:
    """Holds that 'recording' is settled when 'outcome' says and no
    sooner: after its last touch that counts and by its end; in every
    look from then on no ball heading at a goal and every pin counted
    and credited as in the last; and the look before, if neither a
    touch nor the pins put it there, a ball still heading at a goal.
    Returns when."""
    settled = outcome.settledAt(recording)
    touched = outcome.touchedLast(recording)
    counted = outcome.countedFrom(recording)
    self.assertGreaterEqual(settled, max(touched, counted))
    self.assertLessEqual(settled, recording.known())
    rate, count = recording.rate, recording.count()
    stride = max(1, int(rate // LOOKS))
    last = recording.lastPins()
    for number in sorted({*range(0, count, stride), count - 1}):
      when = number / rate
      balls, pins = recording.ballsAt(when), recording.pinsAt(when)
      if when >= settled - HAIR:
        self.assertEqual(outcome.headingsOf(balls, pins), ())
      if when >= counted - HAIR and len(last):
        self.assertEqual(outcome.standsIn(pins), outcome.standsIn(last))
        self.assertEqual(list(pins[:, 8] > 1.5), list(last[:, 8] > 1.5))
        self.assertEqual(list(pins[:, 9]), list(last[:, 9]))
    if settled > max(touched, counted) + HAIR:
      before = settled - stride / rate
      self.assertTrue(outcome.headingsOf(recording.ballsAt(before),
                                         recording.pinsAt(before)))
    return settled

  def test_first_break(self) -> None:
    """The user's first break, a point, is settled after its last ball
    meeting and before its end: red rolls at the cue ball for seconds
    after the point is made."""
    recording = Recorder(MOTION, 250.0).recorded(firstBreak())
    settled = self.assertSettled(CAROM, recording)
    met = [when for when, touch in recording.touches
           if touch.kind == 'ball']
    self.assertEqual(len(met), 2)
    self.assertGreater(settled, met[-1] + 1.0)
    self.assertLess(settled, recording.known() - 1.0)

  def test_through_the_pins(self) -> None:
    """Red's shot through the pins is settled after its last pin and
    ball, once the pins count as they end and no ball heads at a ball,
    a pin or a pocket any more, before its end."""
    recorder = KegleRecorder(KegleMotion(), 250.0)
    recording = recorder.recorded(throughThePins())
    outcome = Outcome(recorder.motion.motion, recorder.fieldOf())
    settled = self.assertSettled(outcome, recording)
    self.assertEqual(len(recorder.fallenOf(recording)), 5)
    self.assertGreater(outcome.countedFrom(recording), 1.0)
    self.assertGreater(settled, outcome.touchedLast(recording))
    self.assertLess(settled, recording.known() - 1.0)

  def test_not_over(self) -> None:
    """A recording with more to come has no outcome to settle yet: it
    raises."""
    over = recordingOf([TABLE.opening()] * 10, 100.0)
    coming = Recording(over.names, over.rate, over.parts, over.starts,
                       over.touches, False)
    with self.assertRaises(ValueError):
      CAROM.settledAt(coming)

  def test_in_time(self) -> None:
    """Twenty seconds at a thousand samples a second, every ball
    moving all the while among the five pins, are reckoned in well
    under a hundredth of a second, the window's frame not held up."""
    samples, size = 20000, 50
    spread = numpy.random.default_rng(7)
    states = numpy.zeros((samples, 3, STATE))
    states[:, :, 0] = spread.uniform(100.0, WIDTH - 100.0, (samples, 3))
    states[:, :, 1] = spread.uniform(100.0, LENGTH - 100.0, (samples, 3))
    states[:, :, 2] = 1.0
    states[:, :, 6:8] = spread.uniform(-900.0, 900.0, (samples, 3, 2))
    rows = numpy.array([pinRows()] * samples)
    starts = tuple(range(0, samples, size))
    recording = Recording(
      NAMES, 1000.0, tuple(states[start:start + size] for start in starts),
      starts, ((0.3, Touch('ball', 'white', 'red')),), True,
      tuple(rows[start:start + size] for start in starts))
    best = math.inf
    for _ in range(9):
      began = time.perf_counter()
      settled = KEGLER.settledAt(recording)
      best = min(best, time.perf_counter() - began)
    self.assertGreater(settled, 19.0)
    self.assertLess(best, 0.010)
