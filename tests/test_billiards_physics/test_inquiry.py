"""
TestInquiry covers 'Prediction', 'predictions' and 'Inquiry', a round
of the research: the predictions come round by round, each with its
source and a band; a number inside its band loses nothing and one
outside it loses the square of its miss; an untaught table misses the
spin in place and is taught to show it in a few steps, the table kept
being the best one met and still obeying every rule; how each
prediction fares is told with its numbers; a loss that is no number stops
the teaching; and what is no band, no scale and no count of numbers
raises. What the predictions are judged by is what a table played out
shows: the grip over a whole slide, how long a cushion has a ball and how
deep, the way a ball runs once it rolls again; and the newer ones are missed
by the tables they were written against: a cloth that lets a ball slide
on, one that takes the side off a ball at once or never, a cushion as
soft as it was once learned to be, one that gives a hard ball back whole,
and two balls that grip each other the same at any slip.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import torch

from worQt.billiards_physics import ClothLaw, ContactLedger, CushionLaw
from worQt.billiards_physics import FINE, FINEST, GRAVITY, HAIR, Inquiry
from worQt.billiards_physics import Physics, Prediction, RADIUS, REACH
from worQt.billiards_physics import hardRules, predictions

from . import PhysicsTest, nonsense


def named(part: str) -> Prediction:
  """The 'named' function returns the one prediction with 'part' in its
  name."""
  told, = [each for each in predictions(6) if part in each.name()]
  return told


def leant(net: torch.nn.Module, told: float) -> None:
  """The 'leant' function has a net say 'told' whatever it is asked."""
  torch.nn.init.zeros_(net[-1].weight)
  torch.nn.init.constant_(net[-1].bias, told)


class TestInquiry(PhysicsTest):
  """
  TestInquiry covers a round: predictions, their loss, the teaching.
  """

  #  Proving the rules plays tables a step of time after a step:
  #  minutes on one busy core.
  __time_out__ = 900.0

  def test_rounds(self) -> None:
    """Each round adds its predictions to those before; every one has
    a name of its own, a statement, a source and a band."""
    counts = [len(predictions(number)) for number in range(7)]
    self.assertEqual(counts, [5, 11, 13, 20, 21, 24, 26])
    every = predictions(6)
    self.assertEqual(len({each.name() for each in every}), len(every))
    sources = {each.source() for each in every}
    self.assertIn('the user, at the table', sources)
    self.assertGreaterEqual(len(sources), 3)
    for each in every:
      low, high = each.band()
      self.assertEqual(len(low), len(high))
      self.assertGreater(len(each.statement()), 30)
      self.assertEqual(each.measured(Physics()).shape, (len(low),))
    #  A number put to the user's words is told as ours.
    self.assertIn('ours', named('mostly persists').source())
    self.assertIn('pool balls', named('a cut throws').statement())

  def test_whole_slide(self) -> None:
    """The grip over a whole slide, reckoned without a step, is what a
    ball struck at its middle shows as it is stepped until it rolls, on a
    cloth whose grip hangs on the slip; and a cloth that lets it slide on
    is missed."""

    class FadingCloth(ClothLaw):
      """A cloth that grips a fast slip less than a slow one."""

      def gripOf(self, slip: torch.Tensor) -> torch.Tensor:
        """A quarter of the weight at no slip, down to three twentieths."""
        return 0.15 + 0.1 * torch.exp(-slip)

    physics = Physics()
    physics.cloth = FadingCloth()
    fast = torch.tensor((0.5, 1.0, 2.0, 4.0))
    balls = torch.zeros(4, 7)
    balls[:, 3] = fast
    step, lasts = 0.0005, torch.zeros(4)
    prediction = named('gripped by a fifth')
    with torch.no_grad():
      for _ in range(2000):
        slip = balls[:, 3] + RADIUS * balls[:, 4]
        ends = 3.5 * physics.cloth.gripOf(slip) * GRAVITY
        lasts = lasts + torch.minimum(slip / ends, torch.tensor(step))
        #  The grip alone: no rolling resistance.
        gone = torch.minimum(slip, ends * step)
        balls[:, 3] = balls[:, 3] - gone * 2.0 / 7.0
        balls[:, 4] = balls[:, 4] - gone * 5.0 / 7.0 / RADIUS
      told = prediction.measured(physics)
      self.assertLess(float((fast / (3.5 * GRAVITY * lasts) - told
                             ).abs().max()), 1e-3)
      self.assertGreater(float(told[0] - told[3]), 0.04)
      self.assertTrue(prediction.held(Physics()))
      slick = Physics()
      leant(slick.cloth.gripNet, -20.0)
      self.assertFalse(prediction.held(slick))

  def test_side_wears(self) -> None:
    """A cloth that wears side off as fast as it may, and one that wears
    it off as slowly as it may, are missed by the wear and by the spin in
    place alike; one between shows both."""
    held = []
    for told in (-20.0, -0.5, 20.0):
      physics = Physics()
      leant(physics.cloth.twistNet, told)
      held.append([named(part).held(physics)
                   for part in ('side wears off', 'a spin in place')])
    self.assertEqual(held, [[False] * 2, [True] * 2, [False] * 2])

  def test_cushion_has(self) -> None:
    """How long a cushion has a ball and how deep it gets are what a table
    played shows, the ledger tells them with the way out in one go, and
    they have a slope; a cushion four times as soft is missed."""
    physics = Physics()
    prediction = named('ten milliseconds')
    lasts, deepest = prediction.measured(physics).tolist()
    ball = torch.tensor((((0.7, REACH - HAIR, 0.0, -2.0, 0.0, 0.0, 0.0),),))
    within, deep = 0, 0.0
    with torch.no_grad():
      for _ in range(300):
        ball = physics.played(ball, 0.00005, 0.00005, 0.00005)
        gone = REACH - HAIR - float(ball[0, 0, 1])
        within, deep = within + (gone > 0.0), max(deep, gone)
    self.assertLess(abs(within * 0.05 - lasts), 0.15)
    self.assertLess(abs(1000.0 * deep - deepest), 0.05)
    came = torch.tensor(((0.0, -2.0, 0.0, 0.0, 0.0),
                         (1.0, -0.5, 9.0, 3.0, -40.0),
                         (1.0, 0.5, 0.0, 0.0, 0.0)))
    ledger = ContactLedger(physics)
    ledger.struck(came)
    self.assertEqual(float(ledger.staysOf(came).abs().max()), 0.0)
    ledger.played()
    ledger.turnedTo(0)
    self.assertTrue(torch.equal(ledger.struck(came), physics.struck(came)))
    stays = ledger.staysOf(came)
    self.assertTrue(torch.equal(stays, physics.staysOf(came)))
    self.assertEqual(float(stays[2].abs().max()), 0.0)
    prediction.measured(physics).sum().backward()
    slope = physics.cushion.springNet[-1].bias.grad
    self.assertTrue(bool(slope.isfinite()))
    self.assertGreater(float(slope.abs()), 0.1)

    class MellowCushion(CushionLaw):
      """A cushion's spring as it was once let learn to be."""

      LASTS = 0.02

    physics.cushion = MellowCushion()
    self.assertFalse(prediction.held(physics))

  def test_lively_at_any_speed(self) -> None:
    """The liveliness is asked at eight speeds, each as many times the one
    before: a cushion that gives a hard ball back whole and a soft one as
    it should is missed at the hard end alone."""

    class SpringingCushion(CushionLaw):
      """A cushion that drives a fast ball on instead of damping it."""

      def dampingOf(self, depth: torch.Tensor,
                    rate: torch.Tensor) -> torch.Tensor:
        """The plain damper, turned round and weak over 3 m/s."""
        return CushionLaw.dampingOf(self, depth, rate) * torch.where(
          rate.abs() > 3.0, -0.4, 1.0)

    prediction = named('lively as the user')
    self.assertTrue(prediction.held(Physics()))
    physics = Physics()
    physics.cushion = SpringingCushion()
    with torch.no_grad():
      missed = prediction.missed(physics)
    self.assertEqual(missed.shape, (8,))
    self.assertEqual(float(missed[0:6].max()), 0.0)
    self.assertGreater(float(missed[7]), 0.0)

  def test_once_rolling(self) -> None:
    """The way a ball runs once it rolls again is the way it takes on the
    cloth, stepped; and reverse side that does nothing for it is
    missed."""
    physics = Physics()
    physics.cloth.DRAG = 0.0
    prediction = named('once rolling')
    #  At 45 degrees, seen from the cushion: along it, off it, the spins;
    #  without side and with 0.4 of the radius of it, reverse.
    part = 1.5 * math.sqrt(0.5)
    came = torch.tensor([(part, -part, part / RADIUS, part / RADIUS, side)
                         for side in (0.0, 2.5 * 0.4 * 1.5 / RADIUS)])
    with torch.no_grad():
      left = physics.struck(came)
      #  By the foot cushion the table has a ball as the cushion sees it.
      balls = torch.cat((torch.zeros(2, 2), left), -1)
      balls = physics.rolledOn(balls, 1.0, 0.002)
      ways = torch.rad2deg(torch.atan2(balls[:, 2], balls[:, 3]))
      told = prediction.measured(physics)
    self.assertLess(abs(float(ways[0] - ways[1]) - float(told[0])), 0.05)
    self.assertFalse(prediction.held(physics))

  def test_a_throw_that_falls(self) -> None:
    """Untaught the balls throw as the formula for pool balls has it: with
    side, by a cut, and nearly square after a half ball. Two balls that
    grip each other the same at any slip are missed by the cut."""
    parts = ('parts them square', 'side throws', 'a cut throws')
    physics = Physics()
    for part in parts:
      self.assertTrue(named(part).held(physics), part)
    physics.collision.GRIP, physics.collision.SLOW_GRIP = 0.06, 0.0
    self.assertFalse(named(parts[1]).held(physics))
    self.assertFalse(named(parts[2]).held(physics))

  def test_loss(self) -> None:
    """Inside its band a number loses nothing; outside, the square of
    its miss in units of the scale, the mean over the numbers, times
    the weight."""
    told = Prediction('a', 'b', 'c', lambda physics: torch.tensor(
      (1.0, 2.5, 4.0)), (1.0, 1.0, 1.0), (2.0, 2.0, 2.0), 0.5, 3.0)
    physics = Physics()
    missed = told.missed(physics)
    self.assertEqual([float(value) for value in missed], [0.0, 1.0, 4.0])
    self.assertAlmostEqual(float(told.loss(physics)), 3.0 * 17.0 / 3.0, 5)
    self.assertFalse(told.held(physics))
    self.assertEqual((told.name(), told.statement(), told.source(),
                      told.weight()), ('a', 'b', 'c', 3.0))
    inside = Prediction('a', 'b', 'c', lambda physics: torch.tensor(
      (1.5,)), (1.0,), (2.0,), 0.5)
    self.assertEqual(float(inside.loss(physics)), 0.0)
    self.assertTrue(inside.held(physics))

  def test_taught(self) -> None:
    """An untaught table misses the spin in place; taught by round
    nought's predictions it shows all of them within a hundred steps,
    and still obeys every rule."""
    torch.manual_seed(5)
    inquiry = Inquiry(Physics(), hardRules(), predictions(0))
    before = {row['name']: row for row in inquiry.fares()}
    spin = 'cloth: a spin in place lasts three seconds'
    self.assertFalse(before[spin]['held'])
    self.assertLess(before[spin]['measured'][0], 3.0)
    steps = []
    first, least = inquiry.taught(100, 0.003,
                                  lambda step, loss: steps.append(loss))
    self.assertGreater(first, 0.1)
    self.assertEqual(least, 0.0)
    self.assertEqual(steps[0], first)
    self.assertEqual(float(inquiry.loss()), 0.0)
    after = inquiry.fares()
    self.assertTrue(all(row['held'] for row in after))
    self.assertGreaterEqual(
      {row['name']: row for row in after}[spin]['measured'][0], 3.0)
    for name, breach, room, holds in inquiry.proved(1):
      self.assertTrue(holds, (name, breach, room))
    self.assertEqual(len(inquiry.rules()), len(hardRules()))
    self.assertEqual(len(inquiry.predictions()), len(predictions(0)))
    self.assertIsInstance(inquiry.physics(), Physics)

  def test_a_lost_loss_raises(self) -> None:
    """A loss that is no number stops the teaching there and then, and the
    table is left as the best one met before it."""
    calls = []

    def measured(physics: Physics) -> torch.Tensor:
      """How fast a rim of a metre a second wears; no number at the third
      asking."""
      calls.append({name: value.clone()
                    for name, value in physics.state_dict().items()})
      wear = physics.cloth.twistOf(torch.ones(1))
      return wear * (math.nan if len(calls) == 3 else 1.0)

    physics = Physics()
    inquiry = Inquiry(physics, (), (Prediction(
      'a', 'b', 'c', measured, (2.0,), (3.0,), 1.0),))
    with self.assertRaises(ArithmeticError):
      inquiry.taught(6, 0.003)
    self.assertEqual(len(calls), 3)
    for name, value in physics.state_dict().items():
      self.assertTrue(torch.equal(value, calls[1][name]), name)

  def test_sources(self) -> None:
    """The three seconds of a spin in place are told as the user's wish for
    the game and not as seen at a table; the wear of side rests on what was
    measured and on the books, narrow only where a carom ball was; and what
    only our notes have him say is told so."""
    spin, side = named('a spin in place'), named('side wears off')
    self.assertIn('wish for the game', spin.source())
    self.assertNotIn('at the table', spin.source())
    self.assertIn('measured', side.source())
    self.assertNotIn('user', side.source())
    self.assertEqual(side.band()[1], (5.0,) * 2 + (13.0,) * 5)
    for part in ('ten milliseconds', 'lively as the user'):
      self.assertIn('our notes', named(part).source())

  def test_raises(self) -> None:
    """What is no band, no scale, no weight and no count raises."""
    def one(physics: Physics) -> torch.Tensor:
      """One number."""
      return torch.zeros(1)

    for low, high, scale, weight in (((1.0,), (0.0,), 1.0, 1.0),
                                     ((0.0, 0.0), (1.0,), 1.0, 1.0),
                                     ((0.0,), (1.0,), 0.0, 1.0),
                                     ((0.0,), (1.0,), 1.0, -1.0)):
      with self.assertRaises(ValueError):
        Prediction('a', 'b', 'c', one, low, high, scale, weight)
    with self.assertRaises(ValueError):
      Prediction('a', 'b', 'c', one, (0.0, 0.0), (1.0, 1.0), 1.0).measured(
        Physics())

  def test_measured_in_one_go(self) -> None:
    """The numbers every prediction is judged by are the same whether
    its balls go through the cushion by themselves or with those of
    all the others in one go."""
    physics = Physics()
    every = predictions(6)
    inquiry = Inquiry(physics, hardRules(), every)
    with torch.no_grad():
      together = inquiry.measures()
      self.assertEqual(len(together), len(every))
      for each, told in zip(every, together):
        alone = each.measured(physics)
        self.assertEqual(told.shape, alone.shape)
        self.assertLess(float((told - alone).abs().max()), 1e-3)
        self.assertEqual(each.heldOf(told), each.held(physics))
        self.assertAlmostEqual(float(each.lossOf(told)),
                               float(each.loss(physics)), 3)

  def test_only_what_was_asked(self) -> None:
    """The ledger answers the balls written in the first pass and no
    others: balls of the same number that are not the same balls, as
    from a prediction whose balls hang on an earlier contact, raise,
    and so does a step of time of one's own."""
    ledger = ContactLedger(Physics())
    came = torch.tensor(((0.0, -2.0, 0.0, 0.0, 0.0),))
    one = torch.tensor(((0.5, 0.5, 0.0, 2.0, 0.0, 0.0, 0.0),))
    other = torch.tensor(((0.5, 0.5615, 0.0, 0.0, 0.0, 0.0, 0.0),))
    with torch.no_grad():
      ledger.struck(came)
      ledger.collided(one, other)
      self.assertEqual(ledger.entered(), 2)
      ledger.played()
      ledger.turnedTo(0)
      self.assertGreater(float(ledger.struck(came)[0, 1]), 1.0)
      self.assertGreater(float(ledger.collided(one, other)[1][0, 3]), 1.0)
      ledger.turnedTo(0)
      with self.assertRaises(ValueError):
        ledger.struck(0.5 * came)
      ledger.turnedTo(1)
      with self.assertRaises(ValueError):
        ledger.collided(one, one)
      with self.assertRaises(ValueError):
        ledger.struck(came, 0.5 * FINE)
      with self.assertRaises(ValueError):
        ledger.collided(one, other, 0.5 * FINEST)

  def test_open_questions(self) -> None:
    """Tables that are the same have no questions open; where one has
    learned something else, the balls at a cushion they disagree most
    about come first, each told in words with what every table makes
    of it."""
    from worQt.billiards_physics import openQuestions
    same = openQuestions((Physics(), Physics()), 5)
    self.assertEqual(len(same), 5)
    self.assertEqual(max(question['wide'] for question in same), 0.0)
    other = openQuestions((Physics(), nonsense(7, 1.0)), 6)
    wide = [question['wide'] for question in other]
    self.assertEqual(wide, sorted(wide, reverse=True))
    self.assertGreater(wide[0], 1.0)
    for question in other:
      self.assertEqual(len(question['ways']), 2)
      self.assertEqual(len(question['paces']), 2)
      self.assertIn('m/s', question['words'])
      self.assertIn('degrees off square', question['words'])
