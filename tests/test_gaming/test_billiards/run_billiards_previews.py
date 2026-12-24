"""
RunBilliardsPreviews covers the shots 'BilliardsWindow' has its
previewers play while the player aims with a map shown: the aim turned
before every frame, seconds on end, the frames go on, each asking the
previewers for the shot anew and none ever waiting for them (the window
froze for good here); once the aim stops, the map is handed the shot
last aimed, as the engine plays it. At the three-cushion table and at
keglebillard's.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import tempfile
import threading
import time
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QSettings

from worQt.gaming.billiards.gui import BilliardsWindow

from . import BilliardsWidgetTest

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from typing import Callable

#  The names the window keeps its settings under.
SETTINGS = ('worQt', 'billiards')
#  The frames the aim is turned through, one after the other: the window
#  froze within a hundred of them.
FRAMES = 200
#  How long a frame may take, in seconds, a busy machine allowed for;
#  and how long before one is taken for stuck, and ended.
SLOW = 1.0
STUCK = 6.0


class RunBilliardsPreviews(BilliardsWidgetTest):
  """Tests for the previews of 'BilliardsWindow'."""

  __time_out__ = 180.0

  #  The windows a test opened ('openWindow'): 'tearDown' closes those
  #  it left showing.
  __opened_windows__ = ()
  #  When the frame under way began, 'None' between frames; the longest
  #  a frame took; and what ends the threads watching the frames.
  __frame_began__ = None
  __longest_frame__ = 0.0
  __watch_over__ = None

  def setUp(self) -> None:
    """The 'setUp' method keeps the window's settings in a folder of
    the test's own, the usual one put back after it, so that no test
    here reads or writes the user's."""
    super().setUp()
    native, user = QSettings.Format.NativeFormat, QSettings.Scope.UserScope
    usual = Path(QSettings(*SETTINGS).fileName()).parent.parent
    folder = tempfile.TemporaryDirectory()
    self.addCleanup(folder.cleanup)
    self.addCleanup(QSettings.setPath, native, user, str(usual))
    QSettings.setPath(native, user, folder.name)
    kept = Path(QSettings(*SETTINGS).fileName())
    self.assertIn(Path(folder.name), kept.parents)
    self.__watch_over__ = threading.Event()
    self.__longest_frame__ = 0.0

  def tearDown(self) -> None:
    """The 'tearDown' method ends the threads watching the frames and
    closes the windows the test opened and left showing, a failed
    test's, which never came to close its own, so that their workers
    and sounds end with them: before the base disposes of the windows,
    after which none may be touched."""
    self.__watch_over__.set()
    opened, self.__opened_windows__ = self.__opened_windows__, ()
    try:
      for window in opened:
        if window.isVisible():
          window.close()
    finally:
      super().tearDown()

  def openWindow(self) -> BilliardsWindow:
    """The window, shown live, its scene loaded, its frames stopped: the
    test runs them by hand ('frame'), watched."""
    window = BilliardsWindow()
    self.__opened_windows__ = (*self.__opened_windows__, window)
    self.showLive(window)
    view = window.view
    self.assertTrue(self.waitUntil(lambda: view.loaded, 10000))
    window.frameTimer.stop()
    workers = (window.worker, *window.previewers())
    watcher = threading.Thread(None, self.watch, None, (workers,))
    watcher.daemon = True
    watcher.start()
    return window

  def watch(self, workers: tuple) -> None:
    """Ends a frame stuck 'STUCK' seconds, until the test is over, by
    killing the processes of 'workers', the window's: a frame waiting
    for one of them then goes on, and the test fails for a slow frame
    instead of hanging. Run in a thread of its own."""
    while not self.__watch_over__.wait(0.25):
      began = self.__frame_began__
      if began is None or time.monotonic() - began < STUCK:
        continue
      for worker in workers:
        process = worker.__shot_process__
        if process is not None:
          process.kill()

  def frame(self, window: BilliardsWindow) -> None:
    """Runs one frame of 'window' by hand, timed, and lets a hundredth
    of a second pass."""
    self.__frame_began__ = time.monotonic()
    window.tick()
    took = time.monotonic() - self.__frame_began__
    self.__frame_began__ = None
    self.__longest_frame__ = max(self.__longest_frame__, took)
    self.wait(10)

  def framesUntil(self, window: BilliardsWindow, met: Callable[[], bool],
                  seconds: float) -> bool:
    """Runs frames of 'window' until 'met' holds, 'seconds' at most, and
    tells whether it came to hold."""
    deadline = time.monotonic() + seconds
    while not met() and time.monotonic() < deadline:
      self.frame(window)
    return True if met() else False

  def aimTurned(self, window: BilliardsWindow) -> None:
    """Holds 'window', its side map shown, to its frames going on while
    the aim turns before each of them, each asking the previewers for
    the shot anew, and to the map having the shot last aimed as the
    engine plays it once the aim stops."""
    unfolded = window.unfoldedMap
    window.toggleUnfolded()
    self.assertTrue(window.unfolded)
    self.assertTrue(self.framesUntil(
      window, lambda: unfolded.engineWay() is not None, 20.0))
    asked = 0
    for _ in range(FRAMES):
      window.turnAim(1.0, 0.0)
      key = window.__preview_key__
      self.frame(window)
      asked += 0 if window.__preview_key__ == key else 1
    self.assertLess(self.__longest_frame__, SLOW)
    self.assertGreater(asked, FRAMES - 10)
    for previewer in window.previewers():
      self.assertTrue(previewer.running)
    self.assertIsNone(unfolded.engineWay())
    self.assertTrue(self.framesUntil(
      window, lambda: unfolded.engineWay() is not None, 20.0))
    self.assertEqual(unfolded.shotKey(), window.__preview_key__)
    self.assertTrue(self.framesUntil(
      window, lambda: len(unfolded.runs()) == 3, 20.0))
    self.assertLess(self.__longest_frame__, SLOW)

  def run_turning_aim(self) -> None:
    """At the three-cushion table, the side map shown, the aim turned
    before every frame: the frames go on, and the shot where the aim
    stops is played and shown on the map."""
    window = self.openWindow()
    self.aimTurned(window)
    window.close()

  def run_turning_aim_kegler(self) -> None:
    """At keglebillard's table likewise, its shots, pins and all, the
    larger."""
    window = self.openWindow()
    window.showKegler()
    self.assertTrue(window.isKegler())
    self.aimTurned(window)
    window.close()
