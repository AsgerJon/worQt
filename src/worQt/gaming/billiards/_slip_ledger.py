"""
SlipLedger keeps every slip played for a decision and tells what all of
them together say of any stroke near them.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._skill import Skill

#  The least deviation of a hand the ledger measures by, in degrees,
#  shares and radii: a hand that never slips has none to divide by.
_LEAST = 1e-6
#  How many scoring slips count as half the way to their middle, and how
#  often a stroke is moved on, one slip of the hand at the most each time
#  (the builder's values).
_HELD = 3.0
_MOVES = 2
#  Next to nothing: a stroke no slip was played near.
_NOTHING = 1e-9


class SlipLedger:
  """
  SlipLedger keeps every slip of a hand played while a stroke is thought
  out, whether it scored and whether it kissed ('Itinerary'), and tells
  what they say TOGETHER of any stroke: a slip of one stroke is as good
  a slip of the stroke beside it, only not as likely. So each slip
  weighs, for a stroke, as likely as the hand of 'skill' slips there from
  it, over how likely it was to be played at all: the hand's bell round
  every stroke slips were drawn round, times how many were drawn there,
  summed. A stroke by itself is told the plain shares of its own slips;
  one among others is told much more than its own few could say.

  'add' takes slips in. 'sharesOf(stroke)' returns the share of its slips
  a stroke scores with, the share it kisses with, and how many slips that
  rests on (the slips it would take, played for it alone, to know it as
  well): with no slip that scored the share is nought, resting on as many
  slips as ever, not on none. 'middled(stroke, fear)' returns the stroke
  moved towards the middle of the slips that score round it and away from
  those that kiss, one that kisses pushing 'fear' times as hard as one
  that scores pulls, in aim, pace and point struck together. 'apartOf'
  tells how far apart two strokes are.

  A stroke is (angle, speed, top, side) and is measured in slips of the
  hand, one deviation each way to a unit, the speed by its logarithm.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Private Variables: a deviation each way; the slips played, where
  #  each lies, one if it scored, one if it kissed, and how likely it was
  #  to be played; the strokes slips were drawn round, and how many round
  #  each.
  __slots__ = ('__hand_scale__', '__slip_places__', '__slip_scores__',
               '__slip_kisses__', '__slip_chances__',
               '__centre_places__', '__centre_counts__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, skill: Skill) -> None:
    """The '__init__' method opens an empty ledger for a hand of
    'skill'."""
    tip = max(skill.tip, _LEAST)
    self.__hand_scale__ = numpy.array([
      1.0 / math.radians(max(skill.aim, _LEAST)),
      1.0 / max(skill.pace, _LEAST), 1.0 / tip, 1.0 / tip])
    self.__slip_places__ = numpy.zeros((0, 4))
    self.__slip_scores__ = numpy.zeros(0)
    self.__slip_kisses__ = numpy.zeros(0)
    self.__slip_chances__ = numpy.zeros(0)
    self.__centre_places__ = numpy.zeros((0, 4))
    self.__centre_counts__ = numpy.zeros(0)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def add(self, centres: list, slips: list, scores: list,
          kisses: list) -> None:
    """The 'add' method takes in 'slips', as many round each stroke of
    'centres' and in their order, and whether each of them scored and
    whether it kissed."""
    count, left = divmod(len(slips), max(len(centres), 1))
    if left or not count or {len(scores), len(kisses)} != {len(slips)}:
      raise ValueError('%d slips, %d and %d of them told of, are not as '
                       'many round each of %d strokes' % (
                         len(slips), len(scores), len(kisses),
                         len(centres)))
    places = self._placesOf(slips)
    middles = self._placesOf(centres)
    counts = numpy.full(len(centres), float(count))
    self.__slip_chances__ += self._chancesOf(self.__slip_places__, middles,
                                             counts)
    self.__centre_places__ = numpy.concatenate([self.__centre_places__,
                                                middles])
    self.__centre_counts__ = numpy.concatenate([self.__centre_counts__,
                                                counts])
    self.__slip_chances__ = numpy.concatenate([
      self.__slip_chances__, self._chancesOf(
        places, self.__centre_places__, self.__centre_counts__)])
    self.__slip_places__ = numpy.concatenate([self.__slip_places__, places])
    self.__slip_scores__ = numpy.concatenate([
      self.__slip_scores__, _onesOf(scores)])
    self.__slip_kisses__ = numpy.concatenate([
      self.__slip_kisses__, _onesOf(kisses)])

  def sharesOf(self, stroke: tuple) -> tuple[float, float, float]:
    """The 'sharesOf' method returns the share of its slips 'stroke'
    scores with, the share it kisses with, and how many slips that rests
    on: nought, nought and nought for one no slip was played near."""
    return self._toldAt(self._placesOf([stroke])[0], 0.0)[:3]

  def middled(self, stroke: tuple, fear: float) -> tuple:
    """The 'middled' method returns 'stroke' moved towards the middle of
    the slips that score round it, pushed off by those that kiss, each
    'fear' times as hard as one that scores pulls; the further the more
    that score, twice over and no further than a slip of the hand each
    time; 'stroke' itself, to the last digit, with none scoring."""
    start = self._placesOf([stroke])[0]
    place = start
    for _ in range(_MOVES):
      share, _, count, shift = self._toldAt(place, fear)
      size = math.sqrt(float((shift * shift).sum()))
      held = share * count / (share * count + _HELD)
      place = place + shift * held * min(1.0, 1.0 / max(size, _NOTHING))
    if (place == start).all():
      return tuple(stroke)
    angle, pace, top, side = (place / self.__hand_scale__).tolist()
    return angle, math.exp(pace), top, side

  def apartOf(self, one: tuple, other: tuple) -> float:
    """The 'apartOf' method returns how far apart two strokes are, in
    slips of the hand."""
    first, second = self._placesOf([one, other])
    return math.sqrt(float((self._gapsOf(first, second) ** 2).sum()))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _placesOf(self, strokes: list) -> numpy.ndarray:
    """Returns where each of 'strokes' lies, in slips of the hand."""
    return numpy.array([(angle, math.log(speed), top, side)
                        for angle, speed, top, side in strokes]
                       ) * self.__hand_scale__

  def _gapsOf(self, places: numpy.ndarray,
              place: numpy.ndarray) -> numpy.ndarray:
    """Returns the way from 'place' to each of 'places', the angle the
    short way round."""
    gaps = places - place
    turn = 2.0 * math.pi * self.__hand_scale__[0]
    gaps[..., 0] -= turn * numpy.rint(gaps[..., 0] / turn)
    return gaps

  def _chancesOf(self, places: numpy.ndarray, middles: numpy.ndarray,
                 counts: numpy.ndarray) -> numpy.ndarray:
    """Returns how likely a slip was to be played at each of 'places',
    'counts' of them drawn round each of 'middles': the hand's bell round
    each, times its count, summed."""
    gaps = self._gapsOf(places[:, None, :], middles[None, :, :])
    bells = numpy.exp(-0.5 * (gaps * gaps).sum(2))
    return (bells * counts).sum(1)

  def _toldAt(self, place: numpy.ndarray, fear: float) -> tuple:
    """Returns what the slips say of the stroke at 'place': the share
    that score, the share that kiss, how many slips that rests on, and
    the way from it to the middle of the scoring ones, those that kiss
    pushing off by 'fear' each."""
    gaps = self._gapsOf(self.__slip_places__, place)
    weights = numpy.exp(-0.5 * (gaps * gaps).sum(1)) / numpy.maximum(
      self.__slip_chances__, _NOTHING * _NOTHING)
    total = float(weights.sum())
    if total <= _NOTHING:
      return 0.0, 0.0, 0.0, numpy.zeros(4)
    count = total * total / float((weights * weights).sum())
    scoring = weights * self.__slip_scores__
    kissing = weights * self.__slip_kisses__
    scored, kissed = float(scoring.sum()), float(kissing.sum()) / total
    if scored <= _NOTHING:
      return 0.0, kissed, count, numpy.zeros(4)
    pulling = scoring - fear * kissing
    return (scored / total, kissed, count,
            (pulling[:, None] * gaps).sum(0) / scored)


def _onesOf(told: list) -> numpy.ndarray:
  """Returns one for each of 'told' that is so, nought for the rest."""
  return numpy.array([1.0 if each else 0.0 for each in told])
