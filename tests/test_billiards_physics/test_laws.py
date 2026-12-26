"""
TestLaws covers the learned table's three laws as they are before
anything is taught, the plain laws they are written round: the cloth
grips a sliding ball with a fifth of its weight until it rolls with
five sevenths of its speed, slows a rolling one by the book's rolling
resistance and leaves its way straight; a ball square into a cushion
is in it a hundredth of a second, sinks a tenth of its width and
comes back along its way with most of its speed; the cushion holds
what it took of the ball's energy meanwhile and gives no more back; a
table played is the same played in pieces, its balls' places, speeds
and spins carried on; two balls meeting are together a quarter of a
thousandth of a second, pressed a sixth of a millimetre; a full stun
hit stops ball 1; right side on ball 1 sends ball 2 to the left and
turns it the other way; a ball coming along a cushion with running
side leaves it faster along it; a ball with draw or with side loses
energy at a cushion, and its frictions work against its slips; the
table is small; and a table played forward keeps its balls on the
cloth, losing energy.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import torch

from worQt.billiards_physics import GRAVITY, LENGTH, RADIUS, REACH, WIDTH
from worQt.billiards_physics import Physics

from . import PhysicsTest


class TestLaws(PhysicsTest):
  """
  TestLaws covers 'ClothLaw', 'CushionLaw', 'CollisionLaw' and
  'Physics' as they begin.
  """

  def test_small(self) -> None:
    """The table is a few thousand numbers, not heavy to run."""
    self.assertLess(Physics().size(), 5000)
    self.assertGreater(Physics().size(), 1000)

  def test_cloth(self) -> None:
    """A ball sliding without spin is gripped by a fifth of its weight
    until it rolls, with five sevenths of its speed; rolling, it slows
    by the rolling resistance and keeps its way."""
    physics = Physics()
    ball = torch.tensor(((0.0, 0.0, 0.6, 0.8, 0.0, 0.0, 0.0),))
    with torch.no_grad():
      soon = physics.cloth.rubbed(ball, 0.01)
      slip = math.hypot(float(soon[0, 2] - RADIUS * soon[0, 5]),
                        float(soon[0, 3] + RADIUS * soon[0, 4]))
      self.assertAlmostEqual(slip, 1.0 - 3.5 * 0.2 * GRAVITY * 0.01, 5)
      later = physics.rolledOn(ball, 0.4, 0.004)
      speed = math.hypot(float(later[0, 2]), float(later[0, 3]))
      self.assertAlmostEqual(speed, 5.0 / 7.0, 1)
      self.assertAlmostEqual(float(later[0, 2] / later[0, 3]), 0.75, 4)
      self.assertAlmostEqual(float(later[0, 2] - RADIUS * later[0, 5]),
                             0.0, 4)
      on = physics.rolledOn(later, 1.0, 0.01)
      lost = speed - math.hypot(float(on[0, 2]), float(on[0, 3]))
      self.assertAlmostEqual(lost, 5.0 / 7.0 * 0.01 * GRAVITY, 3)
      self.assertAlmostEqual(float(on[0, 2] / on[0, 3]), 0.75, 4)

  def test_cushion(self) -> None:
    """A ball rolling square into the foot cushion comes straight back
    with most of its speed; one sliding in without spin and without
    the cloth's rub would come back with nine tenths; one coming
    along it with running side leaves faster along it than one
    without."""
    physics = Physics()
    with torch.no_grad():
      ball = torch.tensor(((0.7, REACH, 0.0, -2.0, 2.0 / RADIUS, 0.0,
                            0.0),))
      back = physics.bounced(ball, 2)
      self.assertGreater(float(back[0, 3]), 1.6)
      self.assertLess(float(back[0, 3]), 1.9)
      self.assertAlmostEqual(float(back[0, 2]), 0.0, 6)
      self.assertAlmostEqual(float(back[0, 6]), 0.0, 6)
      plain = torch.tensor(((1.0, -1.0, 1.0 / RADIUS, 1.0 / RADIUS, 0.0),))
      running = plain.clone()
      running[0, 4] = -40.0
      self.assertGreater(float(physics.struck(running)[0, 0]),
                         float(physics.struck(plain)[0, 0]) + 0.05)
      away = torch.tensor(((0.3, 1.0, 5.0, 5.0, 5.0),))
      self.assertTrue(torch.equal(physics.struck(away), away))

  def test_cushion_in_time(self) -> None:
    """A ball sliding square into a cushion at 2 m/s is in it about a
    hundredth of a second and sinks about a tenth of its width, the
    table stepping finely meanwhile; the energy of its motion and what
    the cushion's spring holds never rises on the way; and the ball
    comes out as 'struck' has it."""
    physics = Physics()
    start = torch.tensor((((0.7, REACH + 0.004, 0.0, -2.0, 0.0, 0.0,
                            0.0),),))
    with torch.no_grad():
      balls, deepest, within, energies = start, 0.0, 0, []
      for _ in range(40):
        balls = physics.played(balls, 0.0005)
        depth = REACH - float(balls[0, 0, 1])
        deepest = max(deepest, depth)
        within += 1 if depth > 0.0 else 0
        energies.append(float(physics.energyOf(balls)))
      self.assertGreater(deepest, 0.005)
      self.assertLess(deepest, 0.007)
      self.assertGreater(within * 0.0005, 0.008)
      self.assertLess(within * 0.0005, 0.012)
      self.assertGreater(float(balls[0, 0, 3]), 1.5)
      for before, after in zip(energies, energies[1:]):
        self.assertLessEqual(after, before * (1.0 + 1e-4))
      self.assertLess(energies[-1], 0.9 * energies[0])
      #  The same ball, seen from the cushion and just touching it.
      came = torch.tensor(((0.0, -float(balls.new_tensor(2.0)), 0.0, 0.0,
                            0.0),))
      touching = torch.tensor((((0.7, REACH, 0.0, -2.0, 0.0, 0.0,
                                 0.0),),))
      left = physics.struck(came)
      played = physics.played(touching, 0.02)
      self.assertAlmostEqual(float(left[0, 1]), float(played[0, 0, 3]), 1)
      self.assertEqual(physics.impulsesOf(came).shape, (1, 6))
      works = physics.worksOf(came)
      self.assertEqual(works.shape, (1, 3))
      self.assertLess(float(works.max()), 1e-6)

  def test_steps_carry_on(self) -> None:
    """Three balls played for a quarter of a second in one go and in
    five pieces end the same: each step takes up the places, speeds
    and spins the last one left."""
    physics = Physics()
    balls = torch.tensor((((0.4, 0.5, 2.5, 3.0, 20.0, -30.0, 40.0),
                           (0.9, 1.4, -3.0, -1.0, 0.0, 0.0, -60.0),
                           (0.7, 2.3, 0.5, -4.0, 50.0, 10.0, 0.0)),))
    with torch.no_grad():
      whole = physics.played(balls, 0.25)
      pieces = balls
      for _ in range(5):
        pieces = physics.played(pieces, 0.05)
      self.assertLess(float((whole - pieces)[..., 0:2].abs().max()), 2e-3)
      self.assertLess(float((whole - pieces)[..., 2:4].abs().max()), 2e-2)

  def test_cushion_takes_energy(self) -> None:
    """Fast balls with draw, sliding and rolling, with side and
    without, square on and at an angle, each leave the cushion with
    less energy than they came with, yet with most of it; and the
    cushion pushes every one of them."""
    physics = Physics()
    rows = []
    for angle in (0.0, 0.5, 1.0):
      for roll in (-1.0, 0.0, 1.0):
        for side in (-60.0, 0.0, 60.0):
          across, into = 4.0 * math.sin(angle), 4.0 * math.cos(angle)
          rows.append((across, -into, roll * into / RADIUS,
                       roll * across / RADIUS, side))
    came = torch.tensor(rows)
    with torch.no_grad():
      left = physics.struck(came)
      impulses = physics.impulsesOf(came)

    def energyOf(ball: torch.Tensor) -> torch.Tensor:
      """The energy of balls seen from the cushion, over half the mass."""
      return (ball[:, 0:2] ** 2).sum(-1) + 0.4 * RADIUS ** 2 * (
        ball[:, 2:5] ** 2).sum(-1)

    kept = energyOf(left) / energyOf(came)
    self.assertLess(float(kept.max()), 0.999)
    self.assertGreater(float(kept.min()), 0.3)
    self.assertGreater(float(impulses[:, 0].min()), 0.0)

  def test_collision(self) -> None:
    """A full hit without spin stops ball 1 nearly dead; right side on
    ball 1 sends ball 2 a little to the left and turns it the other
    way, and takes a little of ball 1's own spin."""
    physics = Physics()
    with torch.no_grad():
      one = torch.tensor(((0.5, 0.5, 0.0, 2.0, 0.0, 0.0, 0.0),))
      other = torch.tensor(((0.5, 0.5 + 2.0 * RADIUS, 0.0, 0.0, 0.0, 0.0,
                             0.0),))
      first, second = physics.collided(one, other)
      self.assertAlmostEqual(float(first[0, 3]), 0.05, 2)
      self.assertAlmostEqual(float(second[0, 3]), 1.95, 2)
      one[0, 6] = 30.0
      first, second = physics.collided(one, other)
      self.assertLess(float(second[0, 2]), -0.01)
      self.assertLess(float(second[0, 6]), -0.5)
      self.assertLess(float(first[0, 6]), 30.0)
      self.assertGreater(float(first[0, 2]), 0.01)

  def test_meeting_in_time(self) -> None:
    """Two balls meeting at 2 m/s are together about a quarter of a
    thousandth of a second and pressed a sixth of a millimetre into
    each other, the table stepping at its finest meanwhile; the energy
    of their motion and what the spring between them holds never rises
    on the way; and they part as 'parted' has it."""
    physics = Physics()
    start = torch.tensor((((0.5, 0.5, 0.0, 2.0, 0.0, 0.0, 0.0),
                           (0.5, 0.5 + 2.0 * RADIUS + 0.0002, 0.0, 0.0,
                            0.0, 0.0, 0.0)),))
    with torch.no_grad():
      balls, deepest, within, energies = start, 0.0, 0, []
      for _ in range(60):
        balls = physics.played(balls, 0.00001)
        overlap = 2.0 * RADIUS - float(balls[0, 1, 1] - balls[0, 0, 1])
        deepest = max(deepest, overlap)
        within += 1 if overlap > 0.0 else 0
        energies.append(float(physics.energyOf(balls)))
      self.assertGreater(deepest, 0.0001)
      self.assertLess(deepest, 0.0002)
      self.assertGreater(within * 0.00001, 0.0002)
      self.assertLess(within * 0.00001, 0.0003)
      for before, after in zip(energies, energies[1:]):
        self.assertLessEqual(after, before * (1.0 + 2e-3))
      self.assertLess(energies[-1], 0.97 * energies[0])
      self.assertAlmostEqual(float(balls[0, 0, 3]), 0.05, 2)
      self.assertAlmostEqual(float(balls[0, 1, 3]), 1.95, 2)
      one = torch.tensor(((0.0, 2.0, 0.0, 0.0, 0.0),))
      still = torch.zeros(1, 5)
      first, second = physics.parted(one, still)
      self.assertAlmostEqual(float(second[0, 1]), float(balls[0, 1, 3]), 2)
      self.assertEqual(physics.metImpulsesOf(one, still).shape, (1, 9))
      works = physics.metWorksOf(one, still)
      self.assertEqual(works.shape, (1, 2))
      self.assertLess(float(works.max()), 1e-6)
      apart = torch.tensor(((0.0, -1.0, 0.0, 0.0, 0.0),))
      first, second = physics.parted(apart, still)
      self.assertTrue(torch.equal(first, apart))
      self.assertTrue(torch.equal(second, still))

  def test_played(self) -> None:
    """Three balls played for a second and a half stay on the cloth,
    apart, with less energy than they began with, and at rest stay as
    they lie."""
    physics = Physics()
    balls = torch.tensor((((0.4, 0.5, 2.5, 3.0, 20.0, -30.0, 40.0),
                           (0.9, 1.4, -3.0, -1.0, 0.0, 0.0, -60.0),
                           (0.7, 2.3, 0.5, -4.0, 50.0, 10.0, 0.0)),))
    with torch.no_grad():
      had = float(physics.energyOf(balls))
      after = physics.played(balls, 1.5, 0.002)
      self.assertLess(float(physics.energyOf(after)), had)
      self.assertGreaterEqual(float(after[..., 0].min()), REACH - 1e-6)
      self.assertLessEqual(float(after[..., 0].max()), WIDTH - REACH + 1e-6)
      self.assertGreaterEqual(float(after[..., 1].min()), REACH - 1e-6)
      self.assertLessEqual(float(after[..., 1].max()),
                           LENGTH - REACH + 1e-6)
      for i in range(3):
        for j in range(i + 1, 3):
          gap = after[0, i, 0:2] - after[0, j, 0:2]
          self.assertGreaterEqual(float((gap * gap).sum().sqrt()),
                                  2.0 * RADIUS - 1e-5)
      still = torch.cat((balls[..., 0:2], torch.zeros(1, 3, 5)), -1)
      self.assertTrue(torch.equal(physics.played(still, 0.2, 0.002),
                                  still))
