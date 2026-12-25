"""
TestFormation covers 'Formation', a three-cushion opening drawn from
nine spots as the Korean tours draw it: the nine spots where the tour
numbers them, the middle ones the head, middle and foot spots, the
first and third of the head string the FFB's own two; twenty-seven
formations, each as likely to be drawn; the balls laid by one, the
breaker's on the head string, the other player's across the middle,
red on the foot string, none touching another and never as the fixed
opening lays them; told by its numbers; the same for the same numbers,
also in another process; and what is no formation raising.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import pickle
import random

from worQt.gaming.billiards import CaromTable, Formation

from . import BilliardsTest

TABLE = CaromTable()
WIDTH, LENGTH, APART = TABLE.width, TABLE.length, TABLE.apart


class TestFormation(BilliardsTest):
  """
  TestFormation covers 'Formation': the opening drawn from nine spots.
  """

  def test_spots(self) -> None:
    """The nine spots lie three on the head string, three across the
    middle and three on the foot string, each three from the breaker's
    left to his right as he stands at the head."""
    self.assertEqual(Formation.spotOn(TABLE, 2), TABLE.headSpot())
    self.assertEqual(Formation.spotOn(TABLE, 5), TABLE.centreSpot())
    self.assertEqual(Formation.spotOn(TABLE, 8), TABLE.footSpot())
    self.assertEqual(Formation.spotOn(TABLE, 1), TABLE.spot(4))
    self.assertEqual(Formation.spotOn(TABLE, 3), TABLE.spot(5))
    for row, along in enumerate((0.75, 0.5, 0.25)):
      left, middle, right = (Formation.spotOn(TABLE, 3 * row + k)
                             for k in (1, 2, 3))
      self.assertEqual(left, (0.5 * WIDTH + APART, along * LENGTH))
      self.assertEqual(middle, (0.5 * WIDTH, along * LENGTH))
      self.assertEqual(right, (0.5 * WIDTH - APART, along * LENGTH))

  def test_every(self) -> None:
    """There are twenty-seven formations, one spot of each three, each
    told by its numbers."""
    every = Formation.every()
    self.assertEqual(len(every), 27)
    self.assertEqual(len(set(every)), 27)
    for formation in every:
      head, middle, foot = formation.numbers()
      self.assertIn(head, (1, 2, 3))
      self.assertIn(middle, (4, 5, 6))
      self.assertIn(foot, (7, 8, 9))
      self.assertEqual(formation.said(), '%d-%d-%d' % (head, middle, foot))
    self.assertEqual(Formation(3, 4, 8).said(), '3-4-8')
    self.assertEqual(Formation(3, 4, 8).numbers(), (3, 4, 8))

  def test_told(self) -> None:
    """The formation told where none is drawn is the one the user
    showed from a Korean broadcast: the breaker's ball on the head
    spot, the other player's across the middle on the breaker's left,
    the table's larger 'x', red on the foot spot; no three on a line."""
    told = Formation.told()
    self.assertEqual(told, Formation(2, 4, 8))
    white, yellow, red = told.ballsOn(TABLE, 'white')
    self.assertEqual((white.x, white.y), TABLE.headSpot())
    self.assertEqual((yellow.x, yellow.y),
                     (0.5 * WIDTH + APART, 0.5 * LENGTH))
    self.assertEqual((red.x, red.y), TABLE.footSpot())

  def test_drawn(self) -> None:
    """A draw is one of the twenty-seven, each as likely, and the same
    again from the same seed."""
    rng = random.Random(20261225)
    counts = {}
    for _ in range(5400):
      formation = Formation.drawn(rng)
      counts[formation] = counts.get(formation, 0) + 1
    self.assertEqual(set(counts), set(Formation.every()))
    self.assertGreater(min(counts.values()), 140)
    self.assertLess(max(counts.values()), 260)
    first = [Formation.drawn(random.Random(7)) for _ in range(3)]
    self.assertEqual(len(set(first)), 1)

  def test_balls(self) -> None:
    """A formation lays the breaker's ball on the head string, the
    other player's across the middle and red on the foot string, white,
    yellow and red in that order, each turned as an opening turns it;
    no ball touches another, and no formation is the fixed opening."""
    turned = {ball.name: ball.turn for ball in TABLE.opening()}
    for formation in Formation.every():
      head, middle, foot = formation.placesOn(TABLE)
      self.assertEqual((head, middle, foot), tuple(
        Formation.spotOn(TABLE, number)
        for number in formation.numbers()))
      for cue, other in (('white', 'yellow'), ('yellow', 'white')):
        balls = formation.ballsOn(TABLE, cue)
        self.assertEqual([ball.name for ball in balls],
                         ['white', 'yellow', 'red'])
        named = {ball.name: ball for ball in balls}
        self.assertEqual((named[cue].x, named[cue].y), head)
        self.assertEqual((named[other].x, named[other].y), middle)
        self.assertEqual((named['red'].x, named['red'].y), foot)
        for ball in balls:
          self.assertEqual(ball.turn, turned[ball.name])
          self.assertEqual((ball.vx, ball.vy, ball.wz), (0.0, 0.0, 0.0))
        for one in balls:
          for two in balls:
            if one.name < two.name:
              self.assertGreater(math.hypot(one.x - two.x, one.y - two.y),
                                 4.0 * TABLE.radius)
        for number in (4, 5):
          self.assertNotEqual(balls, TABLE.openingFor(cue, number))

  def test_same(self) -> None:
    """Formations of the same numbers are the same, here and in
    another process."""
    one, other = Formation(2, 6, 7), Formation(2, 6, 7)
    self.assertEqual(one, other)
    self.assertEqual(hash(one), hash(other))
    self.assertNotEqual(one, Formation(2, 6, 8))
    self.assertNotEqual(one, (2, 6, 7))
    self.assertEqual(repr(one), 'Formation(2, 6, 7)')
    self.assertEqual(pickle.loads(pickle.dumps(one)), one)

  def test_raises(self) -> None:
    """What is no formation, no spot and no breaker's ball raises."""
    for numbers in ((4, 4, 8), (1, 5, 6), (0, 5, 8), (1, 2, 3),
                    (3, 6, 10)):
      with self.assertRaises(ValueError):
        Formation(*numbers)
    for number in (0, 10, -1):
      with self.assertRaises(ValueError):
        Formation.spotOn(TABLE, number)
    with self.assertRaises(ValueError):
      Formation(1, 5, 8).ballsOn(TABLE, 'red')
