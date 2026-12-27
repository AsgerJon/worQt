"""
TestStanceLibrary covers 'StanceLibrary', what the computer opponent
knows of its stick, held to the plain 'Cue' and 'Clearance', the
reference, to the last digit: the cue's blow at over a hundred points,
all over the face of the ball, by the game's own cue and by another;
the stick's least rise at hundreds of stances, balls frozen to a
cushion, in a corner and in the open among them, on the match table and
by a stick keeping more air; a ball struck, one stroke at a time and
many in one go alike; what is asked again is not reckoned again, and
what is kept stays within bounds; one library is shared by all who ask
with the same cue and table; and what no stick reaches, a ball in a
pocket, a point off the ball and a cue no stroke can be followed with
raise as they do there.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random

from worQt.gaming.billiards import Ball, CaromTable, Clearance, Cue
from worQt.gaming.billiards import KegleTable, Motion, StanceLibrary
from worQt.gaming.billiards import _cue, _stance_library

from . import BilliardsTest

TABLE = CaromTable()
CUE = Cue()
REACH = Motion().reach()


def pointsDrawn(count: int, seed: int) -> list:
  """'count' points of the ball's face, (top, side), up to 0.8 of the
  radius off its middle, some of them on its middle lines."""
  rng = random.Random(seed)
  points = [(0.0, 0.0), (0.42, 0.0), (0.6, 0.0), (-0.6, 0.0), (0.0, 0.6),
            (0.0, -0.3)]
  while len(points) < count:
    off, turn = rng.uniform(0.0, 0.8), rng.uniform(0.0, 2.0 * math.pi)
    points.append((off * math.sin(turn), off * math.cos(turn)))
  return points


def stancesDrawn(count: int, seed: int) -> list:
  """'count' stances, each a ball and the way it is aimed, (aimX,
  aimY), with the point struck: a third of the balls frozen to a
  cushion, a few in a corner, the others anywhere."""
  rng, out = random.Random(seed), []
  for index in range(count):
    x = rng.uniform(REACH, TABLE.width - REACH)
    y = rng.uniform(REACH, TABLE.length - REACH)
    if index % 3 == 0:
      x = REACH if index % 2 else TABLE.width - REACH
    if index % 10 == 0:
      y = REACH if index % 4 else TABLE.length - REACH
    angle = rng.uniform(-math.pi, math.pi)
    way = (math.cos(angle), math.sin(angle))
    if index % 7 == 0:
      way = rng.choice(((1.0, 0.0), (0.0, -1.0), (-2.0, 0.0), (0.0, 3.0)))
    out.append((Ball('white', x, y),
                (*way, *CUE.hitOf(rng.uniform(-0.5, 0.6),
                                  rng.uniform(-0.6, 0.6)))))
  return out


class TestStanceLibrary(BilliardsTest):
  """Tests for 'StanceLibrary'."""

  #  Its kernels may have to be compiled first.
  __time_out__ = 180.0

  def test_blows(self) -> None:
    """The blow at every point is the plain cue's, to the last digit:
    of the game's cue, and of a heavier, duller one with a thicker end
    and less grip, followed more coarsely; a point past where the chalk
    holds is drawn in first."""
    dull = Cue(540.0, 205.0, 14.0, 0.6, 0.0013, 0.55, 2e-6)
    for cue, count in ((CUE, 130), (dull, 30)):
      library = StanceLibrary(cue, Clearance(TABLE))
      points = pointsDrawn(count, 5)
      for point, blow in zip(points, library.blowsOf(points)):
        self.assertEqual(blow, _cue._contactOf(cue, *cue.hitOf(*point)),
                         point)

  def test_rises(self) -> None:
    """The least rise at every stance is the plain search's, to the
    last digit, the stick keeping its own air or a finger's width of
    it."""
    for air in (None, 12.0):
      clearance = Clearance(TABLE, air)
      library = StanceLibrary(CUE, clearance)
      lifted = 0
      for ball, stance in stancesDrawn(240, 8):
        wanted = clearance.leastRise(ball, *stance)
        self.assertEqual(library.risesOf(ball, [stance]), [wanted],
                         (ball, stance))
        lifted += 1 if wanted > 5.0 else 0
      self.assertGreater(lifted, 20)

  def test_sent(self) -> None:
    """A ball struck is the ball the plain cue sends off with the stick
    lifted as far as the plain search says, to the last digit; and one
    stroke at a time or a hundred in one go, more than a launch holds,
    are the same."""
    clearance, rng = Clearance(TABLE), random.Random(9)
    for ball in (Ball('white', REACH, 900.0), Ball('red', 700.0, 1500.0)):
      strokes = [(rng.uniform(-math.pi, math.pi),
                  rng.uniform(300.0, 7000.0), *point)
                 for point in pointsDrawn(100, 10)]
      wanted = []
      for angle, speed, top, side in strokes:
        aim = (math.cos(angle), math.sin(angle))
        rise = clearance.leastRise(ball, *aim, *CUE.hitOf(top, side))
        wanted.append(CUE.sent(ball, *aim, speed, top, side, TABLE.radius,
                               rise))
      many = StanceLibrary(CUE, clearance).sent(ball, strokes)
      self.assertEqual(many, wanted)
      single = StanceLibrary(CUE, clearance)
      self.assertEqual([single.sent(ball, [stroke])[0]
                        for stroke in strokes], wanted)
    self.assertEqual(single.sent(ball, []), [])

  def test_kept(self) -> None:
    """What was asked before is told again without being reckoned; no
    more than so many are kept, the oldest let go, and one let go is
    reckoned anew, the same."""
    self.addCleanup(setattr, _stance_library, '_KEPT',
                    _stance_library._KEPT)
    self.addCleanup(setattr, _stance_library, '_launched',
                    _stance_library._launched)
    launched, asked = _stance_library._launched, []

    def counted(launch: tuple, some: list) -> list:
      """'_launched', what it is asked kept."""
      asked.extend(some)
      return launched(launch, some)

    _stance_library._launched = counted
    _stance_library._KEPT = 5
    library = StanceLibrary(CUE, Clearance(TABLE))
    points = pointsDrawn(9, 3)
    first = library.blowsOf(points + points)
    self.assertEqual(asked, points)
    self.assertEqual(first[:9], first[9:])
    self.assertEqual(library.blowsOf(points[4:]), first[4:9])
    self.assertEqual(asked, points)
    self.assertEqual(library.blowsOf(points[:1]), first[:1])
    self.assertEqual(asked, points + points[:1])

  def test_shared(self) -> None:
    """Whoever asks with the same cue and the same woodwork, air and
    stick shares one library; another cue or more air has its own."""
    one = StanceLibrary.shared(CUE, Clearance(TABLE))
    self.assertIs(one, StanceLibrary.shared(Cue(), Clearance(CaromTable())))
    self.assertIsNot(one, StanceLibrary.shared(CUE, Clearance(TABLE, 3.0)))
    self.assertIsNot(one, StanceLibrary.shared(Cue(500.0),
                                               Clearance(TABLE)))

  def test_refused(self) -> None:
    """What the plain ones refuse is refused, as they refuse it: a
    point no stick reaches, the cushion in its place, though asked
    among stances that are well; a ball in a pocket; an aim of no
    length; a point off the ball; and a cue no stroke can be followed
    with."""
    clearance = Clearance(TABLE)
    library = StanceLibrary(CUE, clearance)
    well = (1.0, 0.0, 0.3, 0.0)
    sunk, low = Ball('white', 20.0, 900.0), (1.0, 0.0, -0.9, 0.0)
    with self.assertRaises(ValueError) as plain:
      clearance.leastRise(sunk, *low)
    with self.assertRaises(ValueError) as caught:
      library.risesOf(sunk, [well, low])
    self.assertEqual(str(caught.exception), str(plain.exception))
    self.assertIn('no stick reaches', str(caught.exception))
    ball = Ball('white', 700.0, 900.0)
    parked = Ball('white', *KegleTable(TABLE).parkedAt(0, 0))
    for other, stance in ((parked, well), (ball, (0.0, 0.0, 0.3, 0.0)),
                          (ball, (1.0, 0.0, 0.9, 0.9))):
      with self.assertRaises(ValueError):
        library.risesOf(other, [stance])
    dead = StanceLibrary(Cue(510.0, 210.0, 8.0, 0.0), clearance)
    with self.assertRaises(ValueError) as caught:
      dead.sent(ball, [(0.0, 2000.0, 0.0, 0.0)])
    self.assertIn('liveliness', str(caught.exception))
