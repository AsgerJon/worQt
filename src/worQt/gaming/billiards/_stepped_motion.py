"""
SteppedMotion moves the balls on a carom table by the stepped table:
the research's, taught at the table, played a step of time after a
step.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from ._motion import Motion
from ._stepped_data import SteppedData, steppedData
from ._stepped_tables import SteppedTables

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from pathlib import Path

  from ._carom_table import Ball
  from ._motion import Side

#  How far, in mm, a table's measures may be from those the stepped
#  table was taught on and still be called the same.
_SAME = 1e-6


class SteppedMotion:
  """
  SteppedMotion moves the balls on a carom table as 'Motion' does, by
  the other engine: the research's stepped table
  ('worQt.billiards_physics', the user: "a proper physics simulation
  that steps through time increments such that spin, speed and etc. are
  preserved from step to step"), compiled ('_stepped'), its learned
  numbers read from the data file at 'path', the game's own if not
  given ('SteppedData'). Whoever has 'Motion' play shots, the computer
  opponent's 'Imagination' among them, can be handed this in its place:
  it has what they ask of it, 'table', 'reach', 'sidesOf', 'pressedOf',
  'touchesOf', 'inContact' and 'played'. 'playedAll' plays many tables
  in one go, each as 'played' would, which for hundreds is far quicker
  than one after another. 'SteppedRecorder' samples a shot of it.

  THE BALLS LEAVE THE BED here: a hard one hops off a cushion, one that
  comes down hops back, and one that rides over a cushion's top goes off
  the table. 'Ball.z' and 'Ball.vz' say how high it is and how fast it
  rises; whoever plays a shot a piece at a time hands the balls on as they
  came, or a hop is forgotten where one piece ends. A ball is at rest only
  on the bed. One off the table is told by a 'Touch' of kind 'off', its
  'second' empty, and lies from then on where a ball out of play is kept
  ('isParked'), no ball touching it; one handed in lying there stays.

  'plain' is the game's own motion on the same table, asked only where
  things lie, never how they move. The stepped table was taught on a
  match table with its balls and knows no pockets and no pins: a
  'plain' of other measures, or with pockets, raises 'ValueError', and
  so does a data file that will not do; keglebillard is the game's own
  engine's.

  Two are equal when they are of the same table and the same data file.
  """

  __slots__ = ('plain', 'path', 'table')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, plain: Motion = Motion(),
               path: str | Path = None) -> None:
    """The '__init__' method keeps the 'plain' motion of the table and
    where the data file is, the file read and the table held to it."""
    data = steppedData(path)
    if plain.pockets is not None:
      raise ValueError('the stepped table knows no pockets: a table with '
                       "pockets is played by the game's own engine")
    table = plain.table
    for name, value in (('LENGTH', table.length), ('WIDTH', table.width),
                        ('RADIUS', table.radius), ('NOSE', table.nose)):
      if abs(1000.0 * data.measures[name] - value) > _SAME:
        raise ValueError('the stepped table was taught with a %s of %.3f '
                         'mm, not %.3f' % (name.lower(), 1000.0
                                           * data.measures[name], value))
    self.plain = plain
    self.path = data.path
    self.table = table

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  Python API   # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __eq__(self, other: object) -> bool:
    """The '__eq__' method tells whether 'other' is a stepped motion of
    the same table and data file."""
    if not isinstance(other, SteppedMotion):
      return NotImplemented
    return self.plain == other.plain and self.path == other.path

  def __hash__(self, ) -> int:
    """The '__hash__' method returns the same for equal motions."""
    return hash((self.plain, self.path))

  def __reduce__(self, ) -> tuple:
    """Lets the motion be handed to another process, which reads the
    data file itself."""
    return SteppedMotion, (self.plain, self.path)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def data(self, ) -> SteppedData:
    """The 'data' method returns the numbers the table is played by."""
    return steppedData(self.path)

  def reach(self, ) -> float:
    """The 'reach' method returns how far a ball's middle is from a
    cushion's nose, across the cloth, as it touches it, in mm."""
    return self.plain.reach()

  def sidesOf(self, x: float, y: float) -> tuple[Side, ...]:
    """The 'sidesOf' method returns, for a ball with its middle at 'x',
    'y', each cushion as the ball sees it ('Motion.sidesOf')."""
    return self.plain.sidesOf(x, y)

  def pressedOf(self, first: Ball, second: Ball) -> float:
    """The 'pressedOf' method returns how far two balls are pressed
    together, in mm; below nought when apart."""
    return self.plain.pressedOf(first, second)

  def touchesOf(self, balls: tuple[Ball, ...]) -> frozenset:
    """The 'touchesOf' method returns the contacts among 'balls' now,
    each a 'Touch' ('Motion.touchesOf')."""
    return self.plain.touchesOf(balls)

  def inContact(self, balls: tuple[Ball, ...]) -> bool:
    """The 'inContact' method tells whether any of 'balls' touches a
    cushion or another ball ('Motion.inContact')."""
    return self.plain.inContact(balls)

  def resting(self, balls: tuple[Ball, ...]) -> bool:
    """The 'resting' method tells whether every ball of 'balls' is
    still, on the bed or off the table, pushed by nothing the cloth does
    not hold it against."""
    tables = SteppedTables(self.data(), (balls,), 0.0, True)
    tables.run()
    return tables.rests()

  def played(self, balls: tuple[Ball, ...],
             seconds: float) -> tuple[tuple[Ball, ...], tuple]:
    """The 'played' method returns 'balls' as they are 'seconds' later,
    or once all rest, and the contacts that began meanwhile, in the
    order they began, each a 'Touch' once, one there as they are struck
    among them."""
    return self.playedAll((balls,), seconds)[0]

  def playedAll(self, tables: tuple, seconds: float) -> list[tuple]:
    """The 'playedAll' method plays every one of 'tables', each a tuple
    of balls and all as many, for 'seconds' or until its balls rest, in
    one go, and returns for each what 'played' returns of it, to the
    last digit."""
    tables = tuple(tables)
    if not tables:
      return []
    run = SteppedTables(self.data(), tables, seconds, True)
    logs = [[] for _ in tables]
    while not run.over():
      run.run()
      for table, log in enumerate(logs):
        log.extend(touch for _, touch in run.touches(table))
    return [(run.balls(table), tuple(log))
            for table, log in enumerate(logs)]
