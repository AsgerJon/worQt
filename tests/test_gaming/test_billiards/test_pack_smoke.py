"""
TestPackSmoke covers the smoke run of the Mac pack's entry script, as
far as it goes off a Mac: the script run whole in a program of its own,
no window on the desktop ('offscreen', where the scene loads and takes
what it is told but draws nothing), its settings in a folder of its
own and its cached files in one the class's programs share, not the
user's. A pack that is well says every proof it names, in order, the
shot it struck played by its worker among them, saves its picture, says
'[smoke] passed' last and ends with nought, and what it said passes the
'Try it' step of both workflows; one whose scene is not there says so,
tries nothing more, ends with one, and fails both steps; one where a
step of the run raises tells the traceback, closes its window all the
same and ends with one; one that cannot start the process playing its
shots plays its shot itself, as the game does, and the run says so,
ends with one and fails both steps; and one whose window is closed
before it was tried has proven nothing: it does not say it passed, and
ends with one.

Each test runs one program at most, each program is given 'PATIENCE'
at most, and the class's deadline holds them all: a pack hanging in
every one of them still leaves each test to tell of it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from . import BilliardsTest
from ._programs import OVERRUN, PACK, ROOT, WORKFLOWS, gated, packEntry
from ._programs import ranFor, stepOf

#  The program run: what breaks the pack is done first, then the entry
#  script is run as the program it is. ('ranFor' sees to it that
#  neither it nor a process it spawns dumps core, whatever happens to
#  them: no crash notice comes up on a desktop.)
PROGRAM = '''import runpy, sys
%s
sys.argv = ['keglebillard']
runpy.run_path(%r, None, '__main__')
'''
#  A pack whose scene did not come along.
NO_SCENE = '''from pathlib import Path
from worQt.gaming.billiards.gui import TableView
TableView.__scene_file__ = Path('/nowhere/carom.qml')
'''
#  A pack where sitting down to a game raises.
NO_CHAIR = '''from worQt.gaming.billiards.gui import BilliardsWindow
def sitDown(self, kind, mode):
  raise RuntimeError('no chair at the %s table' % kind)
BilliardsWindow.sitDown = sitDown
'''
#  A pack that cannot start the process that plays its shots.
NO_WORKER = '''from worQt.gaming.billiards import ShotWorker
def warm(self):
  raise OSError('no process to be had')
ShotWorker.warm = warm
'''
#  A pack whose window closes, as if by its player, before it is tried.
SHUT_EARLY = '''from PySide6.QtCore import QTimer
from worQt.gaming.billiards.gui import BilliardsWindow
enterRoom = BilliardsWindow.enterRoom
def enteredAndLeft(self):
  enterRoom(self)
  QTimer.singleShot(300, self.close)
BilliardsWindow.enterRoom = enteredAndLeft
'''
#  How long a smoke run may take here, in seconds: one takes 15 to 30,
#  a dozen more if its kernels changed and are compiled first.
PATIENCE = 120.0
PNG = b'\x89PNG\r\n\x1a\n'


def kernelCache() -> str:
  """Returns the folder Warp keeps its compiled kernels under here,
  whatever its version, as it says once started: named to a program
  ('WARP_CACHE_PATH'), the program finds the kernels this machine has
  compiled already though its other cached files are kept apart."""
  import warp as wp

  wp.config.log_level = wp.LOG_WARNING
  wp.init()
  return str(Path(wp.config.kernel_cache_dir).parent)


def smoked(breaking: str, seconds: str, cache: str,
           kernels: str) -> tuple[int, str, bytes]:
  """Runs the pack's entry script in smoke mode, 'breaking' done first,
  the room open 'seconds' before it is tried, its cached files kept in
  the folder 'cache' but for Warp's kernels, in 'kernels', and returns
  its exit status, all it wrote and the bytes of the picture it saved,
  none if it saved none."""
  with tempfile.TemporaryDirectory() as folder:
    shot = Path(folder) / 'smoke.png'
    env = dict(os.environ)
    env['QT_QPA_PLATFORM'] = 'offscreen'
    env['XDG_CONFIG_HOME'] = str(Path(folder) / 'config')
    env['XDG_CACHE_HOME'] = cache
    env['WARP_CACHE_PATH'] = kernels
    env['PYTHONPATH'] = str(ROOT / 'src')
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    env['KEGLEBILLARD_SMOKE'] = seconds
    env['KEGLEBILLARD_SHOT'] = str(shot)
    program = PROGRAM % (breaking, str(PACK))
    status, said = ranFor([sys.executable, '-c', program], str(ROOT), env,
                          PATIENCE)
    picture = shot.read_bytes() if shot.is_file() else b''
  return status, said, picture


def smokeLines(said: str) -> list[str]:
  """The lines of 'said' that the smoke run itself says, each from its
  '[smoke] ' on, as the workflows look for them: another of the app's
  processes may have left words of its own before one, on its line."""
  return [line[line.index('[smoke] '):] for line in said.splitlines()
          if '[smoke] ' in line]


class TestPackSmoke(BilliardsTest):
  """Tests for the smoke run of the Mac pack's entry script."""

  __time_out__ = 750.0
  __smoke_cache__ = None  # the folder its programs keep cached files in
  __smoke_kernels__ = None  # the folder Warp keeps kernels under here

  @classmethod
  def setUpClass(cls) -> None:
    """The class's programs share a folder of their own for what they
    cache, there while the class runs, and Warp's kernels as this
    machine has them."""
    super().setUpClass()
    cls.__smoke_cache__ = tempfile.TemporaryDirectory()
    cls.__smoke_kernels__ = kernelCache()

  @classmethod
  def tearDownClass(cls) -> None:
    """Takes the programs' cache folder away again."""
    cls.__smoke_cache__.cleanup()
    super().tearDownClass()

  def _smoked(self, breaking: str, seconds: str) -> tuple[int, str, bytes]:
    """Runs the pack in smoke mode ('smoked') on the class's folders."""
    return smoked(breaking, seconds, self.__smoke_cache__.name,
                  self.__smoke_kernels__)

  def test_patience(self) -> None:
    """The class's deadline holds a program for each of its tests, each
    given all of 'PATIENCE': a pack that hangs in every one of them is
    told of by each test, not cut short by the harness."""
    tests = [name for name in dir(type(self)) if name.startswith('test_')]
    self.assertIn('test_passes', tests)
    self.assertLess(len(tests) * PATIENCE, type(self).__time_out__)

  def test_passes(self) -> None:
    """A pack that is well says every proof, in order, saves its
    picture, says it passed last and ends with nought; both workflows
    pass what it said; and what it caches it keeps in the folder it
    was given."""
    status, said, picture = self._smoked('', '2')
    self.assertEqual(status, 0, said)
    lines = smokeLines(said)
    proofs = packEntry().PROOFS
    self.assertEqual(len(lines), len(proofs), said)
    for line, proof in zip(lines, proofs):
      self.assertTrue(line.startswith('[smoke] %s' % proof), line)
    self.assertIn('[smoke] shot ok', lines)
    self.assertEqual(lines[-1], '[smoke] passed')
    self.assertNotIn('Traceback', said)
    self.assertTrue(picture.startswith(PNG))
    for workflow in WORKFLOWS:
      gate, told = gated(stepOf(workflow, 'Try it'), said.splitlines(),
                         'exit 0')
      self.assertEqual(gate, 0, told)
    cached = [path for path in Path(self.__smoke_cache__.name).rglob('*')
              if path.is_file()]
    self.assertTrue(cached)

  def test_scene_missing(self) -> None:
    """A pack whose scene is not there says so, tries nothing more,
    ends with one, and fails both workflows' steps: the picture is
    saved all the same, to be looked at."""
    status, said, picture = self._smoked(NO_SCENE, '1')
    self.assertEqual(status, 1, said)
    lines = smokeLines(said)
    self.assertTrue(lines[1].startswith("[smoke] FAILED 'scene ok': "),
                    said)
    self.assertIn('/nowhere/carom.qml', lines[1])
    self.assertEqual(lines[2], '[smoke] picture saved')
    self.assertTrue(lines[3].startswith('[smoke] FAILED: '), said)
    for proof in ('scene ok', 'the room is open', 'languages ok',
                  'kegler ok', 'shot ok'):
      self.assertIn(proof, lines[3])
    self.assertEqual(len(lines), 4, said)
    self.assertTrue(picture.startswith(PNG))
    for workflow in WORKFLOWS:
      gate, told = gated(stepOf(workflow, 'Try it'), said.splitlines(),
                         'exit %d' % status)
      self.assertNotEqual(gate, 0, told)
      self.assertIn("never said '[smoke] scene ok'", told)

  def test_step_raises(self) -> None:
    """A pack where a step of the run raises tells the traceback and
    that it failed, closes its window all the same, not left hanging,
    and ends with one."""
    status, said, _ = self._smoked(NO_CHAIR, '1')
    self.assertNotEqual(status, OVERRUN, said)
    self.assertEqual(status, 1, said)
    self.assertIn('RuntimeError: no chair at the kegler table', said)
    self.assertIn('Traceback', said)
    lines = smokeLines(said)
    self.assertIn('[smoke] languages ok', lines)
    self.assertNotIn('[smoke] kegler ok', lines)
    self.assertNotIn('[smoke] passed', lines)
    self.assertTrue(lines[-1].startswith('[smoke] FAILED: '), said)

  def test_no_worker(self) -> None:
    """A pack that cannot start the process playing its shots plays the
    shot itself, as the game does, nothing raised; the run holds all
    that comes before, tells that the shot was not the worker's, does
    not say it passed and ends with one; both workflows' steps fail,
    naming the shot."""
    status, said, _ = self._smoked(NO_WORKER, '1')
    self.assertEqual(status, 1, said)
    self.assertNotIn('Traceback', said)
    lines = smokeLines(said)
    self.assertIn('[smoke] kegler ok', lines)
    self.assertTrue(lines[-2].startswith("[smoke] FAILED 'shot ok': "),
                    said)
    self.assertIn('worker', lines[-2])
    self.assertNotIn('[smoke] passed', lines)
    self.assertTrue(lines[-1].startswith('[smoke] FAILED: '), said)
    self.assertIn('shot ok', lines[-1])
    for workflow in WORKFLOWS:
      gate, told = gated(stepOf(workflow, 'Try it'), said.splitlines(),
                         'exit %d' % status)
      self.assertNotEqual(gate, 0, told)
      self.assertIn("never said '[smoke] shot ok'", told)

  def test_shut_early(self) -> None:
    """A pack whose window is closed before it was tried has proven
    nothing of the room: it names every proof never tried, does not say
    it passed, and ends with one, though its window closed with
    nought."""
    status, said, picture = self._smoked(SHUT_EARLY, '30')
    self.assertEqual(status, 1, said)
    lines = smokeLines(said)
    self.assertEqual(len(lines), 2, said)
    self.assertTrue(lines[1].startswith('[smoke] FAILED: '), said)
    for proof in packEntry().ROOM_PROOFS:
      self.assertIn(proof, lines[1])
    self.assertEqual(picture, b'')
