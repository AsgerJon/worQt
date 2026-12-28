"""
TestRouteChoice covers the way the opponent takes to his chair past the
player's eye, 'RouteChoice', and the walks it chooses among, 'WalkRoute' by
a 'WayRound': the shortest where the eye is not in the way; round the table
by the other side; wide of a place, all of it without a jump, clear of the
tables; and over drawn strokes and cameras he is far seldomer before the
eye or near it than by the shortest way, and never comes through it where
he need not.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random

from worQt.gaming.billiards._person import STANDING, TableGeometry
from worQt.gaming.billiards._person._route_choice import RouteChoice
from worQt.gaming.billiards._person._seated_figure import SeatedFigure
from worQt.gaming.billiards._person._vantage import hidden
from worQt.gaming.billiards._person._walk_route import WalkRoute
from worQt.gaming.billiards._person._way_round import WayRound

from . import BilliardsTest

FRAME = 1.0 / 60.0
FAR = 2600.0, 850.0, 3900.0  # a corner of the carom table's room


class TestRouteChoice(BilliardsTest):
  """Tests for 'RouteChoice', and 'WalkRoute' by a 'WayRound'."""

  def walkOf(self, geometry: TableGeometry, start: tuple,
             round_: WayRound = None) -> WalkRoute:
    """The walk from 'start' to before the chair, begun at once."""
    there, yaw = SeatedFigure(geometry).before()
    return WalkRoute(geometry, start, 0.0, there, yaw, 0.0, True, 1150.0,
                     0.6, 1.8, round_)

  def test_way_round(self) -> None:
    """By a 'WayRound' he goes round the table by the other side, or out of
    his way by as much as it says, begins and ends where he did, and never
    jumps."""
    geometry = TableGeometry('carom')
    start = -1300.0, -1900.0
    plain = self.walkOf(geometry, start)
    other = self.walkOf(geometry, start, WayRound(True))
    self.assertGreater(other.long, plain.long + 3000.0)
    self.assertTrue(any(other.placeAt(FRAME * k)[0] > geometry.outerX
                        for k in range(900)))
    bowed = self.walkOf(geometry, start,
                        WayRound(False, 0.5, 0.3, 0.3, (-500.0, 0.0)))
    self.assertGreater(bowed.long, plain.long)
    (x, z), (aside, along) = plain._at(0.5), bowed._at(0.5)
    self.assertAlmostEqual(aside, x - 500.0, delta=1.0)
    self.assertAlmostEqual(along, z, delta=1.0)
    for walk in (other, bowed):
      self.assertLess(math.dist(walk.placeAt(0.0), start), 1.0)
      self.assertLess(math.dist(walk.placeAt(math.inf),
                                plain.placeAt(math.inf)), 1.0)
      for k in range(round(walk.ends / FRAME) + 60):
        one, last = (walk.placeAt(FRAME * (k + step)) for step in (0, 1))
        self.assertLess(math.dist(one, last), 1500.0 * FRAME)
        self.assertGreater(geometry.outOf(*one), 230.0)
        turned = walk.yawAt(FRAME * (k + 1)) - walk.yawAt(FRAME * k)
        self.assertLess(abs(turned), math.radians(12.0))

  def test_shortest(self) -> None:
    """With the player's eye far off he goes the shortest way."""
    geometry = TableGeometry('carom')
    choice = RouteChoice(geometry, lambda seconds: FAR)

    def made(round_: WayRound = None) -> WalkRoute:
      """The walk by 'round_'."""
      return self.walkOf(geometry, (-1300.0, -1900.0), round_)

    walk, plain = choice.best(made), made()
    self.assertEqual((walk.begins, walk.ends, walk.long),
                     (plain.begins, plain.ends, plain.long))

  def test_out_of_the_way(self) -> None:
    """The player's camera behind a drawn ball, from anywhere round either
    table: by the way chosen he is before the eye or near it for less than
    two thirds of the time he would be; and through it, within half a
    metre, only if he begins or ends there."""
    rng, before, after = random.Random(7), 0, 0
    for number in range(80):
      geometry = TableGeometry(('carom', 'kegler')[number % 2])
      turn = rng.uniform(-math.pi, math.pi)
      ball = rng.uniform(-650.0, 650.0), rng.uniform(-1350.0, 1350.0)
      eye = (ball[0] + 1826.0 * math.sin(turn), 554.0,
             ball[1] + 1826.0 * math.cos(turn))
      side = rng.uniform(-math.pi, math.pi)
      start = (1580.0 * max(min(1.6 * math.sin(side), 1.0), -1.0),
               2290.0 * max(min(1.6 * math.cos(side), 1.0), -1.0))

      def made(round_: WayRound = None) -> WalkRoute:
        """The walk by 'round_'."""
        return self.walkOf(geometry, start, round_)

      def inWay(walk: WalkRoute) -> tuple[int, float]:
        """In how many frames he is in the eye's way, and how near it he
        comes."""
        places = [walk.placeAt(3.0 * FRAME * k)
                  for k in range(round(walk.ends / FRAME / 3.0) + 1)]
        return (sum(hidden(geometry, eye, place, STANDING)
                    for place in places),
                min(math.dist((eye[0], eye[2]), place) for place in places))

      walk = RouteChoice(geometry, lambda seconds: eye).best(made)
      (was, _), (is_, near) = inWay(made()), inWay(walk)
      before, after = before + was, after + is_
      ends = min(math.dist((eye[0], eye[2]), walk.placeAt(when))
                 for when in (0.0, math.inf))
      if ends > 900.0:
        self.assertGreater(near, 500.0, (number, start, eye))
    self.assertGreater(before, 400)
    self.assertLess(after, 0.67 * before)
