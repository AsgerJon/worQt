"""
TestPack covers how the Mac pack's two workflows hold the app they
build to its smoke run, their 'Try it' steps run here by bash as GitHub
runs them, the app a stand-in saying what it is told to: the two steps
are the same but for how long they wait; the app is asked for a smoke
run and a picture; an app saying every proof the entry script names
('PROOFS') and ending with nought passes; one leaving any single proof
out fails, and the step says which; one with a traceback in what it
said fails; one ending with anything but nought fails, crashed or
killed by the alarm for hanging alike; and the notes of both releases
name the keys every language walks by and where the language is
changed.

It also covers what the smoke run's proofs are worth, the entry
script's fault finders asked of stand-in windows, no Qt in them (all
but the picture's, which is Qt's to save): each finds every fault it
names, one fault for one thing amiss, and nothing in a window that is
well, so none can be emptied unseen; the shot's steps strike it at a
table sat down to, wait for its worker no longer than they say, and
stand up again whatever came of it; the kernels it compiles are all
there are in the billiards, so no engine the menu offers goes unproven;
the run itself ('rehearsal') asks
every finder of its window, where and when it says it does, and keeps
what each finds under the proof it belongs to, so no proof is said for
nothing, and tries nothing more of a scene that is not in whole; and a
line the run says is written whole, so no other process's words part
it from its end.

And it covers the runner of all the programs these tests try
('ranFor'): a program it runs, with what that started, is gone once
whoever runs it is killed, as the harness kills a class running over
its deadline; and no program it runs, nor any that one starts, dumps
core.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import contextlib
import io
import os
import re
import resource
import signal
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING

from worQt.gaming.billiards import Phrasebook, Touch
from worQt.gaming.billiards._phrases import CONTROLS

from . import BilliardsTest, _programs
from ._programs import ROOT, WORKFLOWS, gated, outlasting, packEntry
from ._programs import ranFor, stepOf

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Iterator

TRY = 'Try it'
ALARM = re.compile(r'alarm (\d+);')
#  A stand-in for a test class's child, run as a program told where
#  '_programs.py' is and a file to tell in: through 'ranFor' it runs a
#  shell that starts a sleeper of its own, tells both their process ids
#  in the file and waits; once they are told it kills its own process
#  group, as the harness kills a class running over its deadline.
RUNNER = '''import importlib.util, os, signal, sys, threading, time
spec = importlib.util.spec_from_file_location('programs', sys.argv[1])
programs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(programs)
told = sys.argv[2]
def killedOnceTold():
  while not os.path.exists(told):
    time.sleep(0.01)
  os.killpg(os.getpgrp(), signal.SIGKILL)
threading.Thread(None, killedOnceTold).start()
shell = 'sleep 97 & echo $$ $! > "$0.part"; mv "$0.part" "$0"; wait'
programs.ranFor(['/bin/sh', '-c', shell, told], '/', dict(os.environ),
                60.0)
'''
#  A program telling its own soft limit on core files and that of a
#  process it spawns as the room spawns its workers and its sounds
#  ('spawn': started anew, by exec).
SPAWNER = '''import multiprocessing, resource
def told(pipe):
  pipe.send(resource.getrlimit(resource.RLIMIT_CORE)[0])
if __name__ == '__main__':
  context = multiprocessing.get_context('spawn')
  mine, theirs = context.Pipe()
  process = context.Process(None, told, 'spawned', (theirs,))
  process.start()
  print(resource.getrlimit(resource.RLIMIT_CORE)[0], mine.recv())
  process.join()
'''
#  A window sat down to a game of keglebillard, as 'standIn' takes it.
SAT = {'walking': False, 'sceneWalking': False, 'kegler': True,
       'mode': 'game', 'sceneKegler': True}
#  The touch the smoke run's shot must log: its ball on a cushion.
CUSHION = ((0.9, Touch('cushion', 'red', 'head')),)
#  What 'standIn' is, nothing odd said of it: a window walking the room,
#  speaking the language it is told. And what 'shotStandIn' is: a shot
#  struck when asked for and played out by a worker that runs.
WALKED = {'walking': True, 'sceneWalking': True, 'kegler': False,
          'mode': 'sandbox', 'sceneKegler': False, 'speaks': None,
          'aims': None, 'says': None, 'walks': None, 'dots': (0, 5, 0)}
STRUCK = {'struck': True, 'worker': True, 'answers': 3, 'over': True,
          'touches': CUSHION, 'shown': False, 'kept': True}
#  What 'runStandIn' is besides: sitting down and standing up when
#  asked, its scene with no problems.
WHOLE = {'sits': True, 'stands': True, 'problems': ()}


def proofs() -> list[str]:
  """The lines a smoke run that went well says, as the pack's entry
  script names them."""
  return ['[smoke] %s' % proof for proof in packEntry().PROOFS]


def notesOf(workflow: Path) -> str:
  """The notes 'workflow' gives its release, as one line of words."""
  text = workflow.read_text('utf-8')
  return ' '.join(text[text.index('          body: |'):].split())


def standIn(odd: dict) -> SimpleNamespace:
  """A stand-in for the room's window, no Qt in it, well in all the
  pack's fault finders ask of a room, but for what 'odd' says: it walks
  the room ('walking'), its scene too ('sceneWalking'), at no kegler
  table ('kegler', 'sceneKegler'), in the sandbox ('mode'); told a
  language (kept in its 'told') it speaks it, aims and walks by its
  keys and its scene says its words, unless it 'speaks' another, 'aims'
  by other keys, its scene 'says' other words or 'walks' by other keys;
  its free table's board has the 'dots' of a line. All of it is asked
  of its 'state' each time, but 'walking', which is the window's own:
  who changes them has the window sit down or stand up."""
  state = dict(WALKED)
  unknown = sorted(set(odd) - set(state))
  if unknown:
    raise KeyError('a stand-in window has no %s' % ', '.join(unknown))
  state.update(odd)
  window, view = SimpleNamespace(), SimpleNamespace()
  window.view, window.told, window.state = view, ['en'], state
  window.walking = state['walking']

  def book() -> Phrasebook:
    """The book of the language last told."""
    return Phrasebook(window.told[-1])

  def sceneValue(name: str) -> object:
    """What the scene has of 'name'."""
    look = book().said('room.look', *book().controls())
    values = {'walking': state['sceneWalking'],
              'kegler': state['sceneKegler'],
              'words': {'room.look': state['says'] or look},
              'walkKeys': state['walks'] or [87, 65, 83, 68]}
    return values[name]

  window.setLanguage = window.told.append
  window.language = lambda: state['speaks'] or window.told[-1]
  window.aimKeys = lambda: state['aims'] or book().controls()
  window.boards = lambda: ({}, {'dots': state['dots']})
  window.isKegler = lambda: state['kegler']
  window.mode = lambda: state['mode']
  view.sceneValue = sceneValue
  view.walkKeys = lambda: [87, 65, 83, 68]
  return window


def shotStandIn(odd: dict) -> SimpleNamespace:
  """A stand-in for the room's window as the smoke run's shot asks of
  it, no Qt in it, keeping all that is asked in its 'log', well but for
  what 'odd' says: a shot is 'struck' when it is asked for; its worker
  runs ('worker') and has the shot played out ('over') 'answers' steps
  on, the 'touches' it logged with it; and the shot is then shown no
  longer, unless it is 'shown' still."""
  state = dict(STRUCK)
  unknown = sorted(set(odd) - set(state))
  if unknown:
    raise KeyError('a stand-in window has no %s' % ', '.join(unknown))
  state.update(odd)
  window, panel = SimpleNamespace(), SimpleNamespace()
  window.log, window.playing, window.panel = [], False, panel
  panel.powerSlider = SimpleNamespace()
  panel.powerSlider.quantity = 3.0
  window.worker = SimpleNamespace()
  window.worker.running = state['worker']
  shot = SimpleNamespace()
  shot.over, shot.touches, shot.struck = False, (), False

  def shoot(aimX: float, aimY: float) -> None:
    """Strikes, if it is to; the power as it then stands is kept."""
    window.log.append(('shoot', aimX, aimY, panel.powerSlider.quantity))
    shot.struck = window.playing = state['struck']

  def advance(seconds: float) -> None:
    """A step on: the worker's answer comes when it is due."""
    window.log.append('advance')
    state['answers'] -= 1
    if window.playing and state['answers'] <= 0:
      shot.over, shot.touches = state['over'], state['touches']
      window.playing = state['shown']

  def recording() -> SimpleNamespace | None:
    """The shot struck, if one was and it is kept."""
    return shot if shot.struck and state['kept'] else None

  window.sitDown = lambda kind, mode: window.log.append((kind, mode))
  window.standUp = lambda: window.log.append('standUp')
  window.shoot, window.advance = shoot, advance
  window.recording = recording
  return window


def runStandIn(odd: dict) -> SimpleNamespace:
  """A stand-in for the room's window as the whole smoke run asks of
  it, no Qt in it: 'standIn' and 'shotStandIn' in one, its scene in
  whole ('loaded', a root object, no problems), 'odd' said in the words
  of either. It walks the room as 'standIn' has it until it is asked to
  sit down, sits then at the table and in the mode asked, and walks as
  before once asked to stand up; unless, in words of its own ('WHOLE'),
  it never 'sits', never 'stands', or its scene has 'problems'. Its
  'log' keeps, in order, all it was asked to do: each language told
  ('told' and the language), each sitting down (the table, the mode),
  each 'standUp', and the shot's askings."""
  state = dict(WHOLE)
  unknown = sorted(set(odd) - set(WALKED) - set(STRUCK) - set(state))
  if unknown:
    raise KeyError('a stand-in window has no %s' % ', '.join(unknown))
  state.update({key: odd[key] for key in odd if key in WHOLE})
  room = standIn({key: odd[key] for key in odd if key in WALKED})
  window = shotStandIn({key: odd[key] for key in odd if key in STRUCK})
  stood, view = dict(room.state), room.view
  view.loaded, view.problems = True, list(state['problems'])
  view.rootObject = lambda: view

  def setLanguage(code: str) -> None:
    """Speaks the language 'code', as far as 'standIn' does."""
    window.log.append(('told', code))
    room.setLanguage(code)

  def sitDown(kind: str, mode: str) -> None:
    """Sits down at the 'kind' table in 'mode', if it sits at all."""
    window.log.append((kind, mode))
    if state['sits']:
      kegler = kind == 'kegler'
      room.state.update({**SAT, 'kegler': kegler, 'sceneKegler': kegler,
                         'mode': mode})
      window.walking = False

  def standUp() -> None:
    """Stands up, walking as before it sat, if it stands at all."""
    window.log.append('standUp')
    if state['stands']:
      room.state.update(stood)
      window.walking = stood['walking']

  for name in ('view', 'told', 'walking', 'language', 'aimKeys',
               'boards', 'isKegler', 'mode'):
    setattr(window, name, getattr(room, name))
  window.setLanguage = setLanguage
  window.sitDown, window.standUp = sitDown, standUp
  return window


def stepsOf(steps: Iterator[None]) -> tuple[int, list[str]]:
  """Takes 'steps', a part of the smoke run, to their end and returns
  how many they were and what they return."""
  count = 0
  while True:
    try:
      next(steps)
    except StopIteration as done:
      return count, done.value
    count += 1


def rehearsed(window: SimpleNamespace,
              late: int) -> tuple[int, dict[str, list[str]], list[str]]:
  """Takes 'window' through the entry's whole smoke run ('rehearsal'),
  no picture asked for, its scene coming in 'late' steps on (at once:
  nought; never: less). Returns how many steps the run took, what it
  kept of each proof, and the lines it said."""
  verdict, said = {}, io.StringIO()
  window.view.loaded = late == 0
  shot = os.environ.pop('KEGLEBILLARD_SHOT', None)
  count = 0
  try:
    with contextlib.redirect_stdout(said):
      for _ in packEntry().rehearsal(window, verdict):
        count += 1
        if count == late:
          window.view.loaded = True
  finally:
    if shot is not None:
      os.environ['KEGLEBILLARD_SHOT'] = shot
  return count, verdict, said.getvalue().splitlines()


class TestPack(BilliardsTest):
  """Tests for the 'Try it' step of the Mac pack's workflows, for the
  fault finders of the pack's smoke run, the run's use of them, and for
  the tests' runner of programs."""

  __time_out__ = 120.0

  def test_alike(self) -> None:
    """The two workflows try the app the same way; only how long the
    alarm waits may differ, and it does wait."""
    scripts = [stepOf(workflow, TRY) for workflow in WORKFLOWS]
    for script in scripts:
      self.assertEqual(len(ALARM.findall(script)), 1)
      self.assertGreater(int(ALARM.search(script).group(1)), 60)
    first, second = (ALARM.sub('alarm N;', script) for script in scripts)
    self.assertEqual(first, second)

  def test_passes(self) -> None:
    """An app saying every proof and ending with nought passes; it was
    asked for a smoke run of some seconds and a picture."""
    for workflow in WORKFLOWS:
      status, said = gated(stepOf(workflow, TRY), proofs(), 'exit 0')
      self.assertEqual(status, 0, said)
      asked = re.search(r'^asked (\d+) (\S+)$', said, re.MULTILINE)
      self.assertIsNotNone(asked, said)
      self.assertGreater(int(asked.group(1)), 0)
      self.assertTrue(asked.group(2).endswith('/smoke.png'))

  def test_every_proof(self) -> None:
    """An app leaving any one proof out fails, though it ends with
    nought, and the step names the proof."""
    for workflow in WORKFLOWS:
      script = stepOf(workflow, TRY)
      for proof in proofs():
        rest = [line for line in proofs() if line != proof]
        status, said = gated(script, rest, 'exit 0')
        self.assertNotEqual(status, 0, '%s passed without %s:\n%s' % (
          workflow.name, proof, said))
        self.assertIn("never said '%s'" % proof, said)

  def test_traceback(self) -> None:
    """An app with a traceback in what it said fails, every proof said
    and ended with nought though it be."""
    raised = ['Traceback (most recent call last):', '  File "x.py"',
              'RuntimeError: no']
    for workflow in WORKFLOWS:
      status, said = gated(stepOf(workflow, TRY), raised + proofs(),
                           'exit 0')
      self.assertNotEqual(status, 0, said)

  def test_ending(self) -> None:
    """An app ending with anything but nought fails, every proof said
    though it be: ending with three, or crashed."""
    for workflow in WORKFLOWS:
      script = stepOf(workflow, TRY)
      for ending in ('exit 3', 'kill -SEGV $$'):
        status, said = gated(script, proofs(), ending)
        self.assertNotEqual(status, 0, '%s passed an app that did %r:\n%s'
                            % (workflow.name, ending, said))

  def test_alarm(self) -> None:
    """An app that hangs is killed by the alarm and fails, every proof
    said though it be (the alarm set to two seconds here)."""
    for workflow in WORKFLOWS:
      script = ALARM.sub('alarm 2;', stepOf(workflow, TRY))
      status, said = gated(script, proofs(), 'exec sleep 20')
      self.assertNotEqual(status, 0, said)
      self.assertIn('[smoke] passed', said)

  def test_notes(self) -> None:
    """The notes of both releases name the keys every language walks
    by, W A S D and the Z Q S D of French and Flemish, and the menu the
    language is changed in."""
    for workflow in WORKFLOWS:
      notes = notesOf(workflow)
      for keys in sorted(set(CONTROLS.values())):
        self.assertIn(' '.join(keys), notes, workflow.name)
      self.assertIn('Language menu', notes, workflow.name)

  def test_told_whole(self) -> None:
    """A line of the smoke run is written whole, its end with it, and
    at once: what the app's other processes write to the same place
    cannot come between a line and its end, as it did where nothing is
    buffered (the harness's children), nor does a line wait in a
    buffer."""
    written = []
    out = SimpleNamespace()
    out.write = written.append
    out.flush = lambda: written.append(None)
    before, sys.stdout = sys.stdout, out
    try:
      packEntry().told('scene ok')
    finally:
      sys.stdout = before
    self.assertEqual(written, ['[smoke] scene ok\n', None])

  def test_every_kernel(self) -> None:
    """The run loads every module of the billiards that has a Warp
    kernel, each once, on the processor, and reads the data file of the
    stepped table: an engine left out would only be missed by whoever
    chooses it on his Mac."""
    import warp

    from worQt.gaming.billiards import _runs, _stepped_motion
    folder = Path(_runs.__file__).parent
    there = sorted(str(path) for path in folder.rglob('*.py')
                   if '\n@wp.kernel' in path.read_text('utf-8'))
    self.assertGreater(len(there), 2)
    loaded, read = [], []
    before = warp.load_module, _stepped_motion.steppedData

    def noted(path: object) -> object:
      """Notes that a data file is read, and reads it."""
      read.append(path)
      return before[1](path)

    warp.load_module = lambda module, device: loaded.append(
      (module.__file__, device))
    _stepped_motion.steppedData = noted
    try:
      packEntry().kernelsReady()
    finally:
      warp.load_module, _stepped_motion.steppedData = before
    self.assertEqual(sorted(loaded), [(path, 'cpu') for path in there])
    self.assertEqual(read, [None])

  def test_scene_faults(self) -> None:
    """A scene loaded, with its root object and no problems met, has no
    fault; each thing amiss is one fault of its own: a problem met
    loading, each as it is told, the root object missing, the scene not
    loaded. A scene with all of it amiss has them all."""
    found = packEntry().sceneFaults
    self.assertEqual(found(runStandIn({})), [])
    problems = ['Room.qml:3 is no type', 'Ball.qml is not there']
    self.assertEqual(found(runStandIn({'problems': problems})), problems)
    rootless, unloaded = runStandIn({}), runStandIn({})
    rootless.view.rootObject = lambda: None
    unloaded.view.loaded = False
    faults = found(rootless) + found(unloaded)
    self.assertEqual(len(faults), 2)
    self.assertEqual(len(set(problems + faults)), 4)
    window = runStandIn({'problems': problems})
    window.view.loaded = False
    window.view.rootObject = lambda: None
    self.assertEqual(sorted(found(window)), sorted(problems + faults))

  def test_room_faults(self) -> None:
    """A room walked, its scene walking too, has no fault; a window not
    walking is one fault, a scene not walking another, both are two."""
    found = packEntry().roomFaults
    self.assertEqual(found(standIn({})), [])
    window = found(standIn({'walking': False}))
    scene = found(standIn({'sceneWalking': False}))
    self.assertEqual((len(window), len(scene)), (1, 1))
    self.assertNotEqual(window, scene)
    both = found(standIn({'walking': False, 'sceneWalking': False}))
    self.assertEqual(sorted(both), sorted(window + scene))

  def test_language_faults(self) -> None:
    """A window told a language is told it by the finder itself and,
    speaking it, has no fault in any of the five; each thing amiss is
    one fault of its own, the language named before it: the window
    speaking another, aiming by other keys, the scene saying another
    language's words or walking by other keys, and, in the language
    drawn in dots, a board's line with no dot lit, which is no fault
    in a language drawn in glyphs."""
    found = packEntry().languageFaults
    for code in Phrasebook.languages():
      window = standIn({})
      self.assertEqual(found(window, code), [], code)
      self.assertEqual(window.told, ['en', code])
    other = Phrasebook('fr')
    odd = ({'speaks': 'ko'}, {'aims': other.controls()},
           {'says': other.said('room.look', *other.controls())},
           {'walks': [90, 81, 83, 68]})
    faults = [found(standIn(one), 'da') for one in odd]
    faults.append(found(standIn({'dots': [0, 0, 0]}), 'ko'))
    for fault in faults:
      self.assertEqual(len(fault), 1, faults)
    for fault in faults[:-1]:
      self.assertTrue(fault[0].startswith('da: '), fault)
    self.assertTrue(faults[-1][0].startswith('ko: '), faults[-1])
    self.assertEqual(len(set(fault[0] for fault in faults)), len(faults))
    self.assertEqual(found(standIn({'dots': [0, 0, 0]}), 'da'), [])
    self.assertEqual(found(standIn({'dots': []}), 'ko'), faults[-1])

  def test_table_faults(self) -> None:
    """A window sat down to a game of keglebillard has no fault; each
    thing amiss is one fault of its own: walking still, another game,
    the sandbox, the scene walking still, the scene showing no kegler
    table. A window walking the room has them all."""
    found = packEntry().tableFaults
    self.assertEqual(found(standIn(SAT)), [])
    odd = (('walking', True), ('kegler', False), ('mode', 'sandbox'),
           ('sceneWalking', True), ('sceneKegler', False))
    faults = []
    for key, value in odd:
      window = dict(SAT)
      window[key] = value
      faults.append(found(standIn(window)))
      self.assertEqual(len(faults[-1]), 1, (key, faults[-1]))
    self.assertEqual(len(set(fault[0] for fault in faults)), len(odd))
    self.assertEqual(sorted(found(standIn({}))),
                     sorted(fault[0] for fault in faults))

  def test_shot_faults(self) -> None:
    """A shot played out by the worker, a cushion touched, the worker
    running still, has no fault; each thing amiss is one fault of its
    own: the shot shown still, no shot kept, one not played out, one
    that touched no cushion, and the worker gone, the window then having
    played the shot itself."""
    entry = packEntry()
    odd = ({'shown': True}, {'kept': False}, {'over': False},
           {'touches': ((0.9, Touch('ball', 'red', 'white')),)},
           {'worker': False})
    faults = []
    for one in ({},) + odd:
      window = shotStandIn({'answers': 1, **one})
      window.shoot(0.0, 1.0)
      window.advance(1.0)
      faults.append(entry.shotFaults(window))
    self.assertEqual(faults[0], [])
    for fault in faults[1:]:
      self.assertEqual(len(fault), 1, faults)
    self.assertEqual(len(set(fault[0] for fault in faults[1:])), len(odd))

  def test_shot_steps(self) -> None:
    """The shot's steps sit down to the kegler table's sandbox, strike
    once, at the entry's soft speed, wait for the worker a step at a
    time, and stand up again: nothing found when the worker answers; a
    shot not struck is found at once, no step waited; a worker never
    answering is waited for no longer than the steps the entry gives a
    thing to come ('LATE'), and found; a worker gone is found."""
    entry = packEntry()
    window = shotStandIn({})
    count, found = stepsOf(entry.shotSteps(window))
    self.assertEqual(found, [])
    self.assertEqual(window.log[0], ('kegler', 'sandbox'))
    shots = [asked for asked in window.log if asked[0] == 'shoot']
    self.assertEqual(len(shots), 1)
    self.assertEqual(shots[0][3], entry.SOFT)
    self.assertEqual(window.log[-1], 'standUp')
    self.assertEqual(window.log.count('advance'), 3)
    self.assertLessEqual(count, entry.LATE)
    window = shotStandIn({'struck': False})
    count, unstruck = stepsOf(entry.shotSteps(window))
    self.assertEqual((count, len(unstruck)), (0, 1))
    self.assertEqual(window.log[-1], 'standUp')
    window = shotStandIn({'answers': 10 * entry.LATE})
    count, never = stepsOf(entry.shotSteps(window))
    self.assertEqual(count, entry.LATE)
    self.assertTrue(never)
    self.assertEqual(window.log[-1], 'standUp')
    self.assertNotEqual(never, unstruck)
    count, gone = stepsOf(entry.shotSteps(shotStandIn({'worker': False})))
    self.assertEqual(len(gone), 1)
    self.assertNotIn(gone[0], never + unstruck)

  def test_rehearsal(self) -> None:
    """The smoke run itself asks every finder of its window and keeps
    what each finds under the proof it belongs to, so no proof is said
    for nothing. A window that is well is told every language in the
    room, sits down to a game at the kegler table, is told them all
    there, stands up, sits down to that table's sandbox, strikes once
    and stands up, in that order; every proof is kept with nothing
    against it, in the order the entry names them, and said. A window
    speaking another language has that against 'languages ok' and, the
    same at the table, against 'kegler ok', neither of them said; a
    scene not walking against 'the room is open' and against both
    proofs that end with the player on his feet again; a window that
    never sits down has all that keeps it from the table against
    'kegler ok'; one that never stands up again its not walking against
    both proofs that end standing; and a worker gone is against 'shot
    ok'."""
    entry = packEntry()
    languages = list(Phrasebook.languages())
    proven = [proof for proof in entry.ROOM_PROOFS
              if proof != 'picture saved']
    well = {proof: [] for proof in proven}
    window = runStandIn({})
    _, verdict, said = rehearsed(window, 0)
    self.assertEqual(verdict, well)
    self.assertEqual(list(verdict), proven)
    self.assertEqual(said, ['[smoke] %s' % proof for proof in proven])
    told = [('told', code) for code in languages]
    asked = [one for one in window.log
             if one != 'advance' and one[0] != 'shoot']
    self.assertEqual(asked, told + [('kegler', 'game')] + told + [
      'standUp', ('kegler', 'sandbox'), 'standUp'])
    self.assertEqual(len(window.log) - len(asked), 1 + STRUCK['answers'])
    self.assertTrue(window.walking)
    odd = {'speaks': 'ko'}
    spoken = [fault for code in languages
              for fault in entry.languageFaults(standIn(odd), code)]
    self.assertEqual(len(spoken), len(languages) - 1)
    _, verdict, said = rehearsed(runStandIn(odd), 0)
    self.assertEqual(verdict, {**well, 'languages ok': spoken,
                               'kegler ok': spoken})
    for proof in ('languages ok', 'kegler ok'):
      self.assertNotIn('[smoke] %s' % proof, said)
      self.assertIn("[smoke] FAILED '%s': %s" % (
        proof, '; '.join(spoken)), said)
    odd = {'sceneWalking': False}
    still = entry.roomFaults(standIn(odd))
    self.assertEqual(len(still), 1)
    _, verdict, _ = rehearsed(runStandIn(odd), 0)
    self.assertEqual(verdict, {**well, 'the room is open': still,
                               'kegler ok': still, 'shot ok': still})
    unsat = entry.tableFaults(standIn({}))
    self.assertEqual(len(unsat), 5)
    _, verdict, _ = rehearsed(runStandIn({'sits': False}), 0)
    self.assertEqual(verdict, {**well, 'kegler ok': unsat})
    seated = entry.roomFaults(standIn({'walking': False,
                                       'sceneWalking': False}))
    self.assertEqual(len(seated), 2)
    _, verdict, _ = rehearsed(runStandIn({'stands': False}), 0)
    self.assertEqual(verdict, {**well, 'kegler ok': seated,
                               'shot ok': seated})
    _, verdict, _ = rehearsed(runStandIn({'worker': False}), 0)
    self.assertEqual(len(verdict['shot ok']), 1)
    self.assertEqual(verdict, {**well, 'shot ok': verdict['shot ok']})

  def test_rehearsal_scene(self) -> None:
    """The smoke run tries nothing more of a scene that is not in
    whole: one still loading is waited for, a step at a time, and then
    tried in full as any other; one that never loads is waited for the
    steps the entry gives a thing to come ('LATE') and no longer, and
    found not loaded, kept against 'scene ok', no language told and no
    table sat down to; and one that met problems loading is not waited
    for at all, its problems kept with its not being loaded, and said."""
    entry = packEntry()
    proven = [proof for proof in entry.ROOM_PROOFS
              if proof != 'picture saved']
    prompt, _, _ = rehearsed(runStandIn({}), 0)
    count, verdict, _ = rehearsed(runStandIn({}), 7)
    self.assertEqual(count, prompt + 7)
    self.assertEqual(verdict, {proof: [] for proof in proven})
    window = runStandIn({})
    count, verdict, _ = rehearsed(window, -1)
    self.assertEqual(count, entry.LATE)
    self.assertEqual(list(verdict), ['scene ok'])
    unloaded = verdict['scene ok']
    self.assertEqual(len(unloaded), 1)
    self.assertEqual((window.told, window.log), (['en'], []))
    lacking = ['Room.qml:3 is no type'] + unloaded
    window = runStandIn({'problems': lacking[:1]})
    count, verdict, said = rehearsed(window, -1)
    self.assertEqual(verdict, {'scene ok': lacking})
    self.assertEqual(said, ["[smoke] FAILED 'scene ok': %s"
                            % '; '.join(lacking)])
    self.assertEqual((count, window.told, window.log), (0, ['en'], []))

  def test_ran_dies_along(self) -> None:
    """A program 'ranFor' runs is gone, and what it started with it,
    once whoever runs it is killed: here a stand-in for a test class's
    child, killing its own process group as the harness kills a class
    running over its deadline."""
    env = dict(os.environ)
    with tempfile.TemporaryDirectory() as folder:
      told = Path(folder) / 'told'
      argv = [sys.executable, '-c', RUNNER, _programs.__file__, str(told)]
      status, said = ranFor(argv, str(ROOT), env, 60.0)
      self.assertEqual(status, -signal.SIGKILL, said)
      pids = [int(pid) for pid in told.read_text('ascii').split()]
    try:
      self.assertEqual(len(pids), 2)
      self.assertEqual(outlasting(pids, 20.0), [])
    finally:
      for pid in outlasting(pids, 0.0):
        os.kill(pid, signal.SIGKILL)

  def test_ran_no_core(self) -> None:
    """No program 'ranFor' runs dumps core, nor any it spawns: each has
    the soft limit on core files of one byte, at which Linux hands no
    core to a handler either (unless this process may not set it: a
    hard limit of nought)."""
    hard = resource.getrlimit(resource.RLIMIT_CORE)[1]
    least = 0 if hard == 0 else 1
    with tempfile.TemporaryDirectory() as folder:
      program = Path(folder) / 'spawner.py'
      program.write_text(SPAWNER, 'utf-8')
      status, said = ranFor([sys.executable, str(program)], folder,
                            dict(os.environ), 60.0)
    self.assertEqual(status, 0, said)
    self.assertEqual(said.split(), ['%d' % least] * 2, said)
