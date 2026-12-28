"""
TestOnlooker covers where the player's eye goes while the opponent plays
('Vantage') and how it goes there ('Onlooker'): to a place in the room,
clear of walls and tables, a step or two from the rails, off the opponent's
way, from where his front or side and the ball are seen, over strokes drawn
by chance; to where a ball going to the floor is seen; no one in the way of
the player's own view unseen; the way there told beforehand, and a place
whose way comes too near him left for another; and there and back without a
jump, his head in the picture under the corner, also as he comes from his
chair, the ball too far off to go into it with him.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random

from worQt.gaming.billiards._person import EYE, HURRY, SITTING, Onlooker
from worQt.gaming.billiards._person import TableGeometry, Vantage
from worQt.gaming.billiards._person._onlooker import steppedBack
from worQt.gaming.billiards._person._vantage import BESIDE

from . import BilliardsTest

FRAME = 1.0 / 60.0
ASPECT = 1.5


def strokeOf(rng: random.Random, geometry: TableGeometry) -> tuple:
  """A ball somewhere on the table and a way to strike it, for which the
  player can stand: not from beyond the far side."""
  while True:
    ball = (rng.uniform(-670.0, 670.0), 30.75, rng.uniform(-1380.0, 1380.0))
    turn = rng.uniform(-math.pi, math.pi)
    aim = math.sin(turn), 0.0, math.cos(turn)
    if geometry.outOf(ball[0] - 1500.0 * aim[0],
                      ball[2] - 1500.0 * aim[2]) > 100.0:
      return ball, aim


class TestOnlooker(BilliardsTest):
  """Tests for 'Vantage' and 'Onlooker'."""

  def test_places(self) -> None:
    """All places are in the room, at a standing man's eye height, clear
    of the walls, both tables and the one in the chair, a step or two
    out."""
    for kind in ('carom', 'kegler'):
      geometry = TableGeometry(kind)
      left, right, far, near = geometry.walls()
      places = Vantage(geometry).places
      lap = geometry.chair.at(0.0, 0.0, 100.0)
      self.assertGreater(len(places), 60)
      for x, z in places:
        self.assertTrue(left + 300.0 < x < right - 300.0)
        self.assertTrue(far + 300.0 < z < near - 300.0)
        self.assertGreater(math.dist((x, z), (lap[0], lap[2])), 999.0)
        self.assertGreater(geometry.outOf(x, z), 890.0)
        self.assertLess(geometry.outOf(x, z), 1410.0)
        apart = abs(x - geometry.otherX) - geometry.outerX
        self.assertTrue(apart > 300.0 or abs(z) > geometry.outerZ + 300.0)

  def test_seeing(self) -> None:
    """Over 400 strokes the eye is off his way, sees him from before or
    from the side, never past his back, and the ball beside him, not
    behind; and it is left where it is as long as that serves."""
    rng = random.Random(5)
    for kind in ('carom', 'kegler'):
      geometry = TableGeometry(kind)
      vantage, eye = Vantage(geometry), (0.0, 900.0, 2600.0)
      for _ in range(200):
        ball, aim = strokeOf(rng, geometry)
        his = ball[0] - 950.0 * aim[0], ball[2] - 950.0 * aim[2]
        place = vantage.seeing(eye, (his,), ((ball, aim),))
        self.assertEqual(place[1], EYE)
        x, z = place[0] - his[0], place[2] - his[1]
        apart = math.hypot(x, z)
        self.assertGreater(apart, 1150.0)
        self.assertGreater((x * aim[0] + z * aim[2]) / apart, -0.2)
        toBall = ball[0] - place[0], ball[2] - place[2]
        way = math.hypot(*toBall)
        past = ((his[0] - place[0]) * toBall[1]
                - (his[1] - place[2]) * toBall[0]) / way
        ahead = ((his[0] - place[0]) * toBall[0]
                 + (his[1] - place[2]) * toBall[1]) / way
        self.assertTrue(abs(past) > 350.0 or ahead > way)
        self.assertEqual(vantage.seeing(place, (his,), ((ball, aim),),
                                        place), place)
        eye = place

  def test_falls(self) -> None:
    """A ball gone over any rail is seen from its own side of the table,
    from a step or more off its way."""
    geometry = TableGeometry('carom')
    vantage = Vantage(geometry)
    for x, z in ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)):
      ways = [((geometry.outerX + 90.0 * k) * x + 200.0 * z,
               (geometry.outerZ + 90.0 * k) * z + 300.0 * x)
              for k in range(1, 9)]
      place = vantage.onto((0.0, 1500.0, 0.0), ways)
      self.assertGreater(min(math.dist((place[0], place[2]), way)
                             for way in ways), 700.0)
      for share in (0.25, 0.5, 0.75):
        toX = place[0] + share * (ways[-1][0] - place[0])
        toZ = place[2] + share * (ways[-1][1] - place[2])
        high = EYE + share * (geometry.floor - EYE)
        self.assertTrue(geometry.outOf(toX, toZ) > 0.0 or high > 50.0)

  def test_hides(self) -> None:
    """One close before the eye, or between it and the table, is in the
    way; one behind it, beside it or beyond the table is not."""
    vantage = Vantage(TableGeometry('carom'))
    eye = (0.0, 700.0, 2600.0)
    self.assertTrue(vantage.hides(eye, (100.0, 2000.0)))
    self.assertTrue(vantage.hides((0.0, 700.0, 4000.0), (0.0, 2300.0)))
    self.assertTrue(vantage.hides(eye, (300.0, 3000.0)))
    self.assertFalse(vantage.hides(eye, (0.0, -2600.0)))
    self.assertFalse(vantage.hides(eye, (1700.0, 2700.0)))
    self.assertFalse(vantage.hides(eye, (0.0, 4200.0)))

  def test_seen_over(self) -> None:
    """One in his chair is in the way of an eye low behind him, not of one
    high up that sees the table over his head, nor of one so high above
    him that he is not near it; and one standing there hides more."""
    for kind in ('carom', 'kegler'):
      geometry = TableGeometry(kind)
      vantage, chair = Vantage(geometry), geometry.chair
      him = chair.x, chair.z
      long = math.hypot(*him)
      behind = tuple(part * (1.0 + 1100.0 / long) for part in him)
      for high, standing, sitting in ((500.0, True, True),
                                      (1300.0, True, False),
                                      (3600.0, False, False)):
        eye = behind[0], high, behind[1]
        self.assertEqual(vantage.hides(eye, him), standing)
        self.assertEqual(vantage.hides(eye, him, SITTING), sitting)
      above = him[0], SITTING + 1010.0, him[1]
      self.assertFalse(vantage.hides(above, him, SITTING))
      self.assertTrue(vantage.hides(above, him))

  def seen(self, onlooker: Onlooker, place: tuple) -> tuple:
    """Where on the picture 'place' is, across and down, nought to
    one."""
    x, y, z = (place[k] - onlooker.eye[k] for k in range(3))
    toX, toY, toZ = (onlooker.towards[k] - onlooker.eye[k]
                     for k in range(3))
    flat = math.hypot(toX, toZ)
    size = math.hypot(flat, toY)
    ahead = (x * toX + y * toY + z * toZ) / size
    aside = (z * toX - x * toZ) / flat
    up = (y - ahead * toY / size) * size / flat
    half = math.tan(math.radians(0.5 * onlooker.degrees))
    return (0.5 + 0.5 * aside / (ahead * half * ASPECT),
            0.5 - 0.5 * up / (ahead * half))

  def test_there_and_back(self) -> None:
    """The eye steps back in about a second and home in less, evenly,
    neither place nor sight jumping, also when it is sent elsewhere on
    its way; at once is at once."""
    onlooker = Onlooker()
    self.assertEqual((onlooker.share, onlooker.eye), (0.0, None))
    crown, ball = (900.0, 940.0, -900.0), (200.0, 30.0, -300.0)
    onlooker.back((1500.0, EYE, 2500.0))
    shares, eyes, sights = [], [], []
    for k in range(240):
      if k == 60:
        onlooker.back((-1600.0, EYE, 2500.0))
      if k == 170:
        onlooker.home()
      onlooker.looked(crown, (ball,), (), ASPECT)
      onlooker.advance(FRAME)
      if onlooker.eye is not None:
        shares.append(onlooker.share)
        eyes.append(onlooker.eye)
        sights.append(tuple(a - b for a, b in zip(onlooker.towards,
                                                  onlooker.eye)))
    self.assertAlmostEqual(shares[70], 1.0)
    self.assertEqual((onlooker.share, onlooker.eye), (0.0, None))
    self.assertTrue(all(abs(b - a) < 0.045 for a, b
                        in zip(shares, shares[1:])))
    self.assertTrue(all(math.dist(a, b) < 70.0 for a, b
                        in zip(eyes, eyes[1:])))
    self.assertTrue(all(math.dist(a, b) < 110.0 for a, b
                        in zip(sights, sights[1:])))
    onlooker.back((1500.0, EYE, 2500.0), HURRY)
    for _ in range(round(HURRY / FRAME) + 1):
      onlooker.advance(FRAME)
    self.assertEqual(onlooker.share, 1.0)
    onlooker.atOnce()
    self.assertEqual((onlooker.share, onlooker.eye), (0.0, None))

  def test_way_told(self) -> None:
    """The way the eye would go to a place is told as it then goes: from
    the table, its camera gliding meanwhile, from a place it is at, sent
    elsewhere half way, and home again."""
    clock = [0.0]

    def table(seconds: float) -> tuple:
      """The table's camera so many seconds from now, gliding at first."""
      share = min((clock[0] + seconds) / 0.6, 1.0)
      return -900.0 + 1700.0 * share, 1100.0 - 500.0 * share, 2300.0

    places = ((1500.0, EYE, 2500.0), (-1900.0, EYE, -400.0),
              (1700.0, EYE, -300.0), (1700.0, EYE, -300.0))
    onlooker = Onlooker()
    for place, frames in zip(places, (200, 25, 200, 30)):
      told = onlooker.wayTo(table, place)
      onlooker.back(place)
      gone = 0.0
      for k in range(frames):
        eye = steppedBack(table(0.0), onlooker.eye, onlooker.share)
        self.assertLess(math.dist(onlooker.eyeIn(table, 0.0), eye), 1e-6)
        for seconds, there in told:
          if abs(gone - seconds) < 0.5 * FRAME:
            self.assertLess(math.dist(there, eye), 75.0)
        soon = onlooker.eyeIn(table, FRAME)
        onlooker.advance(FRAME)
        gone += FRAME
        clock[0] += FRAME
        self.assertLess(math.dist(soon, steppedBack(
          table(0.0), onlooker.eye, onlooker.share)), 1e-6)
      if frames == 200:
        self.assertLess(math.dist(told[-1][1], place), 1.0)
    self.assertLess(told[-1][0], 0.01)
    onlooker.home()
    self.assertLess(math.dist(onlooker.eyeIn(table, 5.0), table(0.0)), 1e-6)
    onlooker.atOnce()
    self.assertEqual(onlooker.eyeIn(table, 0.2), table(0.2))

  def test_off_his_way(self) -> None:
    """Of all places the one is taken that serves best, the way there
    counted, whichever ways come near him; the eye stays where it is if no
    other is much better."""
    rng = random.Random(3)
    geometry = TableGeometry('carom')
    vantage, eye = Vantage(geometry), (0.0, 900.0, 2600.0)
    for _ in range(30):
      ball, aim = strokeOf(rng, geometry)
      his = ((ball[0] - 950.0 * aim[0], ball[2] - 950.0 * aim[2]),)
      near = {place: rng.uniform(0.0, 1200.0) for place in vantage.places}
      stroke = (ball, aim),

      def nears(place: tuple) -> float:
        """How near him the way to 'place' comes, drawn."""
        return near.get((place[0], place[2]), 0.0)

      def costOf(place: tuple) -> float:
        """How ill 'place' serves, (x, z)."""
        return (vantage._costOf(place, eye, his, stroke)
                + 4.0 * max(BESIDE - near[place], 0.0) / BESIDE)

      best = min(costOf(place) for place in vantage.places)
      place = vantage.seeing(eye, his, stroke, None, nears)
      self.assertAlmostEqual(costOf((place[0], place[2])), best)

  def test_in_the_picture(self) -> None:
    """Standing anywhere by the ball he plays, his head is in the picture
    and under the corner, the ball in it over the score; a ball followed
    is in its middle."""
    rng = random.Random(8)
    geometry = TableGeometry('carom')
    vantage = Vantage(geometry)
    for _ in range(60):
      ball, aim = strokeOf(rng, geometry)
      his = ball[0] - 1500.0 * aim[0], ball[2] - 1500.0 * aim[2]
      place = vantage.seeing((0.0, 900.0, 2600.0), (his,), ((ball, aim),))
      onlooker = Onlooker()
      onlooker.back(place)
      onlooker.looked((his[0], 940.0, his[1]), (ball,), (), ASPECT)
      onlooker.advance(FRAME)
      across, down = self.seen(onlooker, (his[0], 940.0, his[1]))
      self.assertTrue(0.03 < across < 0.97, across)
      #  The corner's picture ends 0.23 down.
      self.assertGreater(down, 0.255 if across > 0.7 else 0.2)
      self.assertLess(down, 0.42)
      if math.dist((place[0], place[2]), his) > 1800.0:
        across, down = self.seen(onlooker, ball)
        self.assertTrue(0.0 < across < 1.0, across)
        self.assertLess(down, 1.0)
      onlooker.followed(ball)
      for _ in range(90):
        onlooker.advance(FRAME)
      across, down = self.seen(onlooker, ball)
      self.assertAlmostEqual(across, 0.5, 2)
      self.assertAlmostEqual(down, 0.56, delta=0.05)

  def test_from_his_chair(self) -> None:
    """On his way from the chair to the ball, wherever it lies, he is whole
    in the picture, the ball too as soon as the two go into one; the sight
    wanted never jumps, but goes over as he walks."""
    rng = random.Random(12)
    both = 0
    for kind in ('carom', 'kegler') * 20:
      geometry = TableGeometry(kind)
      ball, aim = strokeOf(rng, geometry)
      chair = geometry.chair
      start, end = (chair.x, chair.z), (ball[0] - 950.0 * aim[0],
                                        ball[2] - 950.0 * aim[2])
      place = Vantage(geometry).seeing((0.0, 900.0, 2600.0), (start, end),
                                       ((ball, aim),))
      onlooker, wanted = Onlooker(), []
      onlooker.back(place)
      for k in range(121):
        share = k / 120.0
        him = [a + share * (b - a) for a, b in zip(start, end)]
        if math.dist((place[0], place[2]), him) < 1000.0:
          break  # he walks no straight line past the eye
        crown, hips = (him[0], 940.0, him[1]), (him[0], 100.0, him[1])
        onlooker.looked(crown, (hips, ball), (), ASPECT)
        onlooker._yaw = None  # what is wanted, not what he turns to
        onlooker.advance(FRAME)
        wanted.append(onlooker.towards)
        across, _ = self.seen(onlooker, crown)
        self.assertTrue(0.03 < across < 0.97, across)
        across, _ = self.seen(onlooker, ball)
        both += 1 if 0.0 < across < 1.0 else 0
      far = 2400.0 * math.radians(6.0)
      self.assertTrue(all(math.dist(a, b) < far
                          for a, b in zip(wanted, wanted[1:])))
    self.assertGreater(both, 40 * 121 // 2)
