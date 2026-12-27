"""
TestExams covers what a table is only looked at by after a round,
'exams': whole shots of the user's played from the stroke, and balls off
the bed. None of it is in a round's list, so none gives a loss; each has a
name, who says so, and says what its numbers are. A round tells of each
whether the table shows it, with its numbers. An untaught table shows some
and not others; and a table that is wrong about one does not show it: a
cushion that is dead to a hard ball, a dead slate, two balls that grip each
other hard however fast they slip. Only a nose that rubs harder than any
has been taught to lifts a ball centimetres off the bed.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import torch

from worQt.billiards_physics import CushionLaw, Inquiry, Physics, exams
from worQt.billiards_physics import predictions, setAside
from worQt.billiards_physics._runs import _round

from . import PhysicsTest

#  What an untaught table shows, by a part of each exam's name, and what
#  it does not.
SHOWN = ('harder in is harder out', 'draw with left', 'doubling',
         'a dropped ball', 'hardly hops')
MISSED = ('changed by a third', "the user's draw quiz", 'Tokyo drift',
          'a ball jumps')


def looked(physics: Physics, part: str) -> tuple:
  """The 'looked' function returns the numbers the one exam with 'part' in
  its name has of the table 'physics', and whether it shows them."""
  told, = [each for each in exams() if part in each.name()]
  with torch.no_grad():
    measured = told.measured(physics)
  return measured, told.heldOf(measured)


class TestExams(PhysicsTest):
  """
  TestExams covers 'exams' and what a round tells of them.
  """

  #  The exams play whole shots: a minute or two on one busy core.
  __time_out__ = 600.0

  def test_listed(self) -> None:
    """Every exam has a name of its own, a source and a band, and says
    what is told; none is among the predictions, taught or set aside; and
    a number put to the user's words is told as ours."""
    every = exams()
    names = {each.name() for each in every}
    self.assertEqual(len(names), len(every))
    self.assertEqual(len(every), len(SHOWN) + len(MISSED))
    taught = {each.name() for each in predictions(6) + setAside()}
    self.assertFalse(names & taught)
    for each in every:
      self.assertIn('old is', each.statement())
      self.assertIn('our', each.source())
      low, high = each.band()
      self.assertEqual(len(low), len(high))

  def test_told_by_a_round(self) -> None:
    """A round of no steps tells every exam: whether the untaught table
    shows it, by how much, and what it is about; and it teaches
    nothing."""
    physics, said = Physics(), []
    before = {name: value.clone()
              for name, value in physics.state_dict().items()}
    told = _round(Inquiry(physics, (), predictions(0)), 0, 0, said.append)
    self.assertEqual(said[-1], told)
    lines = [line for line in told.split('\n')
             if line.startswith('- an exam, never taught: ')]
    self.assertEqual(len(lines), len(exams()))
    for each, line in zip(exams(), lines):
      self.assertIn('**%s** (%s)' % (each.name(), each.source()), line)
      self.assertIn(each.statement(), line)
    for parts, words in ((SHOWN, 'the table shows **'),
                         (MISSED, 'the table DOES NOT SHOW **')):
      for part in parts:
        line, = [line for line in lines if part in line.split('**')[1]]
        self.assertIn(words, line)
    self.assertEqual(told.count('- set aside, not taught: '),
                     len(setAside()))
    for name, value in physics.state_dict().items():
      self.assertTrue(torch.equal(value, before[name]))

  def test_wrong_tables_are_told(self) -> None:
    """A cushion dead to a ball that comes at more than 2 m/s sends a
    harder one off hardly faster; a dead slate gives a dropped ball too
    little back; two balls that grip each other hard at any slip hop ball 1
    centimetres high."""

    class DeadeningCushion(CushionLaw):
      """A cushion that takes nearly all of a hard ball's speed."""

      def dampingOf(self, depth: torch.Tensor,
                    rate: torch.Tensor) -> torch.Tensor:
        """The plain damper, ten times as strong over 2 m/s."""
        return CushionLaw.dampingOf(self, depth, rate) * torch.where(
          rate > 2.0, 10.0, 1.0)

    physics = Physics()
    physics.cushion = DeadeningCushion()
    slopes, shown = looked(physics, 'harder in is harder out')
    self.assertFalse(shown)
    self.assertGreater(float(slopes[0:4].min()), 0.5)
    physics.slate.eased = 4.0 * physics.slate.eased
    back, shown = looked(physics, 'a dropped ball')
    self.assertFalse(shown)
    self.assertLess(float(back.max()), 0.3)
    physics.collision.GRIP, physics.collision.SLOW_GRIP = 0.3, 0.0
    hops, shown = looked(physics, 'hardly hops')
    self.assertFalse(shown)
    self.assertGreater(float(hops.max()), 10.0)

  def test_what_lifts_a_ball(self) -> None:
    """A nose that grips half its press up and down throws fast balls with
    heavy top spin well up from the bed; the plain one lets them hop by
    less than a millimetre, but throws up those that come in the air."""
    physics = Physics()
    told, _ = looked(physics, 'a ball jumps')
    self.assertLess(float(told[0]), 1.0)
    self.assertEqual(float(told[1]), 0.0)
    self.assertGreater(float(told[2]), 50.0)
    torch.nn.init.constant_(physics.cushion.upGripRaw, 1.6)
    self.assertGreater(float(physics.cushion.upGrip()), 0.45)
    told, _ = looked(physics, 'a ball jumps')
    self.assertGreater(float(told[0]), 10.0)
