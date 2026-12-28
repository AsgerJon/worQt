"""
TestBallFootage covers the balls as the opponent follows them with his
eyes, 'BallFootage': balls lying; a shot as it goes on and as more of it
comes; a ball gone off the table, on its way down to the floor; and that
another shot, the same one shown again or balls laid anew are other
footage, the one before staying as it was last, so that no eyes on it
jump.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from worQt.gaming.billiards import Ball, CaromTable, Descent, Motion
from worQt.gaming.billiards import Recorder, Recording, Room
from worQt.gaming.billiards._person import BallFootage

from . import BilliardsTest, firstBreak

TABLE = CaromTable()
SHOT, OTHER = firstBreak(), TABLE.opening()
RATE = 250.0
PARKED = -20000.0  # a ball laid so far aside is off the table


class TestBallFootage(BilliardsTest):
  """Tests for 'BallFootage'."""

  def test_lying(self) -> None:
    """Balls lying lie there at any moment, and are the same footage for
    as long as they are where they were."""
    footage = BallFootage(OTHER)
    self.assertEqual(footage.ballsAt(-0.4), OTHER)
    self.assertEqual(footage.ballsAt(3.0), OTHER)
    self.assertTrue(footage.goesOn(tuple(OTHER)))
    self.assertFalse(footage.goesOn(TABLE.lagPosition()))
    self.assertEqual(footage.ballsAt(0.0), OTHER)

  def test_shot(self) -> None:
    """A shot goes on with the clock and with what comes of it: the balls
    of so many seconds ahead are those of the recording there, none before
    it was struck nor after what is known of it; shown again from its
    start, and once it is over, it is other footage, and this one has the
    balls where it had them last."""
    stretches = list(Recorder(Motion(), RATE).stretches(SHOT))
    recording = Recording(tuple(ball.name for ball in SHOT), RATE)
    footage = BallFootage(SHOT, SHOT, recording, 0.0)
    self.assertEqual(footage.ballsAt(0.5), SHOT)
    recording = recording.joined(stretches[0])
    self.assertTrue(footage.goesOn(SHOT, SHOT, recording, 0.02))
    self.assertEqual(footage.ballsAt(9.0),
                     recording.ballsAt(recording.known()))
    for stretch in stretches[1:]:
      recording = recording.joined(stretch)
    self.assertTrue(footage.goesOn(SHOT, SHOT, recording, 1.0))
    for ahead in (-0.4, 0.0, 0.7):
      self.assertEqual(footage.ballsAt(ahead),
                       recording.ballsAt(1.0 + ahead))
    self.assertEqual(footage.ballsAt(-5.0), recording.ballsAt(0.0))
    self.assertFalse(footage.goesOn(SHOT, SHOT, recording, 0.0))
    self.assertFalse(footage.goesOn(SHOT, OTHER, recording, 1.1))
    self.assertFalse(footage.goesOn(recording.last()))
    self.assertEqual(footage.ballsAt(0.0), recording.ballsAt(1.0))

  def test_falling(self) -> None:
    """A ball laid aside, off the table, is where its fall has it; while
    it is still on the table the recording has it."""
    recording = Recorder(Motion(), RATE).recorded(SHOT)
    name = SHOT[0].name
    gone = Ball(name, -240.0, 900.0, SHOT[0].turn, -1500.0, 0.0)
    fall = Descent(gone, 0.5, TABLE.radius,
                   Descent.solidsOf(TABLE, Room(), 'carom'))
    footage = BallFootage(SHOT, SHOT, recording, 1.0, {name: fall})
    self.assertEqual(footage.ballsAt(0.0), recording.ballsAt(1.0))
    states = recording.statesOf(0, recording.count()).copy()
    states[:, 0, 1] = PARKED
    recording = Recording(recording.names, RATE, (states,), (0,), (), True)
    self.assertTrue(footage.goesOn(SHOT, SHOT, recording, 1.1,
                                   {name: fall}))
    balls = {ball.name: ball for ball in footage.ballsAt(0.0)}
    self.assertEqual(balls[name], fall.ballAt(1.1))
    self.assertLess(balls[name].z, -100.0)
    before = footage.ballsAt(-0.01)[0]
    apart = math.dist((before.x, before.y, before.z),
                      (balls[name].x, balls[name].y, balls[name].z))
    self.assertLess(apart, 60.0)
