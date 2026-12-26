"""
CushionLedger has the balls of many predictions played through a
cushion in one go.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch

from ._measures import FINE

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor

  from ._physics import Physics


class CushionLedger:
  """
  CushionLedger stands in for a learned table while its predictions
  are measured, so that every ball they send at a cushion is played
  through it in one go: a ball's way through a cushion is a hundred
  small steps of time, and a hundred balls take them as fast as one.

  It is used in two passes. In the first, 'struck' only writes down
  the balls it is handed and answers with noughts; 'entered' tells how
  many askings are written. 'played' then plays all of them through
  the table's cushion at once. In the second pass, after 'turnedTo'
  has set it at an asking, 'struck' answers that asking and those
  after it, in the order they were written, with the balls as they
  really leave. Anything else asked of it, it has from the table.

  It serves predictions whose balls do not hang on what the cushion
  made of other balls, which is every one of them.
  """

  __slots__ = ('__ledger_physics__', '__ledger_asked__',
               '__ledger_left__', '__ledger_next__')

  def __init__(self, physics: Physics) -> None:
    """The '__init__' method keeps the table 'physics' and begins the
    first pass."""
    self.__ledger_physics__ = physics
    self.__ledger_asked__ = []
    self.__ledger_left__ = None
    self.__ledger_next__ = 0

  def __getattr__(self, name: str) -> object:
    """The '__getattr__' method hands on what the ledger has not
    itself to the table."""
    return getattr(self.__ledger_physics__, name)

  def entered(self, ) -> int:
    """The 'entered' method returns how many askings are written."""
    return len(self.__ledger_asked__)

  def struck(self, inward: Tensor, fine: float = FINE) -> Tensor:
    """The 'struck' method, in the first pass, writes down the balls
    'inward' and answers with noughts; in the second, answers the
    asking the ledger is turned to with those balls as they leave the
    cushion ('Physics.struck'), and turns to the next. An asking that
    is not the one written raises."""
    if self.__ledger_left__ is None:
      self.__ledger_asked__.append(inward)
      return torch.zeros_like(inward)
    entry = self.__ledger_next__
    if entry >= len(self.__ledger_asked__) or (
        self.__ledger_asked__[entry].shape != inward.shape):
      raise ValueError('asking %d of the cushion is not the one written'
                       % entry)
    self.__ledger_next__ = entry + 1
    return self.__ledger_left__[entry]

  def played(self, fine: float = FINE) -> None:
    """The 'played' method ends the first pass: all the balls written
    are played through the table's cushion in one go."""
    asked = self.__ledger_asked__
    if not asked:
      self.__ledger_left__ = ()
      return
    left = self.__ledger_physics__.struck(torch.cat(asked, 0), fine)
    self.__ledger_left__ = torch.split(left, [len(each) for each in asked],
                                       0)

  def turnedTo(self, entry: int) -> None:
    """The 'turnedTo' method sets the ledger at the asking numbered
    'entry', for the second pass to answer from."""
    self.__ledger_next__ = entry
