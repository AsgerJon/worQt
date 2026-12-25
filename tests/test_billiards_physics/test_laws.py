"""
TestLaws covers the learned table's three laws as they are before
anything is taught, the plain laws they are written round: the cloth
grips a sliding ball with a fifth of its weight until it rolls with
five sevenths of its speed, slows a rolling one by the book's rolling
resistance and leaves its way straight; a ball square into a cushion
comes back along its way with nine tenths of its speed; a full stun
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
    with nine tenths of its speed; one coming along it with running
    side leaves faster along it than one without."""
    physics = Physics()
    with torch.no_grad():
      ball = torch.tensor(((0.7, REACH, 0.0, -2.0, 2.0 / RADIUS, 0.0,
                            0.0),))
      back = physics.bounced(ball, 2)
      self.assertAlmostEqual(float(back[0, 3]), 1.8, 5)
      self.assertAlmostEqual(float(back[0, 2]), 0.0, 6)
      self.assertAlmostEqual(float(back[0, 6]), 0.0, 6)
      plain = torch.tensor(((1.0, -1.0, 1.0 / RADIUS, 1.0 / RADIUS, 0.0),))
      running = plain.clone()
      running[0, 4] = -40.0
      self.assertGreater(float(physics.cushion.struck(running)[0, 0]),
                         float(physics.cushion.struck(plain)[0, 0]) + 0.05)
      away = torch.tensor(((0.3, 1.0, 5.0, 5.0, 5.0),))
      self.assertTrue(torch.equal(physics.cushion.struck(away), away))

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
      left = physics.cushion.struck(came)
      impulses = physics.cushion.impulsesOf(came)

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
      self.assertAlmostEqual(float(first[0, 3]), 0.05, 4)
      self.assertAlmostEqual(float(second[0, 3]), 1.95, 4)
      one[0, 6] = 30.0
      first, second = physics.collided(one, other)
      self.assertLess(float(second[0, 2]), -0.01)
      self.assertLess(float(second[0, 6]), -0.5)
      self.assertLess(float(first[0, 6]), 30.0)
      self.assertGreater(float(first[0, 2]), 0.01)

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
