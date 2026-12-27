"""
TestHardRules covers the hard rules of the learned table (the user: "A
list of rules that the physics simulator above must obey. These are
*hard* rules"): every rule holds on a table that has learned nothing
and on tables that have learned nonsense, a little and a lot, whatever
situations are drawn; each rule has a name of its own and a statement;
a rule's search does find a breach where one is made, a table whose
cushion pushes a ball out harder than it took it in, one whose cushion
rubs a ball the way it already slips, tables broken in the ways heights
are easily got wrong, a cloth that knows how fast a ball travels, a
cushion that needs its wall, and five more that rules once passed over; and
a rule with no room below nought.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import torch

from worQt.billiards_physics import ClothLaw, CollisionLaw, CushionLaw
from worQt.billiards_physics import HardRule, Physics, REACH, hardRules

from . import PhysicsTest, nonsense


class TestHardRules(PhysicsTest):
  """
  TestHardRules covers 'HardRule' and 'hardRules': the rules hold by
  how the table is built, not by what it has learned.
  """

  #  Every rule is tried on thousands of situations and on tables
  #  played a step of time after a step, four tables over and more:
  #  ten minutes and more on one busy core.
  __time_out__ = 2400.0

  def obeys(self, physics: Physics, seed: int, *names: str) -> None:
    """The 'obeys' method asserts that the table 'physics' obeys the
    rules of these 'names', every rule where none is given."""
    for rule in hardRules():
      if not names or rule.name() in names:
        breach = rule.breach(physics, seed)
        self.assertLessEqual(breach, rule.tolerance(), (seed, rule.name()))

  def breaks(self, physics: Physics, seed: int, *names: str) -> None:
    """The 'breaks' method asserts that a breach of each of the rules of
    these 'names' is found on the table 'physics'."""
    named = {rule.name(): rule for rule in hardRules()}
    for name in names:
      self.assertFalse(named[name].holds(physics, seed), name)

  def test_listed(self) -> None:
    """The rules are told apart by their names and each says what it
    demands."""
    rules = hardRules()
    self.assertGreaterEqual(len(rules), 21)
    self.assertEqual(len({rule.name() for rule in rules}), len(rules))
    for rule in rules:
      self.assertIsInstance(rule, HardRule)
      self.assertGreater(len(rule.statement()), 30)
      self.assertGreaterEqual(rule.tolerance(), 0.0)

  def test_untaught(self) -> None:
    """A table that has learned nothing obeys every rule."""
    self.obeys(Physics(), 1)

  def test_nonsense(self) -> None:
    """Tables that have learned nonsense, a little and a lot, obey
    every rule all the same."""
    for seed, much in ((2, 0.3), (3, 1.5), (4, 4.0)):
      self.obeys(nonsense(seed, much), seed)

  def test_a_breach_is_found(self) -> None:
    """The search is no empty promise: a rule finds the breach of a
    law made to break it, here a cushion whose spring pushes a ball
    out twice as hard as it took it in."""

    class LivelyCushion(CushionLaw):
      """A cushion that gives back more than it took."""

      def forces(self, ball: torch.Tensor,
                 depth: torch.Tensor) -> torch.Tensor:
        """The plain forces, the push doubled for a ball going out."""
        told = CushionLaw.forces(self, ball, depth)
        twice = torch.where(ball[..., 1] > 0.0, 2.0, 1.0)
        return told * twice.unsqueeze(-1)

    physics = Physics()
    physics.cushion = LivelyCushion()
    self.breaks(physics, 5, 'no energy of nothing',
                'no contact gives energy')
    self.obeys(physics, 5, 'rigid spheres', 'momentum is traded')

  def test_a_helping_friction_is_found(self) -> None:
    """A cushion whose nose rubs every ball the way it already slips
    is a rigid sphere's and only pushes, its friction within its
    share, yet it breaks the rule that no contact gives energy."""

    class HelpingCushion(CushionLaw):
      """A cushion whose friction helps the slip along."""

      def forces(self, ball: torch.Tensor,
                 depth: torch.Tensor) -> torch.Tensor:
        """The plain forces, the two frictions turned round."""
        told = CushionLaw.forces(self, ball, depth)
        return told * told.new_tensor((1.0, -1.0, -1.0))

    physics = Physics()
    self.obeys(physics, 6, 'no contact gives energy')
    physics.cushion = HelpingCushion()
    self.breaks(physics, 6, 'no contact gives energy')
    self.obeys(physics, 6, 'rigid spheres', 'pushes only',
               'friction within its share')

  def test_wrong_heights_are_found(self) -> None:
    """Four tables wrong about heights are each found out: a cloth that
    rubs a ball in the air, a slate that gives a landing back more than
    it took, two balls whose friction forgets how they pass each other
    up and down, and a nose that presses a ball at any height as it
    presses one on the bed."""

    class ClingingCloth(ClothLaw):
      """A cloth that rubs every ball as if it lay on it."""

      def rubbed(self, balls: torch.Tensor, seconds: float | torch.Tensor,
                 load: torch.Tensor = None) -> torch.Tensor:
        """The plain rub, under the ball's weight whatever its load."""
        return ClothLaw.rubbed(self, balls, seconds)

    class ForgetfulBalls(CollisionLaw):
      """Two balls that do not feel each other's speeds up."""

      def forces(self, one: torch.Tensor, other: torch.Tensor,
                 overlap: torch.Tensor) -> torch.Tensor:
        """The plain forces of balls neither rising nor falling."""
        return CollisionLaw.forces(self, one[..., 0:5], other[..., 0:5],
                                   overlap)

    class LevelNose(CushionLaw):
      """A nose as high over every ball's middle as over a lying one's."""

      @staticmethod
      def loadOf(forces: torch.Tensor,
                 height: torch.Tensor = None) -> torch.Tensor:
        """The plain load of a ball on the bed."""
        return CushionLaw.loadOf(forces)

    physics = Physics()
    physics.cloth = ClingingCloth()
    self.breaks(physics, 7, 'flight')
    physics = Physics()
    physics.slate.eased = -0.1 * physics.slate.eased
    self.breaks(physics, 7, 'a hop dies', 'no contact gives energy')
    physics = Physics()
    physics.collision = ForgetfulBalls()
    self.breaks(physics, 7, 'no way is up in the air')
    self.obeys(physics, 7, 'momentum is traded')
    physics = Physics()
    physics.cushion = LevelNose()
    self.breaks(physics, 7, 'rigid spheres')

  def test_wrong_laws_are_found(self) -> None:
    """A cloth that rubs a fast ball a tenth less than a slow one is found
    out, and so is one that takes the side off it sooner; and a cushion
    without the harder spring of packed rubber runs its hard balls into the
    wall that is only there to hold them."""

    class KnowingCloth(ClothLaw):
      """A cloth that knows a ball that travels faster than 3 m/s."""

      def rubbed(self, balls: torch.Tensor, seconds: float | torch.Tensor,
                 load: torch.Tensor = None) -> torch.Tensor:
        """The plain rub, its slip a tenth less rubbed under one."""
        fast = torch.hypot(balls[..., 2], balls[..., 3]) > 3.0
        return ClothLaw.rubbed(self, balls, seconds,
                               load * torch.where(fast, 0.9, 1.0))

    class WearingCloth(ClothLaw):
      """A cloth that takes the side off a fast ball sooner."""

      def rubbed(self, balls: torch.Tensor, seconds: float | torch.Tensor,
                 load: torch.Tensor = None) -> torch.Tensor:
        """The plain rub, a tenth of the wear more under one."""
        left = ClothLaw.rubbed(self, balls, seconds, load)
        fast = torch.hypot(balls[..., 2], balls[..., 3]) > 3.0
        worn = left[..., 6] - balls[..., 6]
        side = left[..., 6] + torch.where(fast, 0.1, 0.0) * worn
        return torch.cat((left[..., 0:6], side.unsqueeze(-1)), -1)

    knows, needed = ('the cloth does not know how fast a ball travels',
                     'the wall is never needed')
    physics = Physics()
    self.obeys(physics, 9, knows, needed)
    for kind in (KnowingCloth, WearingCloth):
      physics.cloth = kind()
      self.breaks(physics, 9, knows)
    physics.cushion.HARD = 0.0
    self.breaks(physics, 9, needed)

  def test_what_was_not_seen(self) -> None:
    """Faults that rules once passed over are found: a cushion that never
    pushes, whose balls the wall behind it holds, and two balls too soft to
    keep each other off; a ball that hangs in the rubber; a cushion that
    sends balls off along it unlike the others, but only as a table is
    played; two balls that part from a slow
    touch faster than they met; and a cloth whose resistance to rolling
    grows with how fast the ball travels."""

    class DraggingCloth(ClothLaw):
      """A cloth that slows a fast ball's roll sooner."""

      def rubbed(self, balls: torch.Tensor, seconds: float | torch.Tensor,
                 load: torch.Tensor = None) -> torch.Tensor:
        """The plain rub, a hundredth of the roll less for each m/s."""
        left = ClothLaw.rubbed(self, balls, seconds, load)
        fast = torch.hypot(balls[..., 2], balls[..., 3]).unsqueeze(-1)
        rolls = left[..., 4:6] * (1.0 - 1e-3 * fast)
        return torch.cat((left[..., 0:4], rolls, left[..., 6:7]), -1)

    overlap = 'no overlap, none past a cushion'
    physics = Physics()
    physics.cushion.forces = lambda ball, depth: torch.zeros_like(
      ball[..., 0:3])
    self.breaks(physics, 8, overlap)
    physics = Physics()
    soft = physics.collision.stiffnessOf
    physics.collision.stiffnessOf = lambda deep: 1e-3 * soft(deep)
    self.breaks(physics, 8, overlap)

    def hung(balls: torch.Tensor, *_: float) -> torch.Tensor:
      """The balls lying at rest eighteen millimetres in the rubber."""
      left = torch.zeros_like(balls)
      left[..., 0], left[..., 1] = 0.7, REACH - 0.018
      return left

    physics = Physics()
    physics.played = hung
    self.breaks(physics, 8, 'down or off')
    physics = Physics()
    kickOf = physics.kickOf

    def slick(seen: torch.Tensor, depth: torch.Tensor,
              seconds: torch.Tensor) -> tuple:
      """The plain kicks, but that the head cushion of a table played, the
      last of four, rubs no ball along it."""
      kick, forces = kickOf(seen, depth, seconds)
      if kick.dim() == 4:
        kick = kick.clone()
        kick[3, ..., (0, 3, 4)] = 0.0
      return kick, forces

    physics.kickOf = slick
    self.breaks(physics, 8, 'every cushion alike')
    self.obeys(physics, 8, 'rigid spheres')
    physics = Physics()
    plain = physics.collision.forces

    def lively(one: torch.Tensor, other: torch.Tensor,
               deep: torch.Tensor) -> torch.Tensor:
      """The plain forces, twice as hard where the two part slowly."""
      parts = other[..., 1] - one[..., 1]
      twice = torch.where((parts > 0.0) & (parts < 0.1), 2.0, 1.0)
      return plain(one, other, deep) * twice.unsqueeze(-1)

    physics.collision.forces = lively
    self.breaks(physics, 8, 'no contact gives energy')
    physics = Physics()
    physics.cloth = DraggingCloth()
    self.breaks(physics, 8,
                'the cloth does not know how fast a ball travels')

  def test_raises(self) -> None:
    """A rule is given no room below nought."""
    with self.assertRaises(ValueError):
      HardRule('a', 'b', lambda physics, chance: 0.0, -1.0)
