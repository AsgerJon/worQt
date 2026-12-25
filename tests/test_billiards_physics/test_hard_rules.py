"""
TestHardRules covers the hard rules of the learned table (the user: "A
list of rules that the physics simulator above must obey. These are
*hard* rules"): every rule holds on a table that has learned nothing
and on tables that have learned nonsense, a little and a lot, whatever
situations are drawn; each rule has a name of its own and a statement;
a rule's search does find a breach where one is made, a table whose
cushion is told to give energy, and one whose cushion rubs a ball the
way it already slips; and a rule with no room below nought.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import torch

from worQt.billiards_physics import MASS, NOSE, RADIUS
from worQt.billiards_physics import HardRule, Physics, hardRules

from . import PhysicsTest, nonsense


class TestHardRules(PhysicsTest):
  """
  TestHardRules covers 'HardRule' and 'hardRules': the rules hold by
  how the table is built, not by what it has learned.
  """

  #  Every rule is tried on thousands of situations and on tables
  #  played, four tables over: a few minutes on one busy core.
  __time_out__ = 420.0

  def test_listed(self) -> None:
    """The rules are told apart by their names and each says what it
    demands."""
    rules = hardRules()
    self.assertGreaterEqual(len(rules), 12)
    self.assertEqual(len({rule.name() for rule in rules}), len(rules))
    for rule in rules:
      self.assertIsInstance(rule, HardRule)
      self.assertGreater(len(rule.statement()), 30)
      self.assertGreaterEqual(rule.tolerance(), 0.0)

  def test_untaught(self) -> None:
    """A table that has learned nothing obeys every rule."""
    physics = Physics()
    for rule in hardRules():
      self.assertTrue(rule.holds(physics, 1),
                      (rule.name(), rule.breach(physics, 1)))

  def test_nonsense(self) -> None:
    """Tables that have learned nonsense, a little and a lot, obey
    every rule all the same."""
    for seed, much in ((2, 0.3), (3, 1.5), (4, 4.0)):
      physics = nonsense(seed, much)
      for rule in hardRules():
        self.assertTrue(rule.holds(physics, seed),
                        (seed, much, rule.name(),
                         rule.breach(physics, seed)))

  def test_a_breach_is_found(self) -> None:
    """The search is no empty promise: a rule finds the breach of a
    law made to break it, here a cushion sending every ball back
    twice as fast."""

    class Lively(torch.nn.Module):
      """A cushion that doubles what comes at it."""

      def struck(self, inward: torch.Tensor) -> torch.Tensor:
        """Every ball back at twice its speed off the cushion."""
        out = inward.clone()
        out[..., 1] = -2.0 * inward[..., 1]
        return out

      def impulsesOf(self, inward: torch.Tensor) -> torch.Tensor:
        """No impulses told."""
        return torch.zeros(*inward.shape[:-1], 6)

      def noseGrip(self, ) -> torch.Tensor:
        """No grip."""
        return torch.zeros(())

      def slateGrip(self, ) -> torch.Tensor:
        """No grip."""
        return torch.zeros(())

    physics = Physics()
    physics.cushion = Lively()
    named = {rule.name(): rule for rule in hardRules()}
    self.assertFalse(named['no energy of nothing'].holds(physics, 5))
    self.assertFalse(named['rigid spheres'].holds(physics, 5))
    self.assertTrue(named['momentum is traded'].holds(physics, 5))

  def test_a_helping_friction_is_found(self) -> None:
    """A cushion whose nose rubs every ball the way it already slips
    along it is a rigid sphere's and only pushes, yet it breaks the
    rule that no contact gives energy."""
    sine = (NOSE - RADIUS) / RADIUS
    cosine = math.sqrt(1.0 - sine * sine)
    reach = RADIUS / (0.4 * MASS * RADIUS * RADIUS)

    class Helping(torch.nn.Module):
      """A cushion whose friction helps the slip along."""

      def impulsesOf(self, inward: torch.Tensor) -> torch.Tensor:
        """A plain push, and a tenth of it along the cushion, the way
        the ball's surface slips there."""
        vt, vn, _, wn, wz = inward.unbind(-1)
        push = MASS * 1.9 * (-vn).clamp_min(0.0) / cosine
        slip = vt + RADIUS * (wn * sine + wz * cosine)
        nothing = torch.zeros_like(push)
        return torch.stack((push, nothing, 0.1 * push * torch.sign(slip),
                            push * sine, nothing, nothing), -1)

      def struck(self, inward: torch.Tensor) -> torch.Tensor:
        """The ball after those impulses, each at its lever."""
        push, _, along, _, _, _ = self.impulsesOf(inward).unbind(-1)
        vt, vn, wt, wn, wz = inward.unbind(-1)
        return torch.stack((vt + along / MASS, vn + cosine * push / MASS,
                            wt, wn + reach * sine * along,
                            wz + reach * cosine * along), -1)

      def noseGrip(self, ) -> torch.Tensor:
        """A grip the friction is within."""
        return torch.full((), 0.14)

      def slateGrip(self, ) -> torch.Tensor:
        """No grip."""
        return torch.zeros(())

    physics = Physics()
    named = {rule.name(): rule for rule in hardRules()}
    self.assertTrue(named['no contact gives energy'].holds(physics, 6))
    physics.cushion = Helping()
    self.assertFalse(named['no contact gives energy'].holds(physics, 6))
    self.assertTrue(named['rigid spheres'].holds(physics, 6))
    self.assertTrue(named['pushes only'].holds(physics, 6))
    self.assertTrue(named['friction within its share'].holds(physics, 6))

  def test_raises(self) -> None:
    """A rule is given no room below nought."""
    with self.assertRaises(ValueError):
      HardRule('a', 'b', lambda physics, chance: 0.0, -1.0)
