"""
KegleRehearsal plays keglebillard strokes as the computer opponent plays
them in its head: the engine's own, with nothing kept of the way there.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from ._kegle_lane import KegleLane
from ._kegle_referee import KegleShot

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._carom_table import Ball
  from ._kegle_motion import KegleMotion
  from ._kegle_pins import PinField

#  Seconds a stroke is played on at the most.
_LONGEST = 60.0


class KegleRehearsal:
  """
  KegleRehearsal plays a keglebillard stroke through, the balls struck
  already, on the table of 'motion', and tells what the referee must
  know of it: 'played'. It is the very stroke 'KegleRecorder' plays, the
  same glides and the same steps in the same order, the pins set up as
  there, to the last digit, at some fifth of the cost: no samples are
  taken and no dots turned, the arrays are kept from one stroke to the
  next, a 'KegleLane' for each number of pins, and the glides are
  compiled too.

  Two things are otherwise. A stroke is ended as soon as a foul of red's
  is certain, red in a pocket (5.7) or a pin of its own down (5.8): a
  foul scores nothing, whatever comes after, though which foul is called
  may then be another. And whether red in hand had come over the middle
  line as it first struck a white (9.4) is read off its way itself,
  where a recording tells it from the samples: nearer the rule, by less
  than a sample.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('motion', '__kept_lanes__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, motion: KegleMotion) -> None:
    """The '__init__' method keeps the 'motion' strokes are played
    on."""
    self.motion = motion
    self.__kept_lanes__ = {}

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def played(self, balls: tuple[Ball, ...],
             inHand: bool) -> tuple[KegleShot, tuple[Ball, ...]]:
    """The 'played' method plays the shot of 'balls', white, yellow and
    red, red struck, put down by hand or not, 'inHand', and returns it
    as the referee sees it, and the balls as they are at its end: at
    rest, or, ended at a foul, as they were then."""
    motion = self.motion
    field = motion.fieldOf(motion.table.pinsPlaced(balls))
    red = {ball.name: ball for ball in balls}['red']
    middle = 0.5 * motion.motion.table.length
    home = 0 if not inHand else 1 if red.y > middle else -1
    lane = self._laneOf(field)
    lane.laid(balls, field, (0, 0, 0))
    zones, passed, touches = motion.zonesOf(field), 0.0, []
    first, over, idle, busy = None, False, False, True
    while busy and passed < _LONGEST:
      gone, busy, came, began = lane.glided(zones, _LONGEST - passed,
                                            0 if over else home, idle)
      passed += gone
      touches.extend(began)
      over = True if over or came else False
      if ('pocket', 'red') in {touch[:2] for touch in began}:
        break
      if first is None:
        first = self._firstWhite(lane, began, over)
      ended, now, idle = 0, 0.0, False
      while busy and not ended and now < _LONGEST - passed:
        watched = home if first is None and not over else 0
        now, ended, came, began = lane.stepped(
          0.0, now, _LONGEST - passed, True, True, True, watched)
        touches.extend(began)
        over = True if over or came else False
        if first is None:
          first = self._firstWhite(lane, began, over)
      passed += now
      if ended > 1:
        break
      if busy:
        idle = now <= 0.0
        if lane.pinsMoved():
          lane.raised(field)
          zones = motion.zonesOf(field)
    lane.raised(field)
    fallen = field.fallen()
    if not inHand:
      return KegleShot(tuple(touches), fallen), lane.balls()
    return KegleShot(tuple(touches), fallen, True, (red.x, red.y),
                     first), lane.balls()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _laneOf(self, field: PinField) -> KegleLane:
    """Returns the lane kept for as many pins as 'field' has."""
    count = len(field.pins)
    if count not in self.__kept_lanes__:
      self.__kept_lanes__[count] = KegleLane(self.motion, field, 3, False)
    return self.__kept_lanes__[count]

  @staticmethod
  def _firstWhite(lane: KegleLane, began: list,
                  over: bool) -> tuple | None:
    """Returns, if red met a white among the contacts that 'began', what
    'KegleShot.firstWhite' holds: whether it had come 'over' the middle
    line, and where along the table that white lies; else 'None'."""
    for kind, first, second in began:
      if kind == 'ball' and 'red' in (first, second):
        white = second if first == 'red' else first
        lying = {ball.name: ball for ball in lane.balls()}[white]
        return over, lying.y
    return None
