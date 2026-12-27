"""
SteppedKegleRehearsal plays keglebillard strokes on the stepped table as
the computer opponent plays them in its head.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from ._kegle_referee import KegleShot
from ._stepped_kegle_tables import SteppedKegleTables

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._carom_table import Ball
  from ._stepped_kegle_motion import SteppedKegleMotion

#  Seconds a stroke is played on at the most.
_LONGEST = 60.0


class SteppedKegleRehearsal:
  """
  SteppedKegleRehearsal plays a keglebillard stroke through, the balls
  struck already, on the table of 'motion' ('SteppedKegleMotion'), and
  tells what the referee must know of it, as 'KegleRehearsal' does on the
  game's own engine: 'played'. It is the very stroke
  'SteppedKegleRecorder' plays, to the last digit, without the samples.

  A stroke is ended as soon as a foul of red's is certain, red in a pocket
  (5.7) or off the table (11), or a pin of its own off the table or down
  for good (5.8): a foul scores nothing, whatever comes after, though which
  foul is called may then be another. Whether red in hand had come over the
  middle line as it first struck a white (9.4) is told of the moment the
  two touched.
  """

  __slots__ = ('motion', )

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, motion: SteppedKegleMotion) -> None:
    """The '__init__' method keeps the 'motion' strokes are played
    on."""
    self.motion = motion

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def played(self, balls: tuple[Ball, ...],
             inHand: bool) -> tuple[KegleShot, tuple[Ball, ...]]:
    """The 'played' method plays the shot of 'balls', white, yellow and
    red, red struck, put down by hand or not, 'inHand', and returns it
    as the referee sees it, and the balls as they are at its end: at
    rest, or, ended at a foul, as they were then."""
    motion, balls = self.motion, tuple(balls)
    field = motion.fieldOf(motion.table.pinsPlaced(balls))
    red = {ball.name: ball for ball in balls}['red']
    home = 0
    if inHand:
      home = 1 if red.y > 0.5 * motion.table.table.length else -1
    tables = SteppedKegleTables(motion.data(), (balls,), (field,), _LONGEST,
                                False, 0.0, 0, True, (home,))
    touches = []
    while not tables.over():
      tables.run()
      touches.extend(touch for _, touch in tables.touches())
    tables.raised(0, field)
    told = tuple(touches), field.fallen()
    if inHand:
      told = (*told, True, (red.x, red.y), tables.firstWhite())
    return KegleShot(*told), tables.balls()
