"""
StubRecorder stands in for a 'Recorder' in the tests of 'ShotWorker',
where a test must decide how a shot goes in the worker's process: how
long each stretch takes, whether the shot ever ends, whether it fails,
and when it goes on past its first stretch. It lives in a module of its
own, as the worker's process, spawned, must be able to import it to take
the shot.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import os
import time
from typing import TYPE_CHECKING

import numpy

from worQt.gaming.billiards import STATE, Stretch

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from typing import Iterator

  from worQt.gaming.billiards import Ball

#  How often a shot held at its gate looks for it, in seconds, and how
#  long it is held at most: its test killed, it goes on then, finds its
#  asker gone and ends with its process, left running by no one.
_LOOK = 0.005
_HELD = 60.0


class StubRecorder:
  """
  StubRecorder plays no shot: its 'stretches' waits 'pause' seconds,
  deaf to all, before each stretch, each of one sample, the balls where
  they lie, and yields 'count' of them, only the last over; never ending
  with a 'count' of nought; raising at once if it 'fails'. Given a
  'gate', the path of a file, it goes on past its first stretch only
  once that file is there, deaf to all till then: the test decides when
  by making the file (a minute on it goes on regardless, so a process
  left alone ends). 'rate' is there as a 'Recorder' has it.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, pause: float, count: int, fails: bool,
               gate: str = '') -> None:
    """The '__init__' method keeps how the shot that is none goes: the
    'pause' before each stretch, the 'count' of them, whether it
    'fails', and the 'gate' it waits at after its first stretch, none by
    default."""
    self.pause = pause
    self.count = count
    self.fails = True if fails else False
    self.gate = gate
    self.rate = 1000.0

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def stretches(self, balls: tuple[Ball, ...]) -> Iterator[Stretch]:
    """The 'stretches' method yields the stretches of the shot that is
    none, 'pause' seconds before each, as 'Recorder.stretches' yields a
    shot's; with a 'gate', none past the first before its file is
    there."""
    if self.fails:
      raise RuntimeError('the stub recorder fails, as its test asked')
    first = 0
    while True:
      time.sleep(self.pause)
      held = time.monotonic() + _HELD
      while (first and self.gate and not os.path.exists(self.gate)
             and time.monotonic() < held):
        time.sleep(_LOOK)
      over = True if first + 1 == self.count else False
      rows = [[ball.x, ball.y, *ball.turn, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
              for ball in balls]
      yield Stretch(first, numpy.array(rows).reshape(1, -1, STATE), (),
                    over)
      if over:
        return
      first += 1
