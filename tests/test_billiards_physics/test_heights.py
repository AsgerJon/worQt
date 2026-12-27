"""
TestHeights covers the balls' heights: a ball is told by seven numbers
on the bed or by nine with its height and its speed up, and comes back
as it was told; on the bed the heights change nothing, to the last
digit; a ball in the air keeps its speed along the table and its spin to
the last digit, whatever goes on beside it, and flies over another
without a touch; a dropped ball comes back at half its speed however
finely it is stepped, its landing spread over many steps, and lies at
last, never gaining energy; top spin sends it off forward as it lands,
side leaves it on the spot; a ball rolling full into another is lifted
and drives the other down, both hop, and both lie again; one dropped on
top of another presses it into the slate and rolls off it; a ball sent
low at a cushion comes back, one sent over it is off the table, lies
still and touches nothing, and one that comes down on the cushion's top
comes back to the bed; into a corner a ball gains nothing either; a
stroke from above makes a ball hop, a level one does not; the slate
holds a ball pressed by no more than its weight, takes one pressed harder
on its spring, lets one go that is lifted and never pulls; a ball driven
hard at a cushion hops off it, as high if it came along the bed as if it
came a hair over it; and the ledger plays balls told both ways in one go.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import torch

from worQt.billiards_physics import BACK, ContactLedger, FINE, GRAVITY
from worQt.billiards_physics import MASS, Physics, RADIUS, REACH, STEP
from worQt.billiards_physics import WIDTH, offOf

from . import PhysicsTest


def lonely(*rows: tuple) -> torch.Tensor:
  """The 'lonely' function returns a table with one ball on it for each
  of 'rows': its nine numbers, those at the end nought where left out."""
  return torch.tensor([(tuple(row) + (0.0,) * (9 - len(row)),)
                       for row in rows])


class TestHeights(PhysicsTest):
  """
  TestHeights covers 'SlateLaw', 'offOf' and the heights 'Physics'
  carries.
  """

  def test_width(self) -> None:
    """Seven numbers come back as seven and nine as nine; any other
    count raises, and so does a ball in the air on the cloth alone, one
    that cannot land, one still in the air on its way down and one under
    the bed."""
    physics = Physics()
    ball = torch.tensor((((0.7, 1.4, 0.0, 1.0, 0.0, 0.0, 0.0),),))
    tall = torch.cat((ball, torch.tensor((((0.01, 0.0),),))), -1)
    with torch.no_grad():
      self.assertEqual(physics.played(ball, 0.01).shape, (1, 1, 7))
      self.assertEqual(physics.played(tall, 0.01).shape, (1, 1, 9))
      self.assertEqual(physics.landed(tall).shape, (1, 1, 9))
      self.assertEqual(physics.landImpulsesOf(tall).shape, (1, 1, 3))
      self.assertEqual(physics.landWorksOf(tall).shape, (1, 1, 2))
      self.assertEqual(physics.struck(torch.zeros(2, 5)).shape, (2, 5))
      seen = torch.zeros(2, 7)
      self.assertEqual(physics.struck(seen).shape, (2, 7))
      self.assertEqual(physics.impulsesOf(seen).shape, (2, 11))
      self.assertEqual(physics.worksOf(seen).shape, (2, 4))
      self.assertEqual(physics.metImpulsesOf(seen, seen).shape, (2, 16))
      self.assertEqual(physics.metWorksOf(seen, seen).shape, (2, 3))
      self.assertEqual(physics.metLineOf(seen, seen).shape, (2, 2))
      self.assertEqual(physics.rolledOn(ball, 0.02, 0.02).shape, (1, 1, 7))
      for work in (lambda: physics.played(tall[..., 0:8], 0.01),
                   lambda: physics.struck(torch.zeros(2, 6)),
                   lambda: physics.rolledOn(tall, 0.02, 0.02),
                   lambda: physics.landed(ball),
                   lambda: physics.landed(tall - tall.new_tensor(
                     (0.0,) * 8 + (1.0,))),
                   lambda: physics.cloth.rubbed(tall, 0.01),
                   lambda: physics.played(lonely(
                     (0.7, 1.4, 0.0, 0.0, 0.0, 0.0, 0.0, -0.01)), 0.01)):
        with self.assertRaises(ValueError):
          work()

  def test_nothing_changes_on_the_bed(self) -> None:
    """A ball nothing lifts goes the same way whether its height is
    told or not, through two cushions, to the last digit; and so does
    one beside a ball in the air, which has its heights carried."""
    physics = Physics()
    ball = torch.tensor((((0.1, 0.1, -3.0, -2.0, 60.0, -90.0, 40.0),),))
    tall = torch.cat((ball, torch.zeros(1, 1, 2)), -1)
    above = lonely((0.7, 1.4, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5))
    with torch.no_grad():
      flat = physics.played(ball, 0.2)
      told = physics.played(tall, 0.2)
      beside = physics.played(torch.cat((tall, above), 0), 0.2)[0:1]
    for each in (told, beside):
      self.assertTrue(torch.equal(each[..., 0:7], flat))
      self.assertEqual(float(each[..., 7:9].abs().max()), 0.0)

  def test_in_the_air(self) -> None:
    """A ball in the air keeps its speed along the table and its spin to
    the last digit while two balls under it meet, one of them in a
    cushion, and flies on over them without a touch; it falls as a
    thrown thing does."""
    physics = Physics()
    flying = (0.6, 0.3, 1.0, -0.5, 77.0, -33.0, 111.0, 0.35, 0.4)
    struck = (0.7, 0.2, 0.3, -4.0, 90.0, 10.0, 50.0, 0.0, 0.0)
    frozen = (0.705, 0.2 - 2.0 * RADIUS - 0.02, 0.0, 0.0, 0.0, 0.0, 0.0,
              0.0, 0.0)
    balls = torch.tensor(((flying, struck, frozen),))
    with torch.no_grad():
      after = physics.played(balls, 0.1)
      alone = physics.played(balls[:, 0:1], 0.1)
      under = physics.played(balls[:, 1:3], 0.1)
    self.assertTrue(torch.equal(after[0, 0, 2:7], balls[0, 0, 2:7]))
    self.assertTrue(torch.equal(alone[0, 0, 2:7], balls[0, 0, 2:7]))
    self.assertAlmostEqual(float(after[0, 0, 8]), 0.4 - 0.1 * GRAVITY, 5)
    self.assertAlmostEqual(float(after[0, 0, 7]),
                           0.35 + 0.04 - 0.005 * GRAVITY, 5)
    self.assertGreater(float((after[0, 1:3] - balls[0, 1:3])[:, 2:4].abs(
    ).min()), 0.01)
    self.assertLess(float((after[0, 1:3] - under[0]).abs().max()), 1e-3)

  def test_over_another(self) -> None:
    """A ball thrown over another, seventy millimetres up, comes down
    behind it, and the other has not stirred."""
    physics = Physics()
    balls = torch.tensor((((0.7, 1.0, 0.0, 2.0, 0.0, 0.0, 0.0, 0.07, 0.4),
                           (0.7, 1.12, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
                           ),))
    with torch.no_grad():
      after = physics.played(balls, 0.1)
    self.assertTrue(torch.equal(after[0, 1], balls[0, 1]))
    self.assertGreater(float(after[0, 0, 1]), 1.19)
    self.assertEqual(float(after[0, 0, 3]), 2.0)

  def test_dropped(self) -> None:
    """A ball dropped from five centimetres reaches the cloth at a metre
    a second after a tenth of a second and leaves it at half of that,
    at the table's steps and at half of them; what it has of energy
    never rises while it is in the air; the table's steps shrink before
    it lands, not after, and the landing is spread over many of them,
    none doing more than a third of it."""
    physics = Physics()
    dropped = lonely((0.7, 1.4, 0.0, 0.0, 0.0, 0.0, 0.0, 0.05))
    down = math.sqrt(2.0 * GRAVITY * 0.05)
    for fine in (FINE, 0.5 * FINE):
      ball, had, speeds, deepest = dropped, None, [0.0], 0.0
      owed = torch.zeros(1, 1, 2)
      with torch.no_grad():
        while speeds[-1] <= 0.0 or float(ball[0, 0, 7]) < 1e-6:
          span = physics._spanOf(ball, owed, STEP, fine, 0.05 * fine)
          before = ball
          ball, owed = physics._stepped(ball, owed, span)
          height, rising = (float(value) for value in ball[0, 0, 7:9])
          self.assertLess(len(speeds), 400)
          if height > physics.slate.sink:
            has = float(physics.energyOf(ball))
            self.assertLessEqual(has, (has if had is None else had) + 1e-7)
            had = has
          if float(before[0, 0, 7]) > 1e-6 >= height:
            self.assertAlmostEqual(speeds[-1], -down, 2)
            self.assertLessEqual(float(span), 1.001 * fine)
            touched = len(speeds)
          speeds.append(rising)
          deepest = min(deepest, height)
      self.assertAlmostEqual(speeds[-1] / down, physics.slate.LIVELY, 1)
      self.assertLess(abs(speeds[-1] / down - physics.slate.LIVELY), 0.02)
      landing = speeds[touched - 1:]
      self.assertGreaterEqual(len(landing), 10)
      most = max(abs(after - before) for before, after in zip(
        landing, landing[1:]))
      self.assertLess(most, (speeds[-1] + down) / 3.0)
      self.assertGreater(deepest, -0.0004)

  def test_lies_at_last(self) -> None:
    """Dropped from twenty centimetres a ball lies on the bed within
    seven tenths of a second, still up and down to the last digit, and
    the table is back at its longest steps."""
    physics = Physics()
    ball = lonely((0.7, 1.4, 0.0, 0.0, 0.0, 0.0, 0.0, 0.2))
    with torch.no_grad():
      ball = physics.played(ball, 0.7)
      self.assertEqual(ball[0, 0, 7:9].tolist(), [0.0, 0.0])
      span = physics._spanOf(ball, torch.zeros(1, 1, 2), STEP, FINE, FINE)
      self.assertAlmostEqual(float(span), STEP, 9)

  def test_landing_rubs(self) -> None:
    """A ball that lands with top spin and no speed runs off forward,
    with at most what the cloth's grip gives under the slate's push and
    never past rolling; one that lands with side alone bounces on the
    spot; and a landing takes energy, by the push and by the rub."""
    physics = Physics()
    sink = physics.slate.sink
    balls = lonely((0.7, 1.4, 0.0, 0.0, -100.0, 0.0, 0.0, sink, -1.0),
                   (0.7, 1.4, 0.0, 0.0, -10.0, 0.0, 0.0, sink, -1.0),
                   (0.7, 1.4, 0.0, 0.0, 0.0, 0.0, 100.0, sink, -1.0))
    with torch.no_grad():
      top, slow, side = physics.landed(balls)[:, 0]
      impulses = physics.landImpulsesOf(balls)[:, 0]
      works = physics.landWorksOf(balls)[:, 0]
    self.assertGreater(float(top[3]), 0.25)
    self.assertLess(float(top[3]), 0.2 * 1.5 + 0.01)
    self.assertAlmostEqual(float(slow[3] + RADIUS * slow[4]), 0.0, 5)
    self.assertLess(float(slow[3]), 2.0 / 7.0 * 10.0 * RADIUS)
    self.assertGreater(float(slow[3]), 0.8 * 2.0 / 7.0 * 10.0 * RADIUS)
    self.assertEqual(side[2:6].tolist(), [0.0, 0.0, 0.0, 0.0])
    self.assertLess(float(side[6]), 100.0)
    self.assertAlmostEqual(float(impulses[0, 0]), MASS * 1.5, 2)
    self.assertAlmostEqual(float(impulses[0, 2]), MASS * float(top[3]), 5)
    self.assertLess(float(works[:, 0].max()), -0.7 * 0.5 * MASS)
    self.assertLess(float(works[0, 1]), 0.0)

  def test_hop(self) -> None:
    """A ball rolling full into another at 2 m/s hops, ball 2 driven
    into the slate hops less, and both lie on the bed again soon."""
    physics = Physics()
    balls = torch.zeros(1, 2, 9)
    balls[0, 0, 0:5] = torch.tensor((0.7, 1.0, 0.0, 2.0, -2.0 / RADIUS))
    balls[0, 1, 0:2] = torch.tensor((0.7, 1.0001 + 2.0 * RADIUS))
    peak = torch.zeros(2)
    with torch.no_grad():
      for _ in range(60):
        balls = physics.played(balls, 0.0005)
        peak = torch.maximum(peak, balls[0, :, 7])
      self.assertGreater(float(peak[1]), 0.00001)
      self.assertGreater(float(peak[0]), 2.0 * float(peak[1]))
      self.assertLess(float(peak[0]), 0.002)
      balls = physics.played(balls, 0.1)
    self.assertEqual(float(balls[..., 7:9].abs().max()), 0.0)

  def test_on_top(self) -> None:
    """A ball dropped straight on top of another presses it into the
    slate and bounces there, no energy won, the speeds the two had along
    the table and their spins kept; a centimetre off it the ball falls to
    one side, and both lie on the bed in the end, apart."""
    physics = Physics()
    above = 2.0 * RADIUS + 0.02
    under = (0.7, 1.4, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    balls = torch.tensor((((0.7, 1.4, 0.0, 0.0, 0.0, 0.0, 9.0, above, 0.0),
                           under),
                          ((0.71, 1.4, 0.0, 0.0, 0.0, 0.0, 0.0, above,
                            0.0), under)))
    with torch.no_grad():
      had, low = physics.energyOf(balls), 0.0
      balls = physics.played(balls, 0.0635)
      for _ in range(20):
        balls = physics.played(balls, 0.0001)
        low = min(low, float(balls[0, 1, 7]))
      balls = physics.played(balls, 0.0045)
      self.assertLess(low, -0.00005)
      self.assertTrue(bool((physics.energyOf(balls) < had).all()))
      self.assertLess(float((balls[0, :, 0:6] - torch.tensor(
        under[0:6])).abs().max()), 1e-5)
      self.assertAlmostEqual(float(balls[0, 0, 6]), 9.0, 4)
      after = physics.played(balls[1:2], 1.0)[0]
    self.assertEqual(float(after[:, 7:9].abs().max()), 0.0)
    self.assertGreater(float((after[0, 0:2] - after[1, 0:2]).norm()),
                       2.0 * RADIUS)
    self.assertGreater(float(after[0, 0]), 0.7)

  def test_over_the_nose(self) -> None:
    """Sent level at a cushion at 2 m/s, a ball half a centimetre up
    comes back, and one four and a half up goes over it: more than fifty
    millimetres past the nose line it is off the table, lies still, has
    no energy left, and stays there however long one plays."""
    physics = Physics()
    balls = lonely((0.7, REACH + 0.01, 0.0, -2.0, 0.0, 0.0, 0.0, 0.005),
                   (0.7, REACH + 0.01, 0.0, -2.0, 5.0, 6.0, 7.0, 0.045))
    with torch.no_grad():
      after = physics.played(balls, 0.1)
      self.assertEqual(offOf(after)[:, 0].tolist(), [False, True])
      self.assertGreater(float(after[0, 0, 3]), 1.0)
      self.assertLess(float(after[1, 0, 1]), -BACK)
      self.assertGreater(float(after[1, 0, 1]), -BACK - 0.01)
      self.assertEqual(float(after[1, 0, 2:9].abs().max()), 0.0)
      self.assertEqual(float(physics.energyOf(after)[1]), 0.0)
      later = physics.played(after, 0.3)
    self.assertTrue(torch.equal(later[1], after[1]))

  def test_off_touches_nothing(self) -> None:
    """A ball off the table lies still in whatever state it is handed,
    told with its height or without, and no ball that comes to the same
    place feels it; the place alone tells it: over the cushion's top a
    ball is still in play."""
    physics = Physics()
    x = -BACK - 0.001
    self.assertEqual(offOf(torch.tensor((
      (x, 1.0), (-x - 2.0 * BACK, 1.0), (WIDTH + BACK + 0.001, 1.0),
      (0.7, 1.0)))).tolist(), [True, False, True, False])
    gone = (x, 1.0, 1.0, 1.0, 10.0, 10.0, 10.0, 0.02, 1.0)
    coming = (0.05, 1.0, -3.0, 0.0, 0.0, 0.0, 0.0, 0.06, 0.0)
    with torch.no_grad():
      beside = physics.played(torch.tensor(((gone, coming),)), 0.1)[0]
      alone = physics.played(torch.tensor(((coming,),)), 0.1)[0]
      flat = physics.played(torch.tensor((((gone[0:7]),),)), 0.01)[0, 0]
    still = torch.tensor(gone[0:2] + (0.0,) * 7)
    self.assertTrue(torch.equal(beside[0], still))
    self.assertTrue(torch.equal(flat, still[0:7]))
    self.assertTrue(torch.equal(beside[1], alone[0]))
    self.assertTrue(bool(offOf(beside).all()))

  def test_on_the_top(self) -> None:
    """A ball let go over the cushion's top, behind the nose line but not
    off the table, comes back to the bed, losing energy, and lies there
    inside the nose."""
    physics = Physics()
    balls = lonely((-0.015, 1.4, 0.0, 0.0, 0.0, 0.0, 0.0, 0.05),
                   (0.7, -0.03, 0.0, 0.0, 0.0, 0.0, 0.0, 0.05))
    with torch.no_grad():
      had = physics.energyOf(balls)
      after = physics.played(balls, 0.8)
      self.assertTrue(bool((physics.energyOf(after) < had).all()))
    self.assertFalse(bool(offOf(after).any()))
    self.assertEqual(float(after[..., 7:9].abs().max()), 0.0)
    self.assertGreater(float(after[0, 0, 0]), REACH)
    self.assertGreater(float(after[1, 0, 1]), REACH)

  def test_into_a_corner(self) -> None:
    """Balls sent into a corner, against two cushions at once, lying and
    from half a centimetre up to over the noses, never gain energy, and
    each in the end lies inside the cushions or is off the table."""
    physics = Physics()
    balls = lonely(*[(0.06, 0.06, -3.0, -2.5, 50.0, -40.0, 30.0, height)
                     for height in (0.0, 0.005, 0.012, 0.03, 0.05)])
    with torch.no_grad():
      had = physics.energyOf(balls)
      for _ in range(4):
        balls = physics.played(balls, 0.4)
        has = physics.energyOf(balls)
        self.assertTrue(bool((has < had + 1e-6).all()))
        had = has
    off = offOf(balls)[:, 0]
    lies = (balls[:, 0, 7:9] == 0.0).all(-1) & (
      balls[:, 0, 0:2] > 0.0).all(-1)
    self.assertTrue(bool((off | lies).all()))
    self.assertFalse(bool(off[0:2].any()))
    self.assertTrue(bool(off[4]))

  def test_a_stroke_from_above(self) -> None:
    """A cue held up drives the ball into the slate: the steeper the
    stroke the higher the hop, as much of it as the speed down gives
    back; a level stroke makes none; and each lies again after a second
    metre."""
    physics = Physics()
    tilts = (0.0, 2.0, 5.0, 8.0)
    downs = [6.0 * math.tan(math.radians(tilt)) for tilt in tilts]
    balls = lonely(*[(0.7, 0.2, 0.0, 6.0, 0.0, 0.0, 0.0, 0.0, -down)
                     for down in downs])
    peak = torch.zeros(4)
    with torch.no_grad():
      for _ in range(12):
        balls = physics.played(balls, 0.005)
        peak = torch.maximum(peak, balls[:, 0, 7])
      balls = physics.played(balls, 0.29)
    self.assertEqual(float(peak[0]), 0.0)
    for height, down in zip(peak.tolist()[1:], downs[1:]):
      told = (0.5 * down) ** 2 / (2.0 * GRAVITY)
      self.assertLess(abs(height / told - 1.0), 0.1)
    self.assertEqual(float(balls[..., 7:9].abs().max()), 0.0)

  def test_slate(self) -> None:
    """The slate bears just what a ball lying on it is pressed with, up to
    twice its weight, pushes a ball in the air not at all, lets a lifted
    one go, and takes one pressed harder on its spring, which it goes down
    in and comes back up from. Taken through in beats, a ball that touches
    it comes out the same whatever balls are beside it."""
    slate = Physics().slate
    height = torch.tensor((0.0, 0.0, 0.0, 0.0, 0.01))
    load = torch.tensor((1.0, 1.9, -5.0, 30.0, 1.0))
    self.assertEqual(slate.holds(load).tolist(),
                     [True, True, False, False, True])
    still = torch.zeros(5)
    push, higher, rising, work = slate.carried(height, still, load, 1e-4)
    self.assertEqual(push.tolist()[0:2], load.tolist()[0:2])
    self.assertEqual(rising.tolist()[0:2], [0.0, 0.0])
    self.assertEqual(work.tolist()[0:2], [0.0, 0.0])
    self.assertGreater(float(rising[2]), 0.0)
    self.assertGreater(float(higher[2]), 0.0)
    self.assertLess(float(rising[3]), 0.0)
    self.assertLess(float(higher[3]), 0.0)
    self.assertEqual(float(push[4]), 0.0)
    self.assertAlmostEqual(float(rising[4]), -GRAVITY * 1e-4, 6)
    self.assertGreaterEqual(float(push.min()), 0.0)
    #  Pressed by thirty weights for ten thousandths of a second it goes
    #  thirty times as deep as its weight has pressed it, less that weight.
    told = height[3:4], still[3:4]
    for _ in range(100):
      push, *told, _ = slate.carried(*told, load[3:4], 1e-4)
    self.assertAlmostEqual(float(push), 30.0, 1)
    self.assertAlmostEqual(float(told[0]) / slate.sink, -29.0, 1)
    #  Alone for a tenth of a step, and beside one that takes five beats.
    height, rising = torch.tensor((1e-7, 1e-7)), torch.tensor((-1.0, -1.0))
    seconds, load = torch.tensor((1e-5, 1e-4)), torch.ones(2)
    both = slate.carried(height, rising, load, seconds)
    one = slate.carried(height[0:1], rising[0:1], load[0:1], seconds[0:1])
    for told, alone in zip(both, one):
      self.assertEqual(float(told[0]), float(alone[0]))

  def test_a_hair_off_the_bed(self) -> None:
    """A ball rolling square into a cushion comes off as fast and hops as
    high whether it lies on the bed as it comes or is a thousandth of a
    millimetre up: a slow one not at all, a hard one, whose press the slate
    gives back late, a millimetre and more; so does a ball frozen on the
    cushion and hit full and hard, whether ball 1 slides or just rolls."""
    physics = Physics()
    fast = torch.tensor((1.0, 3.0, 6.0, 8.0, 10.0)).repeat(2)
    balls = torch.zeros(10, 1, 9)
    balls[:, 0, 0], balls[:, 0, 1] = REACH + 0.0002 * fast, 1.4
    balls[:, 0, 2], balls[:, 0, 5] = -fast, -fast / RADIUS
    balls[5:, 0, 7], balls[5:, 0, 8] = 1e-6, -0.004
    frozen = torch.zeros(2, 2, 9)
    frozen[:, 0, 0], frozen[:, :, 1] = REACH, 1.4
    frozen[:, 1, 0] = REACH + 2.0 * RADIUS + 0.0005
    frozen[:, 1, 2] = -7.0
    frozen[1, 1, 5] = -0.7 / RADIUS

    def topped(balls: torch.Tensor) -> tuple:
      """The first balls 14 ms on, and how high each has got."""
      high = torch.zeros(len(balls))
      for _ in range(14):
        balls = physics.played(balls, 0.001)
        high = torch.maximum(high, balls[:, 0, 7] + balls[
          :, 0, 8].clamp_min(0.0) ** 2 / (2.0 * GRAVITY))
      return balls[:, 0, 2], high

    with torch.no_grad():
      off, high = topped(balls)
      _, hit = topped(frozen)
    self.assertLess(float((off[:5] - off[5:]).abs().max()), 5e-3)
    self.assertLess(float((high[:5] - high[5:]).abs().max()), 5e-5)
    self.assertLess(float(high[0:2].max()), 1e-6)
    self.assertGreater(float(high[3]), 0.001)
    self.assertGreater(float(high[4]), float(high[3]))
    self.assertGreater(float(hit.min()), 0.75 * float(hit.max()))

  def test_ledger(self) -> None:
    """Balls told with their heights and without go through the cushion
    in one go, each coming back as it was told."""
    physics = Physics()
    low = torch.tensor(((0.5, -2.0, 0.0, 0.0, 10.0),))
    tall = torch.tensor(((0.5, -2.0, 0.0, 0.0, 10.0, 0.01, 0.0),))
    ledger = ContactLedger(physics)
    with torch.no_grad():
      ledger.struck(low), ledger.struck(tall)
      ledger.played()
      ledger.turnedTo(0)
      first, second = ledger.struck(low), ledger.struck(tall)
      self.assertEqual((first.shape, second.shape), ((1, 5), (1, 7)))
      self.assertLess(float((first - physics.struck(low)).abs().max()), 1e-4)
      self.assertLess(float((second - physics.struck(tall)).abs().max()),
                      1e-4)
