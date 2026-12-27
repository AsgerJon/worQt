"""
TestSteppedKegle covers keglebillard on the stepped table as the game plays
it, 'SteppedKegleMotion' and 'SteppedKegleRecorder': a shot through the
pins is recorded as it is played at once, to the last digit, balls, pins
and touches, at any rate and in stretches of any size, none longer than
asked; far from pins and pockets it is three-cushion's to the last digit;
the first sample is the balls as struck, the pins standing, the last the
balls at rest; the referee and the game's loop read it. The nasty lies all
end, no number lost, their balls on the cloth or gone: a ball rolling over
a lying pin hops, one climbs a pin at a cushion, one let down on a pin's
head comes off it, one is met by a pin that falls or rolls at it; one that
comes to rest up on two pins ends its shot there, handed on in pieces too.
A ball between two pins with hundredths of a mm to spare touches neither.
Pins flung evaporate over the cushion, and only the balls must settle. It
asks for no torch, goes to another process and streams back from the
'ShotWorker' the same; what it cannot play is refused, and 'KegleMotion'
refuses the stepped table; a ball in a pocket's slot is not.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import functools
import math
import os
import pickle
import sys
import time

import numpy

from worQt.gaming.billiards import PIN_STATE, STATE, STILL, Ball, CaromTable
from worQt.gaming.billiards import KegleGame, KegleMotion, KegleTable
from worQt.gaming.billiards import Motion, Outcome, PinContacts, PinField
from worQt.gaming.billiards import Recording, ShotWorker, SteppedKegleMotion
from worQt.gaming.billiards import SteppedKegleRecorder, SteppedMotion
from worQt.gaming.billiards import SteppedRecorder
from worQt.gaming.billiards._carom_table import isParked
from worQt.gaming.billiards._kegle_motion import flingOf
from worQt.gaming.billiards._kegle_pins import _turned

from . import BilliardsTest, throughThePins
from ._programs import ROOT, ranFor

KEGLE = KegleTable()
RADIUS = KEGLE.table.radius
MOTION = SteppedKegleMotion()
RECORDER = SteppedKegleRecorder(MOTION)
X, Y = KEGLE.middle()
#  Degrees from upright: a pin lying on its body and its head.
FLAT = 92.97
#  How long any shot may last, in seconds, the longest of these being a
#  ball spinning in place.
LONGEST = 30.0
#  The bytes a shot asked of the worker may take at the most, and how long
#  it may take to stream back, a new process and its kernels loading first
#  ('test_stepped_recorder').
SMALL = 4096
PATIENCE = 60.0


def rolling(name: str, x: float, y: float, vx: float, vy: float,
            high: float = 0.0, side: float = 0.0) -> Ball:
  """The ball 'name' at 'x', 'y', 'high' mm up, turning as a roll does,
  and 'side' rad/s about the upright."""
  return Ball(name, x, y, STILL, vx, vy, -vy / RADIUS, vx / RADIUS, side,
              False, high)


def withPins(*laid: tuple) -> PinField:
  """A field of pins laid by hand, awake: each its number, where, mm, and
  its turn from upright, degrees about the table's two axes; its lowest
  point on the cloth where 'z' is None."""
  field = MOTION.fieldOf(tuple(row[0] for row in laid))
  for pin, (_, x, y, z, across, along) in zip(field.pins, laid):
    pin.q = _turned([1.0, 0.0, 0.0, 0.0], [math.radians(across),
                                           math.radians(along), 0.0], 1.0)
    pin.p = [x, y, 60.0 if z is None else z]
    if z is None:
      low = [field._world(pin, local)[0][2] for local in field.foot] + [
        field._world(pin, (0.0, 0.0, h))[0][2] - size
        for _, _, h, size in field.spheres]
      pin.p[2] -= min(low)
    pin.awake = True
  return field


@functools.cache
def throughThem() -> Recording:
  """Red struck through the cross, recorded a thousand times a second."""
  return RECORDER.recorded(throughThePins())


class TestSteppedKegle(BilliardsTest):
  """Tests for 'SteppedKegleMotion' and 'SteppedKegleRecorder'."""

  #  The kernels may have to be compiled first, here and in the worker.
  __time_out__ = 300.0

  def _ends(self, balls: tuple, field: PinField, piece: float) -> tuple:
    """Plays 'balls' among the pins of 'field' to their end, and returns
    them, the touches, each its kind and what met, and how high each ball
    came at the most, looked at every 'piece' seconds."""
    log, high, now = [], [ball.z for ball in balls], 0.0
    while now < LONGEST:
      balls, touches = MOTION.played(balls, field, piece)
      now += piece
      log.extend(touch[:] for touch in touches)
      high = [max(most, ball.z) for most, ball in zip(high, balls)]
      if MOTION.resting(balls, field):
        break
    self.assertLess(now, LONGEST, log[:4])
    for ball in balls:
      self.assertTrue(all(map(math.isfinite, (ball.x, ball.y, ball.z))))
    return balls, log, high

  def test_as_played(self) -> None:
    """Recorded, a shot through the pins ends as played at once, balls,
    pins and touches the same to the last digit, at any rate and in
    stretches of any size."""
    field = MOTION.fieldOf()
    after, touches = MOTION.played(throughThePins(), field, 60.0)
    whole = throughThem()
    self.assertEqual(whole.last(), after)
    self.assertEqual(whole.touchesOf(), touches)
    self.assertIn('pin', [touch.kind for touch in touches])
    pins = numpy.array(field.rows(whole.names))
    self.assertTrue(numpy.array_equal(whole.lastPins(), pins))
    self.assertEqual(RECORDER.fallenOf(whole), field.fallen())
    self.assertGreater(len(field.fallen()), 2)
    for rate, size in ((100.0, 50), (250.0, 13), (777.0, 1), (1000.0, 1),
                       (1000.0, 13)):
      other = SteppedKegleRecorder(MOTION, rate, size).recorded(
        throughThePins())
      self.assertEqual(other.last(), after, rate)
      self.assertEqual(other.touches, whole.touches, rate)
      self.assertTrue(numpy.array_equal(other.lastPins(), pins), rate)
    halves = SteppedKegleRecorder(MOTION, 1000.0, 7).recorded(
      throughThePins())
    self.assertTrue(numpy.array_equal(
      halves.statesOf(0, halves.count()), whole.statesOf(0, whole.count())))
    self.assertTrue(numpy.array_equal(numpy.concatenate(halves.pinParts),
                                      numpy.concatenate(whole.pinParts)))

  def test_samples(self) -> None:
    """The first sample is the balls as struck and the pins standing, the
    last the balls at rest; no stretch is longer than asked, each has as
    many samples of the pins as of the balls, and the first comes before
    the shot is played out; a pin and a ball go on from sample to sample
    without a leap; and pins not set up are not there."""
    stretches = list(RECORDER.stretches(throughThePins()))
    self.assertGreater(len(stretches), 20)
    for stretch in stretches:
      count = len(stretch.states)
      self.assertLessEqual(count, 50)
      self.assertEqual(stretch.states.shape, (count, 3, STATE))
      self.assertEqual(stretch.pins.shape, (count, 5, PIN_STATE))
    recording = throughThem()
    self.assertEqual(recording.ballsAt(0.0), throughThePins())
    standing = numpy.array(MOTION.fieldOf().rows(recording.names))
    self.assertTrue(numpy.array_equal(recording.pinsAt(0.0), standing))
    self.assertTrue(RECORDER.resting(recording.last()))
    pins = numpy.concatenate(recording.pinParts)
    leaps = numpy.abs(numpy.diff(pins[:, :, 1:4], axis=0)).max()
    self.assertLess(leaps, 12.0)
    self.assertGreater(leaps, 0.5)
    fewer = SteppedKegleRecorder(MOTION, 250.0, 50, 60.0, (0, 4)).recorded(
      throughThePins())
    numbers = numpy.concatenate(fewer.pinParts)[:, :, 0]
    self.assertEqual(numbers.min(0).tolist(), [0.0, 4.0])
    none = SteppedKegleRecorder(MOTION, 250.0, 50, 60.0, ()).recorded(
      throughThePins())
    self.assertEqual(none.lastPins().shape, (0, PIN_STATE))

  def test_far_off(self) -> None:
    """A shot that comes near no pin and no pocket is three-cushion's own,
    every sample to the last digit, through a cushion and a ball."""
    balls = (rolling('white', 300.0, 560.0, 900.0, 250.0),
             Ball('yellow', 900.0, 760.0), Ball('red', 1100.0, 300.0))
    mine = RECORDER.recorded(balls)
    plain = SteppedRecorder(MOTION.motion).recorded(balls)
    self.assertEqual(mine.touches, plain.touches)
    self.assertIn('ball', [touch.kind for touch in mine.touchesOf()])
    self.assertTrue(numpy.array_equal(mine.statesOf(0, mine.count()),
                                      plain.statesOf(0, plain.count())))

  def test_between_two_pins(self) -> None:
    """A ball 0.40 mm off the middle between two pins, 0.02 from one, goes
    through and touches none; 0.2 mm further off it meets that one."""
    for off, meets in ((0.40, False), (0.60, True)):
      ball = rolling('white', X - 41.0 + off, Y - 260.0, 0.0, 700.0)
      field = MOTION.fieldOf()
      _, touches = MOTION.played((ball,), field, 1.0)
      self.assertEqual('pin' in [touch.kind for touch in touches], meets)

  def test_over_a_pin(self) -> None:
    """A ball rolled at 5 m/s over the neck of a pin lying on the open cloth
    hops 14 mm (12 to 16 by a plain reckoning from the pins' laws alone);
    flown at 3 m/s 125 mm up it goes over a standing pin and leaves it
    asleep, 117 up it knocks it."""
    ball = rolling('white', 737.4, 700.0, 0.0, 5000.0)
    _, log, high = self._ends((ball,), withPins(
      (0, 710.0, 800.0, None, 0.0, FLAT)), 0.01)
    self.assertEqual(log[0], ('pin', 'white', '0'))
    self.assertGreater(high[0], 12.0)
    self.assertLess(high[0], 16.0)
    for up, meets in ((125.0, False), (117.0, True)):
      field = MOTION.fieldOf((0,))
      MOTION.played((rolling('white', X, Y - 45.0, 0.0, 3000.0, up),),
                    field, 0.03)
      self.assertEqual(field.pins[0].awake, meets)

  def test_nasty_lies(self) -> None:
    """Lies found to be hard end within half a minute, every ball on the
    cloth or gone: the hardest stroke down the row of pins, a ball driven
    over a pin at the cushion, one stood on a pin's head, one dropped on
    two crossed pins, one rolling along a cushion's top to a slot, one at
    rest in a pocket's mouth spinning, a pin that falls on a ball at rest,
    and one that rolls at a ball spinning in place; each meets what it
    must."""
    lies = (
      ((rolling('white', X, Y - 500.0, 0.0, 10000.0),
        Ball('yellow', 300.0, 500.0), Ball('red', 1100.0, 500.0)),
       MOTION.fieldOf(), ('pin', 'white', '3')),
      ((rolling('white', 330.0, 700.0, -3000.0, 0.0),),
       withPins((0, 10.2, 700.0, None, FLAT, 0.0)), ('pin', 'white', '0')),
      ((Ball('white', X, Y, STILL, 0.0, 0.0, 0.0, 0.0, 0.0, False, 119.7),),
       MOTION.fieldOf((0,)), ('pin', 'white', '0')),
      ((Ball('white', 727.0, 1400.0, STILL, 0.0, 0.0, 0.0, 0.0, 0.0, False,
             60.0, -2000.0),),
       withPins((0, 710.0, 1400.0, None, 0.0, FLAT),
                (1, 728.0, 1384.0, 28.5, FLAT - 8.0, 0.0)),
       ('pin', 'white', '1')),
      ((rolling('white', -25.0, Y - 210.0, 0.0, 1500.0, 41.6),),
       MOTION.fieldOf(()), ('cushion', 'white', 'left')),
      ((Ball('white', 29.01, Y, STILL, 0.0, 0.0, 0.0, 0.0, 150.0),),
       MOTION.fieldOf(()), None),
      ((Ball('yellow', X, Y + 75.0),),
       withPins((0, X, Y, None, -14.0, 0.0)), ('pin', 'yellow', '0')),
      ((Ball('white', 710.0, 755.0, STILL, 0.0, 0.0, 0.0, 0.0, 90.0),),
       withPins((0, 727.0, 795.0, None, 0.0, FLAT)), ('pin', 'white', '0')))
    lies[7][1].pins[0].v = [0.0, -50.0, 0.0]
    lies[7][1].pins[0].w = [5.03, 0.0, 0.0]
    for number, (balls, field, meets) in enumerate(lies):
      after, log, _ = self._ends(balls, field, 0.1)
      if meets is None:
        self.assertEqual((log, after[0][1:3]), ([], balls[0][1:3]))
      else:
        self.assertIn(meets, log, number)
      for ball in after:
        self.assertTrue(isParked(ball.x, ball.y) or ball.z == 0.0, number)

  def test_at_rest_up_on_pins(self) -> None:
    """A ball let down between two pins lying side by side stays there, some
    10 mm up, held by their friction: its shot ends all the same, in one go
    and handed on in pieces, and it is told as at rest where it is; lying
    so, with the pins taken up, it is not at rest."""
    def lie() -> tuple:
      """The ball over the two pins, and the pins."""
      return (Ball('white', 727.4, 1400.0, STILL, 0.0, 0.0, 0.0, 0.0, 0.0,
                   False, 10.6),), withPins(
        (0, 700.0, 1390.05, None, 0.0, FLAT),
        (1, 700.0, 1409.95, None, 0.0, FLAT))

    balls, field = lie()
    recording = SteppedKegleRecorder(MOTION, 250.0)
    after, _ = MOTION.played(balls, field, LONGEST)
    self.assertGreater(after[0].z, 9.0)
    self.assertLess(after[0].z, 10.7)
    self.assertEqual(after[0][4:9], (0.0,) * 5)
    self.assertTrue(MOTION.resting(after, field))
    self.assertFalse(recording.resting(after))
    pieces, _, _ = self._ends(*lie(), 0.05)
    self.assertGreater(pieces[0].z, 9.0)

  def test_flung(self) -> None:
    """Each of the five pins, flung as the window's debug flings it, goes
    over the cushion and evaporates, knocked over, credited to no ball, the
    others standing."""
    balls = KEGLE.opening()
    for number in range(5):
      flung = flingOf(KEGLE, 9810.0, number, 2000.0, 12.0)
      recorder = SteppedKegleRecorder(MOTION, 250.0, 50, 60.0,
                                      (0, 1, 2, 3, 4), (flung,))
      recording = recorder.recorded(balls)
      pins = {int(row[0]): row for row in recording.lastPins()}
      self.assertGreater(pins[number][8], 1.5, number)
      self.assertEqual(recorder.fallenOf(recording), ((number, '?'),))
      self.assertLess(recording.known(), 2.0)
      self.assertEqual(recording.last(), balls)
      #  The first sample has it where it stood, on its way.
      first = recording.pinsAt(0.0)[number]
      self.assertEqual(tuple(first[1:3]), KEGLE.pinSpots()[number])

  def test_the_balls_settle(self) -> None:
    """A shot ends as its balls rest, a pin rolling away from them not
    waited for; one falling towards a pin that stands is."""
    balls = (Ball('white', 300.0, 300.0), Ball('red', 300.0, 2500.0))
    away = withPins((0, 900.0, 1500.0, None, 0.0, FLAT))
    away.pins[0].v = [0.0, 300.0, 0.0]
    self.assertTrue(MOTION.resting(balls, away))
    x, y = KEGLE.pinSpots()[2]
    falls = MOTION.fieldOf((0, 2))
    falls.pins[1].q = _turned([1.0, 0.0, 0.0, 0.0],
                              [0.0, -math.radians(25.0), 0.0], 1.0)
    falls.pins[1].p[2] -= min(falls._world(falls.pins[1], local)[0][2]
                              for local in falls.foot)
    falls.pins[1].awake = True
    self.assertFalse(MOTION.resting(balls, falls))
    MOTION.played(balls, falls, 10.0)
    self.assertEqual(len(falls.fallen()), 2)

  def test_the_game_reads_it(self) -> None:
    """Keglebillard's game calls a shot of it: red through the pins fouls by
    5.8, or red gone with a ball off by 11; and its outcome is settled no
    later than it ends."""
    recording = throughThem()
    game = KegleGame().lagged('white').chosen(True)
    call = game.called(recording, RECORDER)
    self.assertTrue(call.foul)
    self.assertEqual(call.rule, '5.8')
    settled = Outcome(MOTION.motion, RECORDER.fieldOf()).settledAt(recording)
    self.assertLessEqual(settled, recording.known())
    flown = (Ball('white', 900.0, 700.0), Ball('yellow', 900.0, 2100.0),
             rolling('red', 150.0, 700.0, -4000.0, 0.0, 90.0))
    off = RECORDER.recorded(flown)
    self.assertEqual([touch[:] for touch in off.touchesOf()],
                     [('off', 'red', '')])
    self.assertEqual(game.called(off, RECORDER).rule, '11')

  def test_handed_on(self) -> None:
    """Motion and recorder are equal to one made alike, to no other, hash
    alike, and come through pickling as they were, small."""
    flung = (flingOf(KEGLE, 9810.0, 1, 2000.0, 12.0),)
    recorder = SteppedKegleRecorder(MOTION, 500.0, 20, 30.0, (0, 1), flung)
    self.assertEqual(MOTION, SteppedKegleMotion())
    self.assertNotEqual(MOTION, SteppedKegleMotion(
      None, None, None, PinContacts(1e8)))
    self.assertNotEqual(MOTION, MOTION.motion)
    self.assertEqual(hash(RECORDER), hash(SteppedKegleRecorder()))
    self.assertNotEqual(recorder, RECORDER)
    self.assertNotEqual(RECORDER, SteppedRecorder())
    for each in (MOTION, recorder):
      packed = pickle.dumps(each)
      self.assertLess(len(packed), SMALL)
      self.assertEqual(pickle.loads(packed), each)

  def test_streams_from_the_worker(self) -> None:
    """The 'ShotWorker' plays it in its own process and streams it back the
    same, the pins with it."""
    worker = ShotWorker()
    try:
      worker.start(RECORDER, throughThePins())
      recording = Recording(('white', 'yellow', 'red'), RECORDER.rate)
      deadline = time.monotonic() + PATIENCE
      while not recording.over and time.monotonic() < deadline:
        for stretch in worker.waited(1.0):
          recording = recording.joined(stretch)
    finally:
      worker.close()
    self.assertFalse(worker.running)
    self.assertEqual(recording, throughThem())

  def test_no_torch(self) -> None:
    """A shot is played with nothing of torch or of the research
    loaded."""
    code = ('import sys; from worQt.gaming.billiards import KegleTable, '
            'SteppedKegleRecorder; print(SteppedKegleRecorder().resting('
            'KegleTable().opening()), sorted(name for name in sys.modules '
            'if name == "torch" or "billiards_physics" in name))')
    env = dict(os.environ)
    env['PYTHONPATH'] = str(ROOT / 'src')
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    status, said = ranFor([sys.executable, '-c', code], str(ROOT), env,
                          PATIENCE)
    self.assertEqual(status, 0, said)
    self.assertEqual(said.strip().splitlines()[-1], 'True []')

  def test_refused(self) -> None:
    """A motion that is not the stepped table's, one on another carom table,
    no samples; pins laid into each other or into a ball, one of no number,
    a ball in the wood beside a slot: each raises, and 'KegleMotion' raises
    for the stepped table. A ball in a slot, past the noses' line, is
    played."""
    wider = KegleTable(CaromTable(2840.0, 1430.0))
    with self.assertRaises(TypeError):
      SteppedKegleMotion(KEGLE, Motion())
    with self.assertRaises(ValueError):
      SteppedKegleMotion(wider)
    with self.assertRaises(TypeError):
      SteppedKegleRecorder(SteppedMotion())
    with self.assertRaises(TypeError):
      KegleMotion(KEGLE, SteppedMotion()).engine()
    for rate, size in ((0.0, 50), (math.nan, 50), (1000.0, 0)):
      with self.assertRaises(ValueError):
        SteppedKegleRecorder(MOTION, rate, size)
    ball = Ball('white', X, Y + 20.0)
    for field in (MOTION.fieldOf((0,)), withPins(
        (0, X, Y, None, 0.0, 30.0))):
      with self.assertRaises(ValueError):
        MOTION.played((ball,), field, 0.1)
    away = (Ball('white', 300.0, 300.0),)
    crossed = withPins((0, X, Y, None, 0.0, FLAT), (1, X, Y, None, FLAT,
                                                    0.0))
    lost = MOTION.fieldOf((0,))
    lost.pins[0].p[0] = math.nan
    for field in (crossed, lost):
      with self.assertRaises(ValueError):
        MOTION.played(away, field, 0.1)
    half = KEGLE.pockets().half
    with self.assertRaises(ValueError):
      MOTION.played((Ball('white', -5.0, Y + half - 3.0),),
                    MOTION.fieldOf(()), 0.1)
    after, touches = MOTION.played((Ball('white', -5.0, Y),),
                                   MOTION.fieldOf(()), 0.1)
    self.assertEqual([touch[:] for touch in touches],
                     [('pocket', 'white', 'left middle')])
    self.assertEqual(KEGLE.pocketOf(after[0]), 4)
