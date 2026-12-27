"""
TestCaromTable covers 'CaromTable', the shape of a three-cushion table:
a match table's sizes; the foot, head and centre spots on the long
middle line; the balls as a game opens, red on the foot spot, yellow on
the head spot, white on the head string 182.5 mm beside it, each turned
its own way; the FFB's spots, 4 on the breaker's left as he faces the
foot from the head, 5 on his right, the lag on the head string 200 mm
from the long cushions; turns as unit quaternions; the diamonds, seven
a long rail, three a short one, at even steps, 90 mm out from the noses
as the FFB has it; and the balls concerned put back on their spots
(article 2.2.07-E), the cue ball on 3, red on 1, the other on 2, lifted
before any is put down, so only a ball that stays takes a spot, and the
order they are named in changes nothing; a ball whose spot and the
taker's own are both taken goes on the first free spot; and a name
that is not one of the three balls lying on the table is refused.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import itertools
import math
import random

from worQt.gaming.billiards import STILL, Ball, CaromTable, turnOf

from . import BilliardsTest


def spotsOf(table: CaromTable, balls: tuple) -> dict:
  """The spot each of 'balls' lies on, by its name, nought for a ball on
  none."""
  out = {}
  for ball in balls:
    out[ball.name] = next((k for k in (1, 2, 3, 4, 5)
                           if table.spot(k) == (ball.x, ball.y)), 0)
  return out


class TestCaromTable(BilliardsTest):
  """Tests for 'CaromTable'."""

  def test_match_table(self) -> None:
    """A match table: 2840 by 1420 mm between the noses, balls 61.5 mm
    across, the noses 37 mm above the cloth."""
    table = CaromTable()
    self.assertEqual((table.length, table.width), (2840.0, 1420.0))
    self.assertAlmostEqual(2.0 * table.radius, 61.5, 12)
    self.assertEqual(table.nose, 37.0)
    self.assertEqual(table.length, 2.0 * table.width)

  def test_spots(self) -> None:
    """The spots lie on the long middle line: the foot spot a quarter
    of the length from the foot cushion, the head spot as far from the
    head cushion, the centre spot half way."""
    table = CaromTable()
    self.assertEqual(table.footSpot(), (710.0, 710.0))
    self.assertEqual(table.headSpot(), (710.0, 2130.0))
    self.assertEqual(table.centreSpot(), (710.0, 1420.0))
    small = CaromTable(2000.0, 1000.0)
    self.assertEqual(small.footSpot(), (500.0, 500.0))
    self.assertEqual(small.headSpot(), (500.0, 1500.0))

  def test_opening(self) -> None:
    """As a game opens, red lies on the foot spot, yellow on the head
    spot, white on the head string 182.5 mm beside it; all on the
    cloth, none touching another."""
    table = CaromTable()
    white, yellow, red = table.opening()
    self.assertEqual([ball.name for ball in (white, yellow, red)],
                     ['white', 'yellow', 'red'])
    self.assertIsInstance(white, Ball)
    self.assertEqual((red.x, red.y), table.footSpot())
    self.assertEqual((yellow.x, yellow.y), table.headSpot())
    self.assertEqual(white.y, yellow.y)
    self.assertAlmostEqual(white.x - yellow.x, 182.5, 12)
    for ball in (white, yellow, red):
      self.assertGreater(ball.x, table.radius)
      self.assertLess(ball.x, table.width - table.radius)
      self.assertGreater(ball.y, table.radius)
      self.assertLess(ball.y, table.length - table.radius)
    self.assertGreater(white.x - yellow.x, 2.0 * table.radius)

  def test_ffb_spots(self) -> None:
    """The FFB's spots (article 1.3.01) on a 3.10 m table: 1 and 3 71 cm
    from the short cushions, 2 in the middle; 4 and 5 on the head string
    18.25 cm either side of 3, 4 on the left of the breaker standing at
    the head facing the foot, the table's larger 'x', 5 on his right.
    Breaking from spot 5, the cue ball lies there, the others as from
    4. In the lag, white and yellow lie on the head string 20 cm from
    the long cushions, red on spot 1 (article 2.1.01)."""
    table = CaromTable()
    self.assertEqual(table.spot(1), (710.0, 710.0))
    self.assertEqual(table.spot(2), (710.0, 1420.0))
    self.assertEqual(table.spot(3), (710.0, 2840.0 - 710.0))
    self.assertEqual(table.spot(4), (710.0 + 182.5, 2130.0))
    self.assertEqual(table.spot(5), (710.0 - 182.5, 2130.0))
    breakerFacing = (0.0, -1.0)
    left = (-breakerFacing[1], breakerFacing[0])
    four, five = table.spot(4), table.spot(5)
    self.assertGreater((four[0] - 710.0) * left[0], 0.0)
    self.assertLess((five[0] - 710.0) * left[0], 0.0)
    white, yellow, red = table.openingFor('white', 5)
    self.assertEqual((white.x, white.y), table.spot(5))
    self.assertEqual((yellow.x, yellow.y), table.spot(3))
    self.assertEqual((red.x, red.y), table.spot(1))
    white, yellow, red = table.openingFor('yellow', 4)
    self.assertEqual((yellow.x, yellow.y), table.spot(4))
    self.assertEqual((white.x, white.y), table.spot(3))
    white, yellow, red = table.lagPosition()
    self.assertEqual({white.x, yellow.x}, {200.0, 1220.0})
    self.assertEqual((white.y, yellow.y), (2130.0, 2130.0))
    self.assertEqual((red.x, red.y), table.spot(1))

  def test_turns(self) -> None:
    """A ball lies still unless turned; 'turnOf' is the unit quaternion
    of a turn about an axis; the opening's balls lie each turned its own
    way."""
    self.assertEqual(Ball('white', 1.0, 2.0).turn, STILL)
    self.assertEqual(turnOf(0.0, 0.0, 0.0, 1.0), STILL)
    w, x, y, z = turnOf(90.0, 0.0, 0.0, 2.0)
    self.assertAlmostEqual(w, math.sqrt(0.5), 12)
    self.assertAlmostEqual(z, math.sqrt(0.5), 12)
    self.assertEqual((x, y), (0.0, 0.0))
    turns = [ball.turn for ball in CaromTable().opening()]
    for turn in turns:
      self.assertAlmostEqual(sum(part * part for part in turn), 1.0, 12)
      self.assertNotEqual(turn, STILL)
    self.assertEqual(len(set(turns)), 3)

  def test_diamonds(self) -> None:
    """Seven diamonds on each long rail at every eighth of the length,
    three on each short rail at every quarter of the width, their
    middles 90 mm out from the noses (article 1.1.03), on the wood."""
    table = CaromTable()
    diamonds = table.diamonds()
    self.assertEqual(len(diamonds), 20)
    out = table.diamondOut
    self.assertEqual(out, 90.0)
    self.assertGreater(out, table.cushion)
    self.assertLess(out, table.cushion + table.rail)
    left = sorted(y for x, y in diamonds if x == -out)
    right = sorted(y for x, y in diamonds if x == table.width + out)
    foot = sorted(x for x, y in diamonds if y == -out)
    head = sorted(x for x, y in diamonds if y == table.length + out)
    along = [355.0 * k for k in range(1, 8)]
    across = [355.0 * k for k in range(1, 4)]
    for found, wanted in ((left, along), (right, along),
                          (foot, across), (head, across)):
      self.assertEqual(len(found), len(wanted))
      for got, expected in zip(found, wanted):
        self.assertAlmostEqual(got, expected, 9)

  def test_respotted(self) -> None:
    """The balls concerned go back on their spots (article 2.2.07-E):
    the cue ball on 3, red on 1, the other on 2, each still and turned
    as it was, the others untouched. A ball concerned still lying on a
    spot does not take it, being lifted too: the cue ball frozen to the
    yellow on spot 3, or to the red lying over it, goes on spot 3
    whichever is named first. Only a ball that stays takes a spot, and
    sends the ball wanting it to its own."""
    table = CaromTable()
    reach = 2.0 * table.radius
    x, y = table.spot(3)
    turn = turnOf(33.0, 1.0, 0.0, 2.0)
    red = Ball('red', 300.0, 300.0, turn, 5.0, 6.0, 7.0, 8.0, 9.0, True)
    white = Ball('white', x + reach + 0.05, y, turn, 1.0, 2.0, 3.0, 4.0,
                 5.0, True)
    onHead = (white, Ball('yellow', x, y), red)
    for names in (('white', 'yellow'), ('yellow', 'white')):
      after = table.respotted(onHead, 'white', names)
      self.assertEqual(spotsOf(table, after),
                       {'white': 3, 'yellow': 2, 'red': 0}, names)
      self.assertEqual([ball.name for ball in after],
                       ['white', 'yellow', 'red'])
      self.assertIs(after[2], red)
      self.assertEqual(after[0], Ball('white', x, y, turn))
    after = table.respotted(onHead, 'yellow', ('yellow', 'white'))
    self.assertEqual(spotsOf(table, after),
                     {'white': 2, 'yellow': 3, 'red': 0})
    nearHead = (Ball('white', x - 20.0, y + 5.0 + reach),
                Ball('yellow', 300.0, 500.0),
                Ball('red', x - 20.0, y + 5.0))
    overHead = (Ball('white', x + 25.0, y), Ball('yellow', 300.0, 500.0),
                Ball('red', x + 25.0 + reach, y))
    apart = (Ball('white', 400.0, 1000.0), Ball('yellow', 300.0, 500.0),
             Ball('red', 400.0 + reach, 1000.0))
    for balls in (nearHead, overHead, apart):
      for names in (('white', 'red'), ('red', 'white')):
        after = table.respotted(balls, 'white', names)
        self.assertEqual(spotsOf(table, after),
                         {'white': 3, 'yellow': 0, 'red': 1}, names)
        self.assertIs(after[1], balls[1])
    stays = (apart[0], Ball('yellow', x, y), apart[2])
    for names in (('white', 'red'), ('red', 'white')):
      after = table.respotted(stays, 'white', names)
      self.assertEqual(spotsOf(table, after),
                       {'white': 2, 'yellow': 3, 'red': 1}, names)
      self.assertIs(after[1], stays[1])
    alone = table.respotted(stays, 'white', ('white',))
    self.assertEqual(spotsOf(table, alone)['white'], 2)
    self.assertIs(alone[2], stays[2])

  def test_respotted_red_struck(self) -> None:
    """Red struck, as a sandbox lets a player, any ball is put back too:
    red on its own spot, white on the cue ball's, yellow on the middle
    one, and none is lost."""
    table = CaromTable()
    off = tuple(Ball(name, -20000.0, -20000.0 - 100.0 * k) for k, name
                in enumerate(('white', 'yellow', 'red')))
    lying = table.laid({'white': (300.0, 300.0), 'yellow': (500.0, 900.0),
                        'red': (900.0, 1700.0)})
    for k, (name, number) in enumerate((('white', 3), ('yellow', 2),
                                        ('red', 1))):
      balls = (*lying[:k], off[k], *lying[k + 1:])
      after = table.respotted(balls, 'red', (name,))
      self.assertEqual((after[k].x, after[k].y), table.spot(number))
      self.assertEqual([one for one in after if one.name != name],
                       [one for one in lying if one.name != name])

  def test_respotted_strangers(self) -> None:
    """Only the three balls, lying on the table, are put back: a name
    that is no ball at all, a fourth ball that does lie there, and one
    of the three that does not, are each refused loudly, alone or named
    beside a ball that may be put back."""
    table = CaromTable()
    x, y = table.spot(3)
    balls = (Ball('white', 400.0, 1000.0), Ball('yellow', x, y),
             Ball('red', 500.0, 1000.0))
    fourth = balls + (Ball('blue', 300.0, 2000.0),)
    for lying, names in ((balls, ('blue',)), (balls, ('white', 'blue')),
                         (fourth, ('blue',)), (fourth, ('red', 'blue')),
                         (balls[:2], ('red',)),
                         (balls[:2], ('white', 'red'))):
      with self.assertRaises(ValueError):
        table.respotted(lying, 'white', names)

  def test_respotted_first_free(self) -> None:
    """A ball whose spot is taken by a ball that stays, the taker's own
    spot taken by the other that stays, goes on the first free spot: 1,
    else 2, else 3. A ball within a ball's width of a spot takes it."""
    table = CaromTable()
    for cue, name, lies, free in (
        ('white', 'white', {'yellow': 3, 'red': 2}, 1),
        ('white', 'white', {'red': 3, 'yellow': 1}, 2),
        ('white', 'yellow', {'red': 2, 'white': 1}, 3),
        ('yellow', 'red', {'yellow': 1, 'white': 3}, 2)):
      for off in (0.0, 25.0):
        balls = [Ball(name, 300.0, 300.0)]
        for other, number in lies.items():
          x, y = table.spot(number)
          balls.append(Ball(other, x + off, y - off))
        after = table.respotted(tuple(balls), cue, (name,))
        self.assertEqual(spotsOf(table, after)[name], free,
                         (cue, name, lies, off))
        self.assertEqual(after[1:], tuple(balls[1:]))

  def test_respotted_any_order(self) -> None:
    """Over many layouts with balls lying by the spots, the balls
    concerned come back the same in whatever order they are named, no
    ball lying on another; and with no ball that stays by a spot, each
    lies on its own."""
    table = CaromTable()
    reach = 2.0 * table.radius
    dice = random.Random(2207)
    for _ in range(2000):
      balls = []
      while len(balls) < 3:
        if dice.random() < 0.6:
          x, y = table.spot(dice.choice((1, 2, 3)))
          x += dice.uniform(-1.5 * reach, 1.5 * reach)
          y += dice.uniform(-1.5 * reach, 1.5 * reach)
        else:
          x = dice.uniform(table.radius, table.width - table.radius)
          y = dice.uniform(table.radius, table.length - table.radius)
        if all(math.hypot(x - ball.x, y - ball.y) >= reach
               for ball in balls):
          balls.append(Ball(('white', 'yellow', 'red')[len(balls)], x, y))
      balls = tuple(balls)
      cue = dice.choice(('white', 'yellow'))
      other = 'yellow' if cue == 'white' else 'white'
      names = dice.sample(('white', 'yellow', 'red'), dice.choice((1, 2, 3)))
      results = {table.respotted(balls, cue, order)
                 for order in itertools.permutations(names)}
      self.assertEqual(len(results), 1, (balls, cue, names))
      after = next(iter(results))
      for first, second in itertools.combinations(after, 2):
        self.assertGreaterEqual(
          math.hypot(first.x - second.x, first.y - second.y),
          reach - 1e-9, (balls, cue, names))
      staying = [ball for ball in balls if ball.name not in names]
      clear = all(math.hypot(ball.x - table.spot(k)[0],
                             ball.y - table.spot(k)[1]) >= reach
                  for ball in staying for k in (1, 2, 3))
      if clear:
        own = {cue: 3, 'red': 1, other: 2}
        found = spotsOf(table, after)
        for name in names:
          self.assertEqual(found[name], own[name], (balls, cue, names))
