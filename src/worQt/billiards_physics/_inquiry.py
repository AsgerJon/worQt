"""
Inquiry is a learned table with the rules it must obey and the
predictions it is taught by.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import torch

from ._contact_ledger import ContactLedger

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from typing import Callable

  from torch import Tensor

  from ._physics import Physics


class Inquiry:
  """
  Inquiry is a learned table with the rules it must obey and the
  predictions it is taught by: one round of the user's procedure
  ("iterate through addition of rules and predictions that iteratively
  improve the billards physics model"). 'measures' is the numbers each
  prediction is judged by, every ball they send at a cushion and
  every two they have meet played through in one go
  ('ContactLedger'); 'loss' is what the table
  loses on the predictions, summed. 'taught' teaches the table by
  that loss,
  a number of small steps, and returns the loss before and after;
  the rules need no teaching and are not in the loss. 'fares' tells
  how each prediction fares: what it loses, whether it holds, the
  numbers it was judged by. 'proved' looks for a breach of each rule.
  A prediction that still loses once the table has been taught is the
  round's finding: it is at odds with a rule, or with another
  prediction, and 'fares' shows with what it was left.
  """

  __slots__ = ('__inquiry_physics__', '__inquiry_rules__',
               '__inquiry_predictions__')

  def __init__(self, physics: Physics, rules: tuple,
               predictions: tuple) -> None:
    """The '__init__' method keeps the table 'physics', the 'rules'
    and the 'predictions'."""
    self.__inquiry_physics__ = physics
    self.__inquiry_rules__ = tuple(rules)
    self.__inquiry_predictions__ = tuple(predictions)

  def physics(self, ) -> Physics:
    """The 'physics' method returns the learned table."""
    return self.__inquiry_physics__

  def rules(self, ) -> tuple:
    """The 'rules' method returns the rules the table must obey."""
    return self.__inquiry_rules__

  def predictions(self, ) -> tuple:
    """The 'predictions' method returns the predictions the table is
    taught by."""
    return self.__inquiry_predictions__

  def measures(self, ) -> tuple[Tensor, ...]:
    """The 'measures' method returns the numbers each prediction is
    judged by as the table shows them, in the predictions' order. The
    balls of all of them are played through the cushion, and through
    their meetings, in one go: a first pass writes them down, a second
    measures."""
    ledger = ContactLedger(self.__inquiry_physics__)
    first, spans = [], []
    for each in self.__inquiry_predictions__:
      begun = ledger.entered()
      first.append(each.measured(ledger))
      spans.append((begun, ledger.entered()))
    ledger.played()
    told = []
    for each, once, (begun, ended) in zip(self.__inquiry_predictions__,
                                          first, spans):
      if ended == begun:
        told.append(once)
        continue
      ledger.turnedTo(begun)
      told.append(each.measured(ledger))
    return tuple(told)

  def loss(self, ) -> Tensor:
    """The 'loss' method returns what the table loses on the
    predictions, summed."""
    return sum(each.lossOf(told) for each, told in zip(
      self.__inquiry_predictions__, self.measures()))

  def taught(self, steps: int, rate: float = 0.003,
             told: Callable = None) -> tuple[float, float]:
    """The 'taught' method teaches the table by the predictions'
    loss, 'steps' steps of 'rate', and returns the loss before and
    after. 'told', if handed, is called every step with the step and
    its loss, to show how it goes. The table kept is the best one met,
    not the last. A loss that is no number raises, the best table met so
    far kept: every step after it would be lost."""
    physics = self.__inquiry_physics__
    teacher = torch.optim.Adam(physics.parameters(), rate)
    first, least, best = None, None, None
    for step in range(steps + 1):
      loss = self.loss()
      now = loss.item()
      if not math.isfinite(now):
        if best is not None:
          physics.load_state_dict(best)
        raise ArithmeticError('the loss is no number at step %d of %d'
                              % (step, steps))
      first = now if first is None else first
      if least is None or now < least:
        least = now
        best = {name: value.detach().clone()
                for name, value in physics.state_dict().items()}
      if told is not None:
        told(step, now)
      if step == steps or now == 0.0:
        break
      teacher.zero_grad()
      loss.backward()
      torch.nn.utils.clip_grad_norm_(physics.parameters(), 1.0)
      teacher.step()
    physics.load_state_dict(best)
    return first, least

  def fares(self, ) -> tuple[dict, ...]:
    """The 'fares' method returns how each prediction fares on the
    table as it is: its name, its source, what it loses, whether it
    holds, and each number it was judged by with its band."""
    rows = []
    with torch.no_grad():
      for each, told in zip(self.__inquiry_predictions__, self.measures()):
        low, high = each.band()
        rows.append({
          'name': each.name(), 'source': each.source(),
          'loss': float(each.lossOf(told)), 'held': each.heldOf(told),
          'measured': tuple(float(value) for value in told),
          'low': low, 'high': high})
    return tuple(rows)

  def proved(self, seed: int = 0) -> tuple[tuple, ...]:
    """The 'proved' method returns, for each rule, its name, the worst
    breach found in situations drawn from 'seed', the room it is
    given, and whether it holds."""
    physics = self.__inquiry_physics__
    rows = []
    for rule in self.__inquiry_rules__:
      breach = rule.breach(physics, seed)
      rows.append((rule.name(), breach, rule.tolerance(),
                   breach <= rule.tolerance()))
    return tuple(rows)
