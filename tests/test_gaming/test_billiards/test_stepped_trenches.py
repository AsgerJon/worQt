"""
TestSteppedTrenches covers 'SteppedTrenches', the ways ball 1 and ball 2
go as a shot sends them on the stepped table: they are the ways of the
very shot that table plays when it is struck, every sample of it on
them, ball 1's to the first thing it touches, then ball 2's and ball
1's on from there, each ending at the cushion, the ball or the place
where the shot has it; a soft shot on open cloth stops where the shot
does; a ball going over a cushion has its way end there, off the table;
a ball touching a cushion or another ball as the shot begins ends
at once aimed into it, and runs on aimed away; a stroke of no speed
goes nowhere; the other balls are taken as lying still; as few points
as the way needs, a roll two; and the same trenches come from another
process, through the 'ShotWorker', small to ask for, equal where they
are the same shot's and else not; no aim, or a ball that is not there,
raises.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import pickle
import time

import numpy

from worQt.gaming.billiards import Ball, CaromTable, Cue, Recording
from worQt.gaming.billiards import STILL, ShotWorker, SteppedMotion
from worQt.gaming.billiards import SteppedKegleMotion, SteppedKegleRecorder
from worQt.gaming.billiards import SteppedRecorder, SteppedTrenches, Trench

from . import BilliardsTest

TABLE = CaromTable()
MOTION = SteppedMotion()
RADIUS = TABLE.radius
REACH = MOTION.reach()
OPENING = TABLE.opening()
#  mm: how far off a trench a sample of the shot may lie: the way is
#  thinned to 0.05 mm, a place between two samples some hundredths off;
#  and on from a hit, where the ball still goes its old way for as long
#  as the two balls press, a third of a ms, up to 2 mm at 6 m/s, and the
#  trench goes straight to the next sample.
NEAR = 0.1
TURNED = 1.0
#  The bytes a question to the worker may take at the most, as
#  'test_shot_worker' has it, and how long, in seconds, it may take to
#  answer, a new process and its kernels loading first.
SMALL = 4096
PATIENCE = 60.0


def asked(aimX: float, aimY: float, speed: float, top: float = 0.0,
          side: float = 0.0, rise: float = 0.0,
          cue: str = 'white') -> SteppedTrenches:
  """The trenches of a shot with 'cue' aimed so, struck so."""
  return SteppedTrenches(MOTION, Cue(), cue, aimX, aimY, speed, top, side,
                         rise)


def played(shot: SteppedTrenches, balls: tuple) -> Recording:
  """The shot itself, struck from 'balls' and played to its rest."""
  return SteppedRecorder(MOTION).recorded(shot.struckOf(balls))


def offWay(points: tuple, x: float, y: float) -> float:
  """How far the place 'x', 'y' lies from the way through 'points'."""
  places = numpy.asarray(points, float)
  starts, steps = places[:-1], numpy.diff(places, 1, 0)
  sizes = (steps * steps).sum(1)
  along = ((x - starts[:, 0]) * steps[:, 0] + (
    y - starts[:, 1]) * steps[:, 1]) / numpy.where(sizes > 0.0, sizes,
                                                    1.0)
  along = numpy.clip(along, 0.0, 1.0)
  near = starts + steps * along[:, None]
  return float(numpy.hypot(near[:, 0] - x, near[:, 1] - y).min())


class TestSteppedTrenches(BilliardsTest):
  """Tests for 'SteppedTrenches'."""

  #  The kernels may have to be compiled first, here and in the worker.
  __time_out__ = 180.0

  def assertRuns(self, trench: Trench, recording: Recording,
                 since: float, near: float = NEAR) -> float:
    """Asserts that 'trench' is the way its ball goes in 'recording'
    from 'since' on to its next touch, or to its rest, no sample more
    than 'near' mm off it, and ends so; returns when that is."""
    until, touch = recording.known(), None
    for when, each in recording.touches:
      if when > since and trench.name in (each.first, each.second):
        until, touch = when, each
        break
    index = recording.names.index(trench.name)
    first = int(math.ceil(since * recording.rate)) + 1
    last = int(math.floor(until * recording.rate))
    places = recording.placesOf(first, last + 1)[:, index]
    self.assertTrue(len(places))
    for x, y in places.tolist():
      self.assertLess(offWay(trench.points, x, y), near, trench.name)
    x, y = places[-1].tolist()
    #  The way goes on past the last sample by no more than a ball goes
    #  in one, a thousandth of a second at under 7 m/s.
    self.assertLess(math.hypot(trench.endPlace()[0] - x,
                               trench.endPlace()[1] - y), 7.0)
    if touch is None:
      self.assertEqual((trench.end, trench.met), ('stop', ''))
      self.assertLess(math.hypot(trench.endPlace()[0] - x,
                                 trench.endPlace()[1] - y), NEAR)
      return until
    self.assertEqual(trench.end, touch.kind)
    if touch.kind == 'ball':
      self.assertIn(trench.met, (touch.first, touch.second))
      self.assertNotEqual(trench.met, trench.name)
    return until

  def test_the_shot_itself(self) -> None:
    """Shots of many kinds, level and with the butt up, at a ball and
    past it: the trenches are the ways the shot sends the balls, ball
    1's to its first touch, then ball 2's and ball 1's on from the
    hit."""
    white, yellow, red = OPENING
    away = math.atan2(red.y - white.y, red.x - white.x)
    kinds = {}
    for k in range(24):
      turn = away + 0.02 * (k % 8 - 3.5)
      shot = asked(math.cos(turn), math.sin(turn), 900.0 + 190.0 * k,
                   0.1 * (k % 7 - 3), 0.1 * (k % 5 - 2), 4.0 * (k % 3))
      trenches, recording = shot.trenchesOf(OPENING), played(shot, OPENING)
      self.assertEqual(trenches[0].name, 'white')
      self.assertLess(math.hypot(trenches[0].startPlace()[0] - white.x,
                                 trenches[0].startPlace()[1] - white.y),
                      1e-9)
      hit = self.assertRuns(trenches[0], recording, -1.0)
      kinds[trenches[0].end] = kinds.get(trenches[0].end, 0) + 1
      if trenches[0].end != 'ball':
        self.assertEqual(len(trenches), 1)
        continue
      met = {ball.name: ball for ball in OPENING}[trenches[0].met]
      x, y = trenches[0].endPlace()
      self.assertLess(abs(math.hypot(met.x - x, met.y - y) - 2.0 * RADIUS),
                      NEAR)
      self.assertEqual(trenches[1].name, met.name)
      self.assertEqual(trenches[1].startPlace(), (met.x, met.y))
      self.assertRuns(trenches[1], recording, hit, TURNED)
      if len(trenches) == 3:
        self.assertEqual(trenches[2].name, 'white')
        self.assertEqual(trenches[2].startPlace(), (x, y))
        self.assertRuns(trenches[2], recording, hit, TURNED)
    self.assertGreater(kinds.get('ball', 0), 5, kinds)
    self.assertGreater(kinds.get('cushion', 0), 2, kinds)

  def test_stops(self) -> None:
    """A soft shot over open cloth ends where the shot comes to rest, a
    few points its whole way; struck with side and the butt up it bends,
    and needs more; a stroke of no speed goes nowhere."""
    balls = (Ball('white', 700.0, 500.0), Ball('red', 200.0, 2600.0))
    shot = asked(0.0, 1.0, 300.0)
    trench, = shot.trenchesOf(balls)
    self.assertRuns(trench, played(shot, balls), -1.0)
    self.assertEqual(trench.end, 'stop')
    self.assertLess(len(trench.points), 8)
    self.assertGreater(trench.distance(), 300.0)
    bent, = asked(0.0, 1.0, 1200.0, 0.0, 0.4, 20.0).trenchesOf(balls)
    self.assertGreater(len(bent.points), 3)
    self.assertGreater(offWay((bent.startPlace(), bent.endPlace()),
                              *bent.points[len(bent.points) // 2]), 1.0)
    still, = asked(0.0, 1.0, 0.0).trenchesOf(balls)
    self.assertEqual((still.end, still.distance()), ('stop', 0.0))

  def test_off_the_table(self) -> None:
    """The way of a ball that goes over a cushion ends 'off', where its
    middle goes past the cushion's cloth, 50 mm behind the nose, whichever
    sample comes next."""
    shot = asked(1.0, 0.0, 1000.0)
    for away in (100.0, 100.0 + 3000.0 / 250.0 * 0.5):
      thrown = Ball('white', away, 700.0, STILL, -3000.0, 0.0, 0.0, 0.0, 0.0,
                    False, 60.0)
      recording = SteppedRecorder(MOTION, 250.0).recorded((thrown,))
      trench = shot._trenchOf('white', recording.names, numpy.concatenate(
        recording.parts), recording.touches, -1)
      self.assertEqual((trench.name, trench.end, trench.met),
                       ('white', 'off', ''))
      self.assertEqual(trench.startPlace(), (away, 700.0))
      self.assertLess(math.dist(trench.endPlace(), (-50.0, 700.0)), NEAR)

  def test_keglebillard(self) -> None:
    """In keglebillard the shot is played with the pins and the pockets: a
    trench runs on through the pins it fells, the way the ball really
    goes, and ends in a pocket, or at the next cushion or ball; a ball
    waiting in its pocket has none."""
    motion = SteppedKegleMotion()
    kegle, middle = motion.table, motion.table.middle()
    whites = (Ball('white', 200.0, 2300.0), Ball('yellow', 1200.0, 2300.0))

    def shotOf(aimX: float, aimY: float, speed: float) -> SteppedTrenches:
      """The trenches of red struck so."""
      return SteppedTrenches(motion, Cue(), 'red', aimX, aimY, speed, 0.1,
                             0.0, 0.0)

    balls = (*whites, Ball('red', middle[0] + 6.0, 2100.0))
    shot = shotOf(0.0, -1.0, 2500.0)
    trench = shot.trenchesOf(balls)[0]
    recording = SteppedKegleRecorder(motion).recorded(shot.struckOf(balls))
    self.assertIn('pin', [touch.kind for touch in recording.touchesOf()])
    self.assertEqual((trench.name, trench.end), ('red', 'cushion'))
    self.assertLess(trench.endPlace()[1], middle[1] - 500.0)
    until = next(when for when, touch in recording.touches
                 if touch.kind == 'cushion')
    for x, y in recording.placesOf(0, int(until * recording.rate))[
        ::20, recording.names.index('red')].tolist():
      self.assertLess(offWay(trench.points, x, y), TURNED)
    x, y = kegle.holes()[0]
    balls = (*whites, Ball('red', x + 400.0, y + 400.0))
    trench = shotOf(-1.0, -1.0, 1200.0).trenchesOf(balls)[0]
    self.assertEqual((trench.name, trench.end), ('red', 'pocket'))
    self.assertLess(math.dist(trench.endPlace(), (x, y)), 60.0)
    waiting = (*whites, Ball('red', *kegle.parkedAt(0)))
    self.assertEqual(shotOf(0.0, -1.0, 1200.0).trenchesOf(waiting), ())

  def test_touching_at_the_start(self) -> None:
    """Lying against a cushion or a ball, ball 1 ends at once aimed into
    it, the ball sent on; aimed away it runs on."""
    white = Ball('white', REACH, 700.0)
    into, = asked(-1.0, 0.0, 1500.0).trenchesOf((white,))
    self.assertEqual(into.end, 'cushion')
    self.assertLess(into.distance(), NEAR)
    away, = asked(1.0, 0.2, 3000.0).trenchesOf((white,))
    self.assertGreater(away.distance(), 1000.0)
    white = Ball('white', 700.0, 1000.0)
    balls = (white, Ball('red', 700.0, 1000.0 + 2.0 * RADIUS))
    trenches = asked(0.0, 1.0, 1500.0).trenchesOf(balls)
    self.assertEqual((trenches[0].end, trenches[0].met), ('ball', 'red'))
    self.assertLess(trenches[0].distance(), NEAR)
    self.assertEqual(trenches[1].name, 'red')
    self.assertGreater(trenches[1].distance(), 500.0)
    alone, = asked(0.0, -1.0, 3000.0).trenchesOf(balls)
    self.assertEqual(alone.end, 'cushion')

  def test_the_others_lie_still(self) -> None:
    """Set up while the others still roll, the shot is told from the
    balls as they lie at that moment."""
    rolling = tuple(Ball(ball.name, ball.x, ball.y, ball.turn, 0.0, 0.0)
                    if ball.name == 'white' else
                    Ball(ball.name, ball.x, ball.y, ball.turn, 300.0, 90.0)
                    for ball in OPENING)
    shot = asked(0.1, -1.0, 2500.0)
    self.assertEqual(shot.trenchesOf(rolling), shot.trenchesOf(OPENING))

  def test_asked_of_the_worker(self) -> None:
    """The 'ShotWorker' finds the same trenches in a process of its own,
    yielded once; a question is small, equal to itself handed on, and to
    no other shot's."""
    shot = asked(0.05, -1.0, 3000.0, 0.2, 0.1, 2.0)
    here = shot.trenchesOf(OPENING)
    self.assertEqual(list(shot.stretches(OPENING)), [here])
    again = pickle.loads(pickle.dumps(shot))
    self.assertEqual((again, hash(again)), (shot, hash(shot)))
    self.assertLess(len(pickle.dumps((1, shot, OPENING))), SMALL)
    others = (asked(0.05, -1.0, 3000.0, 0.2, 0.1),
              asked(0.05, -1.0, 3000.0, 0.2, 0.1, 2.0, 'yellow'),
              asked(0.06, -1.0, 3000.0, 0.2, 0.1, 2.0), None)
    for other in others:
      self.assertNotEqual(shot, other)
    worker, came = ShotWorker(), []
    try:
      worker.start(shot, OPENING)
      deadline = time.monotonic() + PATIENCE
      while not came and time.monotonic() < deadline:
        came = worker.waited(1.0)
    finally:
      worker.close()
    self.assertFalse(worker.running)
    self.assertEqual(came, [here])

  def test_refused(self) -> None:
    """No aim, or a ball that is not among those lying, raises."""
    with self.assertRaises(ValueError):
      asked(0.0, 0.0, 1000.0)
    with self.assertRaises(ValueError):
      asked(math.nan, 1.0, 1000.0)
    shot = asked(1.0, 0.0, 1000.0)
    with self.assertRaises(ValueError):
      shot.trenchesOf(OPENING[1:])
