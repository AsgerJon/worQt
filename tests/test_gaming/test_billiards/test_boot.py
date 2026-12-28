"""
TestBoot covers how the billiard room is opened, with a stand-in for
the billiards' gui that keeps what is asked of it: 'billiardsShow'
builds the window, has it speak the language last chosen and enters
the room, in that order, before the event loop runs, and returns the
application's exit code; told to, it has the window fill the screen
before the language is set, and calls what it is handed with the
application once the room is open, the loop not yet running; it is
the one place the room is opened: 'python -m worQt.gaming.billiards'
and the Mac pack's entry both come through it, the pack filling the
screen; the module run by 'python -m' loads nothing of Qt until the
room is opened; and 'BILLIARDS_TESTS', the tests 'billiardsTests' runs,
names every test module of the billiards once, those opening windows
last.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import importlib
import os
import sys
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType, SimpleNamespace

from worQt.gaming.billiards import _runs

from . import BilliardsTest
from ._programs import ROOT, packEntry, ranFor

GUI = 'worQt.gaming.billiards.gui'
ENTRY = 'worQt.gaming.billiards.__main__'
SMOKE = 'KEGLEBILLARD_SMOKE'
#  What the stand-in application's event loop ends with, and what the
#  stand-in for 'billiardsShow' returns.
LOOPED = 7
SHOWN = 42


def standIn(log: list) -> ModuleType:
  """A stand-in for the billiards' gui, no Qt in it: its 'BilliardsApp'
  a context whose window keeps what is asked of it in 'log' and whose
  event loop, run as the context is left, ends with 'LOOPED'; its
  'savedLanguage' saying 'xx', its 'savedOpponent' 'yy', its
  'savedRules' 'rr', its 'savedPhysics' 'pp', its 'savedOpening' 'zz'
  and its 'savedBallDesign' 'ww', its 'savedLiveries' 't1' and
  't2'."""
  window = SimpleNamespace()
  window.show = lambda: log.append('show')
  window.showMaximized = lambda: log.append('showMaximized')
  window.setLanguage = lambda code: log.append('setLanguage %s' % code)
  window.setOpponent = lambda level: log.append('setOpponent %s' % level)
  window.setRules = lambda code: log.append('setRules %s' % code)
  window.resumePhysics = lambda code: log.append('resumePhysics %s'
                                                 % code)
  window.setOpening = lambda kind: log.append('setOpening %s' % kind)
  window.setBallDesign = lambda design, game: log.append(
    'setBallDesign %s %s' % (design, game))
  window.setLivery = lambda livery: log.append('setLivery %s' % livery)
  window.enterRoom = lambda: log.append('enterRoom')

  @contextmanager
  def application(*args: str) -> object:
    """The application: its event loop runs as the context is left."""
    app = SimpleNamespace()
    app.window, app.returnCode = window, 1
    yield app
    log.append('loop')
    app.returnCode = LOOPED

  module = ModuleType(GUI)
  module.BilliardsApp = application
  module.savedLanguage = lambda: 'xx'
  module.savedOpponent = lambda: 'yy'
  module.savedRules = lambda: 'rr'
  module.savedPhysics = lambda: 'pp'
  module.savedOpening = lambda: 'zz'
  module.savedBallDesign = lambda game: 'ww'
  module.savedLiveries = lambda: ('t1', 't2')
  return module


class TestBoot(BilliardsTest):
  """Tests for 'billiardsShow' and the entries that come through it."""

  __boot_log__ = None  # what was asked of the stand-ins, in order
  __boot_before__ = None  # the gui, the smoke variable, 'billiardsShow'

  def setUp(self) -> None:
    """Every test has the stand-in gui, its log, and no smoke run asked
    for; what was there is kept, to be put back."""
    self.__boot_log__ = []
    self.__boot_before__ = (sys.modules.get(GUI),
                            os.environ.pop(SMOKE, None),
                            _runs.billiardsShow)
    sys.modules[GUI] = standIn(self.__boot_log__)

  def tearDown(self) -> None:
    """Puts back the gui, the smoke run's variable and 'billiardsShow',
    and forgets the module 'python -m' runs."""
    gui, smoke, show = self.__boot_before__
    _runs.billiardsShow = show
    sys.modules.pop(ENTRY, None)
    sys.modules.pop(GUI, None)
    if gui is not None:
      sys.modules[GUI] = gui
    if smoke is not None:
      os.environ[SMOKE] = smoke

  def _standInShow(self) -> None:
    """Puts a stand-in in 'billiardsShow's place: it keeps what it is
    handed in the log and returns 'SHOWN'."""
    log = self.__boot_log__

    def shown(*args: object) -> int:
      """Keeps what it is handed."""
      log.append(('billiardsShow', *args))
      return SHOWN

    _runs.billiardsShow = shown

  def test_opens(self) -> None:
    """The window is built, speaks the language last chosen, plays
    against the opponent last chosen and enters the room, then the
    event loop runs; its exit code comes back.
    Nothing fills the screen unasked. 'mainBilliards' opens it so."""
    self.assertEqual(_runs.billiardsShow(), LOOPED)
    opening = ['show', 'setLanguage xx', 'setOpponent yy', 'setRules rr',
               'resumePhysics pp', 'setOpening zz', 'setBallDesign ww carom',
                           'setBallDesign ww kegler',
               'setLivery t1', 'setLivery t2', 'enterRoom', 'loop']
    self.assertEqual(self.__boot_log__, opening)
    self.assertEqual(_runs.mainBilliards(), LOOPED)
    self.assertEqual(self.__boot_log__, opening + opening)

  def test_filling(self) -> None:
    """Told to, the window fills the screen once built, before the
    language is set; what is handed over is called with the application
    once the room is open, the loop not yet running."""
    log, handed = self.__boot_log__, []

    def opened(app: object) -> None:
      """Keeps the application and that it was asked."""
      handed.append(app)
      log.append('opened')

    self.assertEqual(_runs.billiardsShow(True, opened), LOOPED)
    self.assertEqual(log, ['show', 'showMaximized', 'setLanguage xx',
                           'setOpponent yy', 'setRules rr',
                           'resumePhysics pp', 'setOpening zz',
                           'setBallDesign ww carom',
                           'setBallDesign ww kegler', 'setLivery t1',
                           'setLivery t2', 'enterRoom', 'opened',
                           'loop'])
    self.assertEqual(len(handed), 1)
    self.assertEqual(handed[0].returnCode, LOOPED)
    log.clear()
    self.assertEqual(_runs.billiardsShow(False, opened), LOOPED)
    self.assertEqual(log, ['show', 'setLanguage xx', 'setOpponent yy',
                           'setRules rr', 'resumePhysics pp',
                           'setOpening zz', 'setBallDesign ww carom',
                           'setBallDesign ww kegler',
                           'setLivery t1', 'setLivery t2', 'enterRoom',
                           'opened', 'loop'])

  def test_entry(self) -> None:
    """'python -m worQt.gaming.billiards' opens the room through
    'billiardsShow', handing it nothing, and returns its exit code."""
    self._standInShow()
    sys.modules.pop(ENTRY, None)
    entry = importlib.import_module(ENTRY)
    self.assertEqual(entry.main(), SHOWN)
    self.assertEqual(self.__boot_log__, [('billiardsShow',)])

  def test_pack(self) -> None:
    """The Mac pack opens the room through 'billiardsShow' too, its
    window filling the screen, and returns its exit code."""
    self._standInShow()
    self.assertEqual(packEntry().main(), SHOWN)
    self.assertEqual(self.__boot_log__, [('billiardsShow', True)])

  def test_entry_light(self) -> None:
    """Loading the module 'python -m' runs loads nothing of Qt: the room
    alone asks for it, as it is opened."""
    code = ('import sys, %s; print(sorted(name for name in sys.modules '
            'if name.startswith("PySide6")))' % ENTRY)
    env = dict(os.environ)
    env['PYTHONPATH'] = str(ROOT / 'src')
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    status, said = ranFor([sys.executable, '-c', code], str(ROOT), env,
                          60.0)
    self.assertEqual(status, 0, said)
    self.assertEqual(said.strip(), '[]')

  def test_tests_listed(self) -> None:
    """'BILLIARDS_TESTS' names every test module of the billiards, the
    'test*' and 'run*' modules beside this one, each once and no other,
    those that open windows, 'run*', after all the others."""
    package = __name__.rpartition('.')[0]
    there = sorted('%s.%s' % (package, path.stem)
                   for path in Path(__file__).parent.glob('*.py')
                   if path.stem.startswith(('test', 'run')))
    listed = list(_runs.BILLIARDS_TESTS)
    self.assertEqual(sorted(listed), there)
    windows = [name.rpartition('.')[2].startswith('run')
               for name in listed]
    self.assertEqual(windows, sorted(windows))
    self.assertIn(True, windows)
