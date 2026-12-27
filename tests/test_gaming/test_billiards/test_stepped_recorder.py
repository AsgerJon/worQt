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
among many is as it is alone; balls lying together, side by side or
spinning in place cost no more steps than others; it can be handed to
another process, and is small; the 'ShotWorker', the computer
opponent's 'Imagination' and the 'Outcome' take it; what it cannot play
is refused, and so is a data file missing or wrong; and none of it asks
for torch.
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
from worQt.gaming.billiards import KegleMotion, Motion, Outcome, Recording
from worQt.gaming.billiards import ShotWorker, SteppedData, SteppedMotion
from worQt.gaming.billiards import SteppedRecorder, Touch
from worQt.gaming.billiards._stepped_tables import SteppedTables

from . import BilliardsTest, firstBreak
from ._programs import ROOT, ranFor

TABLE = CaromTable()
MOTION = SteppedMotion()
RECORDER = SteppedRecorder(MOTION)
RADIUS = TABLE.radius
REACH = MOTION.reach()
NAMES = ('white', 'yellow', 'red')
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
      self.assertEqual((ball.vx, ball.vy, ball.wx, ball.wy, ball.wz),
                       (0.0,) * 5)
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
    moves; and one spinning in place while pressed by a hair against a
    ball, against two frozen with it, or into a cushion, which goes
    nowhere, moves none of them and spins out as long as one alone."""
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
    beside, pushed = [(spun(700.0, 700.0), Ball(
      'yellow', 700.0 + 2.0 * RADIUS - pressed, 700.0))
                      for pressed in (1e-7, 1e-6)]
    triangle = (spun(700.0, 700.0),
                Ball('yellow', 700.0 + 2.0 * RADIUS - 1e-7, 700.0),
                Ball('red', 700.0 + RADIUS,
                     700.0 + math.sqrt(3.0) * RADIUS - 1e-7))
    sunk = (spun(700.0, REACH - 1e-4),)
    for balls in (beside, triangle, sunk):
      self.assertEqual(stepsOf(balls), alone)
      after, touches = MOTION.played(balls, 60.0)
      self.assertEqual(touches, ())
      self.assertEqual(after[1:], balls[1:])
      self.assertEqual((after[0].x, after[0].y, after[0].wz),
                       (balls[0].x, balls[0].y, 0.0))
    #  Pressed harder than the cloth holds, they part, and that is all.
    self.assertLess(stepsOf(pushed)[2], 2000)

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
    for balls in ((Ball('white', -40.0, 700.0),),
                  (white, Ball('red', 710.0, 700.0)),
                  (Ball('white', math.nan, 700.0),), ()):
      with self.assertRaises(ValueError):
        MOTION.played(balls, 1.0)
    with self.assertRaises(ValueError):
      MOTION.playedAll(((white,), TABLE.opening()), 1.0)
    for rate, size in ((0.0, 50), (-1.0, 50), (math.nan, 50), (1000.0, 0)):
      with self.assertRaises(ValueError):
        SteppedRecorder(MOTION, rate, size)
    with self.assertRaises(TypeError):
      SteppedRecorder(Motion())

  def test_data_file(self) -> None:
    """A data file that is not there raises, and so does one that is no
    such file, lacks a number, holds one too many, one that is none, a
    net that does not fit together, or a number no table could have, a
    mass below nought, a step of no time or one longer than the step it
    is finer than, a reach that is not the ball's own: it says which."""
    held = json.loads(STEPPED_FILE.read_text('utf-8'))
    self.assertEqual(SteppedData(STEPPED_FILE).made, held['made'])
    wrongs = [('[1, 2]', 'does not say'), ('no table', 'JSON')]

    def wrong(said: str, change: object) -> None:
      other = json.loads(json.dumps(held))
      change(other)
      wrongs.append((json.dumps(other), said))

    wrong('does not say', lambda each: each.update({'form': 'another'}))
    wrong('MASS', lambda each: each['measures'].pop('MASS'))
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
        ('NOSE', 0.038, 'SINE is'), ('NOSE', 0.07, 'the top of a ball')):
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
