"""
Stance is how the player first stands at the cue ball as the view comes
back to it for the next shot: facing the nearest ball no pin is in the
way of, or past the pins.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

from ._carom_table import isParked

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._carom_table import Ball, CaromTable
  from ._kegle_table import KegleTable

#  How much air, in balls' widths, the cue ball's strip keeps to every
#  pin when no ball can be aimed at and the first aim goes past the pins
#  ('Stance.pastPins'): half a ball (the user: "past the pins with a
#  reasonable margin"). A value of this piece's own, the user's to tune.
PIN_AIR = 0.5
#  Radians: two ways past the pins turning no more than this apart from
#  the nearest ball's way are as near to it ('Stance.pastPins'), what
#  rounding makes of a cue ball lying exactly behind the cross.
_AS_NEAR = 1e-9


class Stance:
  """
  Stance is how the player first stands at the cue ball as the view
  comes back to it for the next shot (the user: "have the initial
  direction be towards the nearest other ball that not obstructed by
  pins, *or* both past the pins with a reasonable margin if both balls
  are blocked"): the way he faces along the cloth, 'headingOf', from
  the balls as they lie for that shot on 'table', in keglebillard among
  the pins of 'kegle'.

  He faces the middle of the nearest other ball on the table that no
  pin is in the way of; the nearest being barred, the next nearest that
  is not. A ball in a pocket is no ball to face. A pin is in the way of
  a ball, 'isBarred', when the strip the cue ball sweeps, a ball wide,
  straight from where it lies to where it would meet that ball, comes
  to touch a pin that will stand as the next shot begins: the pins are
  set up on their spots before every shot, those clear of every ball
  ('KegleTable.pinsPlaced'), 'pinsOf', each as wide as the pin's body.
  A pin not set up, a ball lying on its spot, is in no one's way.
  Three-cushion has no pins: there he faces the nearest other ball.

  Every other ball barred, he faces past the pins, 'pastPins': the way
  nearest to the nearest ball's along which the cue ball's strip, on to
  the cushion, keeps 'air' mm clear of every pin that will stand, by
  default 'PIN_AIR' of a ball's width, and comes no nearer to a pin the
  cue ball lies nearer to than that already; of two ways as near, the
  one on the left of that ball. Where no way does, the cue ball shut in
  among the pins, he faces the nearest ball. With no other ball on the
  table there is no way to face, 'None': he stands as he stood.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('__stance_table__', '__stance_kegle__', '__stance_air__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, table: CaromTable, kegle: KegleTable = None,
               air: float = None) -> None:
    """The '__init__' method keeps the 'table' the balls lie on, the
    keglebillard table 'kegle' whose pins may be in the way, none for
    three-cushion, and how much 'air', in mm, the way past the pins
    keeps to each, 'PIN_AIR' of a ball's width if not given; less than
    none raises."""
    if air is None:
      air = PIN_AIR * 2.0 * table.radius
    if air < 0.0:
      raise ValueError('the air kept to a pin is nought or more, not '
                       '%r mm' % (air,))
    self.__stance_table__ = table
    self.__stance_kegle__ = kegle
    self.__stance_air__ = float(air)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def table(self, ) -> CaromTable:
    """The 'table' method returns the table the balls lie on."""
    return self.__stance_table__

  def kegle(self, ) -> KegleTable | None:
    """The 'kegle' method returns the keglebillard table whose pins may
    be in the way, 'None' for three-cushion."""
    return self.__stance_kegle__

  def air(self, ) -> float:
    """The 'air' method returns how much air, in mm, the way past the
    pins keeps to each pin."""
    return self.__stance_air__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def headingOf(self, balls: tuple[Ball, ...],
                cue: str) -> tuple[float, float] | None:
    """The 'headingOf' method returns the way the player first faces
    for a shot with 'cue' from 'balls' as they lie, along the cloth, of
    length one: at the nearest other ball no pin is in the way of; all
    barred, past the pins ('pastPins'); 'None' with no other ball on
    the table. A cue ball that is not among 'balls', or is in a
    pocket, raises."""
    own = self._ownOf(balls, cue)
    others = self._othersOf(balls, cue)
    if not others:
      return None
    pins = self.pinsOf(balls)
    for _, _, ball in others:
      if not self._barred(own, ball, pins):
        return self._wayTo(own, ball)
    return self.pastPins(balls, cue)

  def pinsOf(self, balls: tuple[Ball, ...]) -> tuple:
    """The 'pinsOf' method returns where the pins stand as a shot of
    'balls' begins, each the middle of its spot: those set up, clear of
    every ball ('KegleTable.pinsPlaced'); none in three-cushion."""
    kegle = self.__stance_kegle__
    if kegle is None:
      return ()
    spots = kegle.pinSpots()
    return tuple(spots[number] for number in kegle.pinsPlaced(balls))

  def isBarred(self, balls: tuple[Ball, ...], cue: str,
               name: str) -> bool:
    """The 'isBarred' method tells whether a pin is in the way from the
    ball 'cue' to the ball 'name' of 'balls': the strip 'cue' sweeps to
    where it would meet 'name' comes to touch a pin that will stand as
    the shot begins. A ball that is not among 'balls' raises."""
    own = self._ownOf(balls, cue)
    named = {ball.name: ball for ball in balls}
    if name not in named or name == cue:
      raise ValueError('the ball faced is another ball of %r, not %r'
                       % (tuple(named), name))
    return self._barred(own, named[name], self.pinsOf(balls))

  def pastPins(self, balls: tuple[Ball, ...],
               cue: str) -> tuple[float, float] | None:
    """The 'pastPins' method returns the way past the pins from 'cue',
    of length one: the way nearest to that of the nearest other ball of
    'balls' on the table along which the strip the cue ball sweeps, on
    to the cushion, keeps 'air' clear of every pin that will stand, and
    comes no nearer to a pin the cue ball lies nearer to than that
    already; that ball's own way where its strip is so clear as it is,
    or where no way is, the cue ball shut in among the pins. Of two
    ways as near, within '_AS_NEAR', the one turning left of the ball,
    anticlockwise seen from above. 'None' with no other ball on the
    table."""
    own = self._ownOf(balls, cue)
    others = self._othersOf(balls, cue)
    if not others:
      return None
    aimX, aimY = self._wayTo(own, others[0][2])
    wanted = math.atan2(aimY, aimX)
    kegle = self.__stance_kegle__
    clear = self.__stance_table__.radius + self.__stance_air__
    if kegle is not None:
      clear += 0.5 * kegle.pinBody
    spans = []
    for x, y in self.pinsOf(balls):
      apart = math.hypot(x - own.x, y - own.y)
      half = math.asin(min(1.0, clear / apart)) if apart > 0.0 else (
        0.5 * math.pi)
      spans.append((math.atan2(y - own.y, x - own.x), half))
    if all(abs(_turned(wanted - middle)) >= half
           for middle, half in spans):
      return aimX, aimY
    edges = [middle + side * half
             for middle, half in spans for side in (1.0, -1.0)]
    free = [edge for edge in edges
            if all(abs(_turned(edge - middle)) >= half - _AS_NEAR
                   for middle, half in spans)]
    if not free:
      return aimX, aimY
    turns = [_turned(edge - wanted) for edge in free]
    least = min(abs(turn) for turn in turns)
    best = wanted + max(turn for turn in turns
                        if abs(turn) <= least + _AS_NEAR)
    return math.cos(best), math.sin(best)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _ownOf(self, balls: tuple[Ball, ...], cue: str) -> Ball:
    """Returns the ball 'cue' of 'balls', on the table; raises if it
    is not among them or lies in a pocket: there is nowhere to stand."""
    named = {ball.name: ball for ball in balls}
    if cue not in named:
      raise ValueError('the cue ball is one of %r, not %r'
                       % (tuple(named), cue))
    own = named[cue]
    if isParked(own.x, own.y):
      raise ValueError('the cue ball %r lies in a pocket: there is '
                       'nowhere to stand at it' % (cue,))
    return own

  def _othersOf(self, balls: tuple[Ball, ...], cue: str) -> list:
    """Returns the other balls of 'balls' on the table, nearest to the
    ball 'cue' first, as near in their order in 'balls': each how far
    off its middle is, its place among 'balls', and the ball. One lying
    in the cue ball's own place raises: there is no way to it."""
    own = self._ownOf(balls, cue)
    others = []
    for index, ball in enumerate(balls):
      if ball.name == cue or isParked(ball.x, ball.y):
        continue
      apart = math.hypot(ball.x - own.x, ball.y - own.y)
      if apart <= 0.0:
        raise ValueError('the balls %r and %r lie in one place: there '
                         'is no way from one to the other'
                         % (cue, ball.name))
      others.append((apart, index, ball))
    return sorted(others)

  def _wayTo(self, own: Ball, ball: Ball) -> tuple[float, float]:
    """Returns the way from 'own' to 'ball', of length one."""
    apart = math.hypot(ball.x - own.x, ball.y - own.y)
    return (ball.x - own.x) / apart, (ball.y - own.y) / apart

  def _barred(self, own: Ball, ball: Ball, pins: tuple) -> bool:
    """Tells whether one of 'pins', each the middle of a pin standing,
    is in the way from 'own' to 'ball': within a ball's radius and half
    the pin's body of the line 'own's middle goes, from where it lies
    to where the two would touch."""
    if not pins:
      return False
    radius = self.__stance_table__.radius
    reach = radius + 0.5 * self.__stance_kegle__.pinBody
    wayX, wayY = self._wayTo(own, ball)
    apart = math.hypot(ball.x - own.x, ball.y - own.y)
    length = max(apart - 2.0 * radius, 0.0)
    for x, y in pins:
      along = (x - own.x) * wayX + (y - own.y) * wayY
      along = min(max(along, 0.0), length)
      nearX, nearY = own.x + along * wayX, own.y + along * wayY
      if math.hypot(x - nearX, y - nearY) <= reach:
        return True
    return False


def _turned(angle: float) -> float:
  """Returns 'angle', in radians, as the turn it is: within half a
  turn either way."""
  return (angle + math.pi) % (2.0 * math.pi) - math.pi
