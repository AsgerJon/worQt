"""
TestStepping covers how a table is stepped through time: balls laid
touching lie still, wherever on the table; a slow ball far up the table
gets on, touches the ball ahead of it and hands on its speed, as it does
near the foot; balls slower than a place can tell go as far as they
should; three balls meeting go the same way whatever they are called, and
a ball in a corner mirrored comes out mirrored; a ball that spins in place
beside another does not hold the table at its finest step, one that slips
beside another does; two all but touching that the cloth pulls together
gain no energy; a step ends just before a touch, at a cushion, on another
ball and on the slate, so that a table played through a cushion gives what
'struck' gives and a start a millionth of a metre off changes the end by
hardly more; a ball in a cushion comes off as fast though the steps change
on the way, two others meeting meanwhile, and though the play is cut short
meanwhile; a sliding ball gets as far as a steady friction lets it, at any
step; one in the air as far as a thrown thing; the clock of a long play
loses nothing; a play is shown to whoever
watches it, step by step, and a number that is none raises; a touch is
told where the ball first meets the cushion; and the rules find a table
whose balls do not feel a slow touch, one whose balls feel only the first
ball's spin, and one that does not see the cloth pull two stiff balls
together.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import itertools
import math

import torch

from worQt.billiards_physics import DIAMOND, FINE, FINEST
from worQt.billiards_physics import GRAVITY, HAIR, LENGTH, Physics, RADIUS
from worQt.billiards_physics import REACH, STEP, WIDTH, hardRules
from worQt.billiards_physics._landings import _touched
from worQt.billiards_physics._physics import _movedOn
from worQt.billiards_physics._rules import _beside, _risen

from . import PhysicsTest


def still(x: float, y: float) -> tuple:
  """The 'still' function returns a ball at rest."""
  return x, y, 0.0, 0.0, 0.0, 0.0, 0.0


def rolling(x: float, y: float, vx: float, vy: float) -> tuple:
  """The 'rolling' function returns a ball rolling along its way."""
  return x, y, vx, vy, -vy / RADIUS, vx / RADIUS, 0.0


def sluggish() -> Physics:
  """The 'sluggish' function returns a table whose two balls do not feel
  each other where they close under two centimetres a second."""
  physics = Physics()
  plain = physics.collision.forces

  def forces(one: torch.Tensor, other: torch.Tensor,
             overlap: torch.Tensor) -> torch.Tensor:
    """The plain forces, none where the two close slowly."""
    slow = (one[..., 1] - other[..., 1]).abs() < 0.02
    return torch.where(slow.unsqueeze(-1), 0.0, plain(one, other, overlap))

  physics.collision.forces = forces
  return physics


def partial() -> Physics:
  """The 'partial' function returns a table whose two balls feel only the
  first one's spin."""
  physics = Physics()
  plain = physics.collision.forces

  def forces(one: torch.Tensor, other: torch.Tensor,
             overlap: torch.Tensor) -> torch.Tensor:
    """The plain forces, the second ball's spin left out."""
    kept = other.new_tensor((1.0, 1.0, 0.0, 0.0, 0.0, 1.0, 1.0))
    return plain(one, other * kept[:other.shape[-1]], overlap)

  physics.collision.forces = forces
  return physics


def stiff(physics: Physics) -> Physics:
  """The 'stiff' function returns 'physics' with two balls as stiff at any
  overlap as they are two tenths of a millimetre into each other."""
  plain = physics.collision.stiffnessOf
  physics.collision.stiffnessOf = lambda overlap: plain(
    torch.full_like(overlap, 2e-4))
  return physics


def heedless() -> Physics:
  """The 'heedless' function returns a table that does not see that the
  cloth pulls at a ball."""
  physics = Physics()
  physics._pullOf = lambda balls: torch.zeros_like(balls[..., 0])
  return physics


class TestStepping(PhysicsTest):
  """
  TestStepping covers 'Physics.played', the steps it takes and the
  places it keeps, and where 'landings' has a ball touch.
  """

  __time_out__ = 300.0

  def turns(self, physics: Physics, balls: torch.Tensor,
            seconds: float) -> int:
    """The 'turns' method returns how many steps 'physics' plays 'balls'
    by for 'seconds'."""
    count, stepped = [0], physics._stepped

    def counted(*handed: tuple) -> tuple:
      """One step more."""
      count[0] += 1
      return stepped(*handed)

    physics._stepped = counted
    physics.played(balls, seconds)
    del physics._stepped
    return count[0]

  def test_laid_touching(self) -> None:
    """Pairs laid two radii apart, any way and anywhere, balls laid at
    the four cushions and one in the far corner lie as they were laid,
    speeds and all, and are played by the longest steps."""
    physics = Physics()
    way = torch.linspace(0.0, 6.2, 60)
    balls = torch.zeros(60, 3, 7)
    balls[:, 0, 0] = 0.2 + 1.0 * torch.rand(60)
    balls[:, 0, 1] = 0.2 + 2.4 * torch.rand(60)
    balls[:, 1, 0] = balls[:, 0, 0] + 2.0 * RADIUS * torch.cos(way)
    balls[:, 1, 1] = balls[:, 0, 1] + 2.0 * RADIUS * torch.sin(way)
    laid = torch.tensor(((REACH, 0.05), (WIDTH - REACH, LENGTH - REACH),
                         (0.7, REACH), (0.05, LENGTH - REACH)))
    balls[:, 2, 0:2] = laid.repeat(15, 1)
    with torch.no_grad():
      self.assertTrue(torch.equal(physics.played(balls, 0.02), balls))
      self.assertLessEqual(self.turns(physics, balls, 0.02), 11)

  def test_a_slow_ball_gets_there(self) -> None:
    """A ball rolling at a centimetre a second on to another touches it
    and hands on most of its speed, the same at the foot and at the
    head; so does one at three millimetres a second."""
    physics = Physics()
    balls = torch.tensor([(rolling(0.7, y - 2.0 * RADIUS - 0.00025 * speed,
                                   0.0, speed), still(0.7, y))
                          for speed in (0.01, 0.003)
                          for y in (0.3, 1.1, 2.1, 2.7)])
    with torch.no_grad():
      left = physics.played(balls, 0.003)
    told = left[:, 1, 3].reshape(2, 4) / torch.tensor(((0.01,), (0.003,)))
    self.assertGreater(float(told.min()), 0.6)
    self.assertLess(float(told.max()), 1.0)
    self.assertLess(float((told - told[:, 0:1]).abs().max()), 0.01)

  def test_places_are_kept(self) -> None:
    """A ball that goes a hundredth of a millimetre in a tenth of a
    second, played at the finest steps, far less a step than a place is
    told to, gets there, up and across the table."""
    physics = Physics()
    balls = torch.tensor(((rolling(0.7, 2.6, 0.0, 0.0001),),
                          (rolling(1.2, 2.6, 0.0001, 0.0),)))
    #  On a cloth that does not slow a rolling ball.
    physics.cloth.dragOf = lambda roll: torch.zeros_like(roll)
    with torch.no_grad():
      left = physics.played(balls, 0.004, FINEST, FINEST, FINEST)
    gone = left[:, 0, 0:2] - balls[:, 0, 0:2]
    self.assertLess(abs(float(gone[0, 1]) - 4e-7), 1.3e-7)
    self.assertLess(abs(float(gone[1, 0]) - 4e-7), 0.7e-7)

  def test_names(self) -> None:
    """Ball 1 sent between two that touch splits them the same way in
    whichever of the six orders the three are named, to the last digit;
    sent straight at the middle it is thrown to neither side."""
    physics = Physics()
    behind = math.sqrt(3.0) * RADIUS + 0.002
    ball = rolling(0.7, 1.5 - behind, 0.0, 3.0)[0:6] + (40.0,)
    straight = still(0.7, 1.5 - behind)[0:3] + (3.0, 0.0, 0.0, 0.0)
    two = (still(0.7 - RADIUS, 1.5), still(0.7 + RADIUS, 1.5))
    balls = torch.tensor(((ball, *two), (straight, *two)))
    told = []
    with torch.no_grad():
      for names in itertools.permutations(range(3)):
        left = torch.zeros_like(balls)
        left[:, names] = physics.played(balls[:, names], 0.003)
        told.append(left)
    for each in told[1:]:
      self.assertTrue(torch.equal(each, told[0]))
    self.assertGreater(float(told[0][0, 1:3, 3].min()), 0.5)
    self.assertLess(abs(float(told[0][1, 0, 2])), 3e-4)

  def test_a_corner_mirrored(self) -> None:
    """A ball in the corner of the left and the foot cushion and the same
    seen across the corner's diagonal come out mirrored, to the last
    digit."""
    physics = Physics()
    balls = torch.tensor(((((REACH + 0.002, REACH - 0.001, -2.0, -1.2, 60.0,
                             -30.0, 50.0)),),))
    about, signs = [1, 0, 3, 2, 5, 4, 6], torch.tensor(
      (1.0, 1.0, 1.0, 1.0, -1.0, -1.0, -1.0))
    with torch.no_grad():
      left = physics.played(balls, 0.03)
      image = physics.played(balls[..., about] * signs, 0.03)
    self.assertTrue(torch.equal(image[..., about] * signs, left))
    self.assertGreater(float(left[0, 0, 2:4].min()), 0.3)

  def test_spins_and_slips(self) -> None:
    """A ball that turns in place beside another, touching it, leaves the
    table at its longest steps, however fast it turns; one whose lowest
    point slips over the cloth does not; and one that rolls away from
    another does."""
    physics = Physics()
    beside = still(0.7, 1.0 + 2.0 * RADIUS)
    side = still(0.7, 1.0)[0:6] + (200.0,)
    top = still(0.7, 1.0)[0:4] + (-20.0, 0.0, 0.0)
    owed = torch.zeros(3, 2, 2)
    balls = torch.tensor(((side, beside), (top, beside),
                          (rolling(0.7, 1.0, 0.0, -0.1), beside)))
    with torch.no_grad():
      spans = physics._spanOf(balls, owed, STEP, FINE, FINEST).tolist()
      self.assertAlmostEqual(spans[0], STEP, 9)
      self.assertLessEqual(spans[1], FINE)
      self.assertAlmostEqual(spans[2], STEP, 9)
      self.assertLessEqual(self.turns(physics, balls[0:1], 0.1), 51)

  def test_pulled_together(self) -> None:
    """A ball at rest with top spin, from half a thousandth of a
    millimetre to a fortieth of one behind another, is pulled into it by
    the cloth, and each table ends with less energy than it began."""
    physics = Physics()
    gaps = (0.5e-6, 2e-6, 6e-6, 12e-6, 24e-6)
    balls = torch.tensor([(still(0.4, 0.4)[0:4] + (-0.3 / RADIUS, 0.0, 0.0),
                           still(0.4, 0.4 + 2.0 * RADIUS + gap))
                          for gap in gaps])
    with torch.no_grad():
      left = physics.played(balls, 0.01)
      kept = physics.energyOf(left) / physics.energyOf(balls)
    self.assertLess(float(kept.max()), 0.95)
    self.assertGreater(float(left[:, 1, 3].min()), 0.0)

  def test_ends_before_a_touch(self) -> None:
    """A step that would go past a touch ends within a millionth of a
    metre short of it: at a cushion, on another ball, on the slate; the
    next one goes through it."""
    physics = Physics()
    fall = 1.0
    balls = torch.zeros(3, 2, 9)
    balls[:, 1, 0:2] = torch.tensor((1.1, 2.2))
    balls[0, 0, 0:7] = torch.tensor(rolling(0.7, REACH + 5e-5, 0.0, -2.0))
    balls[1, 0, 0:7] = torch.tensor(rolling(1.1, 2.2 - 2.0 * RADIUS - 5e-6,
                                            0.0, 2.0))
    balls[2, 0, 0:2], balls[2, 0, 7] = torch.tensor((0.7, 1.4)), 0.001
    balls[2, 0, 8] = -fall
    owed = torch.zeros(3, 2, 2)
    with torch.no_grad():
      span = physics._spanOf(balls, owed, STEP, FINE, FINEST)
      self.assertLess(float(span[0]), 5.1e-5 / 2.0)
      self.assertLess(float(span[1]), 5.6e-6 / 2.0)
      self.assertLess(float(span[2]), 0.001 / fall)
      ends, owed = physics._stepped(balls, owed, span)
      room = (float(ends[0, 0, 1]) - REACH + HAIR,
              float(ends[1, 1, 1] - ends[1, 0, 1]) - 2.0 * RADIUS + HAIR,
              float(ends[2, 0, 7]) - physics.slate.sink)
      for each in room:
        self.assertLess(abs(each), 1e-6)
      span = physics._spanOf(ends, owed, STEP, FINE, FINEST)
      for told, most in zip(span.tolist(), (FINE, FINEST, FINE)):
        self.assertAlmostEqual(told, most, 9)

  def test_played_as_struck(self) -> None:
    """A table played through a cushion gives what 'struck' gives, and one
    played through a meeting what 'parted' gives, wherever in a step the
    touch falls: the first step of the contact begins as they touch."""
    physics = Physics()
    late = (1.0 + torch.arange(8.0)) * 0.00021
    balls = torch.zeros(8, 2, 7)
    balls[:, 0] = torch.tensor(rolling(0.7, REACH - HAIR, 0.0, -2.0))
    balls[:, 0, 1] += 2.0 * late
    balls[:, 1, 0:2] = torch.tensor((0.2, 2.0))
    #  On a cloth that does nothing, so that all come at the same speed.
    physics.cloth.rubbed = lambda balls, seconds, load=None: balls
    seen = torch.tensor(((0.0, -2.0, 2.0 / RADIUS, 0.0, 0.0),))
    with torch.no_grad():
      left = physics.played(balls, 0.02)[:, 0]
      told = physics.struck(seen)[0]
      self.assertLess(float((left[:, 3] - told[1]).abs().max()), 2e-4)
      balls[:, 1, 1] = balls[:, 0, 1] + 2.0 * RADIUS - HAIR + 2.0 * late
      balls[:, 0, 1:4] = torch.stack((balls[:, 0, 1], torch.zeros(8),
                                      torch.full((8,), 2.0)), -1)
      balls[:, :, 1] += 1.0
      balls[:, 1, 0] = 0.7
      left = physics.played(balls, 0.0025)
      one = torch.tensor(((0.0, 2.0, 2.0 / RADIUS, 0.0, 0.0),))
      first, second = physics.parted(one, torch.zeros(1, 5))
    self.assertLess(float((left[:, 0, 3] - first[0, 1]).abs().max()), 2e-4)
    self.assertLess(float((left[:, 1, 3] - second[0, 1]).abs().max()), 2e-4)

  def test_no_jumps(self) -> None:
    """Balls sent half full on to another from starts a millionth of a
    metre apart end as evenly apart: no start makes a jump of a tenth of
    a millimetre."""
    physics = Physics()
    balls = torch.tensor([(rolling(0.5, 0.4 + k * 1e-6, 0.0, 2.0),
                           still(0.5 + RADIUS, 0.7)) for k in range(32)])
    with torch.no_grad():
      left = physics.played(balls, 0.4).double()[..., 0:2]
    moves = left[1:] - left[:-1]
    jumps = (moves - moves.median(0).values).norm(dim=-1)
    self.assertLess(float(jumps.max()), 1e-4)

  def test_the_steps_change_on_the_way(self) -> None:
    """A ball square into a cushion at 4 and at 8 m/s comes off as fast,
    to half a hundredth of its speed, though two others of the table meet
    at any moment meanwhile and the table is played by its finest steps
    until they part."""
    physics = Physics()
    #  On a cloth that does nothing, so that it is the steps alone.
    physics.cloth.rubbed = lambda balls, seconds, load=None: balls
    fast = torch.tensor((4.0, 8.0)).repeat_interleave(24)
    late = torch.arange(1.0, 25.0).repeat(2) * 4e-4
    balls = torch.zeros(48, 3, 7)
    balls[:, 0, 0], balls[:, 0, 1], balls[:, 0, 3] = 0.7, REACH - HAIR, -fast
    balls[:, 1, 0:2] = torch.tensor((0.7, 1.4))
    balls[:, 1, 3] = 1.0
    balls[:, 2, 0], balls[:, 2, 1] = 0.7, 1.4 + 2.0 * RADIUS + late
    seen = torch.zeros(48, 5)
    seen[:, 1] = -fast
    with torch.no_grad():
      left = physics.played(balls, 0.014)
      told = physics.struck(seen)[:, 1]
    self.assertGreater(float(left[:, 2, 3].min()), 0.9)
    self.assertLess(float(((left[:, 0, 3] - told) / fast).abs().max()),
                    5e-3)

  def test_cut_short_in_a_cushion(self) -> None:
    """A table told without heights and played in pieces, cut short with
    the ball in the cushion again and again, sends it off as fast as played
    in one go: picked up in the cushion the ball is as deep in the cloth as
    it is pressed."""
    physics = Physics()
    for speed in (0.5, 2.0, 5.0):
      ball = torch.zeros(1, 1, 7)
      ball[0, 0, 0:4] = torch.tensor((0.7, REACH - HAIR, 0.0, -speed))
      with torch.no_grad():
        whole = float(physics.played(ball, 0.02)[0, 0, 3])
        for part in (0.0001, 0.0005, 0.002):
          left = ball
          for _ in range(int(round(0.02 / part))):
            left = physics.played(left, part)
          self.assertEqual(left.shape, (1, 1, 7))
          self.assertLess(abs(float(left[0, 0, 3]) - whole), 3e-3 * speed)

  def test_the_mean_speed(self) -> None:
    """A ball sliding under a steady friction gets as far as the friction
    lets it, whatever the step: half as much short of its speed times the
    time as it has lost of its speed, times the time."""
    physics = Physics()
    ball = torch.tensor((((0.7, 0.3, 0.0, 3.0, 0.0, 0.0, 0.0),),))
    way = 3.0 * 0.2 - 0.5 * 0.2 * GRAVITY * 0.2 ** 2
    with torch.no_grad():
      for step in (0.004, 0.002, 0.0005):
        played = physics.played(ball, 0.2, step)
        self.assertAlmostEqual(float(played[0, 0, 1]) - 0.3, way, 5)
        rolled = physics.rolledOn(ball, 0.2, step)
        self.assertAlmostEqual(float(rolled[0, 0, 1]) - 0.3, way, 5)

  def test_thrown(self) -> None:
    """A ball in the air goes as a thrown thing, its speed along the table
    kept to the last digit, at the longest steps and at the shortest."""
    physics = Physics()
    ball = torch.tensor((((0.7, 0.3, 0.3, 2.0, 50.0, 0.0, 9.0, 0.2, 0.5),),))
    with torch.no_grad():
      for step in (STEP, FINE):
        left = physics.played(ball, 0.1, step)[0, 0]
        self.assertTrue(torch.equal(left[2:7], ball[0, 0, 2:7]))
        self.assertAlmostEqual(float(left[0]), 0.73, 6)
        self.assertAlmostEqual(float(left[1]), 0.5, 6)
        self.assertAlmostEqual(float(left[7]),
                               0.25 - 0.005 * GRAVITY, 5)

  def test_the_clock(self) -> None:
    """Five minutes less a thousand of the finest steps are five minutes
    less five thousandths of a second, though one such step is less than
    the time left is told to; and a table is played on for no more and no
    fewer steps than the time takes."""
    left, behind = torch.tensor((300.0,)), torch.zeros(1)
    for _ in range(1000):
      left, behind = _movedOn(left, torch.tensor((-FINEST,)), behind)
    gone = (300.0 - float(left)) - float(behind)
    self.assertAlmostEqual(gone, 0.005, 7)
    with torch.no_grad():
      self.assertEqual(self.turns(Physics(), torch.tensor(
        ((still(0.7, 1.4),),)), 0.5), 250)

  def test_lost_numbers(self) -> None:
    """A table told by a number that is none, in a place, a speed or a
    height, raises before it is played; one whose laws lose a number on
    the way raises at the end of the play."""
    physics = Physics()
    good = torch.zeros(1, 2, 9)
    good[0, 0, 0:7] = torch.tensor(rolling(0.7, 0.5, 0.0, 2.0))
    good[0, 1, 0:2] = torch.tensor((0.72, 1.6))
    with torch.no_grad():
      for number in (0, 2, 7):
        for lost in (math.nan, math.inf):
          bad = good.clone()
          bad[0, 0, number] = lost
          with self.assertRaises(ValueError):
            physics.played(bad, 0.01)
      plain = physics.cloth.rubbed
      physics.cloth.rubbed = lambda balls, seconds, load=None: (
        plain(balls, seconds, load) * math.nan)
      with self.assertRaises(ArithmeticError):
        physics.played(good, 0.004)

  def test_watched(self) -> None:
    """Whoever watches a play is shown every step of it, each beginning
    where the last ended, the steps of a table summing to its time; and a
    table told to be over stays as it is then while the others go on."""
    physics = Physics()
    balls = torch.tensor(((rolling(0.7, 0.5, 0.0, 1.0),),
                          (rolling(0.7, 0.5, 0.0, 1.0),)))
    seen = []

    def watched(before: torch.Tensor, after: torch.Tensor) -> torch.Tensor:
      """Keeps what it is shown; the second table is over past 0.55 m."""
      seen.append((before, after))
      return torch.tensor((False, float(after[1, 0, 1]) > 0.55))

    with torch.no_grad():
      left = physics.played(balls, 0.1, STEP, FINE, FINEST, watched)
    self.assertEqual(len(seen), 50)
    self.assertTrue(torch.equal(seen[0][0], balls))
    self.assertTrue(torch.equal(seen[-1][1], left))
    for (_, after), (before, _) in zip(seen, seen[1:]):
      self.assertTrue(torch.equal(after, before))
    self.assertGreater(float(left[0, 0, 1]), 0.59)
    self.assertLess(float(left[1, 0, 1]), 0.5525)
    self.assertGreater(float(left[1, 0, 1]), 0.55)

  def test_first_touch(self) -> None:
    """A ball sent at a cushion sixty degrees off square at five metres a
    second is told to touch it where it first gets to it, to a tenth of a
    millimetre, not where it is deepest, twenty millimetres on; laid at
    the cushion and sent along it, it touches none."""
    physics = Physics()
    #  On a cloth that does nothing its way there is a straight line.
    physics.cloth.rubbed = lambda balls, seconds, load=None: balls
    across, along = 5.0 * math.cos(math.pi / 3.0), 5.0 * math.sin(
      math.pi / 3.0)
    balls = torch.tensor([(rolling(0.3 + 0.0021 * k, 0.5, -across, along),)
                          for k in range(5)]
                         + [(rolling(REACH, 0.3, 0.0, 1.0),)])
    told = _touched(physics, balls, 0.3, STEP)
    for k in range(5):
      place = 0.5 + (0.3 + 0.0021 * k - REACH + HAIR) * along / across
      self.assertEqual(float(told[k, 0, 0, 0]), 0.0)
      self.assertLess(abs(float(told[k, 0, 0, 1]) * DIAMOND - place), 2e-4)
    self.assertEqual(float(told[5, 0, 0, 0]), -1.0)

  def test_the_rules_find_it(self) -> None:
    """A table whose balls do not feel a slow touch has balls get there
    and not touch; one whose balls feel only the first one's spin hangs
    on the names; one that does not see the cloth's pull has it draw balls
    into each other within one long step and gives energy, where a light
    press meets as stiff a spring as a hard one; each is found, and a sound
    one obeys these rules and leaves balls laid touching at rest."""
    named = {rule.name(): rule for rule in hardRules()}
    arrives, names, rest = (named[name] for name in (
      'a ball that gets there touches', 'names make no difference',
      'rest stays rest'))

    def rise(physics: Physics) -> float:
      """What pairs all but touching gain of energy, as the rule that none
      comes of nothing looks for it."""
      chance = torch.Generator()
      chance.manual_seed(8)
      with torch.no_grad():
        return float(_risen(physics, _beside(physics, chance), 3, 0.004))

    self.assertFalse(arrives.holds(sluggish(), 8))
    self.assertFalse(names.holds(partial(), 8))
    most = named['no energy of nothing'].tolerance()
    self.assertGreater(rise(stiff(heedless())), 10.0 * most)
    self.assertLessEqual(rise(stiff(Physics())), most)
    for rule in (arrives, names, rest):
      self.assertTrue(rule.holds(Physics(), 8), rule.name())
