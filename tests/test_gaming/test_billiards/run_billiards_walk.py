"""
RunBilliardsWalk walks 'BilliardsWindow' at random and holds, after
every action, what must hold whatever was done before it. A walk is a
fixed seed and a few hundred actions, each one a player with one pointer
could do as the window then stands (a button shown and lit, a key, a
drag while the cloth takes drags, time passing), drawn by the seed and
done through the window's own slots: offscreen nothing is drawn or
picked, so a press on the cloth goes by the slot it is wired to. Held
after every action: nothing raised, by the action or in a slot Qt
called; the three balls finite, on the cloth or, in keglebillard, kept
in a pocket, or off the table while a shot of the new simulation's
shows it and after a lag, and at rest none moving, none in the air and
no two overlapping; in keglebillard at rest the pins standing; the
panel's cue ball the match's; every shot struck in the engine chosen in
the menu 'Physics', at either table, and that one ticked;
'Replay' lit only when the last shot can be shown again, and
showing it when pressed; the club board showing the match; no dead end,
a table at rest always leaving a stroke or a choice; no ball held once
the left button is up or the window is to have let go of it, as E's
menu comes up, whatever is chosen in it; nothing of the game, the shot
or a stroke left over by a new game, another mode or kind, or the room;
and every shot ends: 'finish' ends it, and frames alone play the walk's
last one out. A walk that fails tells its seed, the action and the
actions before it. E at the table is the window's own slot for the key,
its menu popped and put away within the action.

It is the reviewers' walker of 2026-12-24, cut down to the slots and to
what a player can reach: over some 34000 actions those held in the
window as it is now and failed in the one before that day's fixes
('Replay' lit for another game's shot, balls left moving at rest by the
room). Left out: that 'Move balls' is off after 'Three-cushion' or
'Kegler' (it stays on, as yet the user's to settle).
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import itertools
import math
import random
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QSettings
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QApplication

from worQt.gaming.billiards import KegleRecorder, KegleTable, Phrasebook
from worQt.gaming.billiards import Recorder, SteppedKegleRecorder
from worQt.gaming.billiards import SteppedMotion, SteppedRecorder
from worQt.gaming.billiards._carom_table import isParked
from worQt.gaming.billiards.gui import PHYSICS, BilliardsWindow

from . import BilliardsWidgetTest

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from typing import Callable

#  The names the window keeps its settings under.
SETTINGS = ('worQt', 'billiards')
#  The walks' seeds, one a test, and how many actions each takes: taken
#  from the first few (2026-12-26) for each having shots of both engines
#  and of both games.
SEEDS = (3, 5, 7)
STEPS = 200
#  How many draws a walk may take to find its actions: a draw of an
#  action out of reach as the window stands is drawn again.
DRAWS = 100 * STEPS
#  How many of the actions before the failing one a walk tells.
TOLD = 25
#  How many shots a walk must have struck, at the least: fewer, and it
#  no longer walks where the game is (the three here strike 20, 20 and
#  19).
SHOTS = 5
#  How long the worker may take to play one shot out, in ms.
WORKER = 120000
#  How far, in mm, a ball's middle may be shown past where it can lie:
#  while a shot is shown, a ball pressed into a cushion or on its way
#  over one, laid aside 50 behind the noses; at rest, a rounding.
PAST_SHOWN = 51.0
PAST_RESTING = 1e-6
#  How many frames of two seconds may be needed to play a shot out: the
#  engine cuts one at sixty seconds.
FRAMES = 40
#  How fast the walk strikes, in m/s: the soft shots, the most played,
#  the most.
POWERS = (0.3, 0.5, 0.8, 1.2, 1.6, 2.0, 2.0, 3.0, 4.5)
#  What a walk does, each with how often it is drawn against the
#  others; 'RunBilliardsWalk.moves' has what each is.
ACTIONS = (
  ('kind', 0.5), ('mode', 1), ('new', 1), ('skip', 8), ('choose', 10),
  ('spot', 2), ('respot', 3), ('distance', 1), ('shoot', 20),
  ('opening', 12), ('scoring', 6), ('finish', 6), ('advance', 8),
  ('tick', 2), ('pull', 5), ('release', 20), ('mulligan', 2),
  ('replay', 4), ('moving', 6), ('grab', 5), ('drag', 8), ('letGo', 12),
  ('move', 4), ('away', 4), ('placing', 2), ('place', 4), ('mark', 2),
  ('tap', 2), ('look', 2), ('cue', 2), ('views', 1), ('table', 10),
  ('language', 1), ('menu', 2), ('inventory', 1), ('flinging', 1),
  ('fling', 3), ('history', 2), ('key', 2), ('physics', 3),
)


class RunBilliardsWalk(BilliardsWidgetTest):
  """Random walks through 'BilliardsWindow', its invariants held."""

  #  Three windows, each walked 200 actions, fourteen to twenty-five of
  #  them shots the worker plays out: offscreen 20 to 45 s a walk, some
  #  90 s together, on a busy machine, its load average 10 to 20
  #  (2026-12-24); the real display has not been timed.
  __time_out__ = 600.0

  #  The windows a test opened ('openWindow'): 'tearDown' closes those
  #  it left showing.
  __opened_windows__ = ()
  #  The window walked, the dice, each action done so far in words, and
  #  what was raised where no caller saw it ('hooked').
  __walk_window__ = None
  __walk_dice__ = None
  __walk_told__ = None
  __walk_raised__ = None
  #  Whether the walker holds the left button down on the cloth, a ball
  #  grabbed with it, or the right, a stroke pulled.
  __left_down__ = False
  __right_down__ = False
  #  Whether the window has let go of what the left button held, the
  #  balls laid anew under it: a drag then moves nothing.
  __hold_gone__ = False
  #  What the last action began anew: 'kind', 'mode', 'new', 'sit' or
  #  'leave'; empty for any other.
  __walk_change__ = ''
  #  The balls as they lay when a replay began, 'None' when none is
  #  shown; and how many shots the walk has struck.
  __replay_lie__ = None
  __shots_struck__ = 0

  def setUp(self) -> None:
    """The 'setUp' method keeps the window's settings in a folder of
    the test's own, the usual one put back after it; has the pointer the
    walker's view asks the system to move stay where it is; and hears
    what is raised where no caller sees it, in a slot Qt called or as
    an object goes."""
    super().setUp()
    native, user = QSettings.Format.NativeFormat, QSettings.Scope.UserScope
    usual = Path(QSettings(*SETTINGS).fileName()).parent.parent
    folder = tempfile.TemporaryDirectory()
    self.addCleanup(folder.cleanup)
    self.addCleanup(QSettings.setPath, native, user, str(usual))
    QSettings.setPath(native, user, folder.name)
    kept = Path(QSettings(*SETTINGS).fileName())
    self.assertIn(Path(folder.name), kept.parents)
    self.addCleanup(setattr, QCursor, 'setPos', QCursor.setPos)
    QCursor.setPos = staticmethod(self.pointerAsked)
    self.__walk_raised__ = []
    self.addCleanup(setattr, sys, 'excepthook', sys.excepthook)
    self.addCleanup(setattr, sys, 'unraisablehook', sys.unraisablehook)
    sys.excepthook = self.hooked
    sys.unraisablehook = self.unraised

  def tearDown(self) -> None:
    """The 'tearDown' method closes the windows the test opened and
    left showing, a failed walk's, so that their workers and sounds end
    with them."""
    opened, self.__opened_windows__ = self.__opened_windows__, ()
    try:
      for window in opened:
        if window.isVisible():
          window.close()
    finally:
      super().tearDown()

  @staticmethod
  def pointerAsked(*_) -> None:
    """Stands in for the system as the view asks it to put the pointer
    somewhere: the user's own pointer stays where it is."""

  def hooked(self, kind: type, value: BaseException,
             trace: object) -> None:
    """Keeps what was raised in a slot Qt called, which Qt only
    prints."""
    told = traceback.format_exception(kind, value, trace)
    self.__walk_raised__.append(''.join(told))

  def unraised(self, unraisable: object) -> None:
    """Keeps what was raised where nothing could raise it on."""
    self.__walk_raised__.append('%r in %r' % (unraisable.exc_value,
                                              unraisable.object))

  def openWindow(self) -> BilliardsWindow:
    """The window, shown live, its scene loaded, its frames stopped and
    its sounds off: the walk runs the frames by hand."""
    window = BilliardsWindow()
    self.__opened_windows__ = (*self.__opened_windows__, window)
    self.showLive(window)
    view = window.view
    self.assertTrue(self.waitUntil(lambda: view.loaded, 20000))
    self.assertEqual(view.problems, ())
    self.assertTrue(self.waitUntil(
      lambda: view.cameraHeading() is not None, 5000))
    window.frameTimer.stop()
    self.click(window.toolBar.soundBox)
    self.assertFalse(window.sounds.enabled)
    return window

  def run_walk_first(self) -> None:
    """The first walk holds."""
    self.walked(SEEDS[0])

  def run_walk_second(self) -> None:
    """The second walk holds."""
    self.walked(SEEDS[1])

  def run_walk_third(self) -> None:
    """The third walk holds."""
    self.walked(SEEDS[2])

  def walked(self, seed: int) -> None:
    """Walks a new window 'STEPS' actions as 'seed' draws them, each
    within the player's reach as the window stands, holding after each
    what must hold; then has frames play the last shot out."""
    dice = self.__walk_dice__ = random.Random(seed)
    window = self.__walk_window__ = self.openWindow()
    self.__walk_told__ = []
    moves = self.moves()
    names = [name for name, _ in ACTIONS]
    weights = [weight for _, weight in ACTIONS]
    self.assertEqual(sorted(names), sorted(moves))
    for _ in range(DRAWS):
      if len(self.__walk_told__) >= STEPS:
        break
      name = dice.choices(names, weights)[0]
      within, act = moves[name]
      if within():
        self.stepped(seed, name, act)
    self.assertEqual(len(self.__walk_told__), STEPS, 'seed %d' % seed)
    self.stepped(seed, 'the end', self.playedOut)
    self.assertGreaterEqual(self.__shots_struck__, SHOTS, 'seed %d' % seed)
    window.close()

  def stepped(self, seed: int, name: str, act: Callable[[], str]) -> None:
    """Does one action, 'act', called 'name', and holds the window to
    what must hold after it; failing, tells the walk."""
    window = self.__walk_window__
    self.__walk_change__ = ''
    struck, found = window.__struck_balls__, []
    try:
      told = act()
    except Exception:
      told = 'raised'
      found.append('it raised:\n%s' % traceback.format_exc())
    self.__walk_told__.append(('%s %s' % (name, told)).strip())
    QApplication.processEvents()
    if window.__struck_balls__ is not struck:
      self.__shots_struck__ += 1
      found.extend(self.engineWrong())
    try:
      found.extend(self.standing())
      found.extend(self.leftOver())
    except Exception:
      found.append('a check raised:\n%s' % traceback.format_exc())
    if found:
      self.fail(self.report(seed, found))

  def report(self, seed: int, found: list) -> str:
    """What a failing walk tells: its seed, the action that failed and
    how, and the actions before it."""
    told = self.__walk_told__
    first = max(len(told) - 1 - TOLD, 0)
    lines = ['seed %d, action %d, %s:' % (seed, len(told), told[-1])]
    lines.extend('  %s' % one for one in found)
    lines.append('the actions before it:')
    lines.extend('  %d %s' % (first + k + 1, one)
                 for k, one in enumerate(told[first:-1]))
    return '\n'.join(lines)

  #  WHAT A WALK DOES

  def moves(self) -> dict:
    """What a walk does, by the names 'ACTIONS' weighs: for each,
    whether it is within the player's reach as the window stands, and
    the action itself, which draws what it needs from the dice and
    returns it in words."""
    window = self.__walk_window__
    bar, panel = window.toolBar, window.panel

    def shown(button: object) -> Callable[[], bool]:
      """Whether the pointer is free and 'button' shown and lit."""
      return lambda: (self.free() and button.isVisible()
                      and button.isEnabled())

    return {
      'kind': (self.barShown, self.kindSet),
      'mode': (self.barShown, self.modeSet),
      'new': (self.barShown, self.gameBegun),
      'skip': (shown(panel.skipButton), self.lagSkipped),
      'choose': (shown(panel.breakButton), self.breakChosen),
      'spot': (shown(panel.spotFourButton), self.spotChosen),
      'respot': (shown(panel.respotButton), self.respotted),
      'distance': (shown(panel.distanceButton), self.distanceSet),
      'shoot': (lambda: self.strokeFree() and panel.ready
                and not window.moving, self.shot),
      'opening': (lambda: self.strokeFree() and not window.playing
                  and bool(window.openingSpot()), self.openingShot),
      'scoring': (shown(panel.redButton), self.scoringShot),
      'finish': (lambda: window.playing, self.finished),
      'advance': (lambda: window.playing, self.advanced),
      'tick': (self.always, self.ticked),
      'pull': (self.tableFree, self.pulled),
      'release': (lambda: self.__right_down__, self.released),
      'mulligan': (shown(bar.mulliganButton), self.takenBack),
      'replay': (shown(bar.replayButton), self.replayed),
      'moving': (shown(bar.moveButton), self.movingToggled),
      'grab': (self.clothDrags, self.grabbed),
      'drag': (lambda: self.__left_down__, self.dragged),
      'letGo': (lambda: self.__left_down__, self.letGone),
      'move': (self.clothDrags, self.moved),
      'away': (lambda: self.clothDrags() and window.resting(),
               self.heldAway),
      'placing': (shown(panel.redButton), self.placingToggled),
      'place': (self.clothDrags, self.redPlaced),
      'mark': (shown(panel.markButton), self.marked),
      'tap': (self.clothTaps, self.tapped),
      'look': (self.panelShown, self.lookChosen),
      'cue': (shown(panel.whiteButton), self.cueChosen),
      'views': (self.barShown, self.viewToggled),
      'table': (lambda: self.barShown() and window.fullShown,
                self.tableShown),
      'language': (self.free, self.languageSet),
      'menu': (self.always, self.menuChosen),
      'inventory': (lambda: self.free() and window.walking,
                    self.inventoryUsed),
      'flinging': (self.always, self.flingingToggled),
      'fling': (self.pinsFling, self.pinFlung),
      'history': (lambda: self.tableFree() and not window.overhead,
                  self.historyShown),
      'key': (lambda: window.turnLeftKey.isEnabled(), self.keyStruck),
      'physics': (self.free, self.physicsSet),
    }

  @staticmethod
  def always() -> bool:
    """Time passes and the keys are there whatever the pointer does."""
    return True

  def free(self) -> bool:
    """Whether the pointer is free: no button held down on the view."""
    return not (self.__left_down__ or self.__right_down__)

  def barShown(self) -> bool:
    """Whether the pointer is free and the toolbar there to click."""
    return self.free() and self.__walk_window__.toolBar.isVisible()

  def panelShown(self) -> bool:
    """Whether the pointer is free and the panel there to click."""
    return self.free() and self.__walk_window__.panel.isVisible()

  def tableFree(self) -> bool:
    """Whether the pointer is free and the table shown, played at."""
    window = self.__walk_window__
    return (self.free() and window.view.isVisible()
            and not window.walking)

  def strokeFree(self) -> bool:
    """Whether a stroke may be begun on the table: the pointer free,
    the table shown and the cue ball looked from."""
    return self.tableFree() and not self.__walk_window__.panel.marking()

  def clothDrags(self) -> bool:
    """Whether a press on the cloth takes hold of a ball: the table
    shown, 'Move balls' or 'Place red' on."""
    view = self.__walk_window__.view
    return self.tableFree() and bool(view.sceneValue('moving'))

  def clothTaps(self) -> bool:
    """Whether a tap on the cloth looks from a ball: the table shown,
    no drag moving balls."""
    view = self.__walk_window__.view
    return self.tableFree() and not view.sceneValue('moving')

  def pinsFling(self) -> bool:
    """Whether a click on a pin flings it: keglebillard's table shown,
    the debug on."""
    window = self.__walk_window__
    return (self.clothTaps() and window.isKegler()
            and bool(window.view.sceneValue('flinging')))

  def aim(self) -> tuple[float, float]:
    """An aim from the cue ball: at another ball, a little off; down or
    up the table or across it; or anywhere."""
    window, dice = self.__walk_window__, self.__walk_dice__
    cue = window.cueBall()
    others = [ball for ball in window.view.balls
              if ball.name != cue.name and not isParked(ball.x, ball.y)]
    how = dice.random()
    if how < 0.5 and others:
      other = dice.choice(others)
      angle = math.atan2(other.y - cue.y, other.x - cue.x)
      angle += dice.gauss(0.0, 0.03)
    elif how < 0.65:
      angle = dice.choice((0.0, 0.5, 1.0, 1.5)) * math.pi
    else:
      angle = dice.uniform(0.0, 2.0 * math.pi)
    return math.cos(angle), math.sin(angle)

  def place(self) -> tuple[float, float]:
    """A place on the cloth: at a ball, or anywhere two balls' widths
    clear of the cushions."""
    window, dice = self.__walk_window__, self.__walk_dice__
    table = window.view.table
    on = [ball for ball in window.view.balls
          if not isParked(ball.x, ball.y)]
    if on and dice.random() < 0.5:
      ball = dice.choice(on)
      return ball.x + dice.uniform(-20.0, 20.0), ball.y
    clear = 4.0 * table.radius
    return (dice.uniform(clear, table.width - clear),
            dice.uniform(clear, table.length - clear))

  def worked(self) -> None:
    """Waits for the worker to have played the shot shown out, so that
    how far a frame shows it does not hang on how busy the machine
    is."""
    window = self.__walk_window__
    self.assertTrue(self.waitUntil(
      lambda: not window.playing or window.recording().over, WORKER))

  def struck(self, aim: tuple, power: float, top: float, side: float,
             then: str) -> str:
    """Strikes the cue ball along 'aim' at 'power' m/s, the point
    struck 'top' and 'side', as the tests' own 'shoot' does where a
    stroke would; then shows the shot played out ('finish') or leaves
    it at its first frame, the worker having played it ('wait'); in
    words."""
    window = self.__walk_window__
    panel = window.panel
    panel.powerSlider.quantity = power
    panel.picker.setHit(top, side)
    window.shoot(*aim)
    if then == 'finish':
      window.finish()
    else:
      self.worked()
    return 'aim %.4f %.4f power %.1f hit %.2f %.2f %s' % (
      *aim, power, top, side, then)

  def changed(self, change: str) -> None:
    """Notes that the action began 'change' anew, and that the window
    is to have let go of whatever the left button held."""
    self.__walk_change__ = change
    self.__hold_gone__ = True
    self.__replay_lie__ = None

  def kindSet(self) -> str:
    """'Three-cushion' or 'Kegler'."""
    kind = self.__walk_dice__.choice(('carom', 'kegler'))
    self.__walk_window__.setKind(kind)
    self.changed('kind')
    return kind

  def modeSet(self) -> str:
    """'Game' or 'Sandbox'."""
    mode = self.__walk_dice__.choice(('game', 'game', 'sandbox'))
    self.__walk_window__.setMode(mode)
    self.changed('mode')
    return mode

  def gameBegun(self) -> str:
    """'New game' or 'Reset'."""
    self.__walk_window__.newGame()
    self.changed('new')
    return ''

  def lagSkipped(self) -> str:
    """'Skip lag', the coin the walk's own."""
    ball = self.__walk_dice__.choice(('white', 'yellow'))
    self.__walk_window__.skipLag(ball)
    return ball

  def breakChosen(self) -> str:
    """The lag winner's two buttons, or the two of a new layout."""
    breaks = self.__walk_dice__.random() < 0.5
    self.__walk_window__.chooseBreak(breaks)
    return 'the first' if breaks else 'the second'

  def spotChosen(self) -> str:
    """'Left spot' or 'Right spot'."""
    number = self.__walk_dice__.choice((4, 5))
    self.__walk_window__.chooseSpot(number)
    return '%d' % number

  def respotted(self) -> str:
    """'Respot'."""
    self.__walk_window__.respot()
    return ''

  def distanceSet(self) -> str:
    """Keglebillard's next distance."""
    self.__walk_window__.nextDistance()
    return ''

  def shot(self) -> str:
    """A shot as the walk has it: at a lag, half of them straight down
    the table as a lag is played."""
    window, dice = self.__walk_window__, self.__walk_dice__
    aim, power = self.aim(), dice.choice(POWERS)
    top, side = 0.0, 0.0
    if dice.random() < 0.5:
      top, side = dice.uniform(-0.6, 0.6), dice.uniform(-0.6, 0.6)
    then = dice.choice(('finish', 'finish', 'wait', 'wait', 'wait'))
    lag = window.mode() == 'game' and window.match().phase == 'lag'
    if lag and dice.random() < 0.5:
      aim, power = (0.0, -1.0), dice.choice((1.3, 1.5, 1.6, 2.0))
    return self.struck(aim, power, top, side, then)

  def openingShot(self) -> str:
    """The user's first break, struck where three-cushion's balls lie
    as a game opens for the cue ball: it scores, and the player plays
    on."""
    window, dice = self.__walk_window__, self.__walk_dice__
    then = dice.choice(('finish', 'wait'))
    table = window.view.table
    named = {ball.name: ball for ball in window.view.balls}
    cue, red = named[window.panel.cueName], named['red']
    sign = 1.0 if window.openingSpot() == 4 else -1.0
    dx, dy = red.x - cue.x, red.y - cue.y
    off = sign * 1.2 * table.radius / math.hypot(dx, dy)
    aim = (dx + off * dy, dy - off * dx)
    return self.struck(aim, 4.0, 0.38, -0.26 * sign, then)

  def scoringShot(self) -> str:
    """Red, in hand at keglebillard's layout, put down at the head end
    and struck into the marked white half a ball off: pins for points,
    and the series goes on."""
    window, dice = self.__walk_window__, self.__walk_dice__
    then = dice.choice(('finish', 'wait'))
    table = window.view.table
    self.redPut(300.0, 2500.0)
    named = {ball.name: ball for ball in window.view.balls}
    red, other = named['red'], named['yellow']
    if isParked(other.x, other.y) or not window.resting():
      return 'not at a layout'
    dx, dy = other.x - red.x, other.y - red.y
    off = 0.5 * table.radius / math.hypot(dx, dy)
    aim = (dx - off * dy, dy + off * dx)
    return self.struck(aim, 3.5, 0.0, 0.0, then)

  def redPut(self, x: float, y: float) -> None:
    """Puts red, in hand, down at 'x', 'y' if it may lie there, by
    'Place red' and a drag let go."""
    window = self.__walk_window__
    if not window.view.sceneValue('moving'):
      window.togglePlaceRed()
    red = {ball.name: ball for ball in window.view.balls}['red']
    window.grab(red.x, red.y)
    window.drag(x, y)
    window.letGo()

  def finished(self) -> str:
    """The shot shown, shown played out at once: it must have ended."""
    window = self.__walk_window__
    window.finish()
    self.assertFalse(window.playing, 'a shot finished is still shown')
    return ''

  def advanced(self) -> str:
    """The shot shown, shown so much further."""
    seconds = self.__walk_dice__.choice((0.001, 0.02, 0.1, 0.3, 1.0, 3.0,
                                         20.0))
    self.worked()
    self.__walk_window__.advance(seconds)
    return '%.3f' % seconds

  def ticked(self) -> str:
    """Some frames, each the longest a frame shows a shot on by."""
    window = self.__walk_window__
    frames = self.__walk_dice__.choice((1, 1, 3, 10))
    for _ in range(frames):
      self.worked()
      window.__frame_clock__ = time.monotonic() - 1.0
      window.tick()
    return '%d' % frames

  def pulled(self) -> str:
    """The right button pressed on the view, the camera facing an aim
    of the walk's, and pulled back; the button stays down."""
    window, dice = self.__walk_window__, self.__walk_dice__
    view = window.view
    aim = self.aim()
    back = dice.choice((5.0, 25.0, 60.0, 150.0, 300.0, 420.0))
    self.waitUntil(lambda: not view.sceneValue('cameraGliding'), 2000)
    view.faceCamera(*aim)
    QApplication.processEvents()
    self.__right_down__ = True
    window.pullPressed(500.0, 300.0)
    window.pullMoved(500.0, 300.0 + 0.5 * back)
    window.pullMoved(500.0, 300.0 + back)
    return 'aim %.4f %.4f back %.0f' % (*aim, back)

  def released(self) -> str:
    """The right button let go: as it is, after Escape, or pushed back
    to where it was pressed first."""
    window = self.__walk_window__
    how = self.__walk_dice__.choice(('', '', '', 'escape', 'back'))
    if how == 'escape' and window.cancelKey.isEnabled():
      window.cancelKey.activated.emit()
    if how == 'back':
      window.pullMoved(500.0, 300.0)
    self.__right_down__ = False
    window.pullReleased()
    self.worked()
    return how

  def takenBack(self) -> str:
    """'Mulligan': the balls lie as before the shot it takes back."""
    window = self.__walk_window__
    before = window.__mulligan_balls__
    window.mulligan()
    if before is not None and window.mode() == 'sandbox':
      self.assertEqual(window.view.balls, before,
                       'a mulligan left the balls otherwise')
    self.__replay_lie__ = None
    return ''

  def replayed(self) -> str:
    """'Replay', which was lit: the last shot is shown again."""
    window = self.__walk_window__
    lie = window.view.balls
    window.replay()
    self.assertTrue(window.playing, 'Replay was lit and showed nothing')
    self.__replay_lie__ = lie
    return ''

  def movingToggled(self) -> str:
    """'Move balls'."""
    self.__walk_window__.toggleMoving()
    return ''

  def grabbed(self) -> str:
    """The left button pressed on the cloth; it stays down."""
    x, y = self.place()
    self.__left_down__ = True
    self.__hold_gone__ = False
    self.__walk_window__.grab(x, y)
    return '%.1f %.1f' % (x, y)

  def dragged(self) -> str:
    """The pointer moved, the left button down; nothing moves if the
    window has let go of the ball meanwhile."""
    window = self.__walk_window__
    x, y = self.place()
    lying = window.view.balls
    window.drag(x, y)
    if self.__hold_gone__:
      self.assertEqual(window.view.balls, lying,
                       'a drag moved a ball the window had let go of')
    return '%.1f %.1f' % (x, y)

  def letGone(self) -> str:
    """The left button let go."""
    self.__left_down__ = False
    self.__walk_window__.letGo()
    return ''

  def moved(self) -> str:
    """A ball dragged from one place to another and let go."""
    window = self.__walk_window__
    (x, y), (toX, toY) = self.place(), self.place()
    window.grab(x, y)
    window.drag(0.5 * (x + toX), 0.5 * (y + toY))
    window.drag(toX, toY)
    window.letGo()
    return '%.1f %.1f to %.1f %.1f' % (x, y, toX, toY)

  def heldAway(self) -> str:
    """A ball taken hold of and dragged and, the button still down,
    E's 'Back to the table', 'New game' or 'Leave the table' chosen by
    the keys: the window lets go of the ball as the menu comes up; the
    button comes up some action later."""
    window, dice = self.__walk_window__, self.__walk_dice__
    on = [ball for ball in window.view.balls
          if not isParked(ball.x, ball.y)
          and (window.moving or ball.name == 'red')]
    if not on:
      return 'no ball to hold'
    ball, index = dice.choice(on), dice.choice((0, 1, 2))
    self.__left_down__ = True
    self.__hold_gone__ = False
    window.grab(ball.x, ball.y)
    dragged = self.dragged()
    self.tablePicked(index)
    return '%s to %s then table %d' % (ball.name, dragged, index)

  def placingToggled(self) -> str:
    """'Place red'."""
    self.__walk_window__.togglePlaceRed()
    return ''

  def redPlaced(self) -> str:
    """Red dragged towards an end of the table and let go."""
    window, dice = self.__walk_window__, self.__walk_dice__
    table = window.view.table
    x = dice.uniform(0.0, table.width)
    y = dice.choice((dice.uniform(0.0, table.length),
                     dice.uniform(0.0, 0.25 * table.length),
                     dice.uniform(0.75 * table.length, table.length)))
    red = {ball.name: ball for ball in window.view.balls}['red']
    window.grab(red.x, red.y)
    window.drag(x, y)
    window.letGo()
    return '%.1f %.1f' % (x, y)

  def marked(self) -> str:
    """'Mark', along an aim of the walk's."""
    aim = self.aim()
    self.__walk_window__.mark(*aim)
    return '%.4f %.4f' % aim

  def tapped(self) -> str:
    """A tap on the cloth."""
    x, y = self.place()
    self.__walk_window__.tapTable(x, y)
    return '%.1f %.1f' % (x, y)

  def lookChosen(self) -> str:
    """'Look from' a ball, or the ghost where there is one."""
    panel = self.__walk_window__.panel
    names = ['white', 'yellow', 'red']
    ghost = panel.lookGhostButton
    if ghost.isVisible() and ghost.isEnabled():
      names.append('ghost')
    name = self.__walk_dice__.choice(names)
    panel.chooseLook(name)
    return name

  def cueChosen(self) -> str:
    """The cue ball chosen, where it is free."""
    name = self.__walk_dice__.choice(('white', 'yellow'))
    self.__walk_window__.panel.chooseCue(name)
    return name

  def viewToggled(self) -> str:
    """'Top view', 'Unfolded' or 'Full map'."""
    window = self.__walk_window__
    name = self.__walk_dice__.choice(('top', 'map', 'full'))
    {'top': window.toggleOverhead, 'map': window.toggleUnfolded,
     'full': window.toggleFullMap}[name]()
    return name

  def tableShown(self) -> str:
    """'Full map' pressed while it shows: the table again, where the
    strokes are made."""
    self.__walk_window__.toggleFullMap()
    return ''

  def languageSet(self) -> str:
    """A language spoken, not kept."""
    language = self.__walk_dice__.choice(Phrasebook.languages())
    self.__walk_window__.setLanguage(language)
    return language

  def menuChosen(self) -> str:
    """E's menu, which the keys open whatever the pointer holds: at the
    table 'Back to the table', 'New game' or 'Leave the table'; in the
    room, by a table, 'Play a game', 'Sandbox' or 'Walk on'."""
    window, dice = self.__walk_window__, self.__walk_dice__
    if window.walking:
      kind = dice.choice(('carom', 'kegler'))
      index = dice.choice((0, 0, 1, 1, 2))
      menu = window.startMenu(kind)
      actions = [action for action in menu.actions()
                 if action.isEnabled() and not action.isSeparator()]
      actions[index].trigger()
      if index < 2:
        self.changed('sit')
      return '%s %d' % (kind, index)
    index = dice.choice((0, 0, 0, 0, 1, 2))
    self.tablePicked(index)
    return 'table %d' % index

  def tablePicked(self, index: int) -> None:
    """E at the table, by the window's own slot for the key, which
    calls a stroke pulled back off and lets go of a ball held before
    its menu is up; the choice 'index' of that menu, 'Back to the
    table', 'New game' or 'Leave the table'; and the menu put away.
    Whatever was chosen, the window is to have let go of what the left
    button held: the menu takes that button's release."""
    window = self.__walk_window__
    window.useAsked()
    menu = window.__use_menu__
    self.__hold_gone__ = True
    try:
      menu.actions()[index].trigger()
    finally:
      menu.hide()
    if index:
      self.changed(('new', 'leave')[index - 1])

  def inventoryUsed(self) -> str:
    """The walker's inventory: opened, closed, the cue taken or put
    away, or Escape."""
    window = self.__walk_window__
    index = self.__walk_dice__.randrange(4)
    if index == 2:
      window.chooseItem('cue')
    else:
      (window.openInventory, window.closeInventory, None,
       window.view.escapeAsked.emit)[index]()
    return '%d' % index

  def flingingToggled(self) -> str:
    """The debug 'Fling pins', F8."""
    window = self.__walk_window__
    window.__fling_action__.toggle()
    return ''

  def pinFlung(self) -> str:
    """A click on a pin, the debug on."""
    number = self.__walk_dice__.randrange(5)
    self.__walk_window__.flingPin(number)
    self.worked()
    return '%d' % number

  def historyShown(self) -> str:
    """The corner's menu: a shot of the 'History', the menu itself, or
    'Clear'."""
    window, dice = self.__walk_window__, self.__walk_dice__
    index = dice.randrange(-1, 6)
    if index < 4:
      window.showShotOf(index)
    elif index == 4:
      for action in window.minimapMenu().actions():
        action.text()
    else:
      window.clearMinimap()
    return '%d' % index

  def keyStruck(self) -> str:
    """One of the keys that turn the aim, tilt the camera or move the
    point struck, as far as they are the player's."""
    window = self.__walk_window__
    keys = (window.turnLeftKey, window.turnRightKey, window.tiltUpKey,
            window.tiltDownKey, window.spinUpKey, window.spinDownKey,
            window.spinLeftKey, window.spinRightKey, window.centreKey)
    index = self.__walk_dice__.randrange(len(keys))
    if keys[index].isEnabled():
      keys[index].activated.emit()
    return '%d' % index

  def physicsSet(self) -> str:
    """An engine three-cushion is played by, chosen, not kept; the menu
    is greyed in keglebillard."""
    code = self.__walk_dice__.choice(PHYSICS)
    self.__walk_window__.setPhysics(code)
    return code

  def playedOut(self) -> str:
    """Has frames alone show the shot under way to its end, as they do
    for a player who waits: it must end."""
    window = self.__walk_window__
    for _ in range(FRAMES):
      if not window.playing:
        return ''
      self.worked()
      window.advance(2.0)
    self.assertFalse(window.playing, 'the shot shown never ends')
    return ''

  #  WHAT MUST HOLD

  def standing(self) -> list:
    """What does not hold of the window as it stands, in words; nothing
    when all holds."""
    window = self.__walk_window__
    found = ['raised where no caller saw it:\n%s' % one
             for one in self.__walk_raised__]
    del self.__walk_raised__[:]
    found.extend(self.ballsWrong())
    found.extend(self.holdWrong())
    found.extend(self.shotWrong())
    found.extend(self.cueWrong())
    found.extend(self.physicsWrong())
    found.extend(self.replayWrong())
    found.extend(self.boardWrong())
    if not window.playing and not window.walking:
      found.extend(self.deadEnd())
    return found

  def ballsWrong(self) -> list:
    """What is wrong with the balls: one not finite, off the cloth or
    kept in no pocket; at rest, one moving, two overlapping, or
    keglebillard's pins not standing."""
    window = self.__walk_window__
    view, kegler = window.view, window.isKegler()
    table, playing = view.table, window.playing
    found, on, balls = [], [], view.balls
    if sorted(ball.name for ball in balls) != ['red', 'white', 'yellow']:
      found.append('the balls are %r' % (balls,))
    past = PAST_SHOWN if playing else PAST_RESTING
    low = (0.0 if kegler else window.motion.reach()) - past
    for ball in balls:
      if not all(math.isfinite(value) for value in (
          ball.x, ball.y, ball.vx, ball.vy, ball.wx, ball.wy, ball.wz,
          *ball.turn)):
        found.append('a ball is not finite: %r' % (ball,))
      elif isParked(ball.x, ball.y):
        gone = self.offTheTable()
        if not (gone or kegler
                and KegleTable(table).pocketOf(ball) in range(6)):
          found.append('a ball is kept in no pocket: %r' % (ball,))
      elif (low <= ball.x <= table.width - low
            and low <= ball.y <= table.length - low):
        on.append(ball)
      else:
        found.append('a ball is off the cloth: %r' % (ball,))
    if playing:
      return found
    for one, other in itertools.combinations(on, 2):
      gap = math.hypot(one.x - other.x, one.y - other.y)
      if gap < 2.0 * table.radius - PAST_RESTING:
        found.append('%s and %s overlap by %.9f mm at rest' % (
          one.name, other.name, 2.0 * table.radius - gap))
    moving = [ball.name for ball in balls if (
      ball.vx, ball.vy, ball.wx, ball.wy, ball.wz, ball.z, ball.vz
    ) != (0.0,) * 7]
    if moving:
      found.append('at rest %r still move' % (moving,))
    if kegler:
      found.extend(self.pinsWrong())
    return found

  def offTheTable(self) -> bool:
    """Whether a ball may be off the table, over a cushion: a shot of the
    new simulation is shown, or the lag it was is over and its winner
    chooses."""
    window = self.__walk_window__
    lagged = window.mode() == 'game' and window.match().phase == 'choose'
    return (window.playing or lagged) and isinstance(
      window.__play_recorder__, (SteppedRecorder, SteppedKegleRecorder))

  def holdWrong(self) -> list:
    """What is wrong with a drag: a ball still held, a drag moving it,
    though the left button is up or the window is to have let go of it
    (E's menu, a new game, another mode or kind, the room). Asked only
    then: with nothing held the drag it tries moves nothing."""
    if self.__left_down__ and not self.__hold_gone__:
      return []
    window = self.__walk_window__
    view = window.view
    lying = view.balls
    window.drag(0.5 * view.table.width, 0.4 * view.table.length)
    if view.balls != lying:
      return ['a ball is still held: a drag moved it']
    return []

  def pinsWrong(self) -> list:
    """What is wrong with keglebillard's pins at rest: not those the
    balls leave room for, or one not standing."""
    view = self.__walk_window__.view
    rows = view.__pin_rows__
    placed = KegleTable(view.table).pinsPlaced(view.balls)
    if rows is None:
      return [] if len(placed) == 5 else ['all the pins show, %r set up'
                                          % (placed,)]
    found = []
    if sorted(int(row[0]) for row in rows) != sorted(placed):
      found.append('the pins shown are not the %r set up' % (placed,))
    for row in rows:
      up = 1.0 - 2.0 * (row[5] * row[5] + row[6] * row[6])
      if up < 0.999 or row[8] > 1.5:
        found.append('pin %d does not stand at rest' % int(row[0]))
    return found

  def shotWrong(self) -> list:
    """What a shot, a stroke or a drag has left wrong: a replay ended
    with the balls not as they lay before it; with no shot shown, the
    next shot still set up early or 'Fast' still lit; Escape armed or
    the cue shown with no stroke pulled, or a stroke pulled while a
    shot is shown or the room walked; 'Move balls' on in a game, or lit
    otherwise than it is."""
    window = self.__walk_window__
    view, panel, bar = window.view, window.panel, window.toolBar
    found = []
    if not window.playing:
      lie, self.__replay_lie__ = self.__replay_lie__, None
      if lie is not None and view.balls != lie:
        found.append('a replay left the balls not as they lay')
      if window.settingUp() != window.resting():
        found.append('the next shot is set up early, no shot shown')
      if panel.fastButton.isEnabled():
        found.append("'Fast' is lit, no shot shown")
    pulled = window.cancelKey.isEnabled()
    if pulled and (window.playing or window.walking):
      found.append('a stroke is pulled while a shot shows or the room '
                   'is walked')
    if not pulled and (view.sceneValue('stickShown')
                       or view.sceneValue('gaugeShown')):
      found.append('the cue or the speedometer shows, no stroke pulled')
    if pulled and not self.__right_down__:
      found.append('a stroke is pulled, the right button up')
    if window.moving and window.mode() != 'sandbox':
      found.append("'Move balls' is on in a game")
    if bool(bar.moveButton.checked) != bool(window.moving):
      found.append("'Move balls' is lit otherwise than it is")
    if window.moving and not view.sceneValue('moving'):
      found.append("'Move balls' is on and the cloth takes no drag")
    return found

  def cueWrong(self) -> list:
    """What is wrong with the cue ball: in a game not the match's, or
    free to choose; in the sandbox not free; red in three-cushion; or
    none of the balls, or the ball looked from none of them."""
    window = self.__walk_window__
    panel, game = window.panel, window.mode() == 'game'
    found = []
    window.cueBall()
    window.lookBall()
    if game and not window.walking and window.settingUp():
      match = window.match()
      if match.phase in ('play', 'break', 'equalizing'):
        if panel.cueName != match.cueBall():
          found.append('the cue ball is %s, the match plays %s' % (
            panel.cueName, match.cueBall()))
      elif match.phase == 'lag' and panel.cueName == 'red':
        found.append('the cue ball of a lag is red')
    if game == bool(panel.cueFree):
      found.append('the cue ball is free in a game, or not in the '
                   'sandbox')
    if panel.cueName == 'red' and not window.isKegler():
      found.append('the cue ball is red in three-cushion')
    return found

  def engineWrong(self) -> list:
    """What is wrong with the engine the shot just struck is played by:
    not the one chosen, or the other game's. The action that struck it
    chose no other after."""
    window = self.__walk_window__
    recorder = window.__play_recorder__
    due = {('carom', 'classic'): Recorder,
           ('carom', 'stepped'): SteppedRecorder,
           ('kegler', 'classic'): KegleRecorder,
           ('kegler', 'stepped'): SteppedKegleRecorder}[
             window.gameKind(), window.physicsCode()]
    if type(recorder) is due:
      return []
    return ['the shot is played by a %s, not a %s' % (
      type(recorder).__name__, due.__name__)]

  def physicsWrong(self) -> list:
    """What is wrong with the menu 'Physics': another engine ticked than
    plays the strokes."""
    window = self.__walk_window__
    due, found = window.physicsCode(), []
    ticked = [code for code, action in window.__physics_actions__.items()
              if action.isChecked()]
    if ticked != [due]:
      found.append('%r ticked, %s due' % (ticked, due))
    if isinstance(window.engine(), SteppedMotion) != (due == 'stepped'):
      found.append('%s due, the engine is %r' % (due, window.engine()))
    return found

  def replayWrong(self) -> list:
    """What is wrong with 'Replay': lit, and the last shot cannot be
    shown again."""
    window = self.__walk_window__
    lit = window.toolBar.replayButton.isEnabled()
    if lit and not window.canReplay():
      return ["'Replay' is lit and there is nothing to show again"]
    return []

  def boardWrong(self) -> list:
    """What is wrong with the club boards: the one shown over the
    table not the one the window has; in a game not the match's points,
    names or player at the table, or without a line; in the sandbox
    not the sandbox's; both not free in the room before a table was sat
    down to; a blank left unfilled in the line or the status."""
    window = self.__walk_window__
    live, idle = window.boards()
    book, found = window.phrasebook(), []
    shown = window.view.sceneValue('liveBoard')
    for key in ('title', 'line', 'at', 'tone'):
      if shown[key] != live[key]:
        found.append('the board shows %s %r, the window has %r' % (
          key, shown[key], live[key]))
    free = book.said('board.free')
    if window.walking and not window.satDown:
      if (live['title'], idle['title']) != (free, free):
        found.append('a board is not free, no table sat down to')
    elif window.mode() == 'game':
      match = window.match()
      at = -1
      if match.phase in ('play', 'break', 'equalizing'):
        at = match.current
      if (list(live['points']), list(live['names']), live['at']) != (
          list(match.scores), list(match.names), at):
        found.append('the board is not the match: %r' % (live,))
      if not live['line']:
        found.append('the board has no line')
    elif live['title'] != book.said('board.sandbox'):
      found.append("the sandbox's board is titled %r" % (live['title'],))
    if '{' in live['line'] or '{' in window.panel.status:
      found.append('a blank is left: %r, %r' % (live['line'],
                                                 window.panel.status))
    return found

  def deadEnd(self) -> list:
    """Whether the table at rest leaves the player nothing to do: no
    stroke and no choice. A cue ball waiting in its pocket in the
    sandbox is none: another may be chosen or red dragged off the
    spot."""
    window = self.__walk_window__
    panel, game = window.panel, window.mode() == 'game'
    phase = window.match().phase
    if window.moving or window.view.sceneValue('moving'):
      return []
    if game and phase == 'over':
      return []
    choices = [name for name, button in (
      ('choose', panel.breakButton), ('red', panel.redButton))
               if button.isVisible() and button.isEnabled()]
    if game and phase == 'choose':
      return [] if 'choose' in choices else [
        'the lag is won and no choice is offered']
    if window._strikes() or (game and 'red' in choices):
      return []
    if not game and isParked(window.cueBall().x, window.cueBall().y):
      return []
    return ['a dead end: no stroke and no choice; phase %s, resting %s, '
            'balls %r' % (phase, window.resting(), window.view.balls)]

  def leftOver(self) -> list:
    """What the last action, having begun a game, a mode, a kind or the
    room anew, has left over of what was before: a shot shown, a
    stroke, red being placed, 'Move balls' (but for a new game or
    kind), the mark, the 'History', 'Replay', the call, the counter,
    the mulligan, white's lag shot; in the room, the aim; at a table,
    the room. A ball still held is 'holdWrong's, asked after every
    action."""
    window, change = self.__walk_window__, self.__walk_change__
    view, panel = window.view, window.panel
    if not change:
      return []
    found = []
    if window.playing:
      found.append('a shot is still shown')
    if window.cancelKey.isEnabled():
      found.append('a stroke is still pulled')
    if view.sceneValue('moving') and not window.moving:
      found.append('red is still being placed')
    if window.moving and change not in ('new', 'kind'):
      found.append("'Move balls' is still on")
    if change == 'leave':
      if not window.walking:
        found.append('the table is not left')
      if view.sceneValue('aiming') or view.sceneValue('trenchesShown'):
        found.append('the aim still shows in the room')
      return ['%s left over: %s' % (change, one) for one in found]
    if window.walking:
      found.append('the room is still walked')
    if window.markPlace() is not None or window.ghosting:
      found.append('the mark')
    if window.__shot_history__:
      found.append("the 'History'")
    if window.canReplay():
      found.append("'Replay'")
    if panel.callWords or view.sceneValue('counterText'):
      found.append('the call or the counter')
    if window.__mulligan_balls__ is not None and change != 'mode':
      found.append('the mulligan')
    lag = window.mode() == 'game' and window.match().phase == 'lag'
    if lag and panel.cueName != 'white':
      found.append("white's lag shot")
    return ['%s left over: %s' % (change, one) for one in found]
