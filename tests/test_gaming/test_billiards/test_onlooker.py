"""
TestOnlooker covers where the player's eye goes while the opponent plays
('Vantage') and how it goes there ('Onlooker'): to a place in the room,
clear of walls and tables, a step or two from the rails, off the
opponent's way, from where his front or side and the ball are seen, over
strokes drawn by chance; to where a ball going to the floor is seen; no
one in the way of the player's own view unseen; and there and back
without a jump, his head in the picture under the corner.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random

from worQt.gaming.billiards._person import EYE, HURRY, Onlooker
from worQt.gaming.billiards._person import TableGeometry, Vantage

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
    of the walls and both tables, a step or two out."""
    for kind in ('carom', 'kegler'):
      geometry = TableGeometry(kind)
      left, right, far, near = geometry.walls()
      places = Vantage(geometry).places
      self.assertGreater(len(places), 60)
      for x, z in places:
        self.assertTrue(left + 300.0 < x < right - 300.0)
        self.assertTrue(far + 300.0 < z < near - 300.0)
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
      self.assertGreater(down, 0.29 if across > 0.7 else 0.2)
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
