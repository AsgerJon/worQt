"""
TestHardRules covers the hard rules of the learned table (the user: "A
list of rules that the physics simulator above must obey. These are
*hard* rules"): every rule holds on a table that has learned nothing
and on tables that have learned nonsense, a little and a lot, whatever
situations are drawn; each rule has a name of its own and a statement;
a rule's search does find a breach where one is made, a table whose
cushion pushes a ball out harder than it took it in, and one whose
cushion rubs a ball the way it already slips; and a rule with no room
below nought.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import torch

from worQt.billiards_physics import CushionLaw, HardRule, Physics
from worQt.billiards_physics import hardRules

from . import PhysicsTest, nonsense


class TestHardRules(PhysicsTest):
  """
  TestHardRules covers 'HardRule' and 'hardRules': the rules hold by
  how the table is built, not by what it has learned.
  """

  #  Every rule is tried on thousands of situations and on tables
  #  played a step of time after a step, four tables over and more:
  #  ten minutes and more on one busy core.
  __time_out__ = 1500.0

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
    law made to break it, here a cushion whose spring pushes a ball
    out twice as hard as it took it in."""

    class Lively(CushionLaw):
      """A cushion that gives back more than it took."""

      def forces(self, ball: torch.Tensor,
                 depth: torch.Tensor) -> torch.Tensor:
        """The plain forces, the push doubled for a ball going out."""
        told = CushionLaw.forces(self, ball, depth)
        twice = torch.where(ball[..., 1] > 0.0, 2.0, 1.0)
        return told * twice.unsqueeze(-1)

    physics = Physics()
    physics.cushion = Lively()
    named = {rule.name(): rule for rule in hardRules()}
    self.assertFalse(named['no energy of nothing'].holds(physics, 5))
    self.assertFalse(named['no contact gives energy'].holds(physics, 5))
    self.assertTrue(named['rigid spheres'].holds(physics, 5))
    self.assertTrue(named['momentum is traded'].holds(physics, 5))

  def test_a_helping_friction_is_found(self) -> None:
    """A cushion whose nose rubs every ball the way it already slips
    is a rigid sphere's and only pushes, its friction within its
    share, yet it breaks the rule that no contact gives energy."""

    class Helping(CushionLaw):
      """A cushion whose friction helps the slip along."""

      def forces(self, ball: torch.Tensor,
                 depth: torch.Tensor) -> torch.Tensor:
        """The plain forces, the two frictions turned round."""
        told = CushionLaw.forces(self, ball, depth)
        return told * told.new_tensor((1.0, -1.0, -1.0))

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
