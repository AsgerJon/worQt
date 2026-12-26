"""
TestInquiry covers 'Prediction', 'predictions' and 'Inquiry', a round
of the research: the predictions come round by round, each with its
source and a band; a number inside its band loses nothing and one
outside it loses the square of its miss; an untaught table misses the
spin in place and is taught to show it in a few steps, the table kept
being the best one met and still obeying every rule; how each
prediction fares is told with its numbers; and what is no band, no
scale and no count of numbers raises.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import torch

from worQt.billiards_physics import ContactLedger, FINE, FINEST
from worQt.billiards_physics import Inquiry, Physics, Prediction
from worQt.billiards_physics import hardRules, predictions

from . import PhysicsTest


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
    counts = [len(predictions(number)) for number in range(4)]
    self.assertEqual(counts, sorted(counts))
    self.assertEqual(len(set(counts)), 4)
    every = predictions(3)
    self.assertEqual(len({each.name() for each in every}), len(every))
    sources = {each.source() for each in every}
    self.assertIn('the user, at the table', sources)
    self.assertGreaterEqual(len(sources), 3)
    for each in every:
      low, high = each.band()
      self.assertEqual(len(low), len(high))
      self.assertGreater(len(each.statement()), 30)
      self.assertEqual(each.measured(Physics()).shape, (len(low),))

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
    every = predictions(3)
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
    from . import nonsense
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
