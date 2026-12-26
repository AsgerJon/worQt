"""
ContactLedger has the balls of many predictions played through a
cushion, and through their meetings, in one go.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch

from ._measures import FINE, FINEST

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from torch import Tensor

  from ._physics import Physics


class ContactLedger:
  """
  ContactLedger stands in for a learned table while its predictions
  are measured, so that every ball they send at a cushion is played
  through it in one go, and every two they have meet are played
  through their meeting in one go: a ball's way through a cushion, and
  two balls' through a meeting, is a hundred small steps of time, and
  a hundred balls take them as fast as one.

  It is used in two passes. In the first, 'struck' and 'collided' only
  write down the balls they are handed and answer with noughts;
  'entered' tells how many askings are written. 'played' then plays
  all the balls sent at a cushion through the table's cushion at once,
  and all the pairs through their meetings at once. In the second
  pass, after 'turnedTo' has set it at an asking, 'struck' and
  'collided' answer that asking and those after it, in the order they
  were written, with the balls as they really leave. Anything else
  asked of it, it has from the table.

  It serves predictions whose balls do not hang on what a cushion or a
  meeting made of other balls, which is every one of them; one whose
  balls did would ask for others in the second pass than in the first,
  and raises.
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
    is not the one written raises, and so does a step other than the
    table's own."""
    if fine != FINE:
      raise ValueError('all balls go through the cushion at one step')
    if self.__ledger_left__ is None:
      self.__ledger_asked__.append((inward,))
      return torch.zeros_like(inward)
    return self._answered((inward,))[0]

  def collided(self, one: Tensor, other: Tensor,
               finest: float = FINEST) -> tuple[Tensor, Tensor]:
    """The 'collided' method, in the first pass, writes down the balls
    'one' and 'other' and answers with noughts; in the second, answers
    the asking the ledger is turned to with those balls as they part
    ('Physics.collided'), and turns to the next. An asking that is not
    the one written raises, and so does a step other than the table's
    own."""
    if finest != FINEST:
      raise ValueError('all balls go through a meeting at one step')
    if self.__ledger_left__ is None:
      self.__ledger_asked__.append((one, other))
      return torch.zeros_like(one), torch.zeros_like(other)
    return self._answered((one, other))

  def played(self, ) -> None:
    """The 'played' method ends the first pass: all the balls written
    for a cushion are played through the table's cushion in one go,
    and all the pairs written through their meetings in one go."""
    asked = self.__ledger_asked__
    physics = self.__ledger_physics__
    left = [None] * len(asked)
    alone = [at for at, each in enumerate(asked) if len(each) == 1]
    pairs = [at for at, each in enumerate(asked) if len(each) == 2]
    if alone:
      sizes = [len(asked[at][0]) for at in alone]
      told = torch.split(physics.struck(torch.cat(
        [asked[at][0] for at in alone], 0)), sizes, 0)
      for at, each in zip(alone, told):
        left[at] = (each,)
    if pairs:
      sizes = [len(asked[at][0]) for at in pairs]
      first, second = physics.collided(
        torch.cat([asked[at][0] for at in pairs], 0),
        torch.cat([asked[at][1] for at in pairs], 0))
      for at, one, other in zip(pairs, torch.split(first, sizes, 0),
                                torch.split(second, sizes, 0)):
        left[at] = (one, other)
    self.__ledger_left__ = left

  def turnedTo(self, entry: int) -> None:
    """The 'turnedTo' method sets the ledger at the asking numbered
    'entry', for the second pass to answer from."""
    self.__ledger_next__ = entry

  def _answered(self, asking: tuple) -> tuple:
    """Returns the answer to 'asking', the one the ledger is turned
    to, and turns to the next; raises where it is not the asking
    written there."""
    entry = self.__ledger_next__
    written = self.__ledger_asked__
    if entry >= len(written) or len(written[entry]) != len(asking) or not (
        all(torch.equal(*each) for each in zip(written[entry], asking))):
      raise ValueError('asking %d of the table is not the one written'
                       % entry)
    self.__ledger_next__ = entry + 1
    return self.__ledger_left__[entry]
