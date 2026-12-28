"""
TestDescent covers 'Descent', the way a ball that left the table falls,
which only the eye and the ear have to do with: one over the rail falls
as things fall to the room's floor, strikes it, comes back up lower each
time, rolls out and lies there, still, within a few seconds; one that
barely crept over the cushion rolls over the rail and falls too; however
hard and whichever way it left, it stays in the room, over its floor and
out of the woodwork; the chair by the wall turns it back, and it lies on
the floor by it, not on its seat; it comes on from the last sample its
shot has of it on its way; and asked of any moment in any order, a frame
at a time or at once, it says the same, each strike on the floor told
once.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random

from worQt.gaming.billiards import STILL, Ball, CaromTable, Descent
from worQt.gaming.billiards import Recording, Room, SteppedMotion
from worQt.gaming.billiards import SteppedRecorder
from worQt.gaming.billiards._carom_table import isParked

from . import BilliardsTest

TABLE = CaromTable()
ROOM = Room()
RADIUS = TABLE.radius
SOLIDS = Descent.solidsOf(TABLE, ROOM, 'carom')
FALLS = 9810.0  # mm/s², as the cloth has it
#  How long a ball may take to lie, in seconds, and how far into wood or
#  stone it may be shown, in mm: what a step's fall takes it in.
PATIENCE = 6.0
DEEP = 0.5


def overThe(side: str, out: float, along: float, up: float,
            high: float) -> Ball:
  """The white ball as it goes off the table over the cushion 'side', 50
  mm behind its nose, 'out' mm/s away from the table, 'along' it and 'up',
  'high' mm over the cloth."""
  if side in ('left', 'right'):
    left = side == 'left'
    return Ball('white', -50.0 if left else TABLE.width + 50.0, 900.0,
                STILL, -out if left else out, along, 0.0, 0.0, 0.0, False,
                high, up)
  foot = side == 'foot'
  return Ball('white', 700.0, -50.0 if foot else TABLE.length + 50.0,
              STILL, along, -out if foot else out, 0.0, 0.0, 0.0, False,
              high, up)


def deepIn(ball: Ball) -> float:
  """How deep, in mm, 'ball' is in any wood or stone of the room."""
  deepest = 0.0
  for low, high, (cosine, sine) in SOLIDS:
    middle = (cosine * ball.x + sine * ball.y,
              cosine * ball.y - sine * ball.x, ball.z + RADIUS)
    away = math.hypot(*(here - min(max(here, least), most)
                        for here, least, most in zip(middle, low, high)))
    deepest = max(deepest, RADIUS - away)
  return deepest


def outside(ball: Ball) -> float:
  """How far 'ball' is out over the table's outer edge, in mm, seen from
  above; nought or less over the table."""
  out = TABLE.cushion + TABLE.rail
  return max(-out - ball.x, ball.x - TABLE.width - out, -out - ball.y,
             ball.y - TABLE.length - out)


class TestDescent(BilliardsTest):
  """Tests for 'Descent'."""

  def test_falls(self) -> None:
    """A ball going off at 2 m/s flies on over the rail, falls as long
    as things take from there, strikes the floor, comes up lower each
    time, twice at least, and lies on the floor before long, clear of
    the table, and goes on lying."""
    way = Descent(overThe('left', 2000.0, 300.0, 0.0, 90.0), 1.5, RADIUS,
                  SOLIDS)
    left = way.ballAt(1.5)
    self.assertEqual(way.ballAt(0.3), left)
    self.assertEqual((left.x, left.z), (-50.0, 90.0))
    falls = math.sqrt(2.0 * (90.0 + TABLE.bed) / FALLS)
    self.assertEqual(way.landingsIn(1.5, 1.5 + falls - 0.01), ())
    first, = way.landingsIn(1.5 + falls - 0.01, 1.5 + falls + 0.01)
    self.assertLess(abs(first - FALLS * falls), 30.0)
    knocks = way.landingsIn(1.5, 1.5 + PATIENCE)
    self.assertGreater(len(knocks), 2)
    self.assertLess(knocks[1], 0.6 * knocks[0])
    again = [way.ballAt(1.5 + falls + 0.002 * k).z + TABLE.bed
             for k in range(200)]
    self.assertGreater(max(again), 50.0)
    self.assertLess(max(again), 0.4 * TABLE.bed)
    self.assertFalse(way.lies(1.5 + falls))
    self.assertTrue(way.lies(1.5 + PATIENCE))
    lain = way.ballAt(1.5 + PATIENCE)
    self.assertEqual(way.ballAt(1000.0), lain)
    self.assertLess(abs(lain.z + TABLE.bed), DEEP)
    self.assertGreater(outside(lain), RADIUS)
    self.assertEqual((lain.vx, lain.vy, lain.vz), (0.0, 0.0, 0.0))

  def test_rolls_out(self) -> None:
    """Down on the floor it soon rolls, its rim standing still on the
    stone."""
    way = Descent(overThe('right', 2500.0, 0.0, 0.0, 60.0), 0.0, RADIUS,
                  SOLIDS)
    ball = way.ballAt(1.2)
    self.assertGreater(ball.vx, 300.0)
    self.assertLess(abs(ball.vz), 1.0)
    self.assertLess(abs(ball.vx - ball.wy * RADIUS), 0.02 * ball.vx)
    self.assertNotEqual(ball.turn, STILL)

  def test_slow_one_falls(self) -> None:
    """One that barely comes over the cushion, riding its top, rolls on
    over the rail and falls past its edge, never through the wood."""
    for side in ('left', 'right', 'foot', 'head'):
      for speed in (80.0, 300.0):
        way = Descent(overThe(side, speed, 0.0, 0.0, 45.0), 0.0, RADIUS,
                      SOLIDS)
        when = 0.0
        while not way.lies(when):
          ball = way.ballAt(when)
          self.assertLess(deepIn(ball), DEEP, (side, speed, when, ball))
          when += 0.016
          self.assertLess(when, PATIENCE)
        lain = way.ballAt(when)
        self.assertLess(abs(lain.z + TABLE.bed), DEEP)
        self.assertGreater(outside(lain), 0.0)

  def test_stays_in_the_room(self) -> None:
    """However hard and whichever way it goes off, spinning as it may,
    it lies on the room's floor in the end, inside its walls, and on the
    way there is at no moment shown in the wood or the stone."""
    dice = random.Random(850)
    for number in range(60):
      side = dice.choice(('left', 'right', 'foot', 'head'))
      ball = overThe(side, dice.uniform(50.0, 9000.0),
                     dice.gauss(0.0, 2000.0), dice.uniform(-500.0, 2500.0),
                     dice.uniform(45.0, 400.0))
      spin = [dice.gauss(0.0, 60.0) for _ in range(3)]
      way = Descent(Ball(*ball[:6], *spin, *ball[9:]), 0.0, RADIUS, SOLIDS)
      for frame in range(round(PATIENCE / 0.016)):
        self.assertLess(deepIn(way.ballAt(0.016 * frame)), DEEP,
                        (number, side, frame))
      self.assertTrue(way.lies(PATIENCE), (number, side))
      lain = way.ballAt(PATIENCE)
      self.assertLess(abs(lain.z + TABLE.bed), DEEP, (number, side))

  def test_off_the_chair(self) -> None:
    """Thrown so hard that it flies into the chair of either table, not
    under it between the legs, it comes off its seat or its back, and lies
    on the floor somewhere else than it would without a chair."""
    dice, met = random.Random(77), 0
    for kind in ROOM.kinds():
      solids = Descent.solidsOf(TABLE, ROOM, kind)
      bare = tuple(solid for solid in solids if solid[2] == (1.0, 0.0))
      self.assertEqual(len(solids) - len(bare), 12)
      chair = ROOM.chairAt(kind).movedBy(-ROOM.tableAt(kind)[0])
      x = 0.5 * TABLE.width + chair.x
      y = 0.5 * TABLE.length - chair.z
      for _ in range(12):
        begins = (-60.0 if x < 0.0 else TABLE.width + 60.0,
                  dice.uniform(0.0, 700.0))
        wayX, wayY = x - begins[0], y - begins[1]
        fast = dice.uniform(5000.0, 7000.0) / math.hypot(wayX, wayY)
        ball = Ball('white', *begins, STILL, fast * wayX, fast * wayY, 0.0,
                    0.0, 0.0, False, 60.0, 400.0)
        way, through = (Descent(ball, 0.0, RADIUS, each)
                        for each in (solids, bare))
        self.assertTrue(way.lies(PATIENCE))
        lain, else_ = way.ballAt(PATIENCE), through.ballAt(PATIENCE)
        self.assertLess(abs(lain.z + TABLE.bed), DEEP)
        met += math.dist((lain.x, lain.y), (else_.x, else_.y)) > 50.0
    self.assertGreater(met, 20)

  def test_from_a_recording(self) -> None:
    """It goes on from the last sample a shot has of the ball on its
    way, whatever the recording's rate, and only for the eye: the
    recording has the ball laid aside all the while."""
    thrown = (Ball('white', 100.0, 700.0, STILL, -3000.0, 0.0, 0.0, 0.0,
                   0.0, False, 60.0), Ball('yellow', 900.0, 2100.0))
    for rate in (1000.0, 250.0):
      recording = SteppedRecorder(SteppedMotion(), rate).recorded(thrown)
      self.assertIsInstance(recording, Recording)
      (left, touch), = [each for each in recording.touches
                        if each[1].kind == 'off']
      way = Descent.of(recording, touch.first, left, RADIUS, SOLIDS)
      self.assertLess(abs(way.began - left), 1.0 / rate + 1e-9)
      ball = way.ballAt(way.began)
      self.assertEqual(ball, recording.ballsAt(way.began)[0])
      self.assertFalse(isParked(ball.x, ball.y))
      after = recording.ballsAt(way.began + 1.0 / rate)[0]
      self.assertTrue(isParked(after.x, after.y))
      soon = way.ballAt(way.began + 0.01)
      self.assertLess(abs(soon.x - ball.x + 30.0), 2.0)

  def test_asked_in_any_order(self) -> None:
    """The way asked a frame at a time, all at once, or back again for a
    replay is the same, and every knock is told in one frame alone."""
    ball = overThe('head', 3000.0, 400.0, 800.0, 90.0)
    frames = [0.016 * k for k in range(round(PATIENCE / 0.016))]
    slow = Descent(ball, 0.0, RADIUS, SOLIDS)
    fast = Descent(ball, 0.0, RADIUS, SOLIDS)
    self.assertTrue(fast.lies(PATIENCE))
    shown = [slow.ballAt(when) for when in frames]
    self.assertEqual([fast.ballAt(when) for when in reversed(frames)],
                     shown[::-1])
    told = [speed for start, end in zip(frames, frames[1:])
            for speed in slow.landingsIn(start, end)]
    self.assertEqual(tuple(told), fast.landingsIn(0.0, PATIENCE))
    self.assertGreater(len(told), 2)
