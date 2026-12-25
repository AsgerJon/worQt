"""
TestClearance covers 'Clearance', how far the stick's butt must be
lifted to pass over the cushion and rail behind the cue ball: a level
stick where its butt reaches no rail; frozen to a cushion and struck
straight away from it, a stick near level only at the very top of what
the chalk holds, well up for the middle, and the more the lower the
point; the rise told the least that passes, a tenth under it not
passing and every steeper one passing; less the further from the
cushion; the same at every cushion and for a stance mirrored; next to
nothing along a cushion but with English towards it; less out of a
corner than square off a cushion; the gap as a stick taken ball by ball
along its length finds it; more air and a fuller stick taking more;
the computer's imagination striking with its stick lifted so; and what
is no stick, no aim, no point of the ball and no rise raising.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random

from worQt.gaming.billiards import AIR, STICK, Ball, CaromTable, Clearance
from worQt.gaming.billiards import Cue, Imagination, Motion

from . import BilliardsTest

TABLE = CaromTable()
RADIUS = TABLE.radius
WIDTH, LENGTH = TABLE.width, TABLE.length
CLEARANCE = Clearance(TABLE)
LIMIT = Cue().limit
#  How far in from a nose line the middle of a ball touching the
#  cushion lies.
REACH = math.sqrt(RADIUS ** 2 - (TABLE.nose - RADIUS) ** 2)
#  How far a rail reaches out past its nose line, and a cushion and its
#  rail in cross-section, out from the nose line and up from the cloth:
#  the face cut back 6 mm at the cloth, as the cushion is drawn.
PAST = TABLE.cushion + TABLE.rail
SECTION = ((6.0, 0.0), (PAST, 0.0), (PAST, TABLE.top),
           (TABLE.cushion, TABLE.top), (0.0, TABLE.nose))


def frozenAt(cushion: str, along: float) -> tuple:
  """A ball frozen to 'cushion', 'along' it from its low end, and the
  way straight off that cushion."""
  places = {'left': ((REACH, along), (1.0, 0.0)),
            'right': ((WIDTH - REACH, along), (-1.0, 0.0)),
            'foot': ((along, REACH), (0.0, 1.0)),
            'head': ((along, LENGTH - REACH), (0.0, -1.0))}
  place, way = places[cushion]
  return Ball('white', *place), way


def radiusAt(along: float) -> float:
  """The stick's radius 'along' it from the tip."""
  for (near, radius), (far, wider) in zip(STICK, STICK[1:]):
    if along <= far:
      return radius + (wider - radius) * (along - near) / (far - near)
  return STICK[-1][1]


def offSection(out: float, up: float) -> float:
  """How far the point 'out', 'up' is from the cross-section, below
  nought inside it: taken edge by edge."""
  inside, nearest, deepest = True, math.inf, -math.inf
  for (ax, ay), (bx, by) in zip(SECTION, SECTION[1:] + SECTION[:1]):
    ex, ey = bx - ax, by - ay
    size = math.hypot(ex, ey)
    over = ((out - ax) * ey - (up - ay) * ex) / size
    inside = inside and over <= 0.0
    deepest = max(deepest, over)
    share = ((out - ax) * ex + (up - ay) * ey) / (size * size)
    share = min(max(share, 0.0), 1.0)
    nearest = min(nearest, math.hypot(out - ax - share * ex,
                                      up - ay - share * ey))
  return deepest if inside else nearest


def gapByBalls(ball: Ball, way: tuple, top: float, side: float,
               rise: float) -> float:
  """The least gap between the stick and the woodwork, the stick taken
  as a ball every quarter of a mm along its length, each against every
  rail; at most 50 mm."""
  lean = math.radians(rise)
  sine, cosine = math.sin(lean), math.cos(lean)
  deep = math.sqrt(1.0 - top * top - side * side)
  hx, hy = way
  forward = (top * sine - deep * cosine) * RADIUS
  x = ball.x + hx * forward + hy * side * RADIUS
  y = ball.y + hy * forward - hx * side * RADIUS
  z = RADIUS + (deep * sine + top * cosine) * RADIUS
  least = 50.0
  steps = int(STICK[-1][0] * 4.0)
  for k in range(steps + 1):
    along = 0.25 * k
    px = x - hx * cosine * along
    py = y - hy * cosine * along
    pz = z + sine * along
    radius = radiusAt(along)
    for out, run, extent in ((-px, py, LENGTH), (px - WIDTH, py, LENGTH),
                             (-py, px, WIDTH), (py - LENGTH, px, WIDTH)):
      if out < -(radius + 50.0) or not -PAST <= run <= extent + PAST:
        continue
      least = min(least, offSection(out, pz) - radius)
  return least


class TestClearance(BilliardsTest):
  """
  TestClearance covers 'Clearance': the least rise of the stick's butt
  that passes over the cushions, the user's "the horizontal cue can
  impact only at the top of the cue ball".
  """

  def test_level_in_the_open(self) -> None:
    """Where the butt reaches no rail the stick lies level, whatever
    point it strikes."""
    ball = Ball('white', 0.5 * WIDTH, 1600.0)
    for top, side in ((0.0, 0.0), (LIMIT, 0.0), (-LIMIT, 0.0),
                      (0.0, LIMIT), (-0.4, -0.4)):
      self.assertEqual(CLEARANCE.leastRise(ball, 0.0, 1.0, top, side), 0.0)
      self.assertTrue(CLEARANCE.clears(ball, 0.0, 1.0, top, side, 0.0))
    self.assertEqual(CLEARANCE.gapOf(ball, 0.0, 1.0, 0.0, 0.0, 0.0), 50.0)

  def test_frozen_to_the_cushion(self) -> None:
    """Frozen to a cushion and struck straight away from it (the user):
    no level stick reaches a point the chalk holds; near level it
    strikes only the very top; the middle takes the butt well up, and
    the lower the point the more."""
    ball, way = frozenAt('foot', 700.0)
    tops = (LIMIT, 0.4, 0.2, 0.0, -0.2, -0.4, -LIMIT)
    rises = [CLEARANCE.leastRise(ball, *way, top, 0.0) for top in tops]
    self.assertGreater(rises[0], 0.0)
    self.assertLess(rises[0], 4.0)
    self.assertGreater(rises[3], 20.0)
    self.assertLess(rises[3], 30.0)
    self.assertGreater(rises[-1], 55.0)
    self.assertLess(rises[-1], 70.0)
    for higher, lower in zip(rises, rises[1:]):
      self.assertLess(higher, lower)
    for top in tops:
      self.assertFalse(CLEARANCE.clears(ball, *way, top, 0.0, 0.0))

  def test_least_is_least(self) -> None:
    """The rise told passes, a tenth under it does not, and every
    steeper stick passes too: by cushions near and far, any aim, any
    point the chalk holds."""
    rng = random.Random(20261225)
    lifted = 0
    for _ in range(120):
      cushion = rng.choice(('left', 'right', 'foot', 'head'))
      extent = LENGTH if cushion in ('left', 'right') else WIDTH
      ball, off = frozenAt(cushion, rng.uniform(REACH, extent - REACH))
      away = rng.choice((0.0, 0.0, 5.0, 40.0, 150.0, 600.0))
      ball = Ball('white', ball.x + away * off[0], ball.y + away * off[1])
      angle = rng.uniform(0.0, 2.0 * math.pi)
      way = (math.cos(angle), math.sin(angle))
      share, about = rng.uniform(0.0, LIMIT), rng.uniform(0.0, 6.2832)
      top, side = share * math.sin(about), share * math.cos(about)
      least = CLEARANCE.leastRise(ball, *way, top, side)
      self.assertEqual(least, round(least, 1))
      self.assertLessEqual(least, 80.0)
      rise = least
      while rise <= 89.0:
        self.assertTrue(CLEARANCE.clears(ball, *way, top, side, rise),
                        (ball, way, top, side, least, rise))
        rise += 0.5
      if least > 0.0:
        lifted += 1
        self.assertFalse(
          CLEARANCE.clears(ball, *way, top, side, least - 0.1),
          (ball, way, top, side, least))
    self.assertGreater(lifted, 40)

  def test_less_further_off(self) -> None:
    """The further the ball lies from the cushion behind it the less
    the butt is lifted, down to a degree or two far out, as every stick
    over a rail is; and level once the butt reaches no rail."""
    rises = []
    for away in (0.0, 30.0, 100.0, 300.0, 1000.0):
      ball = Ball('white', 0.5 * WIDTH, REACH + away)
      rises.append(CLEARANCE.leastRise(ball, 0.0, 1.0, 0.0, 0.0))
    for nearer, further in zip(rises, rises[1:]):
      self.assertGreater(nearer, further)
    self.assertGreater(rises[-1], 0.5)
    self.assertLess(rises[-1], 2.5)
    ball = Ball('white', 0.5 * WIDTH, REACH + 1500.0)
    self.assertEqual(CLEARANCE.leastRise(ball, 0.0, 1.0, 0.0, 0.0), 0.0)

  def test_every_cushion_alike(self) -> None:
    """The four cushions lift the stick alike, and a stance mirrored
    takes the same rise, its English mirrored with it."""
    for top, side in ((0.0, 0.0), (0.3, 0.0), (-0.2, 0.3)):
      rises = set()
      for cushion, along in (('left', 0.5 * LENGTH), ('foot', 0.5 * WIDTH),
                             ('right', 0.5 * LENGTH),
                             ('head', 0.5 * WIDTH)):
        ball, way = frozenAt(cushion, along)
        ball = Ball('white', ball.x + 20.0 * way[0], ball.y + 20.0 * way[1])
        rises.add(CLEARANCE.leastRise(ball, *way, top, side))
      self.assertEqual(len(rises), 1, (top, side, rises))
    ball = Ball('white', 90.0, 400.0)
    mirror = Ball('white', WIDTH - 90.0, 400.0)
    angle = math.radians(25.0)
    one = CLEARANCE.leastRise(ball, math.cos(angle), math.sin(angle), 0.1,
                              0.35)
    other = CLEARANCE.leastRise(mirror, -math.cos(angle), math.sin(angle),
                                0.1, -0.35)
    self.assertGreater(one, 0.0)
    self.assertEqual(one, other)

  def test_along_the_cushion(self) -> None:
    """Frozen to the left cushion and struck up the table the stick
    lies beside the rail, level; English towards the cushion lays its
    butt against it, and it is lifted a little."""
    ball = Ball('white', REACH, 2000.0)
    for side in (0.0, 0.3, LIMIT):
      self.assertEqual(CLEARANCE.leastRise(ball, 0.0, 1.0, 0.0, side), 0.0)
    inside = CLEARANCE.leastRise(ball, 0.0, 1.0, 0.0, -LIMIT)
    self.assertGreater(inside, 0.0)
    self.assertLess(inside, 3.0)

  def test_out_of_the_corner(self) -> None:
    """Frozen in a corner and struck out along the diagonal the
    cushions lie further behind the ball than square off one: the butt
    is lifted, but less."""
    corner = Ball('white', REACH, REACH)
    diagonal = (math.sqrt(0.5), math.sqrt(0.5))
    square, way = frozenAt('foot', 700.0)
    for top in (0.3, 0.0, -0.3):
      out = CLEARANCE.leastRise(corner, *diagonal, top, 0.0)
      off = CLEARANCE.leastRise(square, *way, top, 0.0)
      self.assertGreater(out, 0.0)
      self.assertLess(out, off)

  def test_gap(self) -> None:
    """The gap is what a stick taken ball by ball along its length
    finds: over a rail's top exactly, and at any stance and rise where
    the stick is clear of the wood; one lying in it is told so, at
    least as deep as told."""
    ball = Ball('white', 0.5 * WIDTH, 800.0)
    #  Level at the top of what the chalk holds: the stick's middle
    #  line lies over the rail's top, and its butt end's radius decides,
    #  where it leaves the rail.
    high = RADIUS * (1.0 + LIMIT) - TABLE.top
    deep = math.sqrt(1.0 - LIMIT * LIMIT)
    leaves = PAST + ball.y - deep * RADIUS
    self.assertAlmostEqual(
      CLEARANCE.gapOf(ball, 0.0, 1.0, LIMIT, 0.0, 0.0),
      high - radiusAt(leaves), 3)
    rng = random.Random(4)
    clear, sunk = 0, 0
    for _ in range(40):
      cushion = rng.choice(('left', 'right', 'foot', 'head'))
      extent = LENGTH if cushion in ('left', 'right') else WIDTH
      ball, off = frozenAt(cushion, rng.uniform(REACH, extent - REACH))
      away = rng.choice((0.0, 3.0, 25.0, 120.0, 500.0))
      ball = Ball('white', ball.x + away * off[0], ball.y + away * off[1])
      angle = rng.uniform(0.0, 2.0 * math.pi)
      way = (math.cos(angle), math.sin(angle))
      share, about = rng.uniform(0.0, LIMIT), rng.uniform(0.0, 6.2832)
      top, side = share * math.sin(about), share * math.cos(about)
      rise = rng.choice((0.0, 1.0, 4.0, 12.0, 30.0, 60.0))
      told = CLEARANCE.gapOf(ball, *way, top, side, rise)
      found = gapByBalls(ball, way, top, side, rise)
      if found > 0.0:
        clear += 1
        self.assertAlmostEqual(told, found, 2,
                               (ball, way, top, side, rise))
      else:
        sunk += 1
        self.assertLess(told, 0.01, (ball, way, top, side, rise))
        self.assertGreaterEqual(told, found - 0.01,
                                (ball, way, top, side, rise))
    self.assertGreater(clear, 10)
    self.assertGreater(sunk, 5)

  def test_air_and_stick(self) -> None:
    """More air and a fuller stick lift the butt further, none and a
    thinner one less; the values are kept."""
    ball, way = frozenAt('foot', 700.0)
    usual = CLEARANCE.leastRise(ball, *way, 0.0, 0.0)
    self.assertEqual(CLEARANCE.air(), AIR)
    self.assertEqual(CLEARANCE.stick(), STICK)
    self.assertIs(CLEARANCE.table(), TABLE)
    airy = Clearance(TABLE, 5.0)
    self.assertEqual(airy.air(), 5.0)
    self.assertGreater(airy.leastRise(ball, *way, 0.0, 0.0), usual)
    self.assertLess(Clearance(TABLE, 0.0).leastRise(ball, *way, 0.0, 0.0),
                    usual)
    thin = Clearance(TABLE, AIR, ((0.0, 3.0), (1450.0, 6.0)))
    self.assertEqual(thin.stick(), ((0.0, 3.0), (1450.0, 6.0)))
    self.assertLess(thin.leastRise(ball, *way, 0.0, 0.0), usual)
    short = Clearance(TABLE, AIR, ((0.0, 6.5), (300.0, 8.0)))
    far = Ball('white', 0.5 * WIDTH, REACH + 400.0)
    self.assertEqual(short.leastRise(far, 0.0, 1.0, 0.0, 0.0), 0.0)
    self.assertGreater(CLEARANCE.leastRise(far, 0.0, 1.0, 0.0, 0.0), 0.0)

  def test_imagination(self) -> None:
    """The computer thinks its strokes out with its stick lifted as
    far as the cushion makes it, as the player's is."""
    cue = Cue()
    imagination = Imagination(Motion(), cue)
    ball, way = frozenAt('foot', 700.0)
    angle = math.atan2(way[1], way[0])
    rise = imagination.riseOf(ball, angle, 0.0, 0.3)
    self.assertEqual(rise, CLEARANCE.leastRise(ball, *way, 0.0, 0.3))
    self.assertGreater(rise, 20.0)
    self.assertEqual(imagination.riseOf(ball, angle, 3.0, 0.0),
                     CLEARANCE.leastRise(ball, *way, LIMIT, 0.0))
    other = Ball('red', 400.0, 2000.0)
    struck = imagination.struckOf((ball, other), 'white', angle, 2000.0,
                                  0.0, 0.3)
    self.assertEqual(struck[1], other)
    aim = (math.cos(angle), math.sin(angle))
    self.assertEqual(struck[0], cue.sent(ball, *aim, 2000.0, 0.0, 0.3,
                                         RADIUS, rise))
    self.assertNotEqual(struck[0], cue.sent(ball, *aim, 2000.0, 0.0, 0.3,
                                            RADIUS))

  def test_raises(self) -> None:
    """What is no stance, no stick and no rise raises."""
    ball = Ball('white', 500.0, 500.0)
    with self.assertRaises(ValueError):
      CLEARANCE.leastRise(ball, 0.0, 0.0, 0.0, 0.0)
    with self.assertRaises(ValueError):
      CLEARANCE.leastRise(ball, 0.0, 1.0, 0.9, 0.9)
    with self.assertRaises(ValueError):
      CLEARANCE.leastRise(Ball('white', 500.0, -20000.0), 0.0, 1.0, 0.0,
                          0.0)
    for rise in (-1.0, 90.5):
      with self.assertRaises(ValueError):
        CLEARANCE.clears(ball, 0.0, 1.0, 0.0, 0.0, rise)
      with self.assertRaises(ValueError):
        CLEARANCE.gapOf(ball, 0.0, 1.0, 0.0, 0.0, rise)
    with self.assertRaises(ValueError):
      Clearance(TABLE, -0.5)
    for stick in (((0.0, 6.0),), ((5.0, 6.0), (100.0, 7.0)),
                  ((0.0, 6.0), (100.0, 5.0)), ((0.0, 6.0), (0.0, 7.0)),
                  ((0.0, 0.0), (100.0, 5.0)),
                  ((0.0, 6.0), (100.0, 6.5), (200.0, 9.0))):
      with self.assertRaises(ValueError):
        Clearance(TABLE, AIR, stick)
