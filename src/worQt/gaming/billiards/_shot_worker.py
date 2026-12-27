"""
ShotWorker plays shots in a process of its own and streams them back a
'Stretch' at a time.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import multiprocessing
import time
from typing import TYPE_CHECKING

from worktoy.desc import Field
from worktoy.mcls import BaseObject

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from multiprocessing.connection import Connection

  from ._carom_table import Ball
  from ._kegle_motion import KegleRecorder
  from ._recorder import Recorder, Stretch
  from ._stepped_kegle_recorder import SteppedKegleRecorder
  from ._stepped_recorder import SteppedRecorder


def _served(connection: Connection) -> None:
  """Plays each shot asked for over 'connection', its number, a
  'Recorder' and the balls, sending back each 'Stretch' with the shot's
  number as it is done; a new shot asked for drops the one under way, and
  so does one with 'None' for a recorder, no shot at all
  ('ShotWorker.drop'); each taken is told the asker at once ('_latest');
  'None' asked for, or the asker gone, ends it."""
  message, pending = None, False
  try:
    while True:
      if not pending:
        message = _latest(connection, connection.recv())
      pending = False
      if message is None:
        return
      number, recorder, balls = message
      if recorder is None:
        continue
      for stretch in recorder.stretches(balls):
        if connection.poll():
          message, pending = _latest(connection, connection.recv()), True
          break
        connection.send((number, stretch))
  except (EOFError, OSError):
    return


def _latest(connection: Connection, message: object) -> object:
  """Returns the last of 'message' and those waiting after it on
  'connection', each shot asked for dropping the one before; 'None', to
  end, if any is. Each shot taken is told the asker, its number sent
  back with 'None' for a stretch: the asker writes a shot only to a
  process that has taken the one before, so it never waits on one that
  is not reading."""
  while message is not None:
    connection.send((message[0], None))
    if not connection.poll():
      break
    message = connection.recv()
  return message


class ShotWorker(BaseObject):
  """
  ShotWorker plays shots in a process of its own, so the window asking
  goes on showing them as they come: 'start' asks for a shot, a
  'Recorder' and the balls as they are struck, dropping any under way;
  'received' returns the stretches of it come so far, never waiting;
  'waited' waits for one at most so long first; 'drop' lets go of the
  shot under way for none. The process is spawned, nothing of the asker
  carried over, on the first 'start' or on 'warm', and ends on 'close' or
  with the asker. 'running' tells whether it is there.

  The asker never waits for the process (the user: never block a GUI
  thread; with both ends writing and neither reading, the window froze
  for good while the aim turned with a map shown). A shot is written to
  the process only once it has told it took the one written before: the
  pipe then holds nothing unread that way, and a shot, a kB or two, far
  less than a socket holds, is written at once. Till then only the shot
  last asked for is kept, a later 'start' putting its own in its place,
  and it is written by the 'received' or 'waited' that finds the process
  has taken the one before; whoever asks must go on calling one of
  those two for the shot to be played, as one waiting for its stretches
  does. A shot that cannot be written, its recorder not to be pickled,
  raises where it is written: out of the 'start' that asks for it if the
  process has taken the shot before, else out of the 'received' or
  'waited' that finds it has since; replaced by a later 'start' before
  that, it is let go unwritten and nothing is raised. A shot dropped is
  told the process at once, taken or not: a few bytes, and once a shot,
  so the pipe holds a shot and that at the most.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Fallback Variables
  __fallback_start_method__ = 'spawn'

  #  Private Variables
  __shot_process__: multiprocessing.Process | None = None
  __shot_pipe__: Connection | None = None
  __shot_number__: int = 0
  #  The shot asked for and not yet written to the process, the number
  #  of the shot last written, of the last the process told it took, and
  #  of the last word to drop one ('drop'), numbered as a shot is.
  __shot_asked__: tuple | None = None
  __shot_sent__: int = 0
  __shot_taken__: int = 0
  __shot_dropped__: int = 0

  #  Virtual Variables
  running: Field[bool] = Field()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @running.GET
  def _getRunning(self, ) -> bool:
    """The 'running' getter tells whether the process is there."""
    process = self.__shot_process__
    return False if process is None else process.is_alive()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def warm(self, ) -> None:
    """The 'warm' method spawns the process, if it is not there, so the
    first shot need not wait for it."""
    if self.running:
      return
    self.close()
    context = multiprocessing.get_context(self.__fallback_start_method__)
    mine, theirs = context.Pipe()
    process = context.Process(None, _served, 'billiards-shots', (theirs,))
    process.daemon = True
    process.start()
    theirs.close()
    self.__shot_process__ = process
    self.__shot_pipe__ = mine

  def start(self, recorder: (Recorder | SteppedRecorder | KegleRecorder
                             | SteppedKegleRecorder),
            balls: tuple[Ball, ...]) -> None:
    """The 'start' method asks for the shot 'recorder' plays of 'balls',
    dropping any under way, and never waits for the process: the shot is
    written to it at once if it has taken the one written before, else
    kept, the last asked for only, for 'received' or 'waited' to write
    once it has. A shot that cannot be pickled raises as it is written:
    here only if it is this one, written at once; a shot kept before is
    let go unwritten as this one takes its place, and raises nothing."""
    self.warm()
    self.__shot_number__ += 1
    self.__shot_asked__ = (self.__shot_number__, recorder, tuple(balls))
    self.received()

  def received(self, ) -> list[Stretch]:
    """The 'received' method returns the stretches of the shot last
    asked for that have come since, in order, never waiting; and writes
    that shot to the process, if it is still kept and the process has
    taken the one before."""
    pipe, out = self.__shot_pipe__, []
    if pipe is None:
      return out
    try:
      while pipe.poll():
        number, stretch = pipe.recv()
        if stretch is None:
          self.__shot_taken__ = number
        elif number == self.__shot_number__:
          out.append(stretch)
      self._sendAsked(pipe)
    except (EOFError, OSError):
      self.close()
    return out

  def waited(self, seconds: float) -> list[Stretch]:
    """The 'waited' method returns the stretches as 'received' does,
    waiting 'seconds' at most for one to come if none has: the stretches
    of shots dropped, and the process telling it took a shot, do not end
    the wait; the process gone does."""
    deadline = time.monotonic() + seconds
    while True:
      out = self.received()
      pipe = self.__shot_pipe__
      left = deadline - time.monotonic()
      if out or pipe is None or left <= 0.0:
        return out
      try:
        pipe.poll(left)
      except (EOFError, OSError):
        self.close()
        return []

  def drop(self, ) -> None:
    """The 'drop' method lets go of the shot last asked for, never
    waiting: nothing more of it comes back, and the process, if it was
    written there, is told to play it no further. It stops as it has the
    stretch it is on, and is there for the next shot. Nothing asked for
    since the last 'drop', nothing is told."""
    self.__shot_number__ += 1
    self.__shot_asked__ = None
    self.received()
    pipe = self.__shot_pipe__
    if pipe is None or self.__shot_sent__ == self.__shot_dropped__:
      return
    try:
      pipe.send((self.__shot_number__, None, ()))
    except OSError:
      self.close()
      return
    self.__shot_sent__ = self.__shot_dropped__ = self.__shot_number__

  def close(self, ) -> None:
    """The 'close' method ends the process, if it is there, never
    waiting on the pipe: the process is asked to end only if it has
    taken all written to it, and ends as the pipe closes besides. A shot
    asked for and not yet written is let go. The process itself is waited
    for, a second or two at the most, one still on a stretch as long as
    that takes: only to let go of a shot, 'drop' is for."""
    pipe, process = self.__shot_pipe__, self.__shot_process__
    idle = self.__shot_sent__ <= self.__shot_taken__
    self.__shot_pipe__ = None
    self.__shot_process__ = None
    self.__shot_asked__ = None
    self.__shot_sent__ = 0
    self.__shot_taken__ = 0
    self.__shot_dropped__ = 0
    if pipe is not None:
      try:
        if idle:
          pipe.send(None)
      except OSError:
        pass
      pipe.close()
    if process is not None:
      process.join(1.0)
      if process.is_alive():
        process.terminate()
        process.join(1.0)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _sendAsked(self, pipe: Connection) -> None:
    """Writes the shot asked for to the process over 'pipe', if one is
    kept and the process has taken the shot written before. A shot that
    cannot be written, its recorder not to be pickled, is let go as the
    error is raised, nothing of it written: the next can be asked. The
    error is raised to whoever has the shot written: the 'start' that
    asks for it if the process had taken the shot before, else the
    'received' or 'waited' that finds it has since. A later 'start' has
    put its own shot in place of the one kept before it comes here, so
    a shot replaced is never tried and raises nowhere."""
    asked = self.__shot_asked__
    if asked is None or self.__shot_sent__ > self.__shot_taken__:
      return
    self.__shot_asked__ = None
    pipe.send(asked)
    self.__shot_sent__ = asked[0]
