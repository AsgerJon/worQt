"""
TestAdversary covers 'Adversary', the opponent's turns one after the
other: he comes to the table, thinks, is told his stroke and strikes,
the tip at the ball at the moment he said; his clock stands while balls
still roll where his hand would lie, and with the tip at the ball while
the game does not let him strike; and he goes on into the next turn from
where he is, without a jump.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from worQt.gaming.billiards._person import Adversary

from . import BilliardsTest

FRAME = 1.0 / 60.0
EYE = (0.0, 850.0, 2900.0)
WHITE = (300.0, 30.75, -300.0)
BALLS = {'white': WHITE, 'yellow': (0.0, 30.75, 420.0),
         'red': (-400.0, 30.75, -900.0)}
AIM = (-0.6, 0.0, 0.8)


class TestAdversary(BilliardsTest):
  """Tests for 'Adversary'."""

  def told(self) -> Adversary:
    """An opponent half a second into his turn, told his stroke."""
    adversary = Adversary('carom')
    self.assertTrue(adversary.ready())
    self.assertIsNone(adversary.joints())
    self.assertEqual((adversary.phase(), adversary.places()), ('away', ()))
    adversary.begins('white', BALLS, (), EYE, EYE)
    self.assertEqual(adversary.phase(), 'thinking')
    self.assertFalse(adversary.ready())
    adversary.advance(0.5, True)
    adversary.decided(WHITE, AIM, 3000.0, 0.2, 0.1, 1.5)
    return adversary

  def test_strikes(self) -> None:
    """Told, he strikes in two to six seconds, the tip a ball's radius
    from the ball's middle at that moment and not before."""
    adversary = self.told()
    takes = adversary.meets - adversary.clock
    self.assertTrue(2.0 < takes < 6.0, takes)
    while adversary.clock + FRAME < adversary.meets:
      adversary.advance(FRAME, True)
      self.assertIsNone(adversary.over())
      self.assertGreater(math.dist(adversary.joints()['tip'], WHITE), 30.0)
    adversary.advance(adversary.meets - adversary.clock, True)
    self.assertEqual(adversary.over(), 0.0)
    self.assertAlmostEqual(math.dist(adversary.joints()['tip'], WHITE),
                           30.75, 1)
    #  The game does not let him strike: he waits there.
    adversary.advance(FRAME, True)
    self.assertAlmostEqual(adversary.over(), FRAME)
    adversary.held()
    self.assertEqual(adversary.over(), 0.0)

  def test_waits_for_the_balls(self) -> None:
    """While balls still roll he walks and bends, but his hand comes no
    nearer the cloth than his clock lets it; once they lie he goes on."""
    adversary = self.told()
    for _ in range(600):
      adversary.advance(FRAME, False)
    left = adversary.meets - adversary.clock
    self.assertGreater(left, 1.6)
    hand = adversary.joints()['leftHand']
    self.assertGreater(hand[1], 20.0)
    adversary.advance(1.0, True)
    self.assertAlmostEqual(adversary.meets - adversary.clock, left - 1.0)

  def test_goes_on(self) -> None:
    """After his stroke he gets up, and begins the next turn from where
    he is: no joint jumps from the one into the other."""
    adversary = self.told()
    while adversary.over() is None:
      adversary.advance(FRAME, True)

    def shown(seconds: float) -> dict:
      """White rolling off, the others lying."""
      far = 1200.0 * max(adversary.clock - met + seconds, 0.0)
      place = (WHITE[0] + min(far, 700.0) * AIM[0], WHITE[1],
               WHITE[2] + min(far, 700.0) * AIM[2])
      return {**BALLS, 'white': place}

    met = adversary.meets
    adversary.struck(shown)
    self.assertEqual(adversary.meets, math.inf)
    self.assertIsNone(adversary.over())
    self.assertFalse(adversary.ready())
    while not adversary.ready():
      adversary.advance(FRAME, True)
    self.assertGreater(adversary.joints()['head'][1], 700.0)
    before = adversary.joints()
    adversary.begins('white', shown(0.0), (), EYE, EYE)
    last = before
    for _ in range(90):
      joints = adversary.joints()
      apart = max(math.dist(joints[name], last[name]) for name in joints)
      self.assertLess(apart, 140.0)
      last = joints
      adversary.advance(FRAME, True)
    first = max(math.dist(before[name], place)
                for name, place in before.items())
    self.assertEqual(first, 0.0)
