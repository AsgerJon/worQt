"""
HardRule is a rule the learned table must obey whatever it has learned.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from typing import Callable

  from ._physics import Physics


class HardRule:
  """
  HardRule is a rule the learned table must obey whatever it has
  learned (the user: "A list of rules that the physics simulator above
  must obey. These are *hard* rules. Like balls remain spherical or
  whatever"). It has a 'name', a 'statement' in plain words, and a way
  to look for a breach: 'worst', handed the table and a source of
  chance, tries the rule on many situations drawn by chance and returns
  the worst breach it found, nought or more, in the rule's own unit.
  The rule 'holds' while that is within 'tolerance', the room rounding
  needs. A rule is not taught: the table is built so that it cannot be
  broken, and the search is the proof kept of it, run on a table that
  has learned nothing, on one that has learned nonsense, and on each
  round's.
  """

  __slots__ = ('__rule_name__', '__rule_statement__', '__rule_worst__',
               '__rule_tolerance__')

  def __init__(self, name: str, statement: str, worst: Callable,
               tolerance: float) -> None:
    """The '__init__' method keeps the rule's 'name', its 'statement',
    the search for its 'worst' breach and the 'tolerance' rounding is
    given; a tolerance below nought raises."""
    if tolerance < 0.0:
      raise ValueError('a tolerance is nought or more, not %r'
                       % (tolerance,))
    self.__rule_name__ = name
    self.__rule_statement__ = statement
    self.__rule_worst__ = worst
    self.__rule_tolerance__ = float(tolerance)

  def name(self, ) -> str:
    """The 'name' method returns the rule's name."""
    return self.__rule_name__

  def statement(self, ) -> str:
    """The 'statement' method returns the rule in plain words."""
    return self.__rule_statement__

  def tolerance(self, ) -> float:
    """The 'tolerance' method returns the room rounding is given."""
    return self.__rule_tolerance__

  def breach(self, physics: Physics, seed: int) -> float:
    """The 'breach' method returns the worst breach of the rule found
    on the table 'physics' in situations drawn by chance from 'seed',
    nought where none was."""
    chance = torch.Generator()
    chance.manual_seed(seed)
    with torch.no_grad():
      return max(float(self.__rule_worst__(physics, chance)), 0.0)

  def holds(self, physics: Physics, seed: int) -> bool:
    """The 'holds' method tells whether the table 'physics' obeys the
    rule in the situations drawn from 'seed'."""
    return self.breach(physics, seed) <= self.__rule_tolerance__
