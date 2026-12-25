"""
TestStance covers 'Stance', the way the player first faces at the cue
ball as the view comes back to it: in three-cushion the nearest other
ball, whatever lies between; in keglebillard the nearest ball too while
no pin is in the way, also between two pins a ball just passes; the
nearest barred by a pin, the next nearest that is not; both barred, the
way past the pins nearest to the nearest ball's, the cue ball's strip
half a ball clear of every pin and touching that air at one, on the
side the ball lies to, and, exactly behind the cross, on the left, the
same mirrored for a cue ball above, below, left or right of the cross; a
pin not set up, a ball lying on its spot, is in no one's way; a ball in
a pocket is not faced, and with no other ball on the table there is no
way to face; a cue ball among the pins comes no nearer to a pin it has
less than the air to, and shut in by them faces the nearest ball; what
is not a ball of the table, a cue ball in a pocket, two balls in one
place and less than no air raise.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from worQt.gaming.billiards import PIN_AIR, Ball, CaromTable, KegleTable
from worQt.gaming.billiards import Stance

from . import BilliardsTest

TABLE = CaromTable()
KEGLE = KegleTable()
RADIUS = TABLE.radius
WIDTH, LENGTH = TABLE.width, TABLE.length
CAROM = Stance(TABLE)
KEGLER = Stance(TABLE, KEGLE)
SPOTS = KEGLE.pinSpots()
#  How near a pin's middle the middle of a ball passing it just clear
#  comes, and with the air a way past the pins keeps.
BODY = RADIUS + 0.5 * KEGLE.pinBody
CLEAR = BODY + PIN_AIR * 2.0 * RADIUS


def wayOf(start: Ball, end: Ball) -> tuple[float, float]:
  """The way from 'start' to 'end', of length one."""
  dx, dy = end.x - start.x, end.y - start.y
  size = math.hypot(dx, dy)
  return dx / size, dy / size


def nearestTo(own: Ball, way: tuple, spots: tuple) -> float:
  """How near the middle of a ball going from 'own' straight along
  'way', for ever, comes to the nearest of 'spots'."""
  out = math.inf
  for x, y in spots:
    along = max((x - own.x) * way[0] + (y - own.y) * way[1], 0.0)
    out = min(out, math.hypot(x - own.x - along * way[0],
                              y - own.y - along * way[1]))
  return out


def mirrored(balls: tuple, across: bool, along: bool) -> tuple:
  """'balls' mirrored in the table's long middle line, 'across', and in
  its short one, 'along'."""
  return tuple(Ball(ball.name, WIDTH - ball.x if across else ball.x,
                    LENGTH - ball.y if along else ball.y)
               for ball in balls)


class TestStance(BilliardsTest):
  """Tests for 'Stance'."""

  def assertWay(self, got: tuple, wanted: tuple) -> None:
    """Holds that the way 'got' is the way 'wanted'."""
    self.assertIsNotNone(got)
    self.assertAlmostEqual(got[0], wanted[0], 9)
    self.assertAlmostEqual(got[1], wanted[1], 9)

  def test_three_cushion(self) -> None:
    """Three-cushion has no pins: the player faces the nearest other
    ball, of length one, whichever ball he plays, also straight across
    where keglebillard's cross would stand."""
    white = Ball('white', 710.0, 600.0)
    yellow, red = Ball('yellow', 710.0, 2200.0), Ball('red', 300.0, 900.0)
    balls = (white, yellow, red)
    self.assertEqual(CAROM.pinsOf(balls), ())
    self.assertWay(CAROM.headingOf(balls, 'white'), wayOf(white, red))
    self.assertWay(CAROM.headingOf(balls, 'yellow'), wayOf(yellow, red))
    self.assertWay(CAROM.headingOf(balls, 'red'), wayOf(red, white))
    self.assertAlmostEqual(math.hypot(*CAROM.headingOf(balls, 'red')),
                           1.0, 12)
    through = (white, Ball('yellow', 710.0, 1700.0),
               Ball('red', 100.0, 2700.0))
    self.assertEqual(CAROM.headingOf(through, 'white'), (0.0, 1.0))
    self.assertFalse(CAROM.isBarred(through, 'white', 'yellow'))
    self.assertWay(CAROM.pastPins(through, 'white'), (0.0, 1.0))

  def test_open(self) -> None:
    """In keglebillard, no pin in the way, the player faces the nearest
    other ball; all five pins stand for the shot."""
    red, white = Ball('red', 300.0, 600.0), Ball('white', 300.0, 1500.0)
    yellow = Ball('yellow', 1100.0, 2500.0)
    balls = (white, yellow, red)
    self.assertEqual(KEGLER.pinsOf(balls), SPOTS)
    self.assertFalse(KEGLER.isBarred(balls, 'red', 'white'))
    self.assertEqual(KEGLER.headingOf(balls, 'red'), (0.0, 1.0))
    self.assertWay(KEGLER.headingOf(balls, 'yellow'), wayOf(yellow, white))

  def test_one_barred(self) -> None:
    """The nearest ball behind the cross, a pin in the way, the player
    faces the next nearest, which none bars; mirrored, the same."""
    red, white = Ball('red', 710.0, 600.0), Ball('white', 710.0, 2200.0)
    yellow = Ball('yellow', 150.0, 2400.0)
    for across, along in ((False, False), (True, False), (False, True),
                          (True, True)):
      balls = mirrored((white, yellow, red), across, along)
      named = {ball.name: ball for ball in balls}
      self.assertTrue(KEGLER.isBarred(balls, 'red', 'white'))
      self.assertFalse(KEGLER.isBarred(balls, 'red', 'yellow'))
      self.assertWay(KEGLER.headingOf(balls, 'red'),
                     wayOf(named['red'], named['yellow']))

  def test_between_two_pins(self) -> None:
    """A ball passes between two pins rightly set up with a hair to
    spare (the user): the way through the middle of the gap is open, a
    mm beside it a pin is in the way."""
    gap = 0.5 * (SPOTS[1][0] + SPOTS[0][0])
    yellow = Ball('yellow', 100.0, 300.0)
    for x, barred in ((gap, False), (gap - 1.0, True), (gap + 1.0, True)):
      red, white = Ball('red', x, 600.0), Ball('white', x, 2200.0)
      balls = (white, yellow, red)
      self.assertEqual(KEGLER.isBarred(balls, 'red', 'white'), barred)
    balls = (Ball('white', gap, 2200.0), Ball('yellow', gap, 2700.0),
             Ball('red', gap, 600.0))
    self.assertEqual(KEGLER.headingOf(balls, 'red'), (0.0, 1.0))

  def test_both_barred(self) -> None:
    """Both other balls behind the cross, the player faces past the
    pins: the cue ball's strip half a ball clear of every pin, touching
    that air at one, on the side of the cross the nearest ball lies
    to; mirrored across and along, the way mirrored."""
    red, white = Ball('red', 710.0, 600.0), Ball('white', 720.0, 2200.0)
    yellow = Ball('yellow', 760.0, 2300.0)
    first = None
    for across, along in ((False, False), (True, False), (False, True),
                          (True, True)):
      balls = mirrored((white, yellow, red), across, along)
      named = {ball.name: ball for ball in balls}
      own, near = named['red'], named['white']
      self.assertTrue(KEGLER.isBarred(balls, 'red', 'white'))
      self.assertTrue(KEGLER.isBarred(balls, 'red', 'yellow'))
      way = KEGLER.headingOf(balls, 'red')
      self.assertEqual(way, KEGLER.pastPins(balls, 'red'))
      self.assertAlmostEqual(math.hypot(*way), 1.0, 12)
      self.assertAlmostEqual(nearestTo(own, way, SPOTS), CLEAR, 6)
      straight = wayOf(own, near)
      side = straight[0] * way[1] - straight[1] * way[0]
      toBall = (near.x - 0.5 * WIDTH) * (-1.0 if along else 1.0)
      self.assertGreater(-side * toBall, 0.0)
      turn = math.degrees(math.acos(way[0] * straight[0]
                                    + way[1] * straight[1]))
      self.assertGreater(turn, 9.0)
      self.assertLess(turn, 11.0)
      if first is None:
        first = way
      self.assertWay(way, (-first[0] if across else first[0],
                           -first[1] if along else first[1]))

  def test_from_beside_the_cross(self) -> None:
    """From either side of the cross, both balls behind it, the way
    past the pins is the one nearest to the nearest ball's: below the
    cross's arm for a ball a little below the line, above for one a
    little above; and exactly behind the cross, the left one."""
    for across in (False, True):
      for low in (True, False):
        lift = -40.0 if low else 40.0
        balls = mirrored((Ball('white', 1300.0, 1420.0),
                          Ball('yellow', 1250.0, 1420.0 + lift),
                          Ball('red', 100.0, 1420.0)), across, False)
        named = {ball.name: ball for ball in balls}
        own = named['red']
        self.assertTrue(KEGLER.isBarred(balls, 'red', 'white'))
        self.assertTrue(KEGLER.isBarred(balls, 'red', 'yellow'))
        way = KEGLER.headingOf(balls, 'red')
        self.assertAlmostEqual(nearestTo(own, way, SPOTS), CLEAR, 6)
        self.assertEqual(way[1] < 0.0, low)
        self.assertEqual(way[0] < 0.0, across)
    behind = (Ball('white', 710.0, 2200.0), Ball('yellow', 710.0, 2400.0),
              Ball('red', 710.0, 600.0))
    way = KEGLER.headingOf(behind, 'red')
    self.assertAlmostEqual(nearestTo(behind[2], way, SPOTS), CLEAR, 6)
    self.assertLess(way[0], -0.1)
    self.assertGreater(way[1], 0.9)
    above = mirrored(behind, False, True)
    way = KEGLER.headingOf(above, 'red')
    self.assertGreater(way[0], 0.1)
    self.assertLess(way[1], -0.9)

  def test_air(self) -> None:
    """The air kept to the pins is half a ball's width unless given;
    with none, the way past the pins just clears the nearest pin's
    body; the more air, the wider the way round."""
    self.assertAlmostEqual(KEGLER.air(), PIN_AIR * 2.0 * RADIUS, 12)
    self.assertAlmostEqual(KEGLER.air(), RADIUS, 12)
    self.assertIs(KEGLER.table(), TABLE)
    self.assertIs(KEGLER.kegle(), KEGLE)
    self.assertIsNone(CAROM.kegle())
    balls = (Ball('white', 720.0, 2200.0), Ball('yellow', 760.0, 2300.0),
             Ball('red', 710.0, 600.0))
    turns = []
    for air in (0.0, 10.0, RADIUS, 100.0):
      way = Stance(TABLE, KEGLE, air).pastPins(balls, 'red')
      self.assertAlmostEqual(nearestTo(balls[2], way, SPOTS), BODY + air,
                             6)
      turns.append(way[0])
    self.assertEqual(turns, sorted(turns))
    self.assertGreater(turns[-1], turns[0] + 0.1)

  def test_pin_not_set_up(self) -> None:
    """A pin is not set up while a ball lies on its spot, and is then
    in no one's way: not the cue ball's own, lying on the spot, nor
    one whose way runs over a spot another ball lies by."""
    onSpot = (Ball('white', 1300.0, 1420.0), Ball('yellow', 200.0, 300.0),
              Ball('red', *SPOTS[2]))
    standing = KEGLER.pinsOf(onSpot)
    self.assertEqual(len(standing), 4)
    self.assertNotIn(SPOTS[2], standing)
    self.assertFalse(KEGLER.isBarred(onSpot, 'red', 'white'))
    self.assertEqual(KEGLER.headingOf(onSpot, 'red'), (1.0, 0.0))
    red, white = Ball('red', 628.0, 600.0), Ball('white', 628.0, 2200.0)
    away = (white, Ball('yellow', 100.0, 300.0), red)
    self.assertEqual(len(KEGLER.pinsOf(away)), 5)
    self.assertTrue(KEGLER.isBarred(away, 'red', 'white'))
    beside = Ball('yellow', SPOTS[1][0] - 40.0, SPOTS[1][1])
    by = (white, beside, red)
    self.assertNotIn(SPOTS[1], KEGLER.pinsOf(by))
    self.assertFalse(KEGLER.isBarred(by, 'red', 'white'))
    self.assertWay(KEGLER.headingOf(by, 'red'), wayOf(red, beside))

  def test_pocketed(self) -> None:
    """A ball in a pocket, kept far off the table, is no ball to face:
    the other is faced; with no other ball on the table there is no
    way to face, in either game."""
    red, white = Ball('red', 300.0, 600.0), Ball('white', 200.0, 2500.0)
    gone = Ball('yellow', *KEGLE.parkedAt(0, 1))
    balls = (white, gone, red)
    self.assertWay(KEGLER.headingOf(balls, 'red'), wayOf(red, white))
    self.assertWay(KEGLER.headingOf(balls, 'white'), wayOf(white, red))
    both = (Ball('white', *KEGLE.parkedAt(3, 0)), gone, red)
    self.assertIsNone(KEGLER.headingOf(both, 'red'))
    self.assertIsNone(KEGLER.pastPins(both, 'red'))
    self.assertIsNone(CAROM.headingOf((red,), 'red'))
    self.assertWay(CAROM.headingOf((white, red), 'red'), wayOf(red, white))

  def test_among_the_pins(self) -> None:
    """A cue ball lying nearer to a pin than the air goes no nearer to
    it: between three pins, both balls barred, it faces out of the
    cross, away from all three; shut in by four, on the middle spot,
    where no way is clear, it faces the nearest ball."""
    red = Ball('red', 669.0, 1379.0)
    balls = (Ball('white', 710.0, 2200.0), Ball('yellow', 1300.0, 1420.0),
             red)
    self.assertEqual(len(KEGLER.pinsOf(balls)), 5)
    self.assertTrue(KEGLER.isBarred(balls, 'red', 'white'))
    self.assertTrue(KEGLER.isBarred(balls, 'red', 'yellow'))
    way = KEGLER.headingOf(balls, 'red')
    self.assertWay(way, (-math.sqrt(0.5), -math.sqrt(0.5)))
    near = math.hypot(SPOTS[0][0] - red.x, SPOTS[0][1] - red.y)
    self.assertLess(near, CLEAR)
    self.assertAlmostEqual(nearestTo(red, way, SPOTS), near, 6)
    inside = Ball('red', *SPOTS[0])
    shut = (balls[0], balls[1], inside)
    self.assertEqual(len(KEGLER.pinsOf(shut)), 4)
    self.assertTrue(KEGLER.isBarred(shut, 'red', 'white'))
    self.assertTrue(KEGLER.isBarred(shut, 'red', 'yellow'))
    self.assertEqual(KEGLER.headingOf(shut, 'red'), (1.0, 0.0))

  def test_raises(self) -> None:
    """A cue ball that is no ball of the table, or lies in a pocket; a
    ball faced that is none, or the cue ball itself; two balls in one
    place; and less than no air: each raises."""
    red, white = Ball('red', 300.0, 600.0), Ball('white', 1000.0, 2500.0)
    gone = Ball('yellow', *KEGLE.parkedAt(0, 1))
    balls = (white, gone, red)
    with self.assertRaises(ValueError):
      KEGLER.headingOf(balls, 'blue')
    with self.assertRaises(ValueError):
      KEGLER.headingOf(balls, 'yellow')
    with self.assertRaises(ValueError):
      KEGLER.pastPins(balls, 'yellow')
    with self.assertRaises(ValueError):
      KEGLER.isBarred(balls, 'red', 'blue')
    with self.assertRaises(ValueError):
      KEGLER.isBarred(balls, 'red', 'red')
    with self.assertRaises(ValueError):
      CAROM.headingOf((white, Ball('red', white.x, white.y)), 'white')
    with self.assertRaises(ValueError):
      Stance(TABLE, KEGLE, -1.0)
