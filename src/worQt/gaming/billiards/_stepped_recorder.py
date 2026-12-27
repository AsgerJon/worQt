"""
SteppedRecorder plays a shot on the stepped table and samples it, a
'Stretch' at a time, as 'Recorder' does on the game's own engine.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from ._recorder import Recording, Stretch
from ._stepped_motion import SteppedMotion
from ._stepped_tables import SteppedTables

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Iterator

  from ._carom_table import Ball


class SteppedRecorder:
  """
  SteppedRecorder plays shots on the stepped table of 'motion'
  ('SteppedMotion') and samples them 'rate' times a second, streaming
  them 'size' samples a 'Stretch', each played as it is asked for, the
  first at once; a shot is followed until every ball rests, 'longest'
  seconds at most. It has all that 'Recorder' has, and is handed to
  whatever takes one: the window, the 'ShotWorker', the maps.

  No step of time is cut for a sample, so the samples do not change the
  shot: at any rate and in stretches of any size the balls end the
  same, to the last digit, and the contacts begin the same; and a shot
  that comes to rest ends as 'SteppedMotion.played' has it. A sample is
  taken between the two ends of the step it falls in, in a straight
  line, as the balls go through one; the balls' turns are carried by
  their spin. Every contact is timed where in its step it began, and
  comes with the stretch whose samples reach it, or the one before. The
  first sample is the balls as struck, the last the balls at rest, no
  speed and no spin left, or, a shot cut at 'longest', as they still
  move: nothing but the balls themselves tells the two apart
  ('resting'). A roll ends as the research has it: the game's own roll
  back of a mm and a half is not in it, and no ball is ever 'settling'.

  A ball off the bed is sampled with its height and its speed up. One that
  goes off the table is on its way there up to the last sample before it
  is gone, a 'Touch' of kind 'off' tells when, and every sample after has
  it laid aside ('isParked'); a shot does not wait for it.

  Two recorders are equal when they are of the same table, 'rate',
  'size' and 'longest'.
  """

  __slots__ = ('motion', 'rate', 'size', 'longest')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, motion: SteppedMotion = None, rate: float = 1000.0,
               size: int = 50, longest: float = 60.0) -> None:
    """The '__init__' method keeps the 'motion' shots are played by, the
    game's own data file's if not given, and how they are sampled. A
    'rate' or a 'size' of nought or less raises, and so does a motion
    that is not a stepped one."""
    motion = SteppedMotion() if motion is None else motion
    if not isinstance(motion, SteppedMotion):
      raise TypeError("a 'SteppedRecorder' plays on a 'SteppedMotion', "
                      'not on %r' % (motion,))
    if not rate > 0.0 or size < 1:
      raise ValueError('a shot is sampled more than nought times a '
                       'second, a sample or more a stretch, not %r and %r'
                       % (rate, size))
    self.motion = motion
    self.rate = float(rate)
    self.size = int(size)
    self.longest = float(longest)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  Python API   # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __eq__(self, other: object) -> bool:
    """The '__eq__' method tells whether 'other' records the same shots
    the same way."""
    if not isinstance(other, SteppedRecorder):
      return NotImplemented
    return self._fields() == other._fields()

  def __hash__(self, ) -> int:
    """The '__hash__' method returns the same for equal recorders."""
    return hash(self._fields())

  def __reduce__(self, ) -> tuple:
    """Lets the recorder be handed to another process."""
    return SteppedRecorder, self._fields()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def resting(self, balls: tuple[Ball, ...]) -> bool:
    """The 'resting' method tells whether every ball of 'balls' is
    still, pushed by nothing the cloth does not hold it against."""
    return self.motion.resting(balls)

  def stretches(self, balls: tuple[Ball, ...]) -> Iterator[Stretch]:
    """The 'stretches' method plays 'balls' on from now until all rest,
    yielding the samples a 'Stretch' at a time, the last one 'over'."""
    tables = SteppedTables(self.motion.data(), (balls,), self.longest,
                           False, self.rate, self.size)
    first, touches, over = 0, (), False
    while not over:
      tables.run()
      over = tables.over()
      rows = tables.rows()
      touches = (*touches, *tables.touches())
      if len(rows):
        yield Stretch(first, rows, touches, over)
        first, touches = first + len(rows), ()

  def recorded(self, balls: tuple[Ball, ...]) -> Recording:
    """The 'recorded' method returns the whole shot of 'balls', played
    on until all rest, as a 'Recording'."""
    recording = Recording(tuple(ball.name for ball in balls), self.rate)
    for stretch in self.stretches(balls):
      recording = recording.joined(stretch)
    return recording

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _fields(self, ) -> tuple:
    """Returns what the recorder is made of, in order."""
    return self.motion, self.rate, self.size, self.longest
