"""
BallFootage is the balls as they are shown from one moment on, for the
opponent's eyes: a shot under way, or balls lying.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from .._carom_table import isParked

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from .._carom_table import Ball
  from .._recorder import Recording


class BallFootage:
  """
  BallFootage is the 'balls' lying, or, with a 'recording', which may grow
  still, the 'shot', whatever stands for it, 'seconds' into it, and the
  ways of those that went off the table by their names, 'falls'
  ('Descent').

  Every frame 'goesOn' is told what is shown now, and tells whether that
  is still this, moved on: if so it moves on with it. A shot begun, shown
  again or cut short, or balls laid anew, are other footage; this then
  stays as it was last, so that eyes on it go over to the other without
  a jump. 'ballsAt' returns the balls so many seconds from now, or ago.
  """

  __slots__ = ('_balls', '_shot', '_recording', '_seconds', '_falls')

  def __init__(self, balls: tuple[Ball, ...], shot: object = None,
               recording: Recording = None, seconds: float = 0.0,
               falls: dict = None) -> None:
    """The '__init__' method takes what is shown."""
    self._balls, self._shot = balls, shot
    self._recording, self._seconds = recording, seconds
    self._falls = falls

  def goesOn(self, balls: tuple[Ball, ...], shot: object = None,
             recording: Recording = None, seconds: float = 0.0,
             falls: dict = None) -> bool:
    """The 'goesOn' method tells whether what is shown now, told as
    '__init__' was, is this footage still, and if so moves it on to
    there."""
    if recording is None or self._recording is None:
      return recording is self._recording and balls == self._balls
    if shot is not self._shot or seconds < self._seconds:
      return False
    self._recording, self._seconds = recording, seconds
    self._falls = falls
    return True

  def ballsAt(self, ahead: float) -> tuple[Ball, ...]:
    """The 'ballsAt' method returns the balls 'ahead' seconds from now, as
    far as the shot is known; one that went off the table on its way down
    to the floor, or lying there."""
    if self._recording is None or not self._recording.count():
      return self._balls
    seconds = max(self._seconds + ahead, 0.0)
    balls, falls = self._recording.ballsAt(seconds), self._falls or {}
    return tuple(
      falls[ball.name].ballAt(seconds)
      if ball.name in falls and isParked(ball.x, ball.y) else ball
      for ball in balls)
