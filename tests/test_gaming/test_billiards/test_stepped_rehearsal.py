"""
TestSteppedRehearsal covers 'SteppedKegleRehearsal', a keglebillard stroke
played as the computer opponent plays it in its head on the stepped table:
it is the shot the recorder plays, the balls at rest, the pins fallen and
the touches the same to the last digit; it ends as soon as a foul of red's
is certain, red in a pocket or off the table, or a pin of its credit down,
and its fallen pins are then that foul's; and red played from in hand is
told to have come over the middle line before it struck a white, or not, by
where it was as they touched, from either end of the table.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import random

from worQt.gaming.billiards import STILL, Ball, Cue, KegleGame
from worQt.gaming.billiards import KegleReferee, KegleTable, Streak
from worQt.gaming.billiards import SteppedKegleMotion, SteppedKegleRecorder
from worQt.gaming.billiards import SteppedKegleRehearsal

from . import BilliardsTest, throughThePins

KEGLE = KegleTable()
RADIUS = KEGLE.table.radius
MOTION = SteppedKegleMotion()
REHEARSAL = SteppedKegleRehearsal(MOTION)
#  The fouls of red's a stroke may be ended at.
CERTAIN = ('5.7', '5.8', '11')


def recorderFor(balls: tuple) -> SteppedKegleRecorder:
  """The recorder of a shot from 'balls', the pins set up for them."""
  return SteppedKegleRecorder(MOTION, 1000.0, 50, 60.0,
                              KEGLE.pinsPlaced(balls))


def strokes(count: int) -> list:
  """Red struck 'count' ways, at the outer pins, a white and either long
  cushion, the whites on their spots."""
  rng, out = random.Random(8), []
  white, yellow, _ = KEGLE.opening()
  while len(out) < count:
    red = Ball('red', rng.uniform(80.0, 1340.0), rng.uniform(1800.0, 2700.0))
    if math.hypot(red.x - white.x, red.y - white.y) < 80.0:
      continue
    x, y = rng.choice(KEGLE.pinSpots()[1:3] + (
      (yellow.x, yellow.y), (30.0, 1100.0), (1390.0, 1700.0)))
    dx, dy = x + rng.uniform(-60.0, 60.0) - red.x, y - red.y
    size = math.hypot(dx, dy)
    out.append((white, yellow, Cue().sent(
      red, dx / size, dy / size, rng.uniform(900.0, 4200.0),
      rng.uniform(-0.3, 0.4), rng.uniform(-0.3, 0.3), RADIUS)))
  return out


class TestSteppedRehearsal(BilliardsTest):
  """Tests for 'SteppedKegleRehearsal'."""

  #  The kernels may have to be compiled first.
  __time_out__ = 180.0

  def test_as_recorded(self) -> None:
    """Of forty strokes, each not ended at a foul is the recorder's:
    where the balls lie, which pins are down and whose, and every touch;
    and of one ended at a foul the touches are the recorder's first."""
    whole = 0
    for balls in strokes(40):
      shot, after = REHEARSAL.played(balls, False)
      recorder = recorderFor(balls)
      recording = recorder.recorded(balls)
      touches = recording.touchesOf()
      self.assertEqual(shot.touches, touches[:len(shot.touches)])
      call = KegleReferee(KEGLE).call(shot, Streak())
      if call.foul and call.rule in CERTAIN:
        continue
      whole += 1
      last = recording.last()
      self.assertEqual([ball[:3] for ball in after],
                       [ball[:3] for ball in last])
      self.assertEqual(shot.touches, touches)
      self.assertEqual(shot.fallen, recorder.fallenOf(recording))
      self.assertFalse(shot.inHand)
      self.assertIsNone(shot.firstWhite)
    self.assertGreater(whole, 10)

  def test_ends_at_a_foul(self) -> None:
    """Red through the pins ends as one of its credit is down, red into a
    pocket as it is in, red over the rail as it is off: long before the
    balls rest, and the referee calls it."""
    ended = []
    white, yellow, _ = KEGLE.opening()
    for red, rule in (
        (throughThePins()[2], '5.8'),
        (Ball('red', 500.0, 1420.0, STILL, -2000.0, 0.0, 0.0,
              -2000.0 / RADIUS), '5.7'),
        (Ball('red', 150.0, 1000.0, STILL, -4000.0, 0.0, 0.0,
              -4000.0 / RADIUS, 0.0, False, 90.0), '11')):
      shot, after = REHEARSAL.played((white, yellow, red), False)
      call = KegleReferee(KEGLE).call(shot, Streak())
      self.assertEqual((call.foul, call.rule), (True, rule))
      ended.append((shot, after))
    self.assertTrue(any(ball.vx or ball.vy for ball in ended[0][1]))
    self.assertIn('red', [ball for _, ball in ended[0][0].fallen])
    self.assertEqual(KEGLE.pocketOf(ended[1][1][2]), 4)

  def test_red_in_hand(self) -> None:
    """Red put down in hand at either end and struck at a white short of the
    middle line has not come over it as they touch; at one past it it has;
    and at one a hair past it, met from this side, it has not, though it
    goes on over it. Where the white lay is told as it was struck, and the
    game's reading of the samples says the same."""
    middle = 0.5 * KEGLE.table.length
    for home in (1.0, -1.0):
      start = middle + home * 1000.0
      for y, over in ((middle + home * 300.0, False),
                      (middle - home * 300.0, True),
                      (middle - home * 10.0, False)):
        balls = (Ball('white', 300.0, y), Ball('yellow', 1300.0, middle),
                 Ball('red', 300.0, start, STILL, 0.0, -home * 2500.0,
                      home * 2500.0 / RADIUS))
        shot, _ = REHEARSAL.played(balls, True)
        self.assertEqual((shot.inHand, shot.redFrom), (True, (300.0, start)))
        self.assertEqual(shot.firstWhite[0], over)
        self.assertLess(abs(shot.firstWhite[1] - y), 1e-3)
        recording = recorderFor(balls).recorded(balls)
        told = KegleGame(KEGLE)._firstWhite(recording)
        self.assertEqual(told[0], over)
        self.assertLess(abs(told[1] - y), 1.0)
    balls = (Ball('white', 300.0, 500.0), Ball('yellow', 1300.0, 500.0),
             Ball('red', 700.0, 2500.0, STILL, 0.0, 300.0, -300.0 / RADIUS))
    self.assertIsNone(REHEARSAL.played(balls, True)[0].firstWhite)
