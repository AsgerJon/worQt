"""
SoundPlayer plays a game's sounds, the coin pusher's or another bank of
them, in a process of its own, so a sound system that hangs or dies
never holds up the window.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import importlib
import multiprocessing
import os
import time
import weakref
from pathlib import Path
from typing import TYPE_CHECKING

from worktoy.desc import Field
from worktoy.mcls import BaseObject

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from multiprocessing.connection import Connection

#  The sounds and how many of each may ring at once
COPIES = 3
#  The coin pusher's bank of sounds: where the function making them is.
PUSHER = 'worQt.gaming.pusher._sound_player:_takes'


def _takes() -> dict:
  """Every sound, made: a name, and the takes of it, samples each."""
  from . import _sounds
  clinks = (2900.0, 3300.0, 3750.0, 4300.0)
  return {'clink': [_sounds.clink(f, k) for k, f in enumerate(clinks)],
          'tick': [_sounds.tick(k) for k in range(2)],
          'tray': [_sounds.tray(k) for k in range(2)],
          'beep': [_sounds.beep(880.0)],
          'last': [_sounds.beep(1320.0)],
          'go': [_sounds.go()]}


def _takesOf(bank: str) -> dict:
  """Returns the sounds of 'bank', 'module:function', made by calling
  the function: a name, and the takes of it, samples each."""
  module, name = bank.split(':')
  return getattr(importlib.import_module(module), name)()


def _fileName(process: int, name: str, take: int) -> str:
  """Returns the name of the file the sound process numbered 'process'
  writes take 'take' of sound 'name' to: the number keeps two games
  open at once from taking each other's files."""
  return '%s%s-%d.wav' % (_filePrefix(process), name, take)


def _filePrefix(process: int) -> str:
  """Returns what the name of every file written by the sound process
  numbered 'process' begins with."""
  return 'worQt-sound-%d-' % process


def _removed(path: Path) -> str | None:
  """Removes the file at 'path', one gone already none the worse, and
  returns why it would not go, None once it is gone: told, never
  raised, a file left behind being no reason for the sounds or for
  what closes them to stop."""
  try:
    path.unlink(True)
  except OSError as error:
    return 'a sound file would not go: %s' % error
  return None


def _swept(folder: str, process: int) -> str | None:
  """Removes the files the sound process numbered 'process' left in
  'folder', none but its own, and returns what was in the way, None if
  nothing was: a folder gone holds none; one that cannot be read, or a
  file that will not go, is told, never raised."""
  if not os.path.isdir(folder):
    return None
  try:
    names = os.listdir(folder)
  except OSError as error:
    return 'the sound files could not be looked for: %s' % error
  prefix, said = _filePrefix(process), None
  for name in names:
    if name.startswith(prefix):
      said = _removed(Path(folder, name)) or said
  return said


def _ended(asker: int, process: multiprocessing.Process,
           pipe: Connection, folder: str) -> str | None:
  """Ends the sound process 'process' of the process numbered 'asker':
  asks it to end over 'pipe', has it ended if it does not, then
  removes the files it left in 'folder' and returns what was in the
  way, None if nothing was, as '_swept' tells. Called in any process
  but 'asker', a copy of it made by a fork, it ends nothing and
  returns None: the sounds are not that one's to end."""
  if os.getpid() != asker:
    return None
  try:
    pipe.send(None)
  except (OSError, BrokenPipeError):
    pass
  pipe.close()
  process.join(1.0)
  if process.is_alive():
    process.terminate()
    process.join(1.0)
  if process.is_alive():
    process.kill()
    process.join(1.0)
  return _swept(folder, process.pid)


def _played(connection: Connection, folder: str, bank: str) -> None:
  """Makes the sounds of 'bank', as '_takesOf' has them, writes them to
  'folder', and plays them as asked over 'connection': ('play', name,
  volume) on a copy not ringing, the copies taken in turn; ('loop',
  name, volume) one copy over and over until ('stop', name, 0) stops
  it. Says ('ready', seconds) once all are loaded, or ('trouble',
  words). None, or the asker gone, ends it, before anything else is
  done. Each file is removed once every copy made from it is loaded,
  the sound held in memory from then on, or would not load; those left
  as it ends are removed then. A file that will not go is said apart,
  ('left', words), the sounds being none the worse. Its Qt runs plain,
  nothing of the asker's, so its threads never wait on Python."""
  import sys

  from PySide6.QtCore import QLoggingCategory, QTimer, QUrl
  from PySide6.QtGui import QGuiApplication
  from PySide6.QtMultimedia import QSoundEffect

  from . import _sounds

  began = time.perf_counter()
  QLoggingCategory.setFilterRules('qt.multimedia.ffmpeg.info=false\n'
                                  'qt.multimedia.ffmpeg.debug=false')
  app = QGuiApplication(['worQt-sounds', '-platform', 'offscreen'])
  pools, written = {}, {}
  for name, takes in _takesOf(bank).items():
    pool = []
    for k, samples in enumerate(takes):
      path = Path(folder) / _fileName(os.getpid(), name, k)
      path.write_bytes(_sounds.waveBytes(samples))
      copies = []
      for _ in range(COPIES):
        effect = QSoundEffect()
        effect.setSource(QUrl.fromLocalFile(str(path)))
        copies.append(effect)
      written[path] = copies
      pool.extend(copies)
    pools[name] = pool
  turns = {name: 0 for name in pools}
  looping = {}
  told = [False]
  settled = (QSoundEffect.Status.Ready, QSoundEffect.Status.Error)

  def ready() -> bool:
    """Whether every copy is loaded."""
    return all(effect.status() == QSoundEffect.Status.Ready
               for pool in pools.values() for effect in pool)

  def cleared() -> None:
    """Removes each file no copy is loading from any more, once; says
    so, apart from any trouble with the sounds, if one will not go."""
    for path in [path for path, copies in written.items()
                 if all(effect.status() in settled for effect in copies)]:
      del written[path]
      said = _removed(path)
      if said is not None:
        connection.send(('left', said))

  def asked() -> bool:
    """Reads what is asked and plays it; tells whether to go on: not
    once told to end."""
    while connection.poll():
      message = connection.recv()
      if message is None:
        return False
      kind, name, volume = message
      pool = pools[name]
      if kind == 'loop':
        effect = looping.get(name) or pool[0]
        effect.setLoopCount(QSoundEffect.Loop.Infinite.value)
        effect.setVolume(max(0.0, min(1.0, volume)))
        if not effect.isPlaying():
          effect.play()
        looping[name] = effect
        continue
      if kind == 'stop':
        effect = looping.pop(name, None)
        if effect is not None:
          effect.stop()
          effect.setLoopCount(1)
        continue
      for _ in range(len(pool)):
        turns[name] = (turns[name] + 1) % len(pool)
        effect = pool[turns[name]]
        if not effect.isPlaying():
          effect.setVolume(max(0.0, min(1.0, volume)))
          effect.play()
          break
    return True

  def heard() -> None:
    """Ends as told to or with the asker gone, before anything else;
    else plays what is asked, removes the files loaded from and says
    once when ready."""
    try:
      if not asked():
        app.quit()
        return
      cleared()
      if not told[0]:
        if ready():
          told[0] = True
          connection.send(('ready', time.perf_counter() - began))
        elif any(effect.status() == QSoundEffect.Status.Error
                 for pool in pools.values() for effect in pool):
          told[0] = True
          connection.send(('trouble', 'a sound would not load'))
    except (EOFError, OSError, BrokenPipeError):
      app.quit()

  timer = QTimer()
  timer.timeout.connect(heard)
  timer.start(10)
  app.exec()
  for path in written:
    _removed(path)
  sys.exit(0)


class SoundPlayer(BaseObject):
  """
  SoundPlayer plays a game's sounds, the coin pusher's unless 'start' is
  given another bank ('module:function', the function returning the
  sounds by name, the takes of each), in a process of its own,
  spawned, nothing of the asker carried over: its Qt runs plain, so the
  sound system's threads never wait on the asker's Python, and if the
  sound system hangs or dies only the sounds stop. 'start' spawns it;
  'play' asks for a sound by name at a volume, never waiting; 'loop'
  plays one over and over until 'stop'; 'heard'
  reads what it said: 'ready' once all its sounds are loaded, after
  'readyAfter' s, or 'trouble'. 'running' tells whether it is there,
  'exitCode' how it ended; 'close' ends it. The files the process
  writes its sounds to do not outlive it: it removes each once loaded,
  and those left as it ends, the asker gone; 'close' removes those it
  left, ended before it had loaded them. A player never closed is
  held by nothing for it: let go, or there still as Python ends, its
  process is ended and its files removed just as 'close' does, by the
  asker alone, never by a copy of it made by a fork. A file that will
  not go, or a folder that cannot be looked in, stops nothing and
  raises nothing: 'leftover' tells of it, never 'trouble', the sounds
  being none the worse.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Fallback Variables
  __fallback_start_method__ = 'spawn'

  #  Private Variables
  __sound_process__: multiprocessing.Process | None = None
  __sound_pipe__: Connection | None = None
  __sound_ending__: weakref.finalize | None = None
  __sound_ready__: float | None = None
  __sound_trouble__: str | None = None
  __sound_leftover__: str | None = None

  #  Virtual Variables
  running: Field[bool] = Field()
  exitCode: Field[int] = Field()
  ready: Field[bool] = Field()
  readyAfter: Field[float] = Field()
  trouble: Field[str] = Field()
  leftover: Field[str] = Field()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @running.GET
  def _getRunning(self, ) -> bool:
    """The 'running' getter tells whether the process is there."""
    process = self.__sound_process__
    return False if process is None else process.is_alive()

  @exitCode.GET
  def _getExitCode(self, ) -> int | None:
    """The 'exitCode' getter returns how the process ended, None while it
    runs or before it started."""
    process = self.__sound_process__
    return None if process is None else process.exitcode

  @ready.GET
  def _getReady(self, ) -> bool:
    """The 'ready' getter tells whether every sound is loaded."""
    return self.__sound_ready__ is not None

  @readyAfter.GET
  def _getReadyAfter(self, ) -> float | None:
    """The 'readyAfter' getter returns how long the sounds took to make
    and load, in s, None until they are."""
    return self.__sound_ready__

  @trouble.GET
  def _getTrouble(self, ) -> str | None:
    """The 'trouble' getter returns what went wrong, if the process said
    so, else None."""
    return self.__sound_trouble__

  @leftover.GET
  def _getLeftover(self, ) -> str | None:
    """The 'leftover' getter returns why a file of the sounds is still
    there, as the process said or as 'close' found, else None."""
    return self.__sound_leftover__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def start(self, folder: str, bank: str = None) -> None:
    """The 'start' method spawns the process, writing the sounds of
    'bank', the coin pusher's if none is given, to 'folder', if it is
    not there. What 'close' does is from then on done as the player is
    let go, or as Python ends with it still there, if 'close' was not
    called before: Python ends a process of its own at once, its files
    left where they are. The player itself is held by none of it."""
    if self.running:
      return
    self.close()
    context = multiprocessing.get_context(self.__fallback_start_method__)
    mine, theirs = context.Pipe()
    process = context.Process(None, _played, 'worQt-sounds',
                              (theirs, folder, bank or PUSHER))
    process.daemon = True
    process.start()
    self.__sound_ending__ = weakref.finalize(
      self, _ended, os.getpid(), process, mine, folder)
    theirs.close()
    self.__sound_process__ = process
    self.__sound_pipe__ = mine
    self.__sound_ready__ = None
    self.__sound_trouble__ = None
    self.__sound_leftover__ = None

  def play(self, name: str, volume: float) -> None:
    """The 'play' method asks for sound 'name' at 'volume' (0 to 1), if
    the process is there and ready; it never waits."""
    pipe = self.__sound_pipe__
    if pipe is None or self.__sound_ready__ is None:
      return
    try:
      pipe.send(('play', name, float(volume)))
    except (OSError, BrokenPipeError):
      self.__sound_pipe__ = None

  def loop(self, name: str, volume: float) -> None:
    """The 'loop' method asks for sound 'name' at 'volume' (0 to 1)
    over and over until 'stop' stops it, if the process is there and
    ready; it never waits."""
    self._send(('loop', name, float(volume)))

  def stop(self, name: str) -> None:
    """The 'stop' method stops sound 'name' looping, if it is; it never
    waits."""
    self._send(('stop', name, 0.0))

  def _send(self, message: tuple) -> None:
    """Sends 'message' to the process, if it is there and ready."""
    pipe = self.__sound_pipe__
    if pipe is None or self.__sound_ready__ is None:
      return
    try:
      pipe.send(message)
    except (OSError, BrokenPipeError):
      self.__sound_pipe__ = None

  def heard(self, ) -> None:
    """The 'heard' method reads what the process said, never waiting."""
    pipe = self.__sound_pipe__
    if pipe is None:
      return
    try:
      while pipe.poll():
        kind, value = pipe.recv()
        if kind == 'ready':
          self.__sound_ready__ = value
        elif kind == 'left':
          self.__sound_leftover__ = value
        else:
          self.__sound_trouble__ = value
    except (EOFError, OSError):
      self.__sound_pipe__ = None

  def close(self, ) -> None:
    """The 'close' method ends the process, if it is there, and removes
    the files it left: those it had not loaded yet, ended so soon. A
    file that will not go, or a folder that cannot be looked in, does
    not make it raise: 'leftover' tells of it."""
    ending = self.__sound_ending__
    self.__sound_pipe__ = self.__sound_process__ = None
    self.__sound_ending__ = None
    if ending is not None:
      self.__sound_leftover__ = ending()
