"""
TestKeglePlay covers the compiled keglebillard of the stepped table,
'_stepped._kegle_play': with whole cushions and no pins it is
three-cushion's kernel to the last digit, balls, clocks, steps and touches
alike, balls laid pressed into a cushion too; one step of it is the plain
reckoning's ('PlainKegle'), of balls at the ends of the slots, on the bed
and in the air, over the holes, and at pins standing and lying, at any
height, two of them at one pin; and so are a hundred steps on end through a
knock and over a lying pin. No ball thrown at a slot at any height comes off
it with more energy than it had, and none that climbs a pin at a cushion. A
ball over a hole falls into it, one on the bed at once, one that touches the
leather goes in and one that clears it is off, each told once. A pin met by
a white and a moment after by red is red's (8.1), one met later is not, nor
one that was a white's before; a pin asleep on a ball falls as the ball is
gone; and a table comes out the same among others as alone.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import copy
import functools
import math
import random

import numpy

from worQt.gaming.billiards import STILL, Ball, Cue, KegleTable
from worQt.gaming.billiards import PinField, SteppedKegleMotion, steppedData
from worQt.gaming.billiards._kegle_pins import _turned
from worQt.gaming.billiards._stepped_kegle_tables import SteppedKegleTables
from worQt.gaming.billiards._stepped_tables import SteppedTables

from . import BilliardsTest
from ._plain_kegle import PlainKegle
from .test_stepped_kernels import tableOf

KEGLE = KegleTable()
CAROM = KEGLE.table
RADIUS = CAROM.radius
MOTION = SteppedKegleMotion()
DATA = steppedData()
WIDE, LONG = CAROM.width, CAROM.length
MIDDLE = 0.5 * LONG
HALF = KEGLE.pockets().half
CORNER = KEGLE.pockets().corner
#  s: a step shorter than any the kernel takes but between two balls, so
#  one asked for so long is one step.
STEP = 1e-5
#  How near the kernel and the plain reckoning come out after one step, in
#  mm, mm/s and rad/s, the ball's and the pins'.
NEAR = 1e-7
#  A pin lying on its body and its head, degrees from upright.
FLAT = 92.97


class WholeKegleTables(SteppedKegleTables):
  """Keglebillard's tables with the slots and holes filled in: four whole
  cushions."""

  __slots__ = ()

  def _slots(self, measures: dict) -> object:
    """The slots of a table that has none."""
    slots = super()._slots(measures)
    slots.pieces = 4
    return slots

  def _strayed(self, measures: dict, metres: numpy.ndarray) -> numpy.ndarray:
    """Which balls lie off the cloth, as three-cushion has it."""
    return SteppedTables._strayed(self, measures, metres)


@functools.cache
def plainKegle() -> PlainKegle:
  """The plain reckoning by the numbers the game plays by."""
  return PlainKegle(KEGLE, tableOf(DATA))


def fieldOf(*numbers: int) -> PinField:
  """The pins 'numbers' on their spots."""
  return MOTION.fieldOf(numbers)


def moving(rng: random.Random, name: str, x: float, y: float, high: float,
           speed: float) -> Ball:
  """The ball 'name' at 'x', 'y' and 'high' mm, going any way at up to
  'speed' mm/s and spinning as fast."""
  most = speed / RADIUS
  vz = rng.uniform(-0.4, 0.4) * speed if high else 0.0
  return Ball(name, x, y, STILL, *(rng.uniform(-speed, speed)
                                   for _ in range(2)),
              *(rng.uniform(-most, most) for _ in range(3)), False, high, vz)


def lain(field: PinField, number: int, x: float, y: float,
         way: float) -> None:
  """Lays pin 'number' of 'field' on the cloth with its middle at 'x',
  'y', its top along 'way', radians, asleep, a thousandth of a mm into the
  cloth: laid flush, whether it bears there is a matter of rounding."""
  pin = {pin.number: pin for pin in field.pins}[number]
  lean = math.radians(FLAT)
  pin.q = _turned([1.0, 0.0, 0.0, 0.0],
                  [-lean * math.sin(way), lean * math.cos(way), 0.0], 1.0)
  pin.p = [x, y, 40.0]
  pin.p[2] -= 1e-3 + min(field._world(pin, (0.0, 0.0, z))[0][2] - size
                         for _, _, z, size in field.spheres)


def struck(rng: random.Random) -> tuple[Ball, ...]:
  """Three balls lying clear, white struck any way at 0.6 to 7 m/s."""
  spots = []
  while len(spots) < 3:
    x = rng.uniform(RADIUS + 5.0, WIDE - RADIUS - 5.0)
    y = rng.uniform(RADIUS + 5.0, LONG - RADIUS - 5.0)
    if all(math.hypot(x - a, y - b) > 2.0 * RADIUS + 5.0 for a, b in spots):
      spots.append((x, y))
  way = rng.uniform(0.0, 2.0 * math.pi)
  white = Cue().sent(Ball('white', *spots[0]), math.cos(way), math.sin(way),
                     rng.uniform(600.0, 7000.0), rng.uniform(-0.5, 0.5),
                     rng.uniform(-0.5, 0.5), RADIUS)
  return white, Ball('yellow', *spots[1]), Ball('red', *spots[2])


def energiesOf(rows: numpy.ndarray) -> numpy.ndarray:
  """The energy of each ball in 'rows', balls by 'STATE', J: of its speed,
  its spin and its height."""
  given = DATA.measures
  moves = (rows[..., (6, 7, 13)] ** 2).sum(-1) * 1e-6
  turns = (rows[..., 8:11] ** 2).sum(-1)
  return 0.5 * given['MASS'] * moves + 0.5 * given['INERTIA'] * turns + (
    given['MASS'] * given['GRAVITY'] * rows[..., 12] * 1e-3)


class TestKeglePlay(BilliardsTest):
  """Tests for the compiled keglebillard of the stepped table."""

  #  The kernels may have to be compiled first, and the plain reckoning is
  #  slow.
  __time_out__ = 420.0

  def _alike(self, balls: tuple, field: PinField, steps: int,
             near: float) -> None:
    """Holds the kernel to the plain reckoning over 'steps' steps from
    'balls' and 'field'."""
    mine, pins = balls, copy.deepcopy(field)
    plain, others = balls, copy.deepcopy(field)
    for _ in range(steps):
      tables = SteppedKegleTables(DATA, (mine,), (pins,), STEP, True)
      tables.run()
      self.assertTrue(tables.over())
      self.assertEqual(sum(tables.steps()), 1, mine)
      mine = tables.balls()
      tables.raised(0, pins)
      plain = plainKegle().stepped(plain, others, STEP)
    for one, other in zip(mine, plain):
      for name in ('x', 'y', 'z', 'vx', 'vy', 'vz', 'wx', 'wy', 'wz'):
        self.assertLess(abs(getattr(one, name) - getattr(other, name)), near,
                        (name, one, other, balls))
    for one, other in zip(pins.pins, others.pins):
      self.assertEqual((one.awake, one.off), (other.awake, other.off))
      for name in 'pvqw':
        apart = max(abs(a - b) for a, b in zip(getattr(one, name),
                                               getattr(other, name)))
        self.assertLess(apart, near, (name, balls))

  def test_whole_cushions(self) -> None:
    """With whole cushions and no pins forty shots are three-cushion's to
    the last digit: where the balls end, how long and by how many steps
    they were played, and every touch with its time."""
    rng = random.Random(5)
    shots = tuple(struck(rng) for _ in range(40))
    bare = tuple(MOTION.fieldOf(()) for _ in shots)
    plain = SteppedTables(DATA, shots, 60.0, True)
    mine = WholeKegleTables(DATA, shots, bare, 60.0, True)
    logs = {plain: [[] for _ in shots], mine: [[] for _ in shots]}
    for tables, log in logs.items():
      while not tables.over():
        tables.run()
        for table, told in enumerate(log):
          told.extend(tables.touches(table))
    self.assertEqual(logs[plain], logs[mine])
    for name in ('balls', 'clocks', 'steps', 'turns', 'ended'):
      self.assertTrue(numpy.array_equal(plain._array(name),
                                        mine._array(name)), name)

  def test_pressed_in(self) -> None:
    """A ball handed in pressed into a whole cushion, on the bed, is taken
    as deep in the cloth as three-cushion takes it, and comes off the same;
    beside a slot a cushion does as much."""
    reach = 1000.0 * DATA.measures['REACH']
    shots = tuple((Ball('white', reach - deep, 700.0, STILL, vx, 400.0),)
                  for deep, vx in ((0.05, 0.0), (1.0, -300.0), (4.0, 0.0)))
    bare = tuple(MOTION.fieldOf(()) for _ in shots)
    plain = SteppedTables(DATA, shots, 0.4, True)
    for kind in (WholeKegleTables, SteppedKegleTables):
      mine = kind(DATA, shots, bare, 0.4, True)
      for tables in (plain, mine):
        while not tables.over():
          tables.run()
      self.assertTrue(numpy.array_equal(plain._array('balls'),
                                        mine._array('balls')), kind)
      self.assertGreater(plain._array('balls')[2, 0, 2], 0.1)

  def test_slots_ends(self) -> None:
    """At the end of a slot, before the noses' line and behind it, a hair
    over the bed and high in the air, a ball is pushed as the plain
    reckoning has it. (One handed in pressed into a cushion on the bed is
    taken as deep in the cloth: 'test_pressed_in'.)"""
    rng, met = random.Random(3), 0
    ends = [(0.0, MIDDLE - HALF), (0.0, MIDDLE + HALF), (0.0, CORNER),
            (WIDE, MIDDLE + HALF), (WIDE, LONG - CORNER), (CORNER, 0.0),
            (WIDE - CORNER, LONG)]
    while met < 60:
      x0, y0 = rng.choice(ends)
      high = rng.choice((5e-4, rng.uniform(1.0, 44.0)))
      ball = moving(rng, 'white', x0 + rng.uniform(-34.0, 34.0),
                    y0 + rng.uniform(-34.0, 34.0), high, 2000.0)
      deeps = [plainKegle()._met(ball, nose)[3] * 1000.0
               for nose in plainKegle().noses]
      behind = max(-ball.x, ball.x - WIDE, -ball.y, ball.y - LONG)
      if not 0.01 < max(deeps) < 6.0 or behind > 19.0 or (
          high < 1.0 and any(math.hypot(ball.x - hx, ball.y - hy) < 40.1
                             for hx, hy in KEGLE.holes())):
        #  Off it, in deeper than balls go, or in the pocket.
        continue
      met += 1
      self._alike((ball,), fieldOf(), 1, NEAR)

  def test_over_a_hole(self) -> None:
    """Over a hole a ball in the air falls, whatever else it does, and no
    slate bears it on its way."""
    rng = random.Random(4)
    for hx, hy in KEGLE.holes():
      for high in (0.5, 3.0, 20.0):
        inside = (28.0 if hx < 0.0 else -28.0, 0.0 if hy == MIDDLE else
                  28.0 if hy < 0.0 else -28.0)
        ball = moving(rng, 'white', hx + inside[0] * 0.9,
                      hy + inside[1] * 0.9, high, 600.0)
        self._alike((ball,), fieldOf(), 1, NEAR)

  def test_a_ball_at_a_pin(self) -> None:
    """A ball at any height pressing a pin that stands, leans on nothing or
    lies, and two balls pressing one pin, push it and are pushed as the
    plain reckoning has it, up and down too."""
    rng, met = random.Random(6), 0
    while met < 40:
      field = fieldOf(0)
      x, y = KEGLE.middle()
      high = rng.choice((0.0, rng.uniform(1.0, 110.0)))
      if met % 2:
        lain(field, 0, x, y, rng.uniform(0.0, 2.0 * math.pi))
        high = min(high, 25.0)
      way, balls = rng.uniform(0.0, 2.0 * math.pi), []
      for name, turn in (('white', 0.0), ('red', math.pi))[
          :1 + met % 3 // 2]:
        far = 100.0
        while True:
          ball = moving(rng, name, x + far * math.cos(way + turn),
                        y + far * math.sin(way + turn), high, 3000.0)
          pressed = max(RADIUS + size - math.dist(
            field._world(field.pins[0], (0.0, 0.0, z))[0],
            (ball.x, ball.y, RADIUS + ball.z))
            for _, _, z, size in field.spheres)
          if pressed > 0.02 or far < 0.0:
            break
          far -= 0.2
        balls.append(ball)
      if pressed < 0.02 or len(balls) == 2 and math.hypot(
          balls[0].x - balls[1].x, balls[0].y - balls[1].y) < 63.0:
        continue
      met += 1
      self._alike(tuple(balls), field, 1, NEAR)

  def test_through_a_knock(self) -> None:
    """A hundred steps on end, through a knock of a standing pin and up on
    a lying one, end as the plain reckoning's, to a ten-thousandth of a mm
    and of a mm/s."""
    x, y = KEGLE.middle()
    field = fieldOf(0)
    ball = Ball('white', x + 4.0, y - 40.6, STILL, 0.0, 3000.0,
                -3000.0 / RADIUS)
    self._alike((ball,), field, 100, 1e-4)
    lain(field, 0, x, y, 0.0)
    ball = Ball('white', x + 5.0, y - 36.0, STILL, 0.0, 3000.0,
                -3000.0 / RADIUS)
    self._alike((ball,), field, 100, 1e-4)

  def test_no_energy_made(self) -> None:
    """Balls thrown at the slots at any height, 200 of them, and rolled at
    a pin that lies against a cushion and cannot run, come off with no more
    energy than they had."""
    rng, shots, fields = random.Random(9), [], []
    for k in range(200):
      way = rng.uniform(0.2, 1.37) if k % 2 else rng.uniform(-1.4, 1.4)
      x0, y0 = (18.0, 18.0) if k % 2 else (0.0, MIDDLE)
      dx, dy = math.cos(way), math.sin(way)
      speed, beside = rng.uniform(600.0, 5000.0), rng.uniform(-60.0, 60.0)
      far = 0.03 * speed + 60.0
      x = min(max(x0 + far * dx - beside * dy, 32.0), WIDE - 32.0)
      y = min(max(y0 + far * dy + beside * dx, 32.0), LONG - 32.0)
      high = rng.choice((0.0, rng.uniform(1.0, 80.0)))
      shots.append((Ball('white', x, y, STILL, -speed * dx, -speed * dy,
                         speed * dy / RADIUS, -speed * dx / RADIUS, 0.0,
                         False, high, 4905.0 * far / speed if high else 0.0
                         ),))
      fields.append(MOTION.fieldOf(()))
    for speed in (600.0, 1800.0, 3000.0, 6000.0):
      field = fieldOf(0)
      lain(field, 0, 9.95, 700.0, 0.5 * math.pi)
      shots.append((Ball('white', 90.0, 700.0, STILL, -speed, 0.0, 0.0,
                         -speed / RADIUS),))
      fields.append(field)
    tables = SteppedKegleTables(DATA, tuple(shots), tuple(fields), 1.5,
                                False, 2000.0, 500)
    first, most = numpy.zeros(len(shots)), numpy.zeros(len(shots))
    while not tables.over():
      tables.run()
      for table in range(len(shots)):
        rows = tables.rows(table)[:, 0]
        rows = rows[rows[:, 1] > -1000.0]
        if len(rows):
          energy = energiesOf(rows)
          first[table] = first[table] or energy[0]
          most[table] = max(most[table], energy.max())
    self.assertLess((most / first).max(), 1.0 + 1e-6)

  def test_holes(self) -> None:
    """A ball rolling over a hole's edge is in it at once, laid aside by the
    hole and its own place; one flying low over it falls into it, one that
    comes to the leather goes in, and one that clears the leather is off the
    table and in no hole."""
    def played(*balls: Ball) -> tuple:
      """The balls as they end, and what they touched."""
      return MOTION.played(balls, MOTION.fieldOf(()), 5.0)

    rolled = Ball('white', 200.0, MIDDLE, STILL, -900.0, 0.0, 0.0,
                  -900.0 / RADIUS)
    behind = Ball('red', 280.0, MIDDLE, STILL, -900.0, 0.0, 0.0,
                  -900.0 / RADIUS)
    after, touches = played(rolled, behind)
    self.assertEqual([touch[:] for touch in touches], [
      ('pocket', 'white', 'left middle'), ('pocket', 'red', 'left middle')])
    self.assertEqual([KEGLE.pocketOf(ball) for ball in after], [4, 4])
    self.assertNotEqual(after[0].y, after[1].y)
    self.assertEqual((after[0].x, after[0].y), KEGLE.parkedAt(4, 0))
    self.assertEqual((after[1].x, after[1].y), KEGLE.parkedAt(4, 1))
    for high, speed, kinds in ((0.4, 500.0, ['pocket']),
                               (30.0, 4000.0, ['pocket']),
                               (95.0, 4000.0, ['off'])):
      ball = Ball('white', 150.0, MIDDLE, STILL, -speed, 0.0, 0.0,
                  -speed / RADIUS, 0.0, False, high)
      after, touches = played(ball)
      self.assertEqual([touch.kind for touch in touches], kinds, high)
      self.assertEqual(KEGLE.pocketOf(after[0]),
                       4 if kinds == ['pocket'] else -1)

  def test_at_once(self) -> None:
    """A pin white sets going and red meets within a tenth of a ms is red's
    (8.1); one red meets half a ms later stays white's, and so does one
    that was white's before red met it."""
    x, y = KEGLE.middle()

    def credited(late: float, credit: str) -> str:
      """Whose the middle pin is, red 'late' mm behind white."""
      field = fieldOf(0)
      field.pins[0].credit = credit
      far = RADIUS + 9.95
      balls = (Ball('white', x - far - 0.05, y, STILL, 1500.0, 0.0, 0.0,
                    1500.0 / RADIUS),
               Ball('red', x + far + 0.05 + late, y, STILL, -1500.0, 0.0,
                    0.0, -1500.0 / RADIUS))
      _, touches = MOTION.played(balls, field, 0.004)
      self.assertEqual({touch[:] for touch in touches},
                       {('pin', 'white', '0'), ('pin', 'red', '0')})
      return field.pins[0].credit

    self.assertEqual(credited(0.05, ''), 'red')
    self.assertEqual(credited(-0.05, ''), 'red')
    self.assertEqual(credited(0.75, ''), 'white')
    self.assertEqual(credited(0.0, 'white'), 'white')

  def test_propped(self) -> None:
    """A pin fallen onto a ball sleeps leaning on it; as another ball
    knocks that ball away it wakes and falls."""
    x, y = KEGLE.middle()
    field = fieldOf(0)
    pin = field.pins[0]
    pin.q = _turned([1.0, 0.0, 0.0, 0.0], [math.radians(-14.0), 0.0, 0.0],
                    1.0)
    pin.p[2] -= min(field._world(pin, local)[0][2] for local in field.foot)
    pin.awake = True
    balls = (Ball('yellow', x, y + 75.0),)
    balls, _ = MOTION.played(balls, field, 3.0)
    self.assertEqual((pin.awake, pin.propped), (False, True))
    self.assertLess(field.tilt(pin), math.radians(80.0))
    balls = (*balls, Ball('red', balls[0].x + 300.0, balls[0].y, STILL,
                          -2500.0, 0.0, 0.0, -2500.0 / RADIUS))
    MOTION.played(balls, field, 3.0)
    self.assertFalse(pin.awake)
    self.assertGreater(field.tilt(pin), math.radians(80.0))

  def test_among_others(self) -> None:
    """A table played among others comes out as it does alone, balls, pins
    and all, one with fewer pins beside it."""
    x, y = KEGLE.middle()
    shots = tuple((Ball('white', x + off, y - 200.0, STILL, 0.0, 2500.0,
                        -2500.0 / RADIUS), Ball('red', 300.0, 300.0 + off))
                  for off in (-31.0, 6.0, 40.0))
    numbers = ((0, 1, 2, 3, 4), (0, 3), ())
    fields = tuple(fieldOf(*some) for some in numbers)
    tables = SteppedKegleTables(DATA, shots, fields, 60.0, True)
    while not tables.over():
      tables.run()
    for table, (balls, some) in enumerate(zip(shots, numbers)):
      field = fieldOf(*some)
      after, _ = MOTION.played(balls, field, 60.0)
      tables.raised(table, fields[table])
      self.assertEqual(tables.balls(table), after)
      names = ('white', 'red')
      self.assertEqual(fields[table].rows(names), field.rows(names))
      self.assertEqual(len(field.pins), len(some))
