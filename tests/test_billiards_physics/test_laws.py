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
turns it the other way; a cut throws ball 2 as far as Alciatore's formula
has it, the less the harder, and as far on a table played as in a meeting
alone; the harder two balls meet the shorter they
are together, and ball 1 full on two that touch leaves the middle one
nearly still; both contacts begin softly and their springs give back what
they took; a ball square into a cushion at 10 m/s is stopped before the
wall behind it, however soft and lively the cushion has learned to be; a
ball coming along a cushion with running side leaves it faster along it; a
ball with draw or with side loses energy at a cushion, and its frictions
work against its slips; the cloth's grip stays near the books' whatever
is learned; a net at its walls is told, and a table taught by laws of
another shape is not read; the table is small; and a table played forward
keeps its balls on the cloth, losing energy.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from pathlib import Path
from tempfile import TemporaryDirectory

import torch

from worQt.billiards_physics import CollisionLaw, CushionLaw, DEEPEST
from worQt.billiards_physics import FINEST, GRAVITY, HAIR, LENGTH, Physics
from worQt.billiards_physics import RADIUS, REACH, WIDTH, wallShares
from worQt.billiards_physics._runs import _tableFrom

from . import PhysicsTest, nonsense


def thrown(speed: float, cut: float) -> float:
  """The 'thrown' function returns how far off the line of the balls'
  middles ball 2 goes, in degrees, cut 'cut' degrees by a ball 1 at 'speed'
  without spin: Alciatore's formula (TP A.14, from memory)."""
  across = speed * math.sin(math.radians(cut))
  along = speed * math.cos(math.radians(cut))
  grip = 0.009951 + 0.108 * math.exp(-1.088 * across)
  return math.degrees(math.atan(
    min(grip * along / across, 1.0 / 7.0) * across / along))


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

  def test_thrown_by_a_cut(self) -> None:
    """A cut without spin throws ball 2 as far as the formula has it,
    within half a degree, 15 to 75 degrees, half a metre a second
    to four; at 30 degrees more than three times as far slow as hard."""
    physics = Physics()
    hits = [(speed, cut) for cut in (15.0, 30.0, 45.0, 60.0, 75.0)
            for speed in (0.5, 1.0, 2.0, 4.0)]
    ones = torch.tensor([(0.0, 0.0, 0.0, speed, 0.0, 0.0, 0.0)
                         for speed, _ in hits])
    others = torch.zeros_like(ones)
    way = torch.deg2rad(torch.tensor([cut for _, cut in hits]))
    others[:, 0], others[:, 1] = (2.0 * RADIUS * torch.sin(way),
                                  2.0 * RADIUS * torch.cos(way))
    with torch.no_grad():
      second = physics.collided(ones, others)[1]
    told = torch.rad2deg(way - torch.atan2(second[:, 2], second[:, 3]))
    for (speed, cut), found in zip(hits, told.tolist()):
      self.assertLess(abs(found - thrown(speed, cut)), 0.5, (speed, cut))
    self.assertGreater(float(told[4]), 3.0 * float(told[7]))

  def test_thrown_on_the_table(self) -> None:
    """What a meeting alone makes of a cut, 'collided', is what a table
    played makes of it, hard and thin too: the line of the middles turns as
    the two go past each other, by a degree and more at the worst here, and
    they push along it as it is. Seen along the line it has turned to they
    part, whichever is called the first."""
    physics = Physics()
    hits = [(speed, cut) for speed in (0.5, 4.0, 6.0)
            for cut in (30.0, 60.0, 75.0)]
    fast = torch.tensor([speed for speed, _ in hits])
    way = torch.deg2rad(torch.tensor([cut for _, cut in hits]))
    line = torch.stack((torch.sin(way), torch.cos(way)), -1)
    balls = torch.zeros(9, 2, 7)
    balls[:, 1, 0:2] = 0.3
    balls[:, 0, 0:2] = 0.3 - (2.0 * RADIUS - HAIR) * line
    balls[:, 0, 3] = fast
    one = torch.zeros(9, 5)
    one[:, 0], one[:, 1] = -fast * torch.sin(way), fast * torch.cos(way)
    other = torch.zeros(9, 5)
    with torch.no_grad():
      left = physics.played(balls, 0.0007)
      first, second = physics.collided(balls[:, 0], balls[:, 1])
      for told, met in ((left[:, 1], second), (left[:, 0], first)):
        ways = [torch.atan2(ball[:, 2], ball[:, 3]) for ball in (told, met)]
        self.assertLess(float(torch.rad2deg(ways[0] - ways[1]).abs().max()),
                        0.05)
      across, along = physics.metLineOf(one, other).unbind(-1)
      apart = physics.parted(one, other)
      parts = (apart[1] - apart[0])[:, 0] * across + (
        apart[1] - apart[0])[:, 1] * along
      about = one.new_tensor((-1.0, -1.0, -1.0, -1.0, 1.0))
      turned = physics.metLineOf(other * about, one * about)
    self.assertGreater(float(torch.rad2deg(torch.atan2(across, along))[8]),
                       1.0)
    self.assertGreater(float(parts.min()), 0.0)
    self.assertLess(float((turned - torch.stack((across, along), -1)
                           ).abs().max()), 1e-5)

  def test_harder_and_shorter(self) -> None:
    """Two balls that meet at 0.1, 2 and 8 m/s are together 0.46, 0.25
    and 0.19 of a thousandth of a second, pressed the deeper the harder,
    and part at 0.98, 0.95 and 0.94 of the speed they met at."""
    physics = Physics()
    speeds = torch.tensor((0.1, 2.0, 8.0))
    balls = torch.zeros(3, 2, 7)
    balls[:, :, 0], balls[:, 1, 1], balls[:, 0, 3] = 0.3, 0.5, speeds
    balls[:, 0, 1] = 0.5 - 2.0 * RADIUS + HAIR
    lasts, deepest = torch.zeros(3), torch.zeros(3)
    still = torch.zeros(3, 5)
    came = torch.stack((still[:, 0], speeds, *still[:, 0:3].unbind(-1)), -1)
    with torch.no_grad():
      for _ in range(120):
        balls = physics.played(balls, FINEST)
        overlap = 2.0 * RADIUS - HAIR - (balls[:, 1, 1] - balls[:, 0, 1])
        lasts = lasts + FINEST * (overlap > 0.0)
        deepest = torch.maximum(deepest, overlap)
      first, second = physics.parted(came, still)
    for found, told in zip(lasts.tolist(), (4.6e-4, 2.5e-4, 1.9e-4)):
      self.assertLess(abs(found - told), 1.5e-5)
    self.assertLess(abs(float(deepest[1]) - 1.66e-4), 5e-6)
    self.assertLess(float(deepest[2]), 6e-4)
    parts = (second - first)[:, 1] / speeds
    for found, told in zip(parts.tolist(), (0.98, 0.95, 0.94)):
      self.assertAlmostEqual(found, told, 2)

  def test_a_row(self) -> None:
    """Ball 1 without spin full on two that touch sends the far one off
    with most of its speed and leaves the middle one under an eighth."""
    speeds = (0.5, 1.5, 5.0)
    balls = torch.zeros(3, 3, 7)
    balls[:, :, 0], balls[:, 1, 1] = 0.7, 1.0
    balls[:, 2, 1] = 1.0 + 2.0 * RADIUS
    for k, speed in enumerate(speeds):
      balls[k, 0, 1] = 1.0 - 2.0 * RADIUS - 0.0004 * speed
      balls[k, 0, 3] = speed
    with torch.no_grad():
      left = Physics().played(balls, 0.0025)[..., 3]
    for told, speed in zip(left.tolist(), speeds):
      self.assertGreater(told[2], 0.93 * speed)
      self.assertLess(told[1], 0.12 * speed)
      self.assertGreater(told[1], 0.0)

  def test_springs_and_dampers(self) -> None:
    """A contact begins softly: a thousandth of a millimetre in, a
    cushion pushes a ball coming at 2 m/s with a hundredth of what it does
    three millimetres in, two balls each other with a fiftieth of what
    they do a tenth of one in. What a spring holds is what it took to press
    it, past the packed rubber too; and it never pushes harder than its law
    allows."""
    physics = nonsense(6, 0.3)
    cushion, collision = physics.cushion, physics.collision
    came = torch.tensor(((0.0, -2.0, 0.0, 0.0, 0.0),) * 2)
    one, still = came.abs(), torch.zeros(2, 5)
    with torch.no_grad():
      light, deep = cushion.forces(came, torch.tensor((1e-6, 3e-3)))[:, 0]
      self.assertGreater(float(light), 0.0)
      self.assertLess(float(light), 0.01 * float(deep))
      light, deep = collision.forces(one, still,
                                     torch.tensor((1e-6, 1e-4)))[:, 1]
      self.assertGreater(float(light), 0.0)
      self.assertLess(float(light), 0.02 * float(deep))
      #  Not moving, so that the spring alone pushes.
      for law, most in ((cushion, 0.0195), (collision, 5e-4)):
        depths = torch.linspace(0.0, most, 400)
        rest = torch.zeros(400, 5)
        pushed = (law.forces(rest, depths)[:, 0] if law is cushion
                  else law.forces(rest, rest, depths)[:, 1])
        took = torch.cumsum(0.5 * (pushed[1:] + pushed[:-1]), 0) * (
          most / 399.0)
        held = law.storedIn(depths)
        self.assertLess(float((held[1:] - took).abs().max()),
                        2e-3 * float(took[-1]))
        self.assertGreater(float((held[1:] - held[:-1]).min()), 0.0)
        if law is cushion:
          self.assertGreaterEqual(
            float((law.mostOf(depths) - pushed).min()), 0.0)

  def test_stopped_before_the_wall(self) -> None:
    """A ball square into a cushion at 10 m/s sinks past the depth at
    which the rubber is packed and not to the wall, in a cushion as soft
    and as little damped as one may learn to be too; it comes off as
    'struck' has it, with less than it came with. Played a little at a
    time it is handed on with its height: the slate gives under the
    press."""
    soft = Physics()
    for net in (soft.cushion.springNet, soft.cushion.damperNet):
      torch.nn.init.constant_(net[-1].bias, -20.0)
    came = torch.tensor(((0.0, -10.0, 0.0, 0.0, 0.0),))
    for physics in (Physics(), soft):
      ball, deepest = torch.zeros(1, 1, 9), 0.0
      ball[0, 0, 0:4] = torch.tensor((0.7, REACH - HAIR, 0.0, -10.0))
      with torch.no_grad():
        for _ in range(80):
          ball = physics.played(ball, 0.0001)
          deepest = max(deepest, REACH - HAIR - float(ball[0, 0, 1]))
        told = float(physics.struck(came)[0, 1])
      self.assertGreater(deepest, CushionLaw.PACKED + 0.002)
      self.assertLess(deepest, DEEPEST - 0.0005)
      self.assertLess(abs(float(ball[0, 0, 3]) - told), 0.05)
      self.assertLess(told, 9.5)
      self.assertGreater(told, 8.0)

  def test_the_grip_stays(self) -> None:
    """Whatever is learned, the cloth grips a sliding ball with two
    fifteenths of its weight to three tenths, and by the slip alone; and
    two balls with three tenths of their push at the most."""
    slips = torch.linspace(0.0, 8.0, 200)
    for seed in range(4):
      physics = nonsense(seed, 4.0)
      with torch.no_grad():
        grip = physics.cloth.gripOf(slips)
        between = physics.collision.gripOf(slips)
      self.assertGreaterEqual(float(grip.min()), 0.2 / 1.5 - 1e-6)
      self.assertLessEqual(float(grip.max()), 0.2 * 1.5 + 1e-6)
      self.assertGreater(float(between.min()), 0.0)
      self.assertLessEqual(float(between.max()),
                           CollisionLaw.TIGHTEST + 1e-6)

  def test_the_walls_are_watched(self) -> None:
    """No net of an untaught table is near a wall; one pushed as far as it
    goes is told to lie on it wherever it is asked, and the others not."""
    physics = Physics()
    told = wallShares(physics)
    self.assertEqual(len(told), 8)
    self.assertEqual(set(told.values()), {0.0})
    torch.nn.init.constant_(physics.cushion.springNet[-1].bias, -20.0)
    torch.nn.init.constant_(physics.collision.gripNet[-1].bias, 20.0)
    told = wallShares(physics)
    self.assertEqual({name for name, share in told.items() if share == 1.0},
                     {'cushion, spring', 'balls, grip'})
    self.assertEqual(sorted(told.values())[:6], [0.0] * 6)

  def test_an_old_table_is_not_read(self) -> None:
    """The numbers of a table whose cloth was told the ball's speed as
    well do not go into this one; and where the research reads a table it
    kept, one of those is told by its name and by what to do."""
    kept = Physics().state_dict()
    for net in ('gripNet', 'twistNet'):
      name = 'cloth.%s.0.weight' % net
      kept[name] = kept[name].repeat(1, 2)
    with self.assertRaises(RuntimeError):
      Physics().load_state_dict(kept)
    with TemporaryDirectory() as folder:
      old, new = Path(folder) / 'round-1.pt', Path(folder) / 'round-2.pt'
      torch.save(kept, old)
      torch.save(Physics().state_dict(), new)
      with self.assertRaises(ValueError) as told:
        _tableFrom(old)
      self.assertIn('round-1.pt', str(told.exception))
      self.assertIn('move it away', str(told.exception))
      Physics().load_state_dict(_tableFrom(new))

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
