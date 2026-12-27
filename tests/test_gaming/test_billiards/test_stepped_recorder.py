"""
TestSteppedRecorder covers 'SteppedRecorder' and 'SteppedMotion', the
stepped table as the game plays it: a shot is recorded as it is played
at once, to the last digit, at any rate and in stretches of any size,
its first sample the balls as struck, its last the balls at rest, no
speed and no spin left; the first stretch comes before the shot is
played out; every contact is told once, in the order they begin, the
balls touching then, one a ball is struck into as the shot begins at
its start, and none for a ball lying against a cushion or a ball; a
shot cut at its longest is the whole shot until then; a table played
among many is as it is alone; a hard hit has a ball hop off the cushion,
one laid high falls, hops lower each time and lies, one on a cushion's top
touches it once however it hops there, and one thrown over a cushion is
told as off the table, laid aside in a place of its own and called by the
referee, all alike at any rate, in stretches of any size and handed on
half-way; balls lying together, pressed or not, side by side or spinning
in place cost no more steps than others; it can be handed to another
process, and is small; the 'ShotWorker', the computer opponent's
'Imagination' and the 'Outcome' take it; what it cannot play is refused,
and so is a data file missing or wrong; and none of it asks for torch.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import functools
import json
import math
import os
import pickle
import sys
import tempfile
import time
from pathlib import Path

import numpy

from worQt.gaming.billiards import STATE, STEPPED_FILE, STILL, Ball
from worQt.gaming.billiards import CaromTable, Cue, Imagination
from worQt.gaming.billiards import KegleMotion, KegleTable, Motion
from worQt.gaming.billiards import Outcome, Recording, Referee, Shot
from worQt.gaming.billiards import ShotWorker, SteppedData
from worQt.gaming.billiards import SteppedMotion, SteppedRecorder, Touch
from worQt.gaming.billiards._carom_table import isParked
from worQt.gaming.billiards._stepped_tables import SteppedTables

from . import BilliardsTest, firstBreak
from ._programs import ROOT, ranFor

TABLE = CaromTable()
MOTION = SteppedMotion()
RECORDER = SteppedRecorder(MOTION)
RADIUS = TABLE.radius
REACH = MOTION.reach()
NAMES = ('white', 'yellow', 'red')
#  mm: how much deeper than flush two balls, or a ball and a cushion, press
#  each other: the research's 'HAIR'.
HAIR = 1000.0 * MOTION.data().measures['HAIR']
#  mm/s²: how fast a ball in the air gains speed down.
FALLS = 1000.0 * MOTION.data().measures['GRAVITY']
#  How long the shots cut short are followed, in seconds.
CUT = 0.5
#  The bytes a shot asked of the worker may take at the most, as
#  'test_shot_worker' has it.
SMALL = 4096
#  How long a shot may take to stream back whole, in seconds, a new
#  process and its kernels loading first.
PATIENCE = 60.0


@functools.cache
def firstRecording() -> Recording:
  """The user's first break, recorded at a thousand samples a second."""
  return RECORDER.recorded(firstBreak())


@functools.cache
def thrown() -> tuple:
  """The balls with white 60 mm over the cloth on its way over the left
  cushion, 3 m/s, turning, red rolling into the head cushion."""
  return (Ball('white', 100.0, 700.0, STILL, -3000.0, 500.0, 0.0, -90.0,
               20.0, False, 60.0, 0.0), Ball('yellow', 900.0, 1200.0),
          Ball('red', 500.0, 2600.0, STILL, 0.0, 1500.0, -1500.0 / RADIUS))


@functools.cache
def hopping() -> tuple:
  """The balls with white struck square into the left cushion at 8 m/s
  with follow, the others lying about."""
  white = Cue().sent(Ball('white', 500.0, 1700.0), -1.0, 0.0, 8000.0, 0.4,
                     0.0, RADIUS)
  return white, Ball('yellow', 300.0, 400.0), Ball('red', 900.0, 2500.0)


def heightsOf(recording: Recording, name: str) -> numpy.ndarray:
  """How high the ball 'name' of 'recording' is at every sample, in
  mm."""
  index = recording.names.index(name)
  return numpy.concatenate(recording.parts)[:, index, 12]


def stepsOf(balls: tuple) -> tuple:
  """How many long, fine and finest steps 'balls' are played to their
  rest by."""
  tables = SteppedTables(MOTION.data(), (balls,), 60.0, True)
  while not tables.over():
    tables.run()
  return tables.steps()


class TestSteppedRecorder(BilliardsTest):
  """Tests for 'SteppedRecorder' and 'SteppedMotion'."""

  #  The kernels may have to be compiled first, here and in the worker.
  __time_out__ = 180.0

  def test_as_played(self) -> None:
    """Recorded, the shot ends as played at once, every ball and every
    contact the same to the last digit, at any rate, in stretches of any
    size."""
    after, touches = MOTION.played(firstBreak(), 60.0)
    whole = firstRecording()
    self.assertEqual(whole.last(), after)
    self.assertEqual(whole.touchesOf(), touches)
    for rate, size in ((240.0, 50), (1000.0, 1), (37.0, 7), (5000.0, 64)):
      other = SteppedRecorder(MOTION, rate, size).recorded(firstBreak())
      self.assertEqual(other.last(), after, rate)
      self.assertEqual(other.touches, whole.touches, rate)

  def test_samples(self) -> None:
    """The first sample is the balls as struck, the last the balls at
    rest, no speed and no spin left; the samples of one rate lie among
    another's; each turn is of length one."""
    whole = firstRecording()
    self.assertTrue(whole.over)
    self.assertEqual(whole.ballsAt(0.0), firstBreak())
    for ball in whole.last():
      self.assertEqual((ball.vx, ball.vy, ball.wx, ball.wy, ball.wz, ball.z,
                        ball.vz), (0.0,) * 7)
      self.assertFalse(ball.settling)
    self.assertTrue(RECORDER.resting(whole.last()))
    self.assertFalse(RECORDER.resting(firstBreak()))
    self.assertGreater(whole.known(), 2.0)
    self.assertLess(whole.known(), 60.0)
    coarse = SteppedRecorder(MOTION, 250.0).recorded(firstBreak())
    for k in range(0, coarse.count() - 1, 40):
      self.assertLess(numpy.abs(coarse.stateOf(k)
                                - whole.stateOf(4 * k)).max(), 1e-6)
    states = numpy.concatenate(whole.parts)
    self.assertLess(numpy.abs(numpy.linalg.norm(states[:, :, 2:6], None, 2)
                              - 1.0).max(), 1e-12)

  def test_turned_by_its_spin(self) -> None:
    """A ball rolling on is turned about its axis as far as it rolls."""
    rolling = Ball('white', 700.0, 500.0, STILL, 0.0, 800.0,
                   -800.0 / RADIUS, 0.0, 0.0)
    recording = RECORDER.recorded((rolling,))
    ball, = recording.ballsAt(0.05)
    angle = 2.0 * math.atan2(-ball.turn[1], ball.turn[0])
    self.assertAlmostEqual(angle, (ball.y - 500.0) / RADIUS, 3)
    self.assertAlmostEqual(ball.turn[2], 0.0, 12)

  def test_stretches(self) -> None:
    """The stretches follow on, none longer than its size, only the last
    over; the first is there while the shot is far from played."""
    count, overs = 0, []
    stream = RECORDER.stretches(firstBreak())
    before = time.process_time()
    first = next(stream)
    self.assertLess(time.process_time() - before, 0.5)
    for stretch in (first, *stream):
      self.assertEqual(stretch.first, count)
      self.assertLessEqual(len(stretch.states), RECORDER.size)
      self.assertEqual(stretch.states.shape[1:], (3, STATE))
      count += len(stretch.states)
      for when, _ in stretch.touches:
        self.assertLess(when, (count + 1) / RECORDER.rate + 0.002)
      overs.append(stretch.over)
    self.assertEqual(overs, [False] * (len(overs) - 1) + [True])
    self.assertEqual(count, firstRecording().count())
    self.assertEqual(firstRecording(), RECORDER.recorded(firstBreak()))

  def test_touches(self) -> None:
    """Each contact is timed as it begins, in order: the two touch then,
    to within what a ball goes in a sample, and are apart a hundredth of
    a second before; white meets the red first."""
    recording = firstRecording()
    times = [when for when, _ in recording.touches]
    self.assertEqual(times, sorted(times))
    self.assertGreater(len(times), 3)
    first = recording.touchesOf()[0]
    self.assertEqual((first.kind, {first.first, first.second}),
                     ('ball', {'white', 'red'}))
    sides = {'left': 0, 'right': 1, 'foot': 2, 'head': 3}

    def gapOf(touch: Touch, when: float) -> float:
      lying = {ball.name: ball for ball in recording.ballsAt(when)}
      one = lying[touch.first]
      if touch.kind == 'ball':
        return -MOTION.pressedOf(one, lying[touch.second])
      return MOTION.sidesOf(one.x, one.y)[sides[touch.second]][0] - REACH

    for when, touch in recording.touches:
      self.assertLess(abs(gapOf(touch, when)), 4.0, touch)
      self.assertGreater(gapOf(touch, when - 0.01),
                         gapOf(touch, when), touch)

  def test_contact_at_the_start(self) -> None:
    """A ball lying flush to a cushion or a ball and struck into it
    touches it at the start, and once; struck away, or not at all, it
    never did."""
    cue = Cue()
    for gap in (0.0, 5e-7, 2e-6):
      white = cue.sent(Ball('white', REACH + gap, 700.0), -1.0, 1.0,
                       2000.0, 0.0, 0.0, RADIUS)
      touches = RECORDER.recorded((white,)).touches
      self.assertEqual(touches[0][1], Touch('cushion', 'white', 'left'))
      self.assertLess(touches[0][0], 1e-6)
      self.assertEqual([touch.second for when, touch in touches
                        if when < 0.3], ['left'])
      red = Ball('red', 700.0, 1000.0 + 2.0 * RADIUS + gap)
      white = cue.sent(Ball('white', 700.0, 1000.0), 0.0, 1.0, 2000.0,
                       0.0, 0.0, RADIUS)
      touches = RECORDER.recorded((white, red)).touches
      self.assertEqual(touches[0][1], Touch('ball', 'white', 'red'))
      self.assertLess(touches[0][0], 1e-6)
      self.assertEqual(MOTION.played((white, red), 0.1)[1][0],
                       Touch('ball', 'white', 'red'))
    away = cue.sent(Ball('white', REACH, 700.0), 1.0, -1.0, 1000.0, 0.0,
                    0.0, RADIUS)
    lying = Ball('red', REACH, 700.0 + 2.0 * RADIUS)
    recording = RECORDER.recorded((away, lying))
    self.assertTrue(all(when > 0.0 for when, _ in recording.touches))
    self.assertEqual(recording.last()[1], lying)
    self.assertEqual(RECORDER.recorded((lying,)).touches, ())

  def test_hops(self) -> None:
    """A ball struck hard and square into a cushion comes off it over the
    bed, by a mm or more and no higher than the ball itself, comes down,
    hops lower, and rolls on; it ends on the bed. In the air it is not at
    rest, it falls as a thing does, and that it lands is told as no
    touch."""
    recording = RECORDER.recorded(hopping())
    high = heightsOf(recording, 'white')
    self.assertEqual(high[-1], 0.0)
    self.assertGreater(high.min(), -3.0)
    (hit, touch), (until, _) = recording.touches[:2]
    self.assertEqual(touch, Touch('cushion', 'white', 'left'))
    first, last = (int(each * RECORDER.rate) for each in (hit, until))
    self.assertFalse(high[:first + 1].any())
    high = high[:last + 1]
    self.assertGreater(high.max(), 1.0)
    self.assertLess(high.max(), 2.0 * RADIUS)
    when = int(high.argmax()) / RECORDER.rate
    balls = recording.ballsAt(when)
    self.assertFalse(RECORDER.resting(balls))
    self.assertFalse(MOTION.resting((Ball('white', 700.0, 700.0, STILL, 0.0,
                                          0.0, 0.0, 0.0, 0.0, False,
                                          high.max()),)))
    later = recording.ballsAt(when + 0.004)[0]
    self.assertLess(abs(later.z - balls[0].z - 0.004 * balls[0].vz
                        + 0.5 * FALLS * 0.004 ** 2), 0.01)
    self.assertLess(abs(later.vz - balls[0].vz + 0.004 * FALLS), 0.1)
    #  How high each hop goes, one after another.
    up = high > 0.01
    ends = numpy.flatnonzero(up[1:] != up[:-1]) + 1
    hops = [high[a:b].max() for a, b in zip(ends[::2], ends[1::2])]
    self.assertGreater(len(hops), 1)
    self.assertEqual(hops, sorted(hops, reverse=True))
    self.assertEqual(high[-1], 0.0)

  def test_dropped(self) -> None:
    """A ball laid 50 mm over the cloth and let go falls straight down in
    a tenth of a second, its spin about the upright kept on the way, goes
    a hair into the cloth, hops to about a quarter of the height, and ends
    where it was laid, lying still; nothing is told as touched."""
    held = Ball('white', 700.0, 900.0, STILL, 0.0, 0.0, 0.0, 0.0, 30.0,
                False, 50.0)
    recording = RECORDER.recorded((held, Ball('red', 300.0, 300.0)))
    falls = math.sqrt(2.0 * 50.0 / FALLS)
    for when in (0.03, 0.06, 0.09):
      ball = recording.ballsAt(when)[0]
      self.assertLess(abs(ball.z - 50.0 + 0.5 * FALLS * when * when), 0.01)
      self.assertEqual((ball.x, ball.y, ball.wz), (700.0, 900.0, 30.0))
    high = heightsOf(recording, 'white')
    down = int((high <= 0.0).argmax())
    self.assertLess(abs(down / RECORDER.rate - falls), 0.0015)
    self.assertLess(high.min(), -0.05)
    self.assertGreater(high[down:].max(), 0.15 * 50.0)
    self.assertLess(high[down:].max(), 0.35 * 50.0)
    ball, red = recording.last()
    self.assertEqual((ball.x, ball.y, ball.z, ball.vz, ball.wz),
                     (700.0, 900.0, 0.0, 0.0, 0.0))
    self.assertEqual(red, Ball('red', 300.0, 300.0))
    self.assertEqual(recording.touches, ())

  def test_off_the_table(self) -> None:
    """A ball thrown over a cushion touches it not, and is told once as
    off the table as its middle is 50 mm past the nose, a 'Touch' of kind
    'off' with nothing for its second: until then it flies on, between
    samples too, from then on it is laid aside, still, and no ball touches
    it; the others play on to their rest. Played on from there nothing
    comes of it, and the referee calls the foul and has it respotted."""
    recording = RECORDER.recorded(thrown())
    offs = [(when, touch) for when, touch in recording.touches
            if touch.kind == 'off']
    self.assertEqual([touch for _, touch in offs],
                     [Touch('off', 'white', '')])
    gone, = [when for when, _ in offs]
    self.assertLess(abs(gone - 0.05), 1e-6)
    self.assertEqual([touch for _, touch in recording.touches
                      if 'white' in (touch.first, touch.second)],
                     [Touch('off', 'white', '')])
    self.assertIn(Touch('cushion', 'red', 'head'), recording.touchesOf())
    for when in (0.02, 0.0495, gone - 1e-5):
      ball = recording.ballsAt(when)[0]
      self.assertFalse(isParked(ball.x, ball.y))
      self.assertLess(abs(ball.z - 60.0 + 0.5 * FALLS * when * when), 1.0)
      self.assertLess(abs(ball.x - 100.0 + 3000.0 * when), 3.1)
      self.assertEqual(ball.vx, -3000.0)
    for when in (gone + 0.0011, 0.2, recording.known()):
      ball = recording.ballsAt(when)[0]
      self.assertTrue(isParked(ball.x, ball.y))
      self.assertEqual((ball.vx, ball.vy, ball.wx, ball.wy, ball.wz, ball.z,
                        ball.vz), (0.0,) * 7)
    after = recording.last()
    self.assertTrue(RECORDER.resting(after))
    self.assertEqual(MOTION.played(after, 60.0), (after, ()))
    self.assertGreater(recording.known(), 1.0)
    call = Referee().call(Shot('white', 'white', TABLE.opening(),
                               recording.touchesOf(), after, False, -1.0,
                               0.0, False, False))
    self.assertEqual((call.foul, call.article, call.respot),
                     (True, '2.1.14', ('white',)))
    back = TABLE.respotted(after, 'white', call.respot)
    self.assertEqual((back[0].x, back[0].y), TABLE.headSpot())
    self.assertLessEqual(Outcome(MOTION).settledAt(recording),
                         recording.known())
    #  Two gone in one shot lie aside each in a place of its own.
    white, yellow, red = thrown()
    both, _ = MOTION.played((white, yellow, Ball(
      'red', 1300.0, 700.0, STILL, 4000.0, 0.0, 0.0, 0.0, 0.0, False, 50.0,
      500.0)), 60.0)
    self.assertTrue(isParked(both[0].x, both[0].y))
    self.assertTrue(isParked(both[2].x, both[2].y))
    self.assertGreater(math.dist(both[0][1:3], both[2][1:3]), 2.0 * RADIUS)
    self.assertEqual(both[1], yellow)
    #  And so do two gone one after the other, the balls told in another
    #  order the second time.
    over = Ball('yellow', *white[1:])
    later, touches = MOTION.played((over, both[0], red), 60.0)
    self.assertIn(Touch('off', 'yellow', ''), touches)
    self.assertEqual(later[1], both[0])
    self.assertTrue(isParked(later[0].x, later[0].y))
    self.assertGreater(math.dist(later[0][1:3], later[1][1:3]),
                       2.0 * RADIUS)
    self.assertEqual(MOTION.played(later, 60.0), (later, ()))
    #  And in no hole of keglebillard's: this table has none.
    self.assertEqual({KegleTable().pocketOf(ball) for ball in both}, {-1})

  def test_on_a_cushion(self) -> None:
    """A ball let go just over a cushion's top, on its slow way back to the
    bed, hops along it many times, and is told as touching that cushion
    once, as it first comes down on it; its hops lower and its rolling off
    over the nose tell nothing new. It crosses the table and touches the
    other cushion, once."""
    for along in (0.0, 300.0):
      white = Ball('white', -10.0, 900.0, STILL, 60.0, along,
                   -along / RADIUS, 60.0 / RADIUS, 0.0, False, 39.5)
      recording = RECORDER.recorded((white, Ball('red', 1200.0, 2500.0)))
      row = numpy.concatenate(recording.parts)[:, 0]
      row = row[:int((row[:, 0] > RADIUS).argmax())]
      down = row[:, 13] < 0.0
      self.assertGreater((down[1:] & ~down[:-1]).sum(), 5)
      sides = [touch.second for touch in recording.touchesOf()
               if touch.kind == 'cushion' and touch.first == 'white']
      self.assertEqual(sides[0], 'left')
      self.assertEqual(sides.count('left'), 1)
      self.assertEqual(len(sides), len(set(sides)))
      self.assertGreater(recording.touches[0][0], 0.005)

  def test_heights_alike(self) -> None:
    """A shot with a ball in the air is, as any other, the same at any
    rate, in stretches of any size and among many: its balls, its
    contacts, its heights; and handed on half-way, in the air, it goes on
    as it would have."""
    for balls in (thrown(), hopping()):
      whole = RECORDER.recorded(balls)
      after, touches = MOTION.played(balls, 60.0)
      self.assertEqual((whole.last(), whole.touchesOf()), (after, touches))
      for rate, size in ((250.0, 50), (1000.0, 1), (1000.0, 7),
                         (5000.0, 64)):
        other = SteppedRecorder(MOTION, rate, size).recorded(balls)
        self.assertEqual(other.last(), after)
        self.assertEqual(other.touches, whole.touches)
        if rate == 1000.0:
          self.assertTrue(numpy.array_equal(
            numpy.concatenate(other.parts), numpy.concatenate(whole.parts)))
        elif rate == 250.0:
          for k in range(0, other.count() - 1, 5):
            self.assertLess(numpy.abs(other.stateOf(k) - whole.stateOf(
              4 * k)).max(), 1e-6)
    many = MOTION.playedAll((thrown(), hopping(), thrown()), 60.0)
    self.assertEqual(many[1], MOTION.played(hopping(), 60.0))
    self.assertEqual(many[0], many[2])
    high = heightsOf(RECORDER.recorded(hopping()), 'white')
    half = int(high.argmax()) / RECORDER.rate
    begun, _ = MOTION.played(hopping(), half)
    self.assertGreater(begun[0].z, 1.0)
    ended, once = (MOTION.played(balls, more)[0][0] for balls, more in (
      (begun, 0.03), (hopping(), half + 0.03)))
    self.assertLess(abs(ended.z - once.z), 0.01)
    self.assertLess(math.dist(ended[1:3], once[1:3]), 0.01)

  def test_cut(self) -> None:
    """A shot followed half a second at most is over then, the balls as
    they still move, and until then the whole shot, sample for
    sample."""
    whole = firstRecording()
    short = SteppedRecorder(MOTION, 1000.0, 50, CUT).recorded(firstBreak())
    self.assertTrue(short.over)
    self.assertFalse(RECORDER.resting(short.last()))
    self.assertGreaterEqual(short.known(), CUT)
    self.assertLess(short.known(), CUT + 0.0025)
    for k in range(round(CUT * 1000.0)):
      self.assertTrue(numpy.array_equal(short.stateOf(k),
                                        whole.stateOf(k)), k)
    begun = len(short.touches)
    self.assertEqual(short.touches, whole.touches[:begun])
    self.assertGreater(whole.touches[begun][0], CUT)
    for ball, other in zip(short.last(), whole.ballsAt(CUT)):
      self.assertAlmostEqual(ball.x, other.x, 6)
      self.assertAlmostEqual(ball.y, other.y, 6)

  def test_among_many(self) -> None:
    """Sixty shots played in one go are each as it is played alone, to
    the last digit; none played is none."""
    cue, (white, yellow, red) = Cue(), TABLE.opening()
    tables = []
    for k in range(60):
      way = 0.1 * k
      tables.append((cue.sent(white, math.cos(way), math.sin(way),
                              1000.0 + 80.0 * k, 0.3, 0.01 * k - 0.3,
                              RADIUS), yellow, red))
    many = MOTION.playedAll(tuple(tables), 60.0)
    self.assertEqual(len(many), 60)
    for k in (0, 17, 59):
      self.assertEqual(many[k], MOTION.played(tables[k], 60.0))
    self.assertEqual(MOTION.playedAll((), 60.0), [])

  def test_no_dear_lies(self) -> None:
    """No lie sends a table into the finest steps for longer than its
    hits take: a ball spinning in place beside one lying still, two
    rolling side by side at one speed, one rolling along the cushion it
    lies flush to, three frozen together in a corner while nothing
    moves; one spinning in place while pressed by a hair against a
    ball, against two frozen with it, or into a cushion, which goes
    nowhere, moves none of them and spins out as long as one alone; and
    three lying still, one a thousandth of a mm in a cushion, the others
    against it and each other: at the most they come that much apart (they
    crept for three seconds, half a million of the finest steps)."""
    spinning = (Ball('white', 700.0, 700.0, STILL, 0.0, 0.0, 0.0, 0.0,
                     40.0), Ball('red', 900.0, 900.0))
    rolling = tuple(
      Ball(name, x, 300.0, STILL, 1e-14 * x, 2000.0, -2000.0 / RADIUS,
           0.0, 0.0) for name, x in (('white', 300.0), ('red', 900.0)))
    flush = (Ball('white', REACH, 300.0, STILL, 0.0, 1500.0,
                  -1500.0 / RADIUS, 0.0, 0.0), Ball('red', 700.0, 700.0))
    for balls in (spinning, rolling, flush):
      self.assertLess(stepsOf(balls)[2], 2000)
    frozen = (Ball('white', REACH, REACH),
              Ball('yellow', REACH + 2.0 * RADIUS, REACH),
              Ball('red', REACH, REACH + 2.0 * RADIUS))
    self.assertEqual(stepsOf(frozen), (0, 0, 0))
    self.assertEqual(MOTION.played(frozen, 60.0), (frozen, ()))
    recording = RECORDER.recorded(spinning)
    self.assertGreater(recording.known(), 1.0)
    self.assertEqual(recording.last()[0].wz, 0.0)

    def spun(x: float, y: float) -> Ball:
      """White spinning in place at 'x', 'y', going nowhere."""
      return Ball('white', x, y, STILL, 0.0, 0.0, 0.0, 0.0, 200.0)

    alone = stepsOf((spun(700.0, 700.0),))
    self.assertEqual(alone[1:], (0, 0))
    beside, held, pushed = [(spun(700.0, 700.0), Ball(
      'yellow', 700.0 + 2.0 * RADIUS - pressed, 700.0))
                            for pressed in (1e-7, HAIR + 1e-5, 0.001 + HAIR)]
    side = 2.0 * RADIUS - HAIR - 1e-5
    triangle = (spun(700.0, 700.0), Ball('yellow', 700.0 + side, 700.0),
                Ball('red', 700.0 + 0.5 * side,
                     700.0 + math.sqrt(0.75) * side))
    sunk = (spun(700.0, REACH - HAIR - 1e-4),)
    for balls in (beside, held, triangle, sunk):
      self.assertEqual(stepsOf(balls), alone)
      after, touches = MOTION.played(balls, 60.0)
      self.assertEqual(touches, ())
      self.assertEqual(after[1:], balls[1:])
      self.assertEqual((after[0].x, after[0].y, after[0].wz),
                       (balls[0].x, balls[0].y, 0.0))
    #  Pressed harder than the cloth holds, they part, and that is all.
    self.assertLess(stepsOf(pushed)[2], 2000)
    foot, wide = REACH - 1e-3, 2.0 * RADIUS
    lean = math.sqrt(0.75)
    for balls in (
        (Ball('white', 700.0, foot),
         Ball('yellow', 700.0 + lean * (wide - 5e-4),
              foot + 0.5 * (wide - 5e-4)),
         Ball('red', 700.0, foot + wide - 4e-4)),
        (Ball('white', REACH + 0.01 + lean * wide, foot + 0.5 * wide),
         Ball('yellow', REACH + 0.01, foot),
         Ball('red', REACH + 0.01, foot + wide - 6e-4))):
      self.assertLess(stepsOf(balls)[2], 10000)
      for was, now in zip(balls, MOTION.played(balls, 60.0)[0]):
        self.assertLess(math.dist(was[1:3], now[1:3]), 1.5e-3)

  def test_handed_on(self) -> None:
    """A recorder handed to another process is equal there and small;
    one of another rate, size, longest or table is another."""
    again = pickle.loads(pickle.dumps(RECORDER))
    self.assertEqual(again, RECORDER)
    self.assertEqual(hash(again), hash(RECORDER))
    self.assertEqual(again.motion, MOTION)
    self.assertLess(len(pickle.dumps((1, RECORDER, firstBreak()))), SMALL)
    with tempfile.TemporaryDirectory() as folder:
      path = Path(folder) / 'copy.json'
      path.write_text(STEPPED_FILE.read_text('utf-8'), 'utf-8')
      others = (SteppedRecorder(MOTION, 250.0),
                SteppedRecorder(MOTION, 1000.0, 20),
                SteppedRecorder(MOTION, 1000.0, 50, 10.0),
                SteppedRecorder(SteppedMotion(Motion(), path)), None)
      for other in others:
        self.assertNotEqual(RECORDER, other)

  def test_worker(self) -> None:
    """The 'ShotWorker' plays it in a process of its own, sample for
    sample as here."""
    worker = ShotWorker()
    try:
      worker.start(RECORDER, firstBreak())
      recording = Recording(NAMES, RECORDER.rate)
      deadline = time.monotonic() + PATIENCE
      while not recording.over and time.monotonic() < deadline:
        for stretch in worker.waited(1.0):
          recording = recording.joined(stretch)
    finally:
      worker.close()
    self.assertFalse(worker.running)
    self.assertEqual(recording, firstRecording())

  def test_taken_by_others(self) -> None:
    """The computer opponent's 'Imagination' plays its strokes on it,
    and the 'Outcome' settles a shot of it."""
    imagination = Imagination(MOTION, Cue())
    balls = TABLE.opening()
    call, touches, after = imagination.carom(
      balls, 'white', -0.5 * math.pi, 3000.0, 0.3, 0.0, False)
    self.assertFalse(call.foul)
    self.assertTrue(touches)
    self.assertEqual([ball.name for ball in after], list(NAMES))
    settled = Outcome(MOTION).settledAt(firstRecording())
    self.assertGreaterEqual(settled, firstRecording().touches[0][0])
    self.assertLessEqual(settled, firstRecording().known())

  def test_refused(self) -> None:
    """A table with pockets or of other measures, a ball off the cloth,
    two in one place, a number that is none, no balls, no samples: each
    raises."""
    wider = Motion(CaromTable(2840.0, 1430.0))
    larger = Motion(CaromTable(2840.0, 1420.0, 31.0))
    for plain in (wider, larger, KegleMotion().engine()):
      with self.assertRaises(ValueError):
        SteppedMotion(plain)
    white = Ball('white', 700.0, 700.0)
    def raised(x: float, y: float, high: float) -> Ball:
      """A ball 'high' mm over the cloth."""
      return Ball('red', x, y, STILL, 0.0, 0.0, 0.0, 0.0, 0.0, False, high)

    for balls in ((Ball('white', -40.0, 700.0),),
                  (white, Ball('red', 710.0, 700.0)),
                  (raised(-51.0, 700.0, 90.0),), (raised(700.0, 9.0, 1.0),),
                  (raised(700.0, 900.0, -3.1),),
                  (white, raised(710.0, 700.0, 50.0)),
                  (raised(700.0, 900.0, math.inf),),
                  (Ball('white', math.nan, 700.0),), ()):
      with self.assertRaises(ValueError):
        MOTION.played(balls, 1.0)
    #  Over a cushion's top, or over another ball, there is room.
    for balls in ((raised(-40.0, 700.0, 60.0),),
                  (white, raised(710.0, 700.0, 62.0))):
      MOTION.played(balls, 0.001)
    with self.assertRaises(ValueError):
      MOTION.playedAll(((white,), TABLE.opening()), 1.0)
    for rate, size in ((0.0, 50), (-1.0, 50), (math.nan, 50), (1000.0, 0)):
      with self.assertRaises(ValueError):
        SteppedRecorder(MOTION, rate, size)
    with self.assertRaises(TypeError):
      SteppedRecorder(Motion())

  def test_data_file(self) -> None:
    """A data file that is not there raises, and so does one that is no
    such file, is of the format before balls left the bed, lacks a number,
    holds one too many, one that is none, a net that does not fit
    together, or a number no table could have, a mass below nought, a step
    of no time or one longer than the step it is finer than, a reach that
    is not the ball's own, a slate that stops a ball dead: it says
    which."""
    held = json.loads(STEPPED_FILE.read_text('utf-8'))
    self.assertEqual(SteppedData(STEPPED_FILE).made, held['made'])
    wrongs = [('[1, 2]', 'does not say'), ('no table', 'JSON')]

    def wrong(said: str, change: object) -> None:
      other = json.loads(json.dumps(held))
      change(other)
      wrongs.append((json.dumps(other), said))

    wrong('does not say', lambda each: each.update({'form': 'another'}))
    wrong('format 1, and the game now plays by format 2: write it anew',
          lambda each: each.update({'form': 'worQt stepped table 1'}))
    wrong('MASS', lambda each: each['measures'].pop('MASS'))
    wrong('HAIR', lambda each: each['measures'].pop('HAIR'))
    wrong('slate', lambda each: each.pop('slate'))
    wrong('springRaw', lambda each: each['collision']['numbers'].pop(
      'springRaw'))
    wrong('stops a ball dead', lambda each: each['slate'][
      'numbers'].update({'eased': 700.0}))
    wrong('slate.numbers.sink is', lambda each: each['slate'][
      'numbers'].update({'sink': 1e-5}))
    wrong('SOFT', lambda each: each['cloth']['numbers'].update(
      {'SOFT': 1.0}))
    wrong('upGripRaw', lambda each: each['cushion']['numbers'].pop(
      'upGripRaw'))
    wrong('gripNet', lambda each: each['collision']['nets'].pop(
      'gripNet'))
    wrong('finite', lambda each: each['cushion']['numbers'].update(
      {'EASE': math.nan}))
    wrong('springNet layer 1', lambda each: each['cushion']['nets'][
      'springNet'][1]['weights'].pop())
    wrong('dragNet layer 0 should be rows', lambda each: each['cloth'][
      'nets']['dragNet'][0].update({'weights': 1.0}))
    wrong('SPAN is 0.0, not above', lambda each: each['cloth'][
      'numbers'].update({'SPAN': 0.0}))
    for name, value, said in (
        ('MASS', -0.21, 'not above'), ('FINE', 0.0, 'not above'),
        ('STEP', 1e-5, 'as short as'), ('FINEST', 2e-4, 'as short as'),
        ('REACH', 0.03075, 'REACH is'), ('MASS', 0.2, 'INERTIA is'),
        ('NOSE', 0.038, 'SINE is'), ('NOSE', 0.07, 'the top of a ball'),
        ('CREST', 0.037, 'not above the nose')):
      wrong(said, lambda each, name=name, value=value: each[
        'measures'].update({name: value}))
    with tempfile.TemporaryDirectory() as folder:
      path = Path(folder) / 'table.json'
      with self.assertRaises(FileNotFoundError):
        SteppedMotion(Motion(), path)
      for text, said in wrongs:
        path.write_text(text, 'utf-8')
        with self.assertRaisesRegex(ValueError, said):
          SteppedData(path)

  def test_no_torch(self) -> None:
    """A shot is played with nothing of torch or of the research
    loaded, and nothing written that was not asked for."""
    code = ('import sys; from worQt.gaming.billiards import CaromTable, '
            'SteppedMotion; print(SteppedMotion().resting('
            'CaromTable().opening()), sorted(name for name in sys.modules '
            'if name == "torch" or "billiards_physics" in name))')
    env = dict(os.environ)
    env['PYTHONPATH'] = str(ROOT / 'src')
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    status, said = ranFor([sys.executable, '-c', code], str(ROOT), env,
                          PATIENCE)
    self.assertEqual(status, 0, said)
    self.assertEqual(said.strip(), 'True []')
