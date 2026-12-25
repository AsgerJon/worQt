"""
PhysicsTest is the base class for the tests of the learned table, and
'nonsense' a table that has learned nonsense.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import torch
from worktoy.work_test import BaseTest

from worQt.billiards_physics import Physics


def nonsense(seed: int, much: float) -> Physics:
  """The 'nonsense' function returns a table that has learned
  nonsense: every number of an untaught one moved by chance, 'much'
  at a time, from 'seed'."""
  torch.manual_seed(seed)
  physics = Physics()
  with torch.no_grad():
    for each in physics.parameters():
      each.add_(torch.randn_like(each) * much)
  return physics


class PhysicsTest(BaseTest):
  """Base class for the tests of the learned table: one thread of the
  processor, as the research's rounds run."""

  @classmethod
  def setUpClass(cls) -> None:
    """Keeps torch to one thread."""
    super().setUpClass()
    torch.set_num_threads(1)
