"""
TestItinerary covers the 'Itinerary', without Qt: what the cue ball met,
read from a shot's touches. A kiss is the ball it hit first met again,
before the other ball, a cushion having been touched by either of the two
in between: by the cue ball or by the ball it hit, whichever way round the
touch names them. Met again with no cushion between it is the same hit,
as a ball struck full and followed through; a cushion touched before the
first hit, or by the third ball, makes no kiss of it; nor is one what
comes after the other ball is met. The cushions counted are the cue
ball's own after its first hit. On the engine a ball played square off
the ball before it, which comes straight back at it off the cushion,
kisses, and its referee's call may still be a point: the two are apart.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from worQt.gaming.billiards import Ball, CaromTable, Cue, Imagination
from worQt.gaming.billiards import Itinerary, Motion, Touch

from . import BilliardsTest

TABLE = CaromTable()
#  The touches the cases are laid out of.
HIT = Touch('ball', 'white', 'yellow')
BACK = Touch('ball', 'yellow', 'white')
CAROM = Touch('ball', 'red', 'white')
MINE = Touch('cushion', 'white', 'left')
ITS = Touch('cushion', 'yellow', 'head')
THIRD = Touch('cushion', 'red', 'foot')
OTHERS = Touch('ball', 'yellow', 'red')


class TestItinerary(BilliardsTest):
  """Tests for what the cue ball met on its way."""

  __time_out__ = 60.0

  def test_kisses(self) -> None:
    """The first ball met again after a cushion of either is a kiss,
    until the other ball is met; without one it is the same hit."""
    for touches, kissed in (
        ((HIT, MINE, BACK), True), ((HIT, ITS, HIT), True),
        ((HIT, OTHERS, ITS, BACK, MINE, CAROM), True),
        ((HIT, MINE, MINE, MINE, CAROM), False),
        ((HIT, BACK, MINE, CAROM), False),
        ((HIT, BACK, ITS, BACK), True),
        ((MINE, HIT, BACK), False), ((HIT, THIRD, BACK), False),
        ((HIT, MINE, CAROM, MINE, BACK), False),
        ((HIT, CAROM, ITS, BACK), False), ((HIT, OTHERS, BACK), False),
        ((MINE, MINE), False), ((), False)):
      self.assertIs(Itinerary(touches, 'white').kissed, kissed, touches)

  def test_the_way(self) -> None:
    """The ball met first is told by name, whichever it is, none empty;
    and only the cue ball's cushions after it are counted."""
    way = Itinerary((MINE, HIT, MINE, ITS, THIRD, MINE, CAROM, MINE),
                    'white')
    self.assertEqual((way.first, way.cushions), ('yellow', 3))
    way = Itinerary((MINE, CAROM, MINE, HIT), 'white')
    self.assertEqual((way.first, way.cushions), ('red', 1))
    way = Itinerary((MINE, MINE, OTHERS), 'white')
    self.assertEqual((way.first, way.cushions, way.kissed), ('', 0, False))

  def test_on_the_engine(self) -> None:
    """A ball struck full, stopped where it hit, is kissed by the other
    coming straight back off the cushion; cut thin, it is not."""
    balls = (Ball('white', 710.0, 1500.0), Ball('yellow', 710.0, 2300.0),
             Ball('red', 200.0, 300.0))
    imagination = Imagination(Motion(), Cue())
    angle = 0.5 * math.pi
    thin = angle + math.asin(1.8 * TABLE.radius / 800.0)
    ways = [Itinerary(touches, 'white') for _, touches, _ in
            imagination.caroms(balls, 'white', (
              (angle, 3000.0, -0.3, 0.0), (thin, 3000.0, 0.42, 0.0)),
                               False)]
    self.assertEqual([way.first for way in ways], ['yellow', 'yellow'])
    self.assertEqual([way.kissed for way in ways], [True, False])
