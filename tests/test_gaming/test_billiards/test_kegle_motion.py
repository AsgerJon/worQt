"""
TestKegleMotion covers 'KegleMotion', keglebillard's balls and pins
moved together, and 'KegleRecorder', a shot of them sampled: a shot
nowhere near the pins plays as three-cushion plays it, exactly; on the
cloth a ball stops exactly on the edge of a pin's zone, to be stepped
with the pins from there, and one on that edge leaving it, or a hair
off a pocket's jaw leaving that, is seen coming back when its slide
turns it round; one sliding along inside a pocket's slot, out past its
jaw, clear of it, and curving back into the cushion beyond, is seen
reaching that cushion; a fallen pin stays on the cloth, slowing a
ball that meets it and shoved by it (the user: pins must be allowed to
remain on the table slowing the balls); near the pins, and while a pin
moves, a ball is stepped on the motion's own cloth, as it glides on it
elsewhere; a pin fallen onto a ball sleeps leaning on it, and wakes and
falls as the ball is knocked away, never left leaning on nothing, the
same however the steps are cut, and so does a pin lying across another
as that one is knocked from under it; a pin hit square on and hard flies
over the cushion, off the table (the user: it is yeeted off the
table), evaporating where it crosses the noses' line (the user: as in
Portal's grid), knocked over, out of play, in the plain Python as in
the kernel; a shot recorded ends as the balls rest though a pin moves
on (the user: only the balls must settle), the same at any rate, but
not while that pin may yet knock one still standing, falling onto it
or rolling into it as its spin sets it going; a ball rolled into a
middle or a corner pocket goes in, kept far off the table, while one
rolled into the cushion beside it, or onto a jaw, comes back; the
'Motion' with the pockets, asked to play or to step through hits
itself, which know no pockets, refuses loudly, rather than roll a ball
out through a slot; recorded, a shot through the pins comes out the
same at any rate, to the last digit, and as played at once over its
whole length; the samples hold the pins, standing on their spots as
the shot begins, and the pins it leaves fallen; a process that has run
no kernel yet plays its first shot through the pins without a word of
the kernels' maker starting.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import os
import sys

import numpy

from worQt.gaming.billiards import STILL, Ball, Cloth, KegleMotion
from worQt.gaming.billiards import KegleRecorder, KegleTable, Motion
from worQt.gaming.billiards import PinField, Trails
from worQt.gaming.billiards._kegle_motion import flingOf
from worQt.gaming.billiards._kegle_pins import _rotated, _turned
from worQt.gaming.billiards._motion import Hits
from worQt.gaming.billiards._kegle_table import HOLE_NAMES

from . import BilliardsTest, throughThePins
from ._programs import ROOT, ranFor
from .test_kegle_pins import tipped

TABLE = KegleTable()
MOTION = KegleMotion()
RADIUS = TABLE.table.radius
#  A program of its own, a process that has run no kernel before: it
#  plays one keglebillard shot, red rolled up the table into the pins,
#  and says whether a ball met a pin, in one line, nothing else.
FIRST_SHOT = '''
from worQt.gaming.billiards import STILL, Ball, KegleMotion
from worQt.gaming.billiards import KegleRecorder, KegleTable
table = KegleTable()
x, y = table.pinSpots()[0]
spin = -1500.0 / table.table.radius
red = Ball('red', x, y - 200.0, STILL, 0.0, 1500.0, spin, 0.0, 0.0)
balls = (Ball('white', *table.spots()[0]),
         Ball('yellow', *table.spots()[1]), red)
recording = KegleRecorder(KegleMotion(), 250.0).recorded(balls)
met = [touch for touch in recording.touchesOf() if touch.kind == 'pin']
print('pins met: %s' % (True if met else False))
'''


def rolling(name: str, x: float, y: float, vx: float, vy: float) -> Ball:
  """A ball at 'x', 'y' rolling at 'vx', 'vy' mm/s."""
  return Ball(name, x, y, STILL, vx, vy, -vy / RADIUS, vx / RADIUS, 0.0)


def farOff() -> tuple[Ball, ...]:
  """The three balls at rest, far from the pins."""
  return (Ball('white', 200.0, 300.0), Ball('yellow', 1200.0, 300.0),
          Ball('red', 700.0, 2600.0))


def fallingOnto(degrees: float) -> PinField:
  """A field of the middle pin, standing, and the pin to its right,
  tipped 'degrees' over toward it on its foot's edge and let go,
  credited to white."""
  field = PinField(TABLE, (0, 2))
  pin = field.pins[1]
  pin.q = _turned([1.0, 0.0, 0.0, 0.0],
                  [0.0, -math.radians(degrees), 0.0], 1.0)
  low = min(field._world(pin, local)[0][2] for local in field.foot)
  pin.p[2] -= low
  pin.awake, pin.credit, pin.mover = True, 'white', 'white'
  return field


def lyingAcross(along: float, under: float) -> PinField:
  """A field of two pins: the middle one lying on the cloth along
  the table, and the left one dropped across it from just above, level,
  crossing it 'under' mm up it from its foot and 'along' mm from its
  own; both awake."""
  field = PinField(TABLE, (0, 1))
  lower, upper = field.pins
  lower.q = _turned([1.0, 0.0, 0.0, 0.0], [math.radians(92.97), 0.0, 0.0],
                    1.0)
  lower.p = [700.0, 1400.0, 9.2]
  low = min(field._world(lower, local)[0][2] for local in field.foot)
  for x, y, z, size in field.spheres:
    low = min(low, field._world(lower, (x, y, z))[0][2] - size)
  lower.p[2] -= low
  upper.q = _turned([1.0, 0.0, 0.0, 0.0], [0.0, math.radians(90.0), 0.0],
                    1.0)
  foot, top = field._axis(lower)
  share = (under + field.centre) / field.shape.height()
  cross = [foot[k] + share * (top[k] - foot[k]) for k in range(3)]
  upper.p = [cross[0] - (along - field.centre), cross[1], 40.0]
  upper.awake = lower.awake = True
  return field


def spinningBeside(apart: float, spin: float) -> PinField:
  """A field of the left pin, standing, and the middle pin lying
  'apart' mm to its right, its top toward the foot cushion, not moving
  but spinning 'spin' rad/s about its own axis, the way that rolls it
  at the standing one, credited to white."""
  x, y = TABLE.pinSpots()[1]
  field = PinField(TABLE, (1, 0))
  pin = field.pins[1]
  pin.q = _turned([1.0, 0.0, 0.0, 0.0], [math.radians(92.97), 0.0, 0.0],
                  1.0)
  axis = _rotated(pin.q, (0.0, 0.0, 1.0))
  pin.p = [x + apart, y - 15.0, 9.2]
  pin.w = [spin * part for part in axis]
  pin.awake, pin.credit, pin.mover = True, 'white', 'white'
  return field


class TestKegleMotion(BilliardsTest):
  """Tests for 'KegleMotion' and 'KegleRecorder'."""

  #  Some twenty tests and, after any change to a kernel, Warp's
  #  compiling of it in 'setUpClass': 24 s on a busy machine, which the
  #  default 30 s leaves no room for.
  __time_out__ = 120.0

  @classmethod
  def setUpClass(cls) -> None:
    """Records the shot through the pins at two rates, once."""
    super().setUpClass()
    shot = throughThePins()
    cls.recordings = {rate: KegleRecorder(MOTION, rate).recorded(shot)
                      for rate in (250.0, 1000.0)}

  def test_far_from_pins(self) -> None:
    """A shot nowhere near the pins, white into the foot cushion and
    back, plays as three-cushion plays it, exactly, the pins left
    standing."""
    balls = (rolling('white', 300.0, 400.0, 0.0, -400.0),
             Ball('yellow', 1100.0, 300.0), Ball('red', 700.0, 2600.0))
    field = MOTION.fieldOf()
    after, touches = MOTION.played(balls, field, 8.0)
    self.assertEqual((after, touches), Motion().played(balls, 8.0))
    self.assertEqual(field.fallen(), ())
    self.assertFalse(field.awake())

  def test_zone(self) -> None:
    """On the cloth a ball rolled at the cross stops on the edge of the
    near pin's zone, and from there is stepped with the pins."""
    x, y = TABLE.pinSpots()[3]
    ball = rolling('white', x, 600.0, 0.0, 1500.0)
    field = MOTION.fieldOf()
    glide = MOTION.glided((ball,), field, 5.0)
    cx, cy, size = MOTION.zonesOf(field)[3]
    after = glide.after[0]
    self.assertAlmostEqual(math.hypot(after.x - cx, after.y - cy), size, 6)
    self.assertTrue(MOTION.busy(glide.after, field))
    self.assertFalse(MOTION.busy((ball,), field))

  def test_zone_edge(self) -> None:
    """A ball on the edge of a pin's zone and moving out of it is not
    near the pin; its slide turning it round, it is seen coming back:
    the glide ends as it comes into the zone, to be stepped with the
    pins, not somewhere past the pin."""
    field = MOTION.fieldOf()
    zones = MOTION.zonesOf(field)
    cx, cy, size = min(zones)
    number = field.pins[zones.index((cx, cy, size))].number
    for off in (0.0, 5e-7, 2e-6):
      ball = Ball('white', cx - size - off, cy, STILL, -50.0, 0.0, 0.0,
                  3000.0 / RADIUS, 0.0)
      if off > 0.0:
        self.assertFalse(MOTION.busy((ball,), field))
        glide = MOTION.glided((ball,), field, 5.0)
        after = glide.after[0]
        self.assertLess(glide.span, 0.1)
        self.assertLess(abs(math.hypot(after.x - cx, after.y - cy)
                            - size), 1e-5)
        self.assertGreater(after.vx, 0.0)
        self.assertTrue(MOTION.nearing(after, zones))
        self.assertTrue(MOTION.busy(glide.after, field))
      touches = MOTION.played((ball,), MOTION.fieldOf(), 1.0)[1]
      self.assertIn(('pin', 'white', str(number)), touches)

  def test_jaw_within_touch(self) -> None:
    """A ball a hair off a pocket's jaw, moving off it, touches
    nothing; its slide turning it round, it is seen coming back: the
    glide ends as it presses the jaw, logged as its cushion."""
    engine = MOTION.engine()
    reach, pockets = engine.reach(), TABLE.pockets()
    jx, jy = 0.0, 0.5 * TABLE.table.length - pockets.half
    self.assertIn((jx, jy, 0), engine.jawsOf())
    dx, dy = math.cos(math.radians(20.0)), math.sin(math.radians(20.0))
    for gap in (0.0, 5e-7, 2e-6):
      ball = Ball('white', jx + (reach + gap) * dx,
                  jy + (reach + gap) * dy, STILL, 50.0 * dx, 50.0 * dy,
                  3000.0 * dy / RADIUS, -3000.0 * dx / RADIUS, 0.0)
      self.assertEqual(MOTION.captured((ball,))[1], ())
      self.assertFalse(engine.touching(ball))
      self.assertIsNotNone(engine.hitTime(ball, 'sliding', 0.3))
      glide = engine.glided((ball,), 5.0)
      after = glide.after[0]
      self.assertEqual(glide.touches, (('cushion', 'white', 'left'),))
      self.assertLess(abs(math.hypot(after.x - jx, after.y - jy) - reach),
                      1e-6)
      self.assertTrue(engine.touching(after))

  def test_out_of_a_slot(self) -> None:
    """A ball sliding down the left middle pocket's slot, its middle
    nearer the noses' line than it could be at a cushion, comes out past
    the slot's jaw clear of it and curves back into the cushion beyond:
    it is seen reaching that cushion, the glide ending as it touches,
    logged, not somewhere inside the cushion."""
    engine = MOTION.engine()
    reach = engine.reach()
    ball = Ball('red', 27.349079039990503, 1445.8625714754367, STILL,
                128.84707790117358, -1649.5829834418803,
                49.39331175598768, -19.049136372761044,
                -49.37718671593988)
    self.assertTrue(engine.isOpen(0, ball.x, ball.y))
    self.assertFalse(engine.touching(ball))
    self.assertEqual(MOTION.captured((ball,))[1], ())
    lasts = engine.cloth.phaseTime(ball, 'sliding', RADIUS)
    time = engine.hitTime(ball, 'sliding', lasts)
    self.assertIsNotNone(time)
    self.assertGreater(time, 0.09)
    self.assertIsNone(engine.hitTime(ball, 'sliding', 0.09))
    glide = MOTION.glided((ball,), MOTION.fieldOf(()), 5.0)
    after = glide.after[0]
    self.assertEqual(glide.touches, (('cushion', 'red', 'left'),))
    self.assertLess(abs(after.x - reach), 1e-6)
    self.assertLess(after.y, 0.5 * TABLE.table.length
                    - TABLE.pockets().half)
    self.assertFalse(engine.isOpen(0, after.x, after.y))
    inward = Ball('red', 27.0, 1420.0, STILL, -400.0, 0.0, 0.0,
                  -400.0 / RADIUS, 0.0)
    self.assertIsNone(engine.hitTime(inward, 'rolling', 0.05))

  def test_lying_pins_slow(self) -> None:
    """A pin lying fallen on the cloth stays there, slowing a ball that
    meets it, and is shoved along by it (the user)."""
    field = tipped(12.0)
    MOTION.played((), field, 1.0)
    pin = field.pins[0]
    self.assertGreater(math.degrees(field.tilt(pin)), 80.0)
    lying = list(pin.p)
    ball = rolling('white', lying[0], lying[1] - 300.0, 0.0, 1000.0)
    after, touches = MOTION.played((ball,), field, 0.6)
    alone = Cloth().advanced(ball, 0.6, RADIUS)
    self.assertLess(math.hypot(after[0].vx, after[0].vy),
                    0.9 * math.hypot(alone.vx, alone.vy))
    self.assertGreater(math.dist(pin.p[:2], lying[:2]), 50.0)
    self.assertIn(('pin', 'white', '1'), touches)

  def test_cloth_kept(self) -> None:
    """Near the pins the balls are stepped on the motion's own cloth,
    as they glide on it everywhere else: on a slower cloth, or under
    another gravity, a ball rolled between two pins, its side spin
    dying, or sliding through between them, touching neither, ends as
    that cloth alone brings it, within the steps' hair; not as the
    cloth as it comes would bring it."""
    plain = Cloth()
    cloths = (plain, Cloth(plain.sliding, 0.03, *plain[2:]),
              Cloth(plain.sliding, plain.rolling, plain.patch, 5000.0,
                    *plain[4:]))
    spots = TABLE.pinSpots()
    x, y = 0.5 * (spots[0][0] + spots[1][0]), spots[0][1]
    shots = ((Ball('white', x, y - 150.0, STILL, 0.0, 400.0,
                   -400.0 / RADIUS, 0.0, 30.0), 0.6),
             (Ball('white', x, y - 20.0, STILL, 0.0, 1500.0), 0.3))
    base = Motion()
    ends = []
    for cloth in cloths:
      motion = KegleMotion(TABLE, Motion(base.table, cloth, base.cushion,
                                         base.carom))
      for ball, seconds in shots:
        field = motion.fieldOf((0, 1))
        self.assertFalse(motion.busy((ball,), field))
        after, touches = motion.played((ball,), field, seconds)
        alone = cloth.advanced(ball, seconds, RADIUS)
        self.assertEqual(touches, ())
        self.assertEqual(field.fallen(), ())
        self.assertGreater(after[0].y, y + 50.0)
        self.assertLess(abs(after[0].y - alone.y), 0.01)
        self.assertLess(abs(after[0].vy - alone.vy), 0.01)
        self.assertLess(abs(after[0].wx - alone.wx), 0.01)
        self.assertLess(abs(after[0].wz - alone.wz), 0.01)
        ends.append(alone)
    self.assertGreater(abs(ends[0].y - ends[2].y), 1.0)
    self.assertGreater(abs(ends[0].wz - ends[4].wz), 0.1)
    self.assertGreater(abs(ends[1].y - ends[5].y), 1.0)

  def test_cloth_spin_kept(self) -> None:
    """A ball spinning in place while a pin moves is stepped with the
    pins, on the motion's own cloth there too: its spin dies as that
    cloth has it, with another tail, with none, with no cut-off, and
    not at all on a cloth without friction."""
    plain = Cloth()
    cloths = (plain, Cloth(*plain[:5], 0.3, plain.spinStop),
              Cloth(*plain[:5], 0.0, plain.spinStop),
              Cloth(*plain[:6], 0.0), Cloth(0.0, *plain[1:]))
    base = Motion()
    left = []
    for cloth in cloths:
      motion = KegleMotion(TABLE, Motion(base.table, cloth, base.cushion,
                                         base.carom))
      for spin in (20.0, 3.0, 0.05):
        ball = Ball('white', 300.0, 500.0, STILL, 0.0, 0.0, 0.0, 0.0, spin)
        field = motion.fieldOf((0,))
        field.pins[0].awake = True
        after = motion.played((ball,), field, 0.04)[0][0]
        self.assertTrue(field.pins[0].awake)
        alone = cloth.advanced(ball, 0.04, RADIUS)
        self.assertAlmostEqual(after.wz, alone.wz, 9)
        left.append(alone.wz)
    self.assertEqual(len(set(left[1::3])), 3)
    self.assertEqual(left[-3:], [20.0, 3.0, 0.05])
    self.assertGreater(left[11], 0.0)
    self.assertEqual(left[2], 0.0)

  def test_prop_knocked_away(self) -> None:
    """A pin fallen onto a ball at rest sleeps leaning on it, 'propped',
    and stays so while the ball stays, all at rest; the ball knocked
    away by another, the pin wakes and falls, to lie on the cloth: it is
    not left leaning on nothing."""
    x, y = TABLE.pinSpots()[1]
    field = tipped(12.0)
    pin = field.pins[0]
    balls, _ = MOTION.played((Ball('white', x, y - 85.0),), field, 3.0)
    lean = math.degrees(field.tilt(pin))
    self.assertTrue(30.0 < lean < 70.0)
    self.assertEqual((pin.awake, pin.propped), (False, True))
    self.assertLess(math.hypot(balls[0].x - x, balls[0].y - y + 85.0), 5.0)
    self.assertTrue(MOTION.resting(balls, field))
    hits = MOTION.hitsOf(balls, field, True)
    self.assertEqual(hits.run(1.0, True)[1], 0.0)
    self.assertTrue(hits.over)
    self.assertEqual((pin.awake, pin.propped), (False, True))
    self.assertEqual(math.degrees(field.tilt(pin)), lean)
    white = balls[0]
    yellow = rolling('yellow', white.x - 300.0, white.y, 1500.0, 0.0)
    after, touches = MOTION.played((white, yellow), field, 4.0)
    self.assertEqual(touches[0], ('ball', 'white', 'yellow'))
    self.assertGreater(after[0].x - white.x, 200.0)
    self.assertEqual((pin.awake, pin.propped), (False, False))
    self.assertGreater(math.degrees(field.tilt(pin)), 80.0)
    self.assertLess(pin.p[2], 2.0 * field.widest)

  def test_lying_across_knocked_away(self) -> None:
    """A pin come to rest lying across another lying pin, one end on
    it and 20 mm up, sleeps so, 'propped' too, though it lies; the
    lower pin knocked out from under it, it wakes and comes down to
    lie on the cloth, both ends low, where it once slept on, its end
    in the air on nothing."""
    field = lyingAcross(70.0, 28.0)
    lower, upper = field.pins
    passed = 0.0
    while field.awake() and passed < 6.0:
      MOTION.played((), field, 0.25)
      passed += 0.25
    self.assertFalse(field.awake())
    self.assertGreater(math.degrees(field.tilt(upper)), 80.0)
    high = max(end[2] for end in field._axis(upper))
    self.assertGreater(high, 2.0 * field.widest)
    self.assertTrue(upper.propped)
    self.assertTrue(MOTION.resting((), field))
    hits = MOTION.hitsOf((), field, True)
    self.assertEqual(hits.run(1.0, True)[1], 0.0)
    self.assertEqual((upper.awake, upper.propped), (False, True))
    lower.awake, lower.v = True, [300.0, 0.0, 0.0]
    MOTION.played((), field, 4.0)
    self.assertFalse(field.awake())
    self.assertGreater(math.dist(lower.p[:2], upper.p[:2]), 50.0)
    high = max(end[2] for end in field._axis(upper))
    self.assertLess(high, 2.0 * field.widest)
    self.assertFalse(upper.propped)

  def test_prop_gone_at_any_cut(self) -> None:
    """The pin leaning on a ball wakes at a step, as that ball is
    knocked away, so the steps come out the same however the runs cut
    them: run at once, or in pieces of 4 ms and of 1 ms as a recorder
    asks for them, the balls and the pin end the same to the last
    digit, the pin woken and fallen."""
    x, y = TABLE.pinSpots()[1]
    ends = []
    for piece in (4.0, 0.004, 0.001):
      field = tipped(12.0)
      pin = field.pins[0]
      balls, _ = MOTION.played((Ball('white', x, y - 85.0),), field, 3.0)
      self.assertEqual((pin.awake, pin.propped), (False, True))
      white = balls[0]
      yellow = rolling('yellow', white.x - 300.0, white.y, 1500.0, 0.0)
      meeting = MOTION.glided((white, yellow), field, 5.0).after
      self.assertTrue(MOTION.busy(meeting, field))
      hits = MOTION.hitsOf(meeting, field)
      used = 0.0
      while not hits.over and used < 4.0:
        used += hits.run(piece, True)[1]
      self.assertTrue(hits.over)
      self.assertFalse(pin.propped)
      self.assertGreater(math.degrees(field.tilt(pin)), 60.0)
      ends.append((hits.balls(), field.rows(('white', 'yellow')), used))
    self.assertEqual(ends[0], ends[1])
    self.assertEqual(ends[0], ends[2])

  def test_yeeted(self) -> None:
    """A pin hit square on at 6 m/s flies over the cushion, off the
    table (the user: it is yeeted off the table), and evaporates where
    its middle crosses the noses' line, as in Portal's grid (the user),
    stopped in the air there, out of play, knocked over; never back on
    the cloth."""
    x, y = TABLE.pinSpots()[3]
    field = MOTION.fieldOf((3,))
    ball = rolling('white', x, y - 300.0, 0.0, 6000.0)
    MOTION.played((ball,), field, 3.0)
    pin = field.pins[0]
    carom = TABLE.table
    self.assertTrue(pin.off)
    self.assertFalse(pin.awake)
    beyond = (-pin.p[0], pin.p[0] - carom.width, -pin.p[1],
              pin.p[1] - carom.length)
    self.assertGreater(max(beyond), 0.0)
    self.assertLess(max(beyond), 5.0)
    self.assertGreater(pin.p[2], carom.top)
    self.assertEqual((pin.v, pin.w), ([0.0] * 3, [0.0] * 3))
    self.assertEqual(field.fallen(), ((3, 'white'),))
    self.assertEqual(MOTION.zonesOf(field), ())

  def test_yeeted_slowly(self) -> None:
    """The plain Python the kernel is checked against has the same
    line: the pin hit square on at 6 m/s is off the table as its middle
    crosses the noses' line, stopped there, asleep, knocked over."""
    x, y = TABLE.pinSpots()[3]
    field = MOTION.fieldOf((3,))
    ball = rolling('white', x, y - 300.0, 0.0, 6000.0)
    field.playedSlowly((ball,), 0.6, Cloth())
    pin = field.pins[0]
    carom = TABLE.table
    self.assertTrue(pin.off)
    self.assertFalse(pin.awake)
    beyond = (-pin.p[0], pin.p[0] - carom.width, -pin.p[1],
              pin.p[1] - carom.length)
    self.assertGreater(max(beyond), 0.0)
    self.assertLess(max(beyond), 5.0)
    self.assertGreater(pin.p[2], carom.top)
    self.assertEqual((pin.v, pin.w), ([0.0] * 3, [0.0] * 3))
    self.assertEqual(field.fallen(), ((3, 'white'),))

  def test_settles_early(self) -> None:
    """Only the balls must settle (the user): with the balls at rest
    and a pin sent sliding and tumbling along the cloth, far from them
    and from any pin standing, a shot recorded is over while that pin
    still moves, down for good, long before it lies still; at 250 and
    at 1000 samples a second alike, the pin left the same to the last
    digit, counted down as it is at its rest."""
    balls = farOff()
    for across in (-800.0, -2500.0):
      flung = ((1, across, 0.0, 0.0, 0.0, 0.0, 0.0),)
      ends = []
      for rate in (250.0, 1000.0):
        recorder = KegleRecorder(MOTION, rate, 50, 60.0, (1,), flung)
        recording = recorder.recorded(balls)
        self.assertTrue(recording.over)
        self.assertEqual(recording.lastPins()[:, 8].tolist(), [1.0])
        self.assertEqual(recorder.fallenOf(recording), ((1, '?'),))
        self.assertEqual(recording.last(), balls)
        ends.append(recording)
      self.assertTrue(numpy.array_equal(ends[0].lastPins(),
                                        ends[1].lastPins()))
      self.assertLess(abs(ends[0].known() - ends[1].known()), 0.01)
      field = recorder.flungOf()
      passed = 0.0
      while field.awake() and passed < 10.0:
        MOTION.played(balls, field, 0.05)
        passed += 0.05
      self.assertLess(ends[1].known(), passed - 0.15)
      self.assertEqual(field.fallen(), ((1, '?'),))

  def test_waits_for_standing(self) -> None:
    """A shot is not called while a pin may yet knock one still
    standing: the balls at rest and a pin falling toward the next,
    82 mm off, the steps of a shot recorded do not end at once, one pin
    down, but go on until the standing pin's count is known; the pins
    down then are those of the same pins played on to their rest, both,
    credited alike."""
    balls = farOff()
    for degrees in (25.0, 40.0):
      early, late = fallingOnto(degrees), fallingOnto(degrees)
      hits = MOTION.hitsOf(balls, early, True)
      used = hits.run(20.0, True)[1]
      self.assertTrue(hits.over)
      self.assertGreater(used, 0.1)
      MOTION.played(balls, late, 20.0)
      self.assertFalse(late.awake())
      self.assertEqual(sorted(late.fallen()), [(0, 'white'), (2, 'white')])
      self.assertEqual(sorted(early.fallen()), sorted(late.fallen()))

  def test_waits_for_spinning(self) -> None:
    """Nor while a pin's spin may yet roll it into one still standing:
    a pin lying still but spinning about its own axis, which the felt
    sets rolling as a log, is reckoned to reach as far as that roll
    takes it; the pins down as the steps of a shot recorded end are
    those of the same pins played on to their rest, the standing pin
    too where the lying one reaches it."""
    balls = farOff()
    reached = []
    for apart, spin in ((120.0, 150.0), (160.0, 150.0), (160.0, 100.0),
                        (260.0, 150.0)):
      early, late = spinningBeside(apart, spin), spinningBeside(apart, spin)
      hits = MOTION.hitsOf(balls, early, True)
      used = hits.run(20.0, True)[1]
      self.assertTrue(hits.over)
      self.assertGreater(used, 0.1)
      MOTION.played(balls, late, 20.0)
      self.assertFalse(late.awake())
      self.assertEqual(sorted(early.fallen()), sorted(late.fallen()))
      reached.append(len(late.fallen()))
    self.assertEqual(reached[0], 2)
    self.assertEqual(reached[-1], 1)

  def test_flung(self) -> None:
    """The window's debug (the user: to see a pin go over a cushion at
    will): each of the five pins, flung as 'flingOf' has it, the balls
    laid out, goes over the cushion and evaporates, out of play, knocked
    over, credited to no ball; the others standing still."""
    balls = TABLE.opening()
    gravity = Cloth().gravity
    for number in range(5):
      flung = flingOf(TABLE, gravity, number, 2000.0, 12.0)
      recorder = KegleRecorder(MOTION, 250.0, 50, 60.0, (0, 1, 2, 3, 4),
                               (flung,))
      recording = recorder.recorded(balls)
      pins = {int(row[0]): row for row in recording.lastPins()}
      self.assertGreater(pins[number][8], 1.5, number)
      self.assertEqual(recorder.fallenOf(recording), ((number, '?'),))
      self.assertLess(recording.known(), 2.0)

  def test_pockets(self) -> None:
    """A ball rolled into the left middle pocket, or the foot left
    corner's, goes in, kept far off the table ('pocketOf'), its touch
    logged; one rolled into the cushion beside the middle pocket, or onto
    its jaw, comes back off the cushion."""
    for ball, hole in ((rolling('white', 300.0, 1420.0, -1500.0, 0.0), 4),
                       (rolling('white', 400.0, 400.0, -1000.0, -1000.0),
                        0)):
      after, touches = MOTION.played((ball,), MOTION.fieldOf(()), 3.0)
      self.assertEqual(TABLE.pocketOf(after[0]), hole)
      self.assertEqual(after[0][1:3], TABLE.parkedAt(hole))
      self.assertIn(('pocket', 'white', HOLE_NAMES[hole]), touches)
    for y in (1700.0, 1470.0):
      ball = rolling('white', 300.0, y, -1500.0, 0.0)
      after, touches = MOTION.played((ball,), MOTION.fieldOf(()), 3.0)
      self.assertEqual(TABLE.pocketOf(after[0]), -1)
      self.assertIn(('cushion', 'white', 'left'), touches)

  def test_engine_refuses_hits(self) -> None:
    """The 'Motion' with the pockets ('engine') glides the balls and
    tells what they touch, but its own steps through hits know no
    pockets: asked to play, to move the balls on or to step them
    through a hit, it refuses with a 'ValueError' saying so, where it
    used to roll a ball out through a slot, past the cushions, with no
    touch at all; 'KegleMotion' pockets that ball, and a 'Motion'
    without pockets plays on as ever."""
    engine = MOTION.engine()
    into = rolling('white', 300.0, 1420.0, -1500.0, 0.0)
    reach = engine.reach()
    hitting = rolling('white', reach, 1700.0, -800.0, 0.0)
    self.assertTrue(engine.inContact((hitting,)))
    self.assertGreater(engine.glided((into,), 3.0).span, 0.0)
    for asked in (lambda: engine.played((into,), 3.0),
                  lambda: engine.advanced((into,), 3.0),
                  lambda: engine.collided((hitting,), 1.0, True),
                  lambda: engine.hitsOf((hitting,)),
                  lambda: Hits(engine, (hitting,), False)):
      with self.assertRaises(ValueError) as caught:
        asked()
      self.assertIn('pockets', str(caught.exception))
    after, touches = MOTION.played((into,), MOTION.fieldOf(()), 3.0)
    self.assertEqual(TABLE.pocketOf(after[0]), 4)
    self.assertGreater(Motion().played((hitting,), 0.1)[0][0].x, reach)

  def test_pocket_recorded(self) -> None:
    """A shot into a pocket, recorded, comes out the same at any rate
    and as played; between the samples either side of its going in the
    ball shows where it was, not flying off, and its trail stops at the
    pocket."""
    shot = (rolling('white', 300.0, 1420.0, -1500.0, 0.0),
            Ball('yellow', 700.0, 700.0), Ball('red', 1000.0, 2400.0))
    slow = KegleRecorder(MOTION, 250.0).recorded(shot)
    fast = KegleRecorder(MOTION, 1000.0).recorded(shot)
    self.assertEqual(slow.last(), fast.last())
    self.assertEqual(slow.touchesOf(), fast.touchesOf())
    after, touches = MOTION.played(shot, MOTION.fieldOf(), fast.known())
    self.assertEqual((after, touches), (fast.last(), fast.touchesOf()))
    went = next(time for time, touch in fast.touches
                if touch.kind == 'pocket')
    for k in range(-3, 4):
      white = fast.ballsAt(went + 0.0004 * k)[0]
      if TABLE.pocketOf(white) < 0:
        self.assertGreater(white.x, -100.0)
    path = Trails().followed(fast, fast.known()).paths(fast,
                                                       fast.known())[0]
    self.assertGreater(float(path[:, 1].min()), 0.0)

  def test_rates(self) -> None:
    """Recorded at 250 and at 1000 samples a second, the shot through
    the pins ends the same to the last digit: the balls, the pins and
    the contacts."""
    slow, fast = self.recordings[250.0], self.recordings[1000.0]
    self.assertEqual(slow.last(), fast.last())
    self.assertTrue(numpy.array_equal(slow.lastPins(), fast.lastPins()))
    self.assertEqual(slow.touchesOf(), fast.touchesOf())

  def test_as_played(self) -> None:
    """Recorded, the shot through the pins ends as played at once over
    its whole length, its contacts the same, the same pins fallen."""
    recording = self.recordings[1000.0]
    field = MOTION.fieldOf()
    after, touches = MOTION.played(throughThePins(), field,
                                   recording.known())
    self.assertEqual(after, recording.last())
    self.assertEqual(touches, recording.touchesOf())
    self.assertEqual(field.fallen(),
                     KegleRecorder(MOTION).fallenOf(recording))

  def test_pins_recorded(self) -> None:
    """The samples hold the pins: standing on their spots as the shot
    begins, all five felled as it ends, some by the balls, their
    touches logged, red's on the near pin first, the rest by the pins
    falling; in this shot every pin is asleep as it ends (a shot may
    end with pins moving on, 'test_settles_early')."""
    recording = self.recordings[1000.0]
    start = recording.pinsAt(0.0)
    spots = TABLE.pinSpots()
    for row in start:
      self.assertEqual(tuple(row[1:3]), spots[int(row[0])])
      self.assertEqual(tuple(row[4:8]), (1.0, 0.0, 0.0, 0.0))
    fallen = KegleRecorder(MOTION).fallenOf(recording)
    self.assertEqual(sorted(number for number, _ in fallen),
                     [0, 1, 2, 3, 4])
    self.assertEqual(recording.touchesOf()[0], ('pin', 'red', '3'))
    met = {touch.second for touch in recording.touchesOf()
           if touch.kind == 'pin'}
    self.assertLess(met, {'0', '1', '2', '3', '4'})
    self.assertIn('3', met)
    self.assertTrue(recording.over)
    self.assertEqual(recording.lastPins()[:, 8].tolist(), [0.0] * 5)

  def test_starts_quietly(self) -> None:
    """A process that has run no kernel yet plays its first shot through
    the pins without a word but its own: the kernels' maker is told to
    start quietly before it starts (a shot worker's first keglebillard
    shot wrote the maker's eight lines into the game's output)."""
    env = dict(os.environ)
    env['PYTHONPATH'] = str(ROOT / 'src')
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    status, said = ranFor([sys.executable, '-c', FIRST_SHOT], str(ROOT),
                          env, 60.0)
    self.assertEqual(status, 0, said)
    self.assertEqual(said.splitlines(), ['pins met: True'])
