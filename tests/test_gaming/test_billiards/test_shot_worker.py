"""
TestShotWorker covers 'ShotWorker': a shot asked of it streams back as
it is recorded here, a keglebillard shot with its pins; a shot asked for
drops the one under way, though that one would never end; asked many in
a row, as a map asks while the aim turns, it plays the last; asking
never waits for the process, not with nothing read and the process stuck
writing, not with the process deaf for seconds, and what is asked is
small enough to be written at once; 'waited' waits its time out past the
stretches of dropped shots; a shot that fails ends the process, and the
next is played by a new one; a shot that cannot be sent is refused
loudly as it is written, at once if the process has taken the shot
before, else by the 'waited' that finds it has since, and the next is
played; kept and then replaced by a later shot before it is written, it
is let go and refused nowhere; a shot dropped for none is let go at
once, nothing of it coming back, its process there for the next; closed,
its process is gone, at once.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import multiprocessing
import os
import tempfile
import threading
import time
from multiprocessing.reduction import ForkingPickler

import numpy

from worQt.gaming.billiards import CaromTable, Cue, KegleMotion
from worQt.gaming.billiards import KegleRecorder, Motion, Recorder
from worQt.gaming.billiards import Recording, ShotWorker

from . import BilliardsTest, firstBreak, throughThePins
from ._stub_recorder import StubRecorder

RECORDER = Recorder(Motion())
#  The recorder of the shots aimed in a row ('aimed'), as the window's
#  previews are recorded.
PREVIEWER = Recorder(Motion(), 250.0)
NAMES = ('white', 'yellow', 'red')
#  Shots that are none, played in the worker's process: one over at
#  once; one of no end, a stretch each hundredth of a second; one of no
#  end and no pause, filling the pipe; one deaf to all for three seconds;
#  one that fails.
QUICK = StubRecorder(0.0, 1, False)
ENDLESS = StubRecorder(0.01, 0, False)
FLOOD = StubRecorder(0.0, 0, False)
DEAF = StubRecorder(3.0, 1, False)
BROKEN = StubRecorder(0.0, 1, True)
#  How long a shot may take to stream back whole, in seconds, a new
#  process and its kernels loading first.
PATIENCE = 40.0
#  How long asking for a shot may take, in seconds: it never waits.
AT_ONCE = 0.5
#  The bytes asked of the process a shot at most: half the 8 kB a Mac's
#  socket holds, Linux's holding far more.
SMALL = 4096


def streamed(worker: ShotWorker, names: tuple, rate: float) -> Recording:
  """The shot under way, all of it, as it streams back, a stretch or
  more at a time; 'PATIENCE' seconds at most."""
  recording = Recording(names, rate)
  deadline = time.monotonic() + PATIENCE
  while not recording.over and time.monotonic() < deadline:
    for stretch in worker.waited(1.0):
      recording = recording.joined(stretch)
  return recording


def roused(worker: ShotWorker) -> bool:
  """Has 'worker' play a shot over at once and tells whether it came
  back: its process is then up, idle and reading."""
  balls = CaromTable().opening()
  worker.start(QUICK, balls)
  return streamed(worker, NAMES, QUICK.rate).over


def unsendable() -> StubRecorder:
  """A shot over at once that cannot be sent to the process: its
  recorder holds a function of no name, which cannot be pickled."""
  recorder = StubRecorder(0.0, 1, False)
  recorder.pause = lambda: 0.0
  return recorder


def aimed(count: int) -> list:
  """'count' shots of the opening, white struck softly, 0.3 m/s, into
  open cloth, each aimed a little further round, as while the aim turns:
  each stops short of everything, so no kernel is loaded to play it."""
  table, cue = CaromTable(), Cue()
  white, yellow, red = table.opening()
  shots = []
  for k in range(count):
    angle = -1.9 + 0.0005 * k
    struck = cue.sent(white, math.cos(angle), math.sin(angle), 300.0,
                      0.2, 0.0, table.radius)
    shots.append((struck, yellow, red))
  return shots


def askedInTime(worker: ShotWorker, recorder: object, shots: list,
                limit: float) -> float | None:
  """Asks 'worker' for each of 'shots' in a row, nothing read, from a
  thread of its own, and returns the longest any one asking took, in
  seconds; 'None' if they were not all asked within 'limit' seconds, the
  process then killed, so the thread and the test can end."""
  took = []

  def ask() -> None:
    """Asks for the shots, timing each."""
    try:
      for shot in shots:
        began = time.monotonic()
        worker.start(recorder, shot)
        took.append(time.monotonic() - began)
    except OSError:
      pass

  thread = threading.Thread(None, ask)
  thread.daemon = True
  thread.start()
  thread.join(limit)
  if not thread.is_alive():
    return max(took)
  process = worker.__shot_process__
  if process is not None:
    process.kill()
  thread.join(5.0)
  return None


class TestShotWorker(BilliardsTest):
  """Tests for 'ShotWorker'."""

  __time_out__ = 300.0

  def test_streams(self) -> None:
    """A shot streams back as it is recorded here, sample for sample;
    closed, the process is gone."""
    worker = ShotWorker()
    try:
      worker.warm()
      self.assertTrue(worker.running)
      struck = firstBreak()
      worker.start(RECORDER, struck)
      recording = streamed(worker, NAMES, RECORDER.rate)
      self.assertTrue(recording.over)
      self.assertEqual(recording, RECORDER.recorded(struck))
    finally:
      worker.close()
    self.assertFalse(worker.running)

  def test_kegler(self) -> None:
    """A keglebillard shot streams back with its pins, as it is recorded
    here, the same pins left fallen."""
    recorder = KegleRecorder(KegleMotion(), 250.0)
    worker, shot = ShotWorker(), throughThePins()
    try:
      worker.start(recorder, shot)
      recording = streamed(worker, NAMES, recorder.rate)
      here = recorder.recorded(shot)
      self.assertTrue(recording.over)
      self.assertEqual(recording, here)
      self.assertEqual(len(recording.pinParts), len(recording.parts))
      self.assertTrue(numpy.array_equal(recording.lastPins(),
                                        here.lastPins()))
      self.assertEqual(len(recorder.fallenOf(recording)), 5)
    finally:
      worker.close()

  def test_drops_under_way(self) -> None:
    """A shot asked for drops the one under way: one of no end, its
    stretches coming, gives way to the next, which streams back whole,
    as it is recorded here."""
    worker, struck = ShotWorker(), aimed(1)[0]
    try:
      worker.start(ENDLESS, struck)
      self.assertTrue(worker.waited(PATIENCE))
      worker.start(PREVIEWER, struck)
      recording = streamed(worker, NAMES, PREVIEWER.rate)
      self.assertTrue(recording.over)
      self.assertEqual(recording, PREVIEWER.recorded(struck))
    finally:
      worker.close()

  def test_latest(self) -> None:
    """Asked many shots in a row, as a map asks while the aim turns,
    reading now and then, it plays the last, as it is recorded here,
    though none before it would ever end."""
    worker, shots = ShotWorker(), aimed(20)
    try:
      self.assertTrue(roused(worker))
      for k, shot in enumerate(shots[:-1]):
        worker.start(ENDLESS, shot)
        time.sleep(0.016)
        if k % 4 == 3:
          worker.received()
      worker.start(PREVIEWER, shots[-1])
      recording = streamed(worker, NAMES, PREVIEWER.rate)
      self.assertTrue(recording.over)
      self.assertEqual(recording, PREVIEWER.recorded(shots[-1]))
      self.assertNotEqual(recording, PREVIEWER.recorded(shots[-2]))
    finally:
      worker.close()

  def test_unread_starts(self) -> None:
    """Asking never waits for the process, though nothing is read and
    the process is stuck writing what it has: four hundred shots asked
    in a row are each asked at once (the window froze for good here, the
    aim turning with a map shown); the last then streams back whole, as
    it is recorded here."""
    worker, shots = ShotWorker(), aimed(400)
    try:
      self.assertTrue(roused(worker))
      worker.start(FLOOD, shots[0])
      time.sleep(0.5)
      longest = askedInTime(worker, PREVIEWER, shots, 20.0)
      self.assertIsNotNone(longest)
      self.assertLess(longest, AT_ONCE)
      recording = streamed(worker, NAMES, PREVIEWER.rate)
      self.assertTrue(recording.over)
      self.assertEqual(recording, PREVIEWER.recorded(shots[-1]))
    finally:
      worker.close()
    self.assertFalse(worker.running)

  def test_deaf_process(self) -> None:
    """Asking never waits for a process deaf to it either, as one is
    while a kernel compiles: six hundred shots asked in a row of one
    deaf for three seconds are each asked at once; the last streams back
    whole once the process hears again."""
    worker, shots = ShotWorker(), aimed(600)
    try:
      self.assertTrue(roused(worker))
      worker.start(DEAF, shots[0])
      time.sleep(0.2)
      longest = askedInTime(worker, PREVIEWER, shots, 20.0)
      self.assertIsNotNone(longest)
      self.assertLess(longest, AT_ONCE)
      recording = streamed(worker, NAMES, PREVIEWER.rate)
      self.assertTrue(recording.over)
      self.assertEqual(recording, PREVIEWER.recorded(shots[-1]))
    finally:
      worker.close()

  def test_asks_small(self) -> None:
    """What is asked of the process a shot, its number, the recorder and
    the balls, is small, pins flung with it too: written at once, whole,
    to a process that has taken the shot before, whatever the socket."""
    flung = tuple((number, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
                  for number in range(5))
    recorders = (
      Recorder(Motion(), 250.0), KegleRecorder(KegleMotion(), 250.0),
      KegleRecorder(KegleMotion(), 250.0, 50, 60.0, (0, 1, 2, 3, 4),
                    flung))
    for recorder, balls in zip(recorders, (firstBreak(), throughThePins(),
                                           throughThePins())):
      asked = ForkingPickler.dumps((2 ** 40, recorder, tuple(balls)))
      self.assertLess(len(asked), SMALL)

  def test_waited(self) -> None:
    """'waited' waits its time out for a stretch of the shot asked for:
    one of a shot dropped, or the process's word that it took a shot,
    does not end the wait; with nothing coming it gives none, when the
    time is up and no sooner; the process gone, none at once."""
    stale, good = StubRecorder(0.0, 2, False).stretches(
      CaromTable().opening())
    mine, theirs = multiprocessing.Pipe()
    worker = ShotWorker()
    worker.__shot_pipe__ = mine
    worker.__shot_number__ = 2

    def sends() -> None:
      """Sends as a process would: a stretch of shot 1, dropped, its
      word of shot 2 taken, then a stretch of shot 2."""
      time.sleep(0.2)
      theirs.send((1, stale))
      theirs.send((2, None))
      time.sleep(0.4)
      theirs.send((2, good))

    thread = threading.Thread(None, sends)
    thread.start()
    began = time.monotonic()
    try:
      came = worker.waited(5.0)
      took = time.monotonic() - began
      self.assertEqual(came, [good])
      self.assertGreater(took, 0.55)
      self.assertLess(took, 4.0)
      began = time.monotonic()
      self.assertEqual(worker.waited(0.3), [])
      self.assertGreater(time.monotonic() - began, 0.29)
      thread.join()
      theirs.close()
      began = time.monotonic()
      self.assertEqual(worker.waited(5.0), [])
      self.assertLess(time.monotonic() - began, 1.0)
      self.assertEqual(worker.received(), [])
    finally:
      thread.join()
      worker.close()
      theirs.close()

  def test_fails_then_plays(self) -> None:
    """A shot that fails in the process ends it: nothing comes of it and
    it is not running; the next shot asked for is played by a new
    process, whole, as it is recorded here."""
    worker, struck = ShotWorker(), aimed(1)[0]
    try:
      self.assertTrue(roused(worker))
      worker.start(BROKEN, struck)
      self.assertEqual(worker.waited(PATIENCE), [])
      self.assertFalse(worker.running)
      self.assertEqual(worker.received(), [])
      worker.start(PREVIEWER, struck)
      self.assertTrue(worker.running)
      recording = streamed(worker, NAMES, PREVIEWER.rate)
      self.assertTrue(recording.over)
      self.assertEqual(recording, PREVIEWER.recorded(struck))
    finally:
      worker.close()

  def test_refuses_unsendable(self) -> None:
    """A shot that cannot be sent to the process, its recorder holding
    what cannot be pickled, is refused loudly as it is written: asked of
    a process that has taken the shot before, at once, as it is asked
    for; and let go: the next shot asked for is played."""
    worker = ShotWorker()
    try:
      self.assertTrue(roused(worker))
      with self.assertRaises(Exception):
        worker.start(unsendable(), CaromTable().opening())
      self.assertTrue(worker.running)
      self.assertEqual(worker.received(), [])
      self.assertTrue(roused(worker))
    finally:
      worker.close()

  def test_unsendable_kept(self) -> None:
    """A shot that cannot be sent, asked of a process that has not yet
    taken the shot written before it, is kept as any other, nothing
    raised as it is asked for nor while the process stays deaf; it is
    refused as it is written, by the 'waited' that finds the process has
    taken that shot; let go then, the process still there, the next shot
    asked for played."""
    worker, balls = ShotWorker(), CaromTable().opening()
    with tempfile.TemporaryDirectory() as folder:
      gate = os.path.join(folder, 'gate')
      try:
        worker.start(StubRecorder(0.0, 2, False, gate), balls)
        self.assertEqual(len(worker.waited(PATIENCE)), 1)
        #  The process has taken that shot and is deaf till the gate is
        #  there: the next is written to it, and stays not taken.
        worker.start(QUICK, balls)
        worker.start(unsendable(), balls)
        self.assertEqual(worker.received(), [])
        self.assertEqual(worker.waited(0.1), [])
        with open(gate, 'w'):
          pass
        with self.assertRaises(Exception):
          worker.waited(PATIENCE)
        self.assertTrue(worker.running)
        self.assertEqual(worker.received(), [])
        self.assertTrue(roused(worker))
      finally:
        worker.close()

  def test_unsendable_replaced(self) -> None:
    """A shot that cannot be sent, kept and then replaced by a later
    shot before it is written, is let go unwritten and refused nowhere:
    not by the 'start' that replaces it, be the process deaf still or
    have it taken the shot before meanwhile, nor by a 'waited' after;
    the shot asked for last is played, whole."""
    worker, balls = ShotWorker(), CaromTable().opening()
    last = StubRecorder(0.0, 3, False)
    with tempfile.TemporaryDirectory() as folder:
      first, second = [os.path.join(folder, name) for name in 'ab']
      try:
        worker.start(StubRecorder(0.0, 2, False, first), balls)
        self.assertEqual(len(worker.waited(PATIENCE)), 1)
        #  The process is deaf till the first gate is there: the next is
        #  written and stays not taken, the unsendable one is kept, and
        #  replaced by a shot that will wait at the second gate.
        worker.start(QUICK, balls)
        worker.start(unsendable(), balls)
        worker.start(StubRecorder(0.0, 2, False, second), balls)
        self.assertEqual(worker.received(), [])
        with open(first, 'w'):
          pass
        self.assertEqual(len(worker.waited(PATIENCE)), 1)
        #  Deaf again, at the second gate: once more a shot written and
        #  not taken, and an unsendable one kept behind it.
        worker.start(QUICK, balls)
        worker.start(unsendable(), balls)
        with open(second, 'w'):
          pass
        #  The process's word that it took the shot written is waited
        #  for and left unread: the 'start' below is the one to find it.
        self.assertTrue(worker.__shot_pipe__.poll(PATIENCE))
        worker.start(last, balls)
        recording = streamed(worker, NAMES, last.rate)
        self.assertTrue(recording.over)
        self.assertEqual(recording.count(), last.count)
        self.assertTrue(worker.running)
        self.assertEqual(worker.received(), [])
      finally:
        worker.close()

  def test_dropped(self) -> None:
    """A shot let go for none, 'drop', never waits for the process, be
    it deaf for three seconds: nothing of the shot comes back; dropped
    again, or with nothing ever asked, nothing is told; and the same
    process plays the next shot whole, the one dropped, which would never
    end, played no further."""
    worker, struck = ShotWorker(), aimed(1)[0]
    deaf = StubRecorder(3.0, 0, False)
    try:
      worker.drop()
      self.assertFalse(worker.running)
      self.assertTrue(roused(worker))
      process = worker.__shot_process__
      for recorder in (ENDLESS, FLOOD, deaf):
        worker.start(recorder, struck)
        while worker.__shot_asked__ is not None:
          worker.received()
          time.sleep(0.01)
        time.sleep(0.2)
        began = time.monotonic()
        worker.drop()
        self.assertLess(time.monotonic() - began, AT_ONCE)
        told = worker.__shot_sent__
        self.assertEqual(worker.received(), [])
        worker.drop()
        self.assertEqual(worker.__shot_sent__, told)
      self.assertEqual(worker.waited(0.3), [])
      worker.start(PREVIEWER, struck)
      recording = streamed(worker, NAMES, PREVIEWER.rate)
      self.assertTrue(recording.over)
      self.assertEqual(recording, PREVIEWER.recorded(struck))
      self.assertIs(worker.__shot_process__, process)
      #  Let go for none, the process is not playing on: it takes the
      #  word itself, with no other shot asked for after it.
      worker.start(ENDLESS, struck)
      self.assertTrue(worker.waited(PATIENCE))
      worker.drop()
      deadline = time.monotonic() + PATIENCE
      while (worker.__shot_taken__ < worker.__shot_sent__
             and time.monotonic() < deadline):
        self.assertEqual(worker.received(), [])
        time.sleep(0.01)
      self.assertEqual(worker.__shot_taken__, worker.__shot_sent__)
    finally:
      worker.close()

  def test_closes(self) -> None:
    """Closed with a shot of no end under way, nothing read and the
    process stuck writing, the process is gone at once; closed again,
    nothing happens; asked again, a new one plays."""
    worker = ShotWorker()
    try:
      self.assertTrue(roused(worker))
      worker.start(FLOOD, CaromTable().opening())
      time.sleep(0.5)
      process = worker.__shot_process__
      began = time.monotonic()
      worker.close()
      self.assertLess(time.monotonic() - began, 3.0)
      self.assertFalse(process.is_alive())
      self.assertFalse(worker.running)
      self.assertEqual(worker.received(), [])
      self.assertEqual(worker.waited(0.05), [])
      worker.close()
      self.assertTrue(roused(worker))
      self.assertTrue(worker.running)
    finally:
      worker.close()
    self.assertFalse(worker.running)
