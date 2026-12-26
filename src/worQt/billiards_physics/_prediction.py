"""
Prediction is something the learned table ought to show, with the room
it is given, and the loss for missing it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import torch

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from typing import Callable

  from torch import Tensor

  from ._physics import Physics


class Prediction:
  """
  Prediction is something the learned table ought to show (the user: "A
  list of softer predictions that assigns a loss to the simulation").
  It has a 'name', a 'statement' in plain words, and its 'source': who
  says so, the user at the table, a measurement in the literature, or
  another model. 'measured', handed the table, plays what the
  prediction is about and returns the numbers it is judged by; each is
  to lie between its 'low' and its 'high'. Inside that band nothing is
  lost. Outside it the miss, in units of 'scale', is squared; 'loss'
  is the mean of those, times the prediction's 'weight'. A prediction
  is soft: it may lose to another, and what it loses is the finding.
  """

  __slots__ = ('__pred_name__', '__pred_statement__', '__pred_source__',
               '__pred_measured__', '__pred_low__', '__pred_high__',
               '__pred_scale__', '__pred_weight__')

  def __init__(self, name: str, statement: str, source: str,
               measured: Callable, low: tuple, high: tuple, scale: float,
               weight: float = 1.0) -> None:
    """The '__init__' method keeps the prediction: its 'name',
    'statement' and 'source', what is 'measured', the band from 'low'
    to 'high' for each number, the 'scale' a miss is counted in and its
    'weight'. Bands of unlike length, one upside down, a scale not
    above nought and a weight below nought raise."""
    low, high = tuple(map(float, low)), tuple(map(float, high))
    if len(low) != len(high) or any(a > b for a, b in zip(low, high)):
      raise ValueError('each number has its band, from low to high, '
                       'not %r to %r' % (low, high))
    if not scale > 0.0 or weight < 0.0:
      raise ValueError('a scale is above nought and a weight nought or '
                       'more, not %r and %r' % (scale, weight))
    self.__pred_name__ = name
    self.__pred_statement__ = statement
    self.__pred_source__ = source
    self.__pred_measured__ = measured
    self.__pred_low__ = low
    self.__pred_high__ = high
    self.__pred_scale__ = float(scale)
    self.__pred_weight__ = float(weight)

  def name(self, ) -> str:
    """The 'name' method returns the prediction's name."""
    return self.__pred_name__

  def statement(self, ) -> str:
    """The 'statement' method returns the prediction in plain words."""
    return self.__pred_statement__

  def source(self, ) -> str:
    """The 'source' method returns who says so."""
    return self.__pred_source__

  def band(self, ) -> tuple[tuple, tuple]:
    """The 'band' method returns the lows and the highs the numbers
    measured are to lie between."""
    return self.__pred_low__, self.__pred_high__

  def weight(self, ) -> float:
    """The 'weight' method returns what the prediction's loss is
    multiplied by."""
    return self.__pred_weight__

  def measured(self, physics: Physics) -> Tensor:
    """The 'measured' method returns the numbers the prediction is
    judged by, as the table 'physics' shows them; a count other than
    the band's raises."""
    told = self.__pred_measured__(physics)
    if told.shape != (len(self.__pred_low__),):
      raise ValueError('the prediction %r is judged by %d numbers, not '
                       'a shape of %r' % (self.__pred_name__,
                                          len(self.__pred_low__),
                                          tuple(told.shape)))
    return told

  def missed(self, physics: Physics) -> Tensor:
    """The 'missed' method returns how far each number lies outside
    its band, nought inside it, in units of the scale."""
    return self.missedOf(self.measured(physics))

  def loss(self, physics: Physics) -> Tensor:
    """The 'loss' method returns what the table 'physics' loses on the
    prediction: the mean of its misses squared, times the weight."""
    return self.lossOf(self.measured(physics))

  def held(self, physics: Physics) -> bool:
    """The 'held' method tells whether the table 'physics' shows the
    prediction: every number inside its band, a thousandth of the
    scale given."""
    with torch.no_grad():
      return self.heldOf(self.measured(physics))

  def missedOf(self, told: Tensor) -> Tensor:
    """The 'missedOf' method returns how far each of the numbers
    'told', measured already, lies outside its band, in units of the
    scale."""
    low, high = told.new_tensor(self.__pred_low__), told.new_tensor(
      self.__pred_high__)
    return (torch.relu(low - told) + torch.relu(told - high)) / (
      self.__pred_scale__)

  def lossOf(self, told: Tensor) -> Tensor:
    """The 'lossOf' method returns what the numbers 'told', measured
    already, lose: the mean of their misses squared, times the
    weight."""
    return self.__pred_weight__ * (self.missedOf(told) ** 2).mean()

  def heldOf(self, told: Tensor) -> bool:
    """The 'heldOf' method tells whether the numbers 'told', measured
    already, all lie inside their bands, a thousandth of the scale
    given."""
    return bool((self.missedOf(told) <= 1e-3).all())
