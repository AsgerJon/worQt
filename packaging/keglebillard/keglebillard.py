"""
Keglebillard is worQt's billiard room as an app of its own (user,
2026-11-16: "My step father plays the keglebillard and likes it. He has
a reasonably new macbook from 2024 can we make him something that just
lets him play the billiards part of worQt? Like a pack that is self
contained."; "let him have to walk over to the kegler"): it opens the
room, walking, cue in hand, to either table. PyInstaller builds it
('keglebillard.spec'), on GitHub for the Mac
(.github/workflows/keglebillard-mac.yml and keglebillard-mac-intel.yml).

Set 'KEGLEBILLARD_SMOKE' to some seconds and it tries itself instead,
saying a line for each thing it proves ('PROOFS', '[smoke] ' before
each): it compiles the billiards' Warp kernels, those of both engines
the menu 'Physics' offers, and reads the new one's data file, opens the
room and,
those seconds later, holds that the scene is in whole, saves a picture
of its window to 'KEGLEBILLARD_SHOT' (if set), holds that the room is
walked, speaks every language in turn, sits down to a game at the
kegler table, speaks them all there too and stands up again, sits down
to that table's sandbox, strikes a soft shot at a cushion, holds that
the worker, a process of its own, played it to its end, and stands up
again, then closes its window. All of it tried and held and the window
closed with nought, its last word is '[smoke] passed' and it ends with
nought; else it says '[smoke] FAILED' with what did not hold or was
never tried and ends with one.

What a smoke run does not see: nothing drawn is looked at (the picture
is saved, not judged, so a shader missing or refused shows only to
whoever opens it); the Korean line of a club board is held to having a
dot lit, which the empty boxes of a system with no Korean font have
too; the maps' three workers play no shot; and no sound is heard.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import multiprocessing
import os
import sys
import time
import traceback
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from collections.abc import Generator, Iterator

  from worQt.gaming.billiards.gui import BilliardsApp, BilliardsWindow

#  What a smoke run proves of the room once it is open, in this order,
#  each said as it holds ('picture saved' only with 'KEGLEBILLARD_SHOT'
#  set); and all a smoke run says when all went well, '[smoke] ' before
#  each: the workflows' 'Try it' steps look for every one of them.
ROOM_PROOFS = ('scene ok', 'picture saved', 'the room is open',
               'languages ok', 'kegler ok', 'shot ok')
PROOFS = ('kernels ready', *ROOM_PROOFS, 'passed')
#  How long a smoke run leaves each of its steps on the screen, ms, and
#  how many such waits more it gives a thing that is still to come: a
#  scene loading, a shot its worker is playing.
PACE = 250
LATE = 240
#  The shot a smoke run strikes, in the kegler table's sandbox as it
#  opens: the cue ball, red, sent straight up the table at the head
#  cushion it lies by, at 'SOFT' m/s, to come back down its own line,
#  beside the pins and the whites; and how far on a step shows a shot,
#  s: all its worker has played of it, no shot being recorded longer.
SOFT = 1.0
WHOLE = 60.0


def kernelsReady() -> float:
  """The 'kernelsReady' function loads (compiling the first time) the
  billiards' Warp kernels on the processor, the game's own engine's,
  keglebillard's, the stepped table's for both games and those the
  computer opponent thinks with, and returns how long it took, s: the
  frozen app must
  carry their sources and Warp's own, and the stepped table's data
  file, read here too."""
  import warp as wp

  from worQt.gaming.billiards import SteppedMotion
  from worQt.gaming.billiards import _hits_kernels, _kegle_glide_kernels
  from worQt.gaming.billiards import _kegle_kernels
  from worQt.gaming.billiards import _stance_kernels, _stroke_kernels
  from worQt.gaming.billiards._stepped import _kegle_play, _play
  began = time.perf_counter()
  wp.init()
  for module in (_hits_kernels, _kegle_kernels, _kegle_glide_kernels,
                 _stance_kernels, _stroke_kernels, _play, _kegle_play):
    wp.load_module(module, device='cpu')
  SteppedMotion()
  return time.perf_counter() - began


def told(words: str) -> None:
  """The 'told' function says 'words' as a line of the smoke run,
  '[smoke] ' before them, whole and at once: the line and its end are
  written as one, so nothing the app's other processes write to the
  same place (the workers, the sounds) comes between the two, and
  nothing waits in a buffer if the app is killed."""
  sys.stdout.write('[smoke] %s\n' % words)
  sys.stdout.flush()


def judged(verdict: dict[str, list[str]], proof: str,
           found: list[str]) -> list[str]:
  """The 'judged' function keeps in 'verdict' what was 'found' against
  'proof', says '[smoke] proof' if nothing was, else '[smoke] FAILED'
  with the proof's name and what was found, and returns 'found'."""
  verdict[proof] = found
  told("FAILED '%s': %s" % (proof, '; '.join(found)) if found else proof)
  return found


def sceneFaults(window: BilliardsWindow) -> list[str]:
  """The 'sceneFaults' function returns what keeps the scene of
  'window' from being in whole: the problems met loading it, its root
  object missing, its not being loaded."""
  view = window.view
  faults = list(view.problems)
  if view.rootObject() is None:
    faults.append('the scene has no root object')
  if not view.loaded:
    faults.append('the scene is not loaded')
  return faults


def roomFaults(window: BilliardsWindow) -> list[str]:
  """The 'roomFaults' function returns what keeps the player of
  'window' from walking the room: the window not walking, or its scene
  not."""
  faults = []
  if not window.walking:
    faults.append('the window is not walking')
  if not window.view.sceneValue('walking'):
    faults.append('the scene is not walking')
  return faults


def pictureFaults(window: BilliardsWindow, shot: str) -> list[str]:
  """The 'pictureFaults' function saves a picture of 'window' to the
  file 'shot' and returns what kept it from being saved ('QWidget.grab':
  the window's own 'grab' is worQt's, other arguments)."""
  from PySide6.QtWidgets import QWidget

  if QWidget.grab(window).save(shot):
    return []
  return ['no picture came to %s' % shot]


def languageFaults(window: BilliardsWindow, code: str) -> list[str]:
  """The 'languageFaults' function has 'window' speak the language
  'code' and returns where it does not, the language named before each:
  the window's own language, the keys it aims by (the language's,
  'Phrasebook.controls'), the scene's words and the keys it walks by,
  and, where the language is drawn in dots sampled from a font
  (Korean), the dots of a club board's line."""
  from worQt.gaming.billiards import Phrasebook

  window.setLanguage(code)
  book, view, faults = Phrasebook(code), window.view, []
  keys = tuple(book.controls())
  if window.language() != code:
    faults.append('the window speaks %s' % window.language())
  if tuple(window.aimKeys()) != keys:
    faults.append('it aims by %s' % ' '.join(window.aimKeys()))
  words = view.sceneValue('words') or {}
  if words.get('room.look') != book.said('room.look', *keys):
    faults.append('the scene says %r' % (words.get('room.look'),))
  if list(view.sceneValue('walkKeys') or ()) != view.walkKeys():
    faults.append('the scene walks by other keys')
  if book.dotted() and not any(window.boards()[1].get('dots', ())):
    faults.append("the free table's board has no dots")
  return ['%s: %s' % (code, fault) for fault in faults]


def tableFaults(window: BilliardsWindow) -> list[str]:
  """The 'tableFaults' function returns what keeps 'window' from being
  sat down to a game of keglebillard: walking still, another game or
  none, its scene walking still or showing no kegler table."""
  faults = []
  if window.walking:
    faults.append('the window walks still')
  if not window.isKegler():
    faults.append('the game is not keglebillard')
  if window.mode() != 'game':
    faults.append('the table is in %s' % window.mode())
  if window.view.sceneValue('walking'):
    faults.append('the scene walks still')
  if not window.view.sceneValue('kegler'):
    faults.append('the scene shows no kegler table')
  return faults


def shotFaults(window: BilliardsWindow) -> list[str]:
  """The 'shotFaults' function returns what keeps the shot last struck
  in 'window' from having been played to its end by the window's
  worker, the process of its own that plays the shots: the shot shown
  still; no shot kept, or one not played out; no cushion touched, where
  it was sent straight at one, so no contact was stepped; and the
  worker gone, for then the window played the shot itself, as it does
  for want of one."""
  recording = window.recording()
  faults = []
  if window.playing:
    faults.append('the shot is shown still')
  if recording is None:
    faults.append('no shot is kept')
  elif not recording.over:
    faults.append('the shot was not played out')
  elif not any(touch.kind == 'cushion' for _, touch in recording.touches):
    faults.append('the shot touched no cushion')
  if not window.worker.running:
    faults.append('the worker is gone: the window played the shot itself')
  return faults


def shotSteps(window: BilliardsWindow) -> Generator[None, None, list[str]]:
  """The 'shotSteps' function is the part of the smoke run of 'window'
  that plays a shot, a step each time it is asked on: the kegler
  table's sandbox sat down to, the cue ball struck at once ('SOFT'
  m/s, straight at the head cushion), then, a step at a time, 'LATE'
  at most, the shot shown as far as the worker has played it, until it
  is shown no longer; the player then stands up again, whatever came
  of it. It returns what did not hold: the shot not struck, or what
  'shotFaults' finds of it."""
  window.sitDown('kegler', 'sandbox')
  window.panel.powerSlider.quantity = SOFT
  window.shoot(0.0, 1.0)
  faults = [] if window.playing else ['the shot was not struck']
  for _ in range(LATE):
    if not window.playing:
      break
    yield
    window.advance(WHOLE)
  faults = faults or shotFaults(window)
  window.standUp()
  return faults


def rehearsal(window: BilliardsWindow,
              verdict: dict[str, list[str]]) -> Iterator[None]:
  """The 'rehearsal' function is the smoke run of 'window', the room
  open in it, a step each time it is asked on, so the event loop turns
  between two and each is drawn. Each of 'ROOM_PROOFS' it says as it
  holds and keeps in 'verdict' ('judged'): the scene in whole (one
  still loading is given 'LATE' steps more) and a picture saved to
  'KEGLEBILLARD_SHOT' (if set), and, with the scene in (nothing more is
  tried without), the room walked; then every language spoken in the
  room; then a game sat down to at the kegler table, every language
  spoken there, and the player stood up again, walking; then a shot
  played to its end by the worker in that table's sandbox
  ('shotSteps'), the player walking again after."""
  from worQt.gaming.billiards import Phrasebook

  for _ in range(LATE):
    if window.view.loaded or window.view.problems:
      break
    yield
  scene = judged(verdict, 'scene ok', sceneFaults(window))
  shot = os.environ.get('KEGLEBILLARD_SHOT')
  if shot:
    judged(verdict, 'picture saved', pictureFaults(window, shot))
  if scene:
    return
  judged(verdict, 'the room is open', roomFaults(window))
  spoken = []
  for code in Phrasebook.languages():
    yield
    spoken.extend(languageFaults(window, code))
  judged(verdict, 'languages ok', spoken)
  yield
  window.sitDown('kegler', 'game')
  played = tableFaults(window)
  for code in Phrasebook.languages():
    yield
    played.extend(languageFaults(window, code))
  yield
  window.standUp()
  judged(verdict, 'kegler ok', played + roomFaults(window))
  yield
  shot = yield from shotSteps(window)
  judged(verdict, 'shot ok', shot + roomFaults(window))
  yield


def stepped(app: BilliardsApp, steps: Iterator[None],
            verdict: dict[str, list[str]]) -> None:
  """The 'stepped' function takes the smoke run 'steps' of 'app' a step
  on and asks itself again 'PACE' later; once they are through, or as
  one raises (its traceback printed, and kept in 'verdict'), it closes
  the window and ends the application."""
  from PySide6.QtCore import QTimer

  try:
    next(steps)
  except StopIteration:
    pass
  except Exception:
    traceback.print_exc()
    judged(verdict, 'every step', ['one raised, as told above'])
  else:
    QTimer.singleShot(PACE, lambda: stepped(app, steps, verdict))
    return
  if not app.window.close():
    judged(verdict, 'window closed', ['it would not close'])
  app.quit()


def armed(app: BilliardsApp, seconds: float,
          verdict: dict[str, list[str]]) -> None:
  """The 'armed' function has the smoke run of 'app' ('rehearsal')
  begin 'seconds' from now, what it proves kept in 'verdict'."""
  from PySide6.QtCore import QTimer

  steps = rehearsal(app.window, verdict)
  QTimer.singleShot(int(1000.0 * seconds),
                    lambda: stepped(app, steps, verdict))


def tried(seconds: float) -> int:
  """The 'tried' function is the smoke run: the kernels compiled, the
  room opened as ever and, 'seconds' later, tried step by step
  ('rehearsal'), its window then closed. It returns nought, '[smoke]
  passed' said last, only if every one of 'ROOM_PROOFS' was tried and
  held, nothing else failed and the window closed with nought; else
  one, the proofs that did not hold or were never tried said."""
  verdict = {}
  told('kernels ready in %.1f s' % kernelsReady())
  from worQt.gaming.billiards._runs import billiardsShow

  code = billiardsShow(True, lambda app: armed(app, seconds, verdict))
  if code:
    judged(verdict, 'closed with nought', ['with %d' % code])
  shot = os.environ.get('KEGLEBILLARD_SHOT')
  amiss = [proof for proof in ROOM_PROOFS if proof not in verdict
           and (shot or proof != 'picture saved')]
  amiss.extend(proof for proof, found in verdict.items() if found)
  if amiss:
    told('FAILED: not held or never tried: %s' % ', '.join(amiss))
    return 1
  told('passed')
  return 0


def main() -> int:
  """The 'main' function opens the billiard room, walking, its window
  filling the screen, as 'billiardsShow' opens it for every way in, and
  returns its exit code once its window closes; with
  'KEGLEBILLARD_SMOKE' set to some seconds it tries itself instead
  ('tried')."""
  smoke = float(os.environ.get('KEGLEBILLARD_SMOKE', '0') or 0.0)
  if smoke:
    return tried(smoke)
  from worQt.gaming.billiards._runs import billiardsShow

  return billiardsShow(True)


if __name__ == '__main__':
  multiprocessing.freeze_support()
  sys.exit(main())
