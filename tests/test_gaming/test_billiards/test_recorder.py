"""
TestRecorder covers 'Recorder' and 'Recording': a shot recorded ends as
'Motion.played' over its whole length ends it, its contacts the same,
whatever the rate; the first sample is the balls as struck, the last
the balls at rest, the samples a rate apart; between samples the balls
are blended; each contact is timed, the balls touching then; the
stretches follow on, only the last over; a stretch not following on is
not joined; a ball left spinning in place ends the shot as its spin
dies; a shot followed no longer than half a second ends there, until
then the shot followed to its rest; two recordings, or two stretches,
are equal when they are the same sample for sample, and none can be
hashed; the pins of a keglebillard shot are blended between two samples
as the balls are, a turn blended the short way round whatever the
sign its numbers come with, and a shot recorded with no pins has none
at any moment; a contact there already as a shot begins, the cue ball
struck into the cushion or ball it lies against, is logged at its
start, and a ball lying flush and not struck into anything logs none;
no ball of this engine ever leaves the bed, one handed in off it raises,
and one recorded so by the other is between two samples in height too.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import functools
import math

import numpy

from worQt.gaming.billiards import PIN_STATE, STATE, STILL, Ball
from worQt.gaming.billiards import CaromTable, Cue, KegleMotion
from worQt.gaming.billiards import KegleRecorder, Motion
from worQt.gaming.billiards import Recorder, Recording, Touch

from . import BilliardsTest, firstBreak, throughThePins

TABLE = CaromTable()
MOTION = Motion()
KEGLE_MOTION = KegleMotion()
RADIUS = TABLE.radius
#  How far from a nose's line the middle of a ball touching it lies.
REACH = MOTION.reach()
#  How long the shots cut short are followed, in seconds.
CUT = 0.5


@functools.cache
def firstRecording() -> Recording:
  """The user's first break, recorded at a thousand samples a second."""
  return Recorder(MOTION).recorded(firstBreak())


@functools.cache
def pinRecording() -> Recording:
  """The shot through the pins, recorded at 250 samples a second."""
  return KegleRecorder(KEGLE_MOTION, 250.0).recorded(throughThePins())


class TestRecorder(BilliardsTest):
  """Tests for 'Recorder' and 'Recording'."""

  #  Keglebillard's kernels may have to be compiled first.
  __time_out__ = 120.0

  def test_as_played(self) -> None:
    """Recorded, the shot ends as played at once over its whole length,
    every ball the same to the last digit, its contacts the same, at
    any rate."""
    after, touches = MOTION.played(firstBreak(), 60.0)
    recording = firstRecording()
    self.assertTrue(recording.over)
    self.assertEqual(recording.last(), after)
    self.assertEqual(recording.touchesOf(), touches)
    coarse = Recorder(MOTION, 240.0).recorded(firstBreak())
    self.assertEqual(coarse.last(), after)
    self.assertEqual(coarse.touchesOf(), touches)

  def test_samples(self) -> None:
    """The first sample is the balls as struck, the last the balls at
    rest; the samples are a rate apart; past the last the balls are as
    at it."""
    recording = firstRecording()
    self.assertEqual(recording.ballsAt(0.0), firstBreak())
    self.assertEqual(recording.count(),
                     round(recording.known() * recording.rate) + 1)
    radius = TABLE.radius
    for ball in recording.last():
      self.assertEqual(MOTION.cloth.phaseOf(ball, radius), 'still')
    self.assertEqual(recording.ballsAt(recording.known() + 5.0),
                     recording.last())
    self.assertGreater(recording.known(), 2.0)
    self.assertLess(recording.known(), 60.0)

  def test_between_samples(self) -> None:
    """Halfway between two samples a ball is halfway between, its turn
    of length one."""
    recording = firstRecording()
    every = 1.0 / recording.rate
    one = recording.ballsAt(1.0)
    other = recording.ballsAt(1.0 + every)
    half = recording.ballsAt(1.0 + 0.5 * every)
    for a, b, c in zip(one, other, half):
      self.assertAlmostEqual(c.x, 0.5 * (a.x + b.x), 9)
      self.assertAlmostEqual(c.y, 0.5 * (a.y + b.y), 9)
      self.assertAlmostEqual(math.hypot(*c.turn), 1.0, 12)

  def test_run_of_samples(self) -> None:
    """'statesOf' gives a run of samples as they are one by one, across
    the stretches they came in, none past the last and none backwards;
    'placesOf' the balls' middles of the same."""
    recording = Recorder().recorded(firstBreak())
    self.assertGreater(len(recording.parts), 3)
    size = len(recording.parts[0])
    for start, stop in ((0, 3), (size - 2, size + 2), (size, 3 * size + 1),
                        (recording.count() - 2, recording.count() + 9)):
      rows = recording.statesOf(start, stop)
      self.assertEqual(len(rows), min(stop, recording.count()) - start)
      for k, row in enumerate(rows):
        self.assertTrue(numpy.array_equal(row, recording.stateOf(start
                                                                 + k)))
      self.assertTrue(numpy.array_equal(recording.placesOf(start, stop),
                                        rows[:, :, :2]))
    self.assertEqual(recording.statesOf(5, 5).shape, (0, 3, STATE))
    self.assertEqual(recording.placesOf(9, 4).shape, (0, 3, 2))

  def test_touch_times(self) -> None:
    """Each contact is timed, in order; at the first, white meeting the
    red at 4 m/s, the two touch to within the 4 mm white goes in a
    sample, the balls being blended through the hit, and were apart
    before."""
    recording = firstRecording()
    times = [time for time, _ in recording.touches]
    self.assertEqual(times, sorted(times))
    self.assertEqual(recording.timeOf(0), 0.0)
    self.assertEqual(recording.timeOf(len(times) + 1), math.inf)
    first = recording.touchesOf()[0]
    self.assertEqual((first.kind, {first.first, first.second}),
                     ('ball', {'white', 'red'}))
    white, _, red = recording.ballsAt(recording.timeOf(1))
    self.assertLess(abs(MOTION.pressedOf(white, red)), 4.0)
    white, _, red = recording.ballsAt(recording.timeOf(1) - 0.01)
    self.assertLess(MOTION.pressedOf(white, red), -10.0)

  def test_stretches(self) -> None:
    """The stretches follow on, each beginning where the last ended,
    none longer than a sample over its size, only the last over; joined,
    they are the recording."""
    recorder = Recorder(MOTION)
    stretches = list(recorder.stretches(firstBreak()))
    count = 0
    for stretch in stretches:
      self.assertEqual(stretch.first, count)
      self.assertLessEqual(len(stretch.states), recorder.size + 1)
      self.assertEqual(stretch.states.shape[1:], (3, STATE))
      count += len(stretch.states)
    self.assertEqual([stretch.over for stretch in stretches],
                     [False] * (len(stretches) - 1) + [True])
    self.assertEqual(count, firstRecording().count())
    self.assertGreater(len(stretches), 10)

  def test_joined(self) -> None:
    """A stretch not beginning where the recording ends is not joined,
    nor any once it is over."""
    stretches = list(Recorder(MOTION).stretches(firstBreak()))
    empty = Recording(('white', 'yellow', 'red'))
    self.assertIs(empty.joined(stretches[1]), empty)
    begun = empty.joined(stretches[0])
    self.assertEqual(begun.count(), len(stretches[0].states))
    self.assertFalse(begun.over)
    self.assertIs(firstRecording().joined(stretches[0]), firstRecording())

  def test_spin_ends(self) -> None:
    """A ball left spinning in place ends the shot as its spin dies, not
    at the longest a shot is followed."""
    recorder = Recorder(MOTION, 100.0)
    spun = (Ball('white', 710.0, 1420.0, STILL, 0.0, 0.0, 0.0, 0.0,
                 40.0),
            Ball('red', 300.0, 300.0))
    recording = recorder.recorded(spun)
    dies = MOTION.cloth.spinningTime(40.0, TABLE.radius)
    self.assertTrue(recording.over)
    self.assertLess(abs(recording.known() - dies), 1.5 / recorder.rate)
    self.assertEqual(recording.last()[0].wz, 0.0)

  def test_cut(self) -> None:
    """A shot followed no longer than half a second ends there, over,
    its last sample the balls as they are then; until then it is the
    shot followed to its rest, every sample to the last digit, and its
    contacts those begun by then. With pins likewise."""
    whole = firstRecording()
    short = Recorder(MOTION, whole.rate, 50, CUT).recorded(firstBreak())
    self._cutAsWhole(short, whole)
    for ball, other in zip(short.last(), whole.ballsAt(CUT)):
      self.assertAlmostEqual(ball.x, other.x, 6)
      self.assertAlmostEqual(ball.y, other.y, 6)
    whole = pinRecording()
    recorder = KegleRecorder(KEGLE_MOTION, whole.rate, 50, CUT)
    short = recorder.recorded(throughThePins())
    self._cutAsWhole(short, whole)
    for k in range(round(CUT * whole.rate)):
      self.assertTrue(numpy.array_equal(short.pinsAt(k / whole.rate),
                                        whole.pinsAt(k / whole.rate)))
    self.assertEqual(short.lastPins().shape, (5, PIN_STATE))

  def _cutAsWhole(self, short: Recording, whole: Recording) -> None:
    """Holds 'short', followed 'CUT' seconds at most, to 'whole', the
    same shot followed to its rest."""
    rate = whole.rate
    self.assertTrue(short.over)
    self.assertLess(short.count(), whole.count())
    self.assertGreaterEqual(short.known(), CUT)
    self.assertLess(short.known(), CUT + 2.5 / rate)
    for k in range(round(CUT * rate)):
      self.assertTrue(numpy.array_equal(short.stateOf(k),
                                        whole.stateOf(k)), k)
    self.assertTrue(short.touches)
    begun = len(short.touches)
    self.assertEqual(short.touches, whole.touches[:begun])
    self.assertGreater(whole.touches[begun][0], CUT)

  def test_equal(self) -> None:
    """Two recordings of the same shot are equal, sample for sample, and
    not unequal; one of another shot, at another rate, or a single
    number off, is unequal; a plain tuple of the same is no recording;
    none can be hashed. Stretches likewise."""
    one = firstRecording()
    two = Recorder(MOTION).recorded(firstBreak())
    self.assertIsNot(one, two)
    self.assertTrue(one == two)
    self.assertFalse(one != two)
    self.assertIn(two, [one])
    for other in (Recorder(MOTION).recorded(TABLE.opening()),
                  Recorder(MOTION, 250.0).recorded(firstBreak()),
                  Recording(one.names, one.rate), tuple(one), None):
      self.assertFalse(one == other)
      self.assertTrue(one != other)
      self.assertFalse(other == one)
      self.assertTrue(other != one)
    parts = list(one.parts)
    parts[3] = numpy.array(parts[3])
    parts[3][5, 0, 0] += 1e-9
    nudged = Recording(one.names, one.rate, tuple(parts), one.starts,
                       one.touches, one.over, one.pinParts)
    self.assertFalse(one == nudged)
    self.assertTrue(one != nudged)
    with self.assertRaises(TypeError):
      hash(one)
    self.assertEqual(pinRecording(), KegleRecorder(
      KEGLE_MOTION, 250.0).recorded(throughThePins()))
    self.assertNotEqual(pinRecording(), one)
    first, second = list(Recorder(MOTION).stretches(firstBreak()))[:2]
    again = next(Recorder(MOTION).stretches(firstBreak()))
    self.assertIsNot(first, again)
    self.assertTrue(first == again)
    self.assertFalse(first != again)
    for other in (second, tuple(first), None):
      self.assertFalse(first == other)
      self.assertTrue(first != other)
    with self.assertRaises(TypeError):
      hash(first)
    pinned = next(KegleRecorder(KEGLE_MOTION, 250.0).stretches(
      throughThePins()))
    self.assertEqual(pinned, next(KegleRecorder(
      KEGLE_MOTION, 250.0).stretches(throughThePins())))
    self.assertNotEqual(pinned, first)

  def test_pins_between_samples(self) -> None:
    """Halfway between two samples a pin knocked about is halfway
    between, its turn of length one and no further from either sample's
    than they are apart; its number, whether it is awake and whom it is
    credited to are as at the sample before."""
    recording = pinRecording()
    rate = recording.rate
    moving = None
    for k in range(recording.count() - 1):
      one = recording.pinsAt(k / rate)
      other = recording.pinsAt((k + 1) / rate)
      if numpy.abs(other[:, 1:4] - one[:, 1:4]).max() > 1.0:
        moving = k
        break
    self.assertIsNotNone(moving)
    half = recording.pinsAt((moving + 0.5) / rate)
    self.assertEqual(half.shape, (5, PIN_STATE))
    self.assertTrue(numpy.allclose(
      half[:, 1:4], 0.5 * (one[:, 1:4] + other[:, 1:4]), 0.0, 1e-9))
    self.assertTrue(numpy.allclose(
      numpy.linalg.norm(half[:, 4:8], None, 1), 1.0, 0.0, 1e-12))
    apart = numpy.abs(numpy.sum(one[:, 4:8] * other[:, 4:8], 1))
    for sample in (one, other):
      near = numpy.abs(numpy.sum(half[:, 4:8] * sample[:, 4:8], 1))
      self.assertTrue((near >= apart - 1e-12).all())
    self.assertTrue(numpy.array_equal(half[:, 0], one[:, 0]))
    self.assertTrue(numpy.array_equal(half[:, 8:], one[:, 8:]))
    self.assertFalse(numpy.array_equal(half[:, 1:8], one[:, 1:8]))

  def test_short_way_round(self) -> None:
    """A turn and the same turn with every number's sign changed are
    one turn: between two samples a tenth of a radian apart, the later
    one's numbers of the other sign, a ball and a pin are half way
    between, a twentieth of a radian from each, not the long way
    round."""
    turned = (-math.cos(0.05), -math.sin(0.05), 0.0, 0.0)
    half = (math.cos(0.025), math.sin(0.025), 0.0, 0.0)
    balls = numpy.array([[[100.0, 200.0, *STILL, 0.0, 0.0, 0.0, 0.0, 0.0,
                           0.0, 4.0, 90.0]],
                         [[100.0, 200.0, *turned, 0.0, 0.0, 0.0, 0.0, 0.0,
                           0.0, 6.0, 70.0]]])
    pins = numpy.array([[[3.0, 10.0, 20.0, 45.0, *STILL, 1.0, -1.0]],
                        [[3.0, 12.0, 20.0, 45.0, *turned, 1.0, -1.0]]])
    recording = Recording(('white',), 100.0, (balls,), (0,), (), True,
                          (pins,))
    ball, = recording.ballsAt(0.005)
    for value, wanted in zip(ball.turn, half):
      self.assertAlmostEqual(value, wanted, 12)
    self.assertAlmostEqual(ball.z, 5.0, 12)
    self.assertAlmostEqual(ball.vz, 80.0, 12)
    pin, = recording.pinsAt(0.005)
    for value, wanted in zip(pin[4:8], half):
      self.assertAlmostEqual(value, wanted, 12)
    self.assertAlmostEqual(pin[1], 11.0, 12)

  def test_no_pins(self) -> None:
    """A keglebillard shot recorded with no pins set up has no pins at
    any moment, at a sample, between two or at its end: none by
    'PIN_STATE', never an error."""
    recorder = KegleRecorder(KEGLE_MOTION, 250.0, 50, 60.0, ())
    recording = recorder.recorded(throughThePins())
    self.assertTrue(recording.over)
    for seconds in (0.0, 0.006, 1.0, recording.known(), math.inf):
      self.assertEqual(recording.pinsAt(seconds).shape, (0, PIN_STATE))
    self.assertEqual(recording.lastPins().shape, (0, PIN_STATE))
    self.assertEqual(recorder.fallenOf(recording), ())

  def test_contact_at_the_start(self) -> None:
    """A contact there already as a shot begins is logged at its start:
    the cue ball lying flush to a cushion and struck into it, or flush
    to a ball and struck into that; a ball lying flush to a cushion or
    a ball and not struck into it logs nothing."""
    recorder, cue = Recorder(MOTION, 250.0), Cue()
    for gap in (0.0, 5e-7, 2e-6):
      white = cue.sent(Ball('white', REACH + gap, 700.0), -1.0, 1.0,
                       2000.0, 0.0, 0.0, RADIUS)
      recording = recorder.recorded((white,))
      self.assertEqual(recording.touches[0][1],
                       Touch('cushion', 'white', 'left'))
      self.assertLess(recording.touches[0][0], 1e-6)
      self.assertEqual([touch.second for when, touch in recording.touches
                        if when < 0.5], ['left'])
      red = Ball('red', 700.0, 1000.0 + 2.0 * RADIUS + gap)
      white = cue.sent(Ball('white', 700.0, 1000.0), 0.0, 1.0, 2000.0,
                       0.0, 0.0, RADIUS)
      recording = recorder.recorded((white, red))
      self.assertEqual(recording.touches[0][1],
                       Touch('ball', 'white', 'red'))
      self.assertLess(recording.touches[0][0], 1e-6)
    away = cue.sent(Ball('white', REACH, 700.0), 1.0, -1.0, 1000.0, 0.0,
                    0.0, RADIUS)
    lying = Ball('red', REACH, 700.0 + 2.0 * RADIUS)
    recording = recorder.recorded((away, lying))
    self.assertTrue(all(when > 0.0 for when, _ in recording.touches))
    self.assertEqual(recording.last()[1], lying)
    self.assertEqual(recorder.recorded((lying,)).touches, ())

  def test_no_heights(self) -> None:
    """No ball of this engine leaves the bed: every sample has its height
    and its speed up nought, with pins too; and one handed in over the
    cloth, or on its way up, is not at rest and raises."""
    recorder = Recorder(MOTION, 250.0)
    for recording in (firstRecording(), pinRecording()):
      states = numpy.concatenate(recording.parts)
      self.assertEqual(states.shape[2], STATE)
      self.assertFalse(states[:, :, 12:].any())
    for high, rising in ((4.0, 0.0), (0.0, 50.0)):
      balls = (Ball('white', 700.0, 700.0, STILL, 0.0, 0.0, 0.0, 0.0, 0.0,
                    False, high, rising),)
      self.assertFalse(recorder.resting(balls))
      with self.assertRaisesRegex(ValueError, 'off the bed'):
        recorder.recorded(balls)
      with self.assertRaisesRegex(ValueError, 'off the bed'):
        MOTION.played(balls, 1.0)
