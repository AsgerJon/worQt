"""
SteppedKegleRecorder plays a keglebillard shot on the stepped table and
samples it, the pins with the balls, as 'KegleRecorder' does on the
game's own engine.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from ._kegle_motion import KegleRecorder
from ._recorder import Recording, Stretch
from ._stepped_kegle_motion import SteppedKegleMotion
from ._stepped_kegle_tables import SteppedKegleTables

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Iterator

  from ._carom_table import Ball
  from ._kegle_pins import PinField


class SteppedKegleRecorder:
  """
  SteppedKegleRecorder plays keglebillard shots on the table of 'motion'
  ('SteppedKegleMotion') and samples them, as 'SteppedRecorder' samples
  three-cushion on the stepped table: 'rate' times a second, 'size'
  samples a 'Stretch' at the most, or as many as one step of the table's
  holds where that is more, each stretch played as it is asked for; a shot
  followed until every ball rests, 'longest' seconds at most. The pins
  'numbers' stand on their spots as each shot begins, and each sample holds
  them too, 'Stretch.pins'; 'flung' are pins sent flying as it begins. It
  has all that 'KegleRecorder' has, and is handed to whatever takes one:
  the window, the 'ShotWorker', the maps, the referee's 'KegleGame'.

  No step is cut for a sample, so the samples do not change the shot, at
  any rate and in stretches of any size, to the last digit. A contact is
  timed where in its step it began; one of a ball and a pin, or a ball gone
  into a pocket, as that step begins, a hundredth of a ms from it.

  Two recorders are equal when they are of the same table, 'rate', 'size',
  'longest', 'numbers' and 'flung'.
  """

  __slots__ = ('motion', 'rate', 'size', 'longest', 'numbers', 'flung')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, motion: SteppedKegleMotion = None,
               rate: float = 1000.0, size: int = 50, longest: float = 60.0,
               numbers: tuple = (0, 1, 2, 3, 4), flung: tuple = ()) -> None:
    """The '__init__' method keeps the 'motion' shots are played by, the
    game's own table's if not given, how they are sampled, and the pins. A
    'rate' or a 'size' of nought or less raises, and so does a motion that
    is not a stepped one of keglebillard."""
    motion = SteppedKegleMotion() if motion is None else motion
    if not isinstance(motion, SteppedKegleMotion):
      raise TypeError("a 'SteppedKegleRecorder' plays on a "
                      "'SteppedKegleMotion', not on %r" % (motion,))
    if not rate > 0.0 or size < 1:
      raise ValueError('a shot is sampled more than nought times a '
                       'second, a sample or more a stretch, not %r and %r'
                       % (rate, size))
    self.motion = motion
    self.rate = float(rate)
    self.size = int(size)
    self.longest = float(longest)
    self.numbers = tuple(numbers)
    self.flung = tuple(flung)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  Python API   # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __eq__(self, other: object) -> bool:
    """The '__eq__' method tells whether 'other' records the same shots
    the same way."""
    if not isinstance(other, SteppedKegleRecorder):
      return NotImplemented
    return self._fields() == other._fields()

  def __hash__(self, ) -> int:
    """The '__hash__' method returns the same for equal recorders."""
    return hash(self._fields())

  def __reduce__(self, ) -> tuple:
    """Lets the recorder be handed to another process."""
    return SteppedKegleRecorder, self._fields()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  The pins as a shot begins, 'numbers' on their spots; the same, those
  #  'flung' sent flying; and the pins a recording leaves knocked over: told
  #  of the recorder's own 'motion', 'numbers' and 'flung', the same on
  #  either engine.
  fieldOf = KegleRecorder.fieldOf
  flungOf = KegleRecorder.flungOf
  fallenOf = KegleRecorder.fallenOf

  def resting(self, balls: tuple[Ball, ...]) -> bool:
    """The 'resting' method tells whether every ball of 'balls' is still,
    no pin asked: on the cloth, or gone from the table, pushed by nothing
    the cloth does not hold it against. One up on fallen pins is not."""
    return self.motion.resting(balls, self.motion.fieldOf(()))

  def stretches(self, balls: tuple[Ball, ...]) -> Iterator[Stretch]:
    """The 'stretches' method plays 'balls' on from now, the pins set up,
    until all rest, yielding the samples a 'Stretch' at a time, the last
    one 'over'."""
    tables = SteppedKegleTables(self.motion.data(), (tuple(balls),),
                                (self.flungOf(),), self.longest, False,
                                self.rate, self.size)
    first, touches, over = 0, (), False
    while not over:
      tables.run()
      over = tables.over()
      rows = tables.rows()
      touches = (*touches, *tables.touches())
      if len(rows):
        yield Stretch(first, rows, touches, over, tables.pinRows())
        first, touches = first + len(rows), ()

  def recorded(self, balls: tuple[Ball, ...]) -> Recording:
    """The 'recorded' method returns the whole shot of 'balls', played on
    until all rest, as a 'Recording', the pins' samples with it."""
    recording = Recording(tuple(ball.name for ball in balls), self.rate)
    for stretch in self.stretches(balls):
      recording = recording.joined(stretch)
    return recording

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _fields(self, ) -> tuple:
    """Returns what the recorder is made of, in order."""
    return (self.motion, self.rate, self.size, self.longest, self.numbers,
            self.flung)
