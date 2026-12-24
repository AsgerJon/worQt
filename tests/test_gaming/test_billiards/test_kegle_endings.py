"""
TestKegleEndings covers how keglebillard shots end, through
'KegleRecorder': a ball lying flush to a cushion, where the window's
drag lays it, pressing it by rounding only, does not hold a shot open,
not of itself and not of another ball; white following on through one
ball into another close behind ends in good time, no ball thrown about;
and a contact there already as a shot begins, a ball struck into the
ball or the cushion it lies against, is logged at its start, one lying
there untouched is not, nor one struck exactly along the cushion it
lies flush to, which rolls to rest on the cloth whatever rounding
leaves of its speed across; a ball gone into a pocket in the first step of
a run of hits ends the shot there, at any rate, no recording going on
with every ball at rest; two balls gone into one pocket are kept in
places of their own, touching nothing, and the shot ends as the second
goes in; a ball stopping by a cushion, where the felt's push back once
bounced it off the cushion for ever, ends its shot in seconds, at any
speed and distance, in keglebillard and in three-cushion.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy

from worQt.gaming.billiards import STILL, Ball, Cue, KegleMotion
from worQt.gaming.billiards import KegleRecorder, KegleTable, Recorder
from worQt.gaming.billiards import Touch

from . import BilliardsTest

TABLE = KegleTable()
MOTION = KegleMotion()
RADIUS = TABLE.table.radius
REACH = MOTION.engine().reach()
WIDTH, LENGTH = TABLE.table.width, TABLE.table.length


def rolling(name: str, x: float, y: float, vx: float, vy: float) -> Ball:
  """A ball at 'x', 'y' rolling at 'vx', 'vy' mm/s."""
  return Ball(name, x, y, STILL, vx, vy, -vy / RADIUS, vx / RADIUS, 0.0)


def idleOf(recording: object) -> float:
  """How long 'recording' goes on, in s, after the last sample in which
  a ball or a pin is not yet as the shot leaves it."""
  states = numpy.concatenate(recording.parts)
  moving = numpy.any(states != states[-1], (1, 2))
  if recording.pinParts and recording.pinParts[0].size:
    pins = numpy.concatenate(recording.pinParts)
    moving = moving | numpy.any(pins != pins[-1], (1, 2))
  last = int(numpy.flatnonzero(moving).max()) if moving.any() else 0
  return (len(states) - 1 - last) / recording.rate


class TestKegleEndings(BilliardsTest):
  """Tests for how keglebillard shots end."""

  __time_out__ = 120.0

  def test_flush_bystander(self) -> None:
    """Red lying flush to the right cushion, a hair pressed by
    rounding, rests: a shot of nothing is over at once, and a shot of
    white off the left cushion is over as white rests, as with red
    lying free, red left as it lay."""
    recorder = KegleRecorder(MOTION, 250.0)
    flush = Ball('red', WIDTH - REACH, 1000.0)
    self.assertLess(WIDTH - flush.x, REACH)
    self.assertTrue(MOTION.resting((flush,), MOTION.fieldOf()))
    still = recorder.recorded((Ball('white', 400.0, 700.0), flush))
    self.assertLess(still.known(), 0.1)
    white = Ball('white', 400.0, 700.0, STILL, -800.0, 0.0, 0.0,
                 -800.0 / RADIUS, 0.0)
    free = recorder.recorded((white, Ball('red', 700.0, 2500.0)))
    self.assertGreater(len(free.touches), 1)
    self.assertLess(free.known(), 20.0)
    lying = recorder.recorded((white, flush))
    self.assertEqual(lying.known(), free.known())
    self.assertEqual(lying.touches, free.touches)
    self.assertEqual(lying.last(), (free.last()[0], flush))

  def test_line_follow(self) -> None:
    """White with follow full on red, the third ball a mm behind red,
    far from the pins: the shot ends in good time, no ball faster than
    white was sent and all on the cloth, the pins standing."""
    balls = (Cue().sent(Ball('white', 300.0, 1311.5), 0.0, -1.0, 2500.0,
                        0.6, 0.0, RADIUS),
             Ball('yellow', 300.0, 937.5), Ball('red', 300.0, 1000.0))
    recorder = KegleRecorder(MOTION, 250.0)
    recording = recorder.recorded(balls)
    self.assertLess(recording.known(), 20.0)
    states = numpy.concatenate(recording.parts)
    self.assertLess(float(numpy.hypot(states[:, :, 6],
                                      states[:, :, 7]).max()), 2800.0)
    self.assertGreater(float(states[:, :, 0].min()), 0.0)
    self.assertLess(float(states[:, :, 0].max()), WIDTH)
    self.assertGreater(float(states[:, :, 1].min()), 0.0)
    self.assertLess(float(states[:, :, 1].max()), LENGTH)
    self.assertEqual(recorder.fallenOf(recording), ())

  def test_contact_at_the_start(self) -> None:
    """A contact there already as a shot begins is logged at its start:
    white lying flush to red and struck into it, or flush to a cushion
    and struck into that; a ball lying flush to a cushion or to another
    ball and not struck into it logs nothing."""
    recorder = KegleRecorder(MOTION, 250.0)
    cue = Cue()
    for gap in (0.0, 5e-7):
      red = Ball('red', 300.0, 700.0 + 2.0 * RADIUS + gap)
      white = cue.sent(Ball('white', 300.0, 700.0), 0.0, 1.0, 2000.0,
                       0.0, 0.0, RADIUS)
      recording = recorder.recorded((white, red))
      self.assertEqual(recording.touches[0],
                       (0.0, Touch('ball', 'white', 'red')))
      self.assertGreater(abs(recording.last()[1].y - red.y), 50.0)
      white = cue.sent(Ball('white', REACH + gap, 700.0), -1.0, 1.0,
                       2000.0, 0.0, 0.0, RADIUS)
      recording = recorder.recorded((white, Ball('red', 700.0, 2500.0)))
      self.assertEqual(recording.touches[0],
                       (0.0, Touch('cushion', 'white', 'left')))
      self.assertEqual([touch for when, touch in recording.touches
                        if when < 0.5],
                       [Touch('cushion', 'white', 'left')])
    away = cue.sent(Ball('white', REACH, 700.0), 1.0, -1.0, 1000.0, 0.0,
                    0.0, RADIUS)
    lying = Ball('red', REACH, 700.0 + 2.0 * RADIUS)
    recording = recorder.recorded((away, lying))
    self.assertTrue(all(when > 0.0 for when, _ in recording.touches))
    self.assertEqual(recording.last()[1], lying)

  def test_struck_along_the_cushion(self) -> None:
    """White lying flush to the left cushion and struck exactly along
    it, with side only: what rounding leaves of its speed across, into
    the cushion or out of it, is no moving in. It touches nothing as
    the shot begins and rolls to rest on the cloth as the ball without
    that residue does, no contact logged, where, the residue inward,
    it once rode the cushion with no rolling resistance all the way
    into the head's corner pocket, and, outward, crept back along it
    on the felt's push until the shot was cut. Stepped with the pins
    while one of them moves, it rolls as the cloth alone slows it,
    there too in contact with nothing."""
    recorder = KegleRecorder(MOTION, 250.0)
    others = (Ball('yellow', 1100.0, 2500.0), Ball('red', 1100.0, 300.0))
    for side in (0.3, -0.3):
      sent = Cue().sent(Ball('white', REACH, 400.0), 0.0, 1.0, 500.0, 0.0,
                        side, RADIUS)
      self.assertLess(abs(sent.vx), 1e-12)
      ends = []
      for across in (0.0, sent.vx, -1e-15, 1e-15):
        white = Ball(sent.name, sent.x, sent.y, sent.turn, across,
                     *sent[5:])
        self.assertFalse(MOTION.busy((white, *others), MOTION.fieldOf()))
        recording = recorder.recorded((white, *others))
        self.assertLess(recording.known(), 10.0, across)
        self.assertEqual(recording.touches, (), across)
        self.assertEqual(TABLE.pocketOf(recording.last()[0]), -1)
        self.assertEqual(recorder.fallenOf(recording), ())
        ends.append(recording.last()[0].y)
      self.assertGreater(ends[0], 1200.0)
      for end in ends[1:]:
        self.assertAlmostEqual(end, ends[0], 6)
    cloth = MOTION.motion.cloth
    for across in (-1e-15, 1e-15):
      ball = Ball('white', REACH, 400.0, STILL, across, 500.0,
                  -500.0 / RADIUS, across / RADIUS, 0.0)
      field = MOTION.fieldOf((0,))
      field.pins[0].awake = True
      self.assertTrue(MOTION.busy((ball,), field))
      after = MOTION.played((ball,), field, 0.04)[0][0]
      self.assertTrue(field.pins[0].awake)
      alone = cloth.advanced(ball, 0.04, RADIUS)
      self.assertLess(alone.vy, 498.0)
      self.assertLess(abs(after.vy - alone.vy), 0.01)
      self.assertLess(abs(after.y - alone.y), 0.01)

  def test_pocketed_at_once(self) -> None:
    """A ball lying over a hole as a shot begins, pressing the slot's
    jaw, goes into the hole in the first step taken, and the shot is
    over there, at any rate: not played on to its limit with every ball
    at rest."""
    middle = 0.5 * LENGTH
    lies = (('white', (Ball('white', 5.0, middle + 20.0),
                       Ball('yellow', 700.0, 700.0),
                       Ball('red', 1000.0, 2400.0))),
            ('red', (Ball('white', 700.0, 2130.0),
                     Ball('yellow', 700.0, 710.0),
                     Ball('red', 0.0, middle + 30.0))))
    for name, balls in lies:
      self.assertTrue(MOTION.busy(balls, MOTION.fieldOf(())))
      ends = []
      for rate in (250.0, 1000.0):
        recorder = KegleRecorder(MOTION, rate, 50, 5.0, ())
        recording = recorder.recorded(balls)
        self.assertLess(recording.known(), 0.1, (name, rate))
        self.assertEqual(recording.touches[-1][1],
                         Touch('pocket', name, 'left middle'))
        self.assertLess(recording.touches[-1][0], 0.01)
        self.assertTrue(MOTION.resting(recording.last(),
                                       recorder.fieldOf()))
        ends.append((recording.last(), recording.touchesOf()))
      self.assertEqual(ends[0], ends[1])
      gone = {ball.name: TABLE.pocketOf(ball) for ball in ends[0][0]}
      self.assertEqual([who for who, hole in gone.items() if hole >= 0],
                       [name])
      self.assertEqual(gone[name], 4)

  def test_nothing_after_rest(self) -> None:
    """Two shots as they came, red struck hard and, as the engine
    stands, gone into a corner pocket as the last thing to happen, which
    once left them recorded on to the limit: however they go, the
    recording ends within a few samples of the last one in which a ball
    or a pin moves, at 250 and at 1000 samples a second alike, as long
    at both, with the same balls and contacts."""
    foot, head = TABLE.spots()
    cue = Cue()
    shots = (
      (Ball('white', *head), Ball('yellow', *foot),
       Ball('red', 1311.456630270945, 2228.4360713852657, STILL,
            -2951.698330425469, -3394.910860788987, 32.97771672436611,
            -29.082359510930697, 22.04119431001398)),
      (Ball('white', 1284.4497838947736, 2243.5829554469396),
       Ball('yellow', 1217.7808896026831, 53.15899120977966),
       cue.sent(Ball('red', 576.4841278245442, 778.4105230471636),
                0.7413797804525498, -0.6710857032720402,
                7035.284732587706, -0.3102274842256093,
                0.18839520861773706, RADIUS)))
    for balls in shots:
      ends, lasted = [], []
      for rate in (250.0, 1000.0):
        recorder = KegleRecorder(MOTION, rate, 50, 60.0,
                                 TABLE.pinsPlaced(balls))
        recording = recorder.recorded(balls)
        self.assertLess(idleOf(recording), 3.5 / rate, rate)
        ends.append((recording.last(), recording.touchesOf()))
        lasted.append(recording.known())
      self.assertEqual(ends[0], ends[1])
      self.assertLess(abs(lasted[0] - lasted[1]), 0.01)

  def test_two_in_one_hole(self) -> None:
    """Two balls rolled one behind the other into one pocket, a corner's
    or a middle one, are kept in places of their own, far off the table
    and off each other, touching nothing: the shot rests and is over as
    the second has gone in, at any rate, and as played at once."""
    middle = 0.5 * LENGTH
    cases = ((0, (rolling('white', 350.0, 350.0, -900.0, -900.0),
                  rolling('yellow', 500.0, 500.0, -900.0, -900.0),
                  Ball('red', 700.0, 2400.0))),
             (4, (rolling('white', 300.0, middle, -1500.0, 0.0),
                  rolling('yellow', 600.0, middle, -1500.0, 0.0),
                  Ball('red', 1000.0, 2400.0))))
    engine = MOTION.engine()
    for hole, balls in cases:
      ends = []
      for rate in (250.0, 1000.0):
        recorder = KegleRecorder(MOTION, rate, 50, 5.0, ())
        recording = recorder.recorded(balls)
        white, yellow, red = recording.last()
        self.assertEqual((TABLE.pocketOf(white), TABLE.pocketOf(yellow),
                          TABLE.pocketOf(red)), (hole, hole, -1))
        self.assertGreater(math.hypot(white.x - yellow.x,
                                      white.y - yellow.y), 4.0 * RADIUS)
        self.assertEqual(engine.touchesOf(recording.last()), set())
        self.assertFalse(engine.inContact(recording.last()))
        self.assertTrue(MOTION.resting(recording.last(),
                                       recorder.fieldOf()))
        went = [when for when, touch in recording.touches
                if touch.kind == 'pocket']
        self.assertEqual(len(went), 2)
        self.assertLess(recording.known(), went[-1] + 2.5 / rate)
        ends.append((recording.last(), recording.touchesOf()))
      self.assertEqual(ends[0], ends[1])
      played = MOTION.played(balls, MOTION.fieldOf(()), 1.5)
      self.assertEqual(played, ends[1])

  def test_stops_by_a_cushion(self) -> None:
    """A ball rolled at the foot cushion to stop by it, from 0.2 to
    10 mm off at 8 to 400 mm/s, pushed back by the felt as its roll
    ends, perhaps into the cushion: every such shot is over within
    10 s, the ball at rest on the cloth, recorded as keglebillard and
    as three-cushion; none bounces off the cushion for ever on the
    felt's push (the first of the shots that ran to their limit,
    2026-11-21)."""
    recorders = (KegleRecorder(MOTION, 250.0),
                 Recorder(MOTION.motion, 250.0))
    longest = 0.0
    for speed in (8.0, 12.0, 14.0, 16.0, 20.0, 30.0, 50.0, 80.0, 150.0,
                  400.0):
      for gap in (0.2, 1.0, 3.0, 10.0):
        balls = (Ball('white', 710.0, REACH + gap, STILL, 0.0, -speed,
                      speed / RADIUS, 0.0, 0.0),
                 Ball('yellow', 300.0, 2000.0), Ball('red', 1100.0, 2000.0))
        for recorder in recorders:
          recording = recorder.recorded(balls)
          self.assertLess(recording.known(), 10.0, (speed, gap))
          white = recording.last()[0]
          self.assertEqual((white.vx, white.vy), (0.0, 0.0))
          self.assertGreater(white.y, REACH - 0.01)
          self.assertLess(white.y, 0.25 * LENGTH)
          longest = max(longest, recording.known())
    self.assertGreater(longest, 1.0)

  def test_two_lying_over_one_hole(self) -> None:
    """Two balls lying over one hole as a shot begins, each pressing a
    jaw of its slot, go into it in the first step taken (the compiled
    steps take them, as 'captured' takes a ball rolled in): in places of
    their own, touching nothing, the shot over at once."""
    middle = 0.5 * LENGTH
    balls = (Ball('white', 5.0, middle + 31.0),
             Ball('yellow', 5.0, middle - 31.0), Ball('red', 1000.0, 2400.0))
    self.assertGreaterEqual(balls[0].y - balls[1].y, 2.0 * RADIUS)
    engine = MOTION.engine()
    for rate in (250.0, 1000.0):
      recorder = KegleRecorder(MOTION, rate, 50, 5.0, ())
      recording = recorder.recorded(balls)
      white, yellow, red = recording.last()
      self.assertEqual((TABLE.pocketOf(white), TABLE.pocketOf(yellow),
                        TABLE.pocketOf(red)), (4, 4, -1))
      self.assertEqual(MOTION.captured(balls)[0], recording.last())
      self.assertNotEqual(white[1:3], yellow[1:3])
      self.assertFalse(engine.inContact(recording.last()))
      self.assertLess(recording.known(), 0.1)
