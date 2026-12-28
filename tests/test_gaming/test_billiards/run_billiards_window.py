"""
RunBilliardsWindow covers 'BilliardsApp', its 'BilliardsWindow' and the
'TableView' in it: the window opens titled; the scene loads without
errors and is given the table's sizes and pieces, the pin's shape made
anew as the game changes, the balls where the game opens them and turned
as they lie, and the twenty diamonds; places and turns on the table turn
into the scene's, the cloth's middle at the origin and the head end
away; resting, the camera turns round the cue ball and the aim shows; a
game lags, breaks and calls the user's first break a point, the call
shown as the point is made, before all rest; the last shot replays, the
balls then as they lay; the sandbox calls shots, takes them back (a
mulligan) with their mark, even under way, moves balls and respots them;
the keys A, D, W and S turn the aim and tilt the camera by the aim step;
looking from the ghost carries it round its ball as the view turns, and
leaves it there; the camera looks from any ball, chosen or tapped, and
on another than the cue ball 'Mark' marks a ghost ball two radii behind
it, kept until the shot; 'Top view' swaps the camera's view and the view
from above, the table's length across it; 'Field of view' sets how much
the camera takes in; the aim line follows the shot's speed; while the
full map shows, the point struck is chosen on the ball's face; new balls
move in the scene. Seen from above, a shot is drawn as it goes, the cue
ball's way bold with the hand behind it, until the balls are laid anew;
'Hand' shows the hand or not. While the balls lie as a game opens, 'Left
spot' and 'Right spot' lay the cue ball either side of the head spot,
the side kept by 'Reset'. With the frames running, 'New game' and
'Reset' lay the balls anew mid-shot. 'Unfolded' shows the map of the
table unfolded beside it, lit, the arc from the cue ball along the
camera's heading, bending the way of the English, its caption naming
the English once the engine has played the shot; again, it hides. 'Full
map' shows 7 by 7 tables instead of the table, every ball in every copy;
again, the table is back. The next shot takes the last one's trails away
as it is struck, and draws only the ways of the balls moving in it. A
press on the full map leaves the aim as it is; a drag turns it about the
cue ball as the pointer turns about it. A shot struck otherwise than by
the stroke ('shoot', the tests' own way) is watched from above, the
table shown in the full map's place, the cushions the cue ball meets
counted over the view; at rest the view is as it was, the map back. The
stroke is the only way a player makes a shot (the user), a spring: the
right button pulled back draws the cue, the speedometer showing how
hard; let go, the cue ball is struck so, watched from where the player
stands; a left click or Escape calls it off. The next shot may be set up
as soon as its cue ball lies still and the shot's outcome is settled, a
stroke begun before all rest refused behind a barrier: not before the
last ball meeting has been shown, though the ball played next lay still
from the start, nor while a ball rolls at a pin it stops short of. As
the view comes back to the cue ball after a shot, the camera heads at
the nearest ball no pin is in the way of, or past the pins, its pitch
kept, also gliding back from a stroke's shot; a replay, a mulligan and
red in hand leave the player's heading; and facing the foot keeps the
pitch as well. The arrow keys move the point struck, End
takes the middle again. 'Sound' turns the sounds off and on. After
'Mark' when it shows, '▸▸ Fast' held down plays the shot under way five
times as fast, as long as it is held; greyed out between shots. The full
map draws the cue ball's way as the engine plays the shot aimed, once it
comes. 'Skip lag' lets a coin decide who breaks. The score shows on the
club board over the table, both players, their points and the distance;
the panel keeps its rows as data. The corner's menu brings the last
shot's ways back, clears them and lists the game's shots. Keglebillard
is laid out as a look in the sandbox, its pins knocked over and set up
again, and played as a game of its own. The room is walked, the cue in
the inventory, a table sat down to by its menu and left again. The
window speaks the language set, Danish, French, Korean or Flemish as
well as English, and keeps none that is only set. The flow of a game
and a shot: 'Sandbox' pressed while a shot is shown lets it go, the
balls at rest as before it; chosen at a table in the room it opens on
the sandbox's own layout, and from a keglebillard game red is its cue
ball; 'Replay' ends with the game, the mode or the kind its shot was
played in; no choice is offered or taken while a shot or a replay is
shown; a mulligan after a debug fling takes the shot and the fling out
of the History; a new game, another mode or kind and E's menu call a
stroke pulled back off; a mark goes with the cue ball it was made for;
a shot the engine cuts at its limit ends with the balls stopped where
they lie; one the engine cannot play is let go, raising once; and a map
switched on after the shot aimed was played shows it as played at
once. The club boards: both free while the room is walked before any
table is sat down to; the line the last call, a lag skipped, only until
the game, the mode or the kind is left; each player beside the ball he
plays; the inning or the series the one the player at the table is in,
the player of an equalizing inning lit. The languages: what was said
before another is spoken, the call kept, the counter, the 'History',
the call under a map, is said again in it; the status reads as
sentences in each; the menus come back to English whatever Qt hands
out between; and the menu 'Language' keeps what it is told, in settings
of the test's own. Keglebillard's rules in the window: its lag is
called by its own referee, citing DDBU's section 2; while red rests
frozen to a ball, or lies on the spot of a white gone into a pocket,
the player at the table chooses 'New layout' or 'Play on', the series
going on either way; and a white waiting in its pocket for its spot is
neither looked from, marked against nor struck, and is back on the spot
once a shot, or in the sandbox a drag, has freed it; and a ball come to
rest in a pocket's mouth rests, struck again as any other. The second
round of the same day: a shot played that the referee cannot call is
let go once, as one the engine cannot play, in the sandbox, in a game
and under a map; at a game's lag the board's line says that a shot was
not played, or that the lag is played again, until white's shot is set
for the new one; a ball held in a drag is let go of as the balls are
laid anew, the mode or the kind changes, the table is left, the drag
is switched off or E's menu comes up over it, and by a click on
'Replay' itself, so that 'Replay' never stands lit and dead, and where
the balls stay as they lie keglebillard's pins are set up for them; a
call that cannot be made is raised once though a map switched on late
asks for it again; in a game,
too, a shot cut at the engine's limit leaves the balls stopped and the
game going on, and one let go after its call was counted leaves the
game as kept; and a table left that was never sat down to still shows
its game on its board; and the cue ball dragged flush into a corner
and stroked along the cushion comes to rest in good time. The menu
'Physics' has both games played by the engine as before or by the new
simulation, and keeps the choice; the stroke, its trenches, the maps'
ways and the computer's strokes are then that engine's, a stroke under
way playing out by the one it was struck in; the window waits for
nothing while the new one is made ready, the status saying so, and
neither does a stroke of the one as before; trenches of an aim no longer
taken are never drawn; the new one not to be had, the window opens and
plays on by the one as before, and says so. The computer opponent's
process is made
ready before it is asked for a stroke; it begins to think as the player
could set up his own next shot, of the balls as they will lie, strikes
once all rest the stroke it would have come to then, and thinks anew, or
no more, as the opponent, the engine or the game is changed meanwhile. A
ball that goes off the table is seen to fall to the room's floor, and
heard, and is put back, in a game by the referee, in the sandbox as he
would, shown again by a replay and taken back by a mulligan.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import contextlib
import gc
import io
import math
import tempfile
import time
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QPointF, QSettings, Qt
from PySide6.QtGui import QMouseEvent, QVector3D
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest

from worQt.gaming.billiards import STILL, Ball, Call, CaromTable
from worQt.gaming.billiards import BallDesign, Clearance
from worQt.gaming.billiards import Formation
from worQt.gaming.billiards import Shot, Touch
from worQt.gaming.billiards import KegleCall, KegleGame, KegleRecorder
from worQt.gaming.billiards import KegleReferee, KegleTable, Phrasebook
from worQt.gaming.billiards import Motion, Recorder, Skill
from worQt.gaming.billiards import SteppedKegleRecorder
from worQt.gaming.billiards import SteppedMotion, SteppedRecorder
from worQt.gaming.billiards import SteppedTrenches
from worQt.gaming.billiards import Streak, turnOf
from worQt.gaming.billiards._carom_table import isParked
from worQt.gaming.billiards.gui import BilliardsApp, BilliardsWindow, Prism
from worQt.gaming.billiards.gui import STROKE_MOST, savedLanguage
from worQt.gaming.billiards.gui import savedBallDesign, savedOpening
from worQt.gaming.billiards.gui import savedPhysics, savedRules

from . import LIFTED_BREAK_AIM, BilliardsWidgetTest, breakAim

#  The names the window keeps its settings under, the language chosen
#  among them ('BilliardsWindow.chooseLanguage').
SETTINGS = ('worQt', 'billiards')
#  How long a map is given to show the shot aimed as the engine plays
#  it, in ms: its three workers are processes of their own, and on a
#  machine busy with other tests the 8 s once given ran out (once, of
#  many runs). A wait for the way to be there: it costs nothing where
#  the workers answer in their usual fraction of a second.
WORKED = 60000


def upOf(row: tuple) -> float:
  """How far up a pin's axis points as a sample holds it, a share: one
  upright, nought lying."""
  return 1.0 - 2.0 * (row[5] * row[5] + row[6] * row[6])


def hasHangul(text: str) -> bool:
  """Whether 'text' holds a Korean letter, a syllable or one of its
  parts: what the club board's own 5 by 7 glyphs cannot draw."""
  return any('\uac00' <= letter <= '\ud7a3'
             or '\u1100' <= letter <= '\u11ff'
             or '\u3130' <= letter <= '\u318f' for letter in text)


class RunBilliardsWindow(BilliardsWidgetTest):
  """Tests for 'BilliardsWindow' and its 'TableView'."""

  #  Sixty-three tests, a window each ('run_language_kept' two, one
  #  after the other), each loading its scene and spawning its shot
  #  worker, its three previewers and its sounds, some playing shots
  #  out. Offscreen, where nothing is drawn, thirty-seven of them took
  #  some 130 s together on a quiet machine, 2.5 to 5 s a window, and up
  #  to 220 s on a busy one; forty-four took 300 s on a busy one, its
  #  load average 17, 4.5 to 13 s a window, and 475 s on a very busy
  #  one, its load average 22 to 27; fifty-four took 223 s, the load
  #  average 4 to 12, and all fifty-eight 229 s, the load average 4 to
  #  9 (2026-12-24). The real display, drawing each scene, has not been
  #  timed since they were twenty-seven ('some four seconds apiece',
  #  270 s allowed, ten a window): 915 s allows each window that and
  #  some, as 780 s did the fifty-five, 840 s the fifty-eight and 855 s
  #  the fifty-nine; the four added last (2026-12-25: the outcome
  #  settled, a ball rolling at a pin, the first aim, the pitch kept
  #  facing the foot) took 4 to 14 s each offscreen, 31 s together, the
  #  load average 4 to 9; the five of the engines (2026-12-26) allow
  #  for fifteen a window more, and so do the five of the computer
  #  thinking early and of a ball off the table (2026-12-27), 6 to 35 s
  #  each offscreen on one busy core. A test added here adds a window.
  __time_out__ = 1125.0

  #  The windows a test opened ('openWindow'): 'tearDown' closes those
  #  it left showing.
  __opened_windows__ = ()

  def setUp(self) -> None:
    """The 'setUp' method keeps the settings, where 'BilliardsWindow.
    chooseLanguage' writes the language, in a folder of the test's own,
    the usual one put back after it, so that no test here reads or
    writes the user's; a system that cannot keep them elsewhere fails
    the test at once."""
    super().setUp()
    native, user = QSettings.Format.NativeFormat, QSettings.Scope.UserScope
    usual = Path(QSettings(*SETTINGS).fileName()).parent.parent
    folder = tempfile.TemporaryDirectory()
    self.addCleanup(folder.cleanup)
    self.addCleanup(QSettings.setPath, native, user, str(usual))
    QSettings.setPath(native, user, folder.name)
    kept = Path(QSettings(*SETTINGS).fileName())
    self.assertIn(Path(folder.name), kept.parents)

  def tearDown(self) -> None:
    """The 'tearDown' method closes the windows the test opened and
    left showing, a failed test's, which never came to close its own,
    so that their workers and sounds end with them."""
    opened, self.__opened_windows__ = self.__opened_windows__, ()
    try:
      for window in opened:
        if window.isVisible():
          window.close()
    finally:
      super().tearDown()

  def openWindow(self) -> BilliardsWindow:
    """The window, shown live, its scene loaded."""
    window = BilliardsWindow()
    self.__opened_windows__ = (*self.__opened_windows__, window)
    self.showLive(window)
    view = window.view
    self.assertTrue(self.waitUntil(lambda: view.loaded, 10000))
    return window

  def run_opens(self) -> None:
    """It opens titled, its scene loaded without errors."""
    window = self.openWindow()
    self.assertEqual(window.windowTitle(), 'Three-cushion')
    self.assertEqual(window.view.problems, ())
    self.assertIsNotNone(window.view.rootObject())
    self.assertIs(BilliardsApp.__window_class__, BilliardsWindow)
    window.close()

  def run_scene_values(self) -> None:
    """The scene has the table's sizes, the balls where they lie, at
    the lag as a game opens, the twenty diamonds and the shapes of both
    tables and the cue; the pin's shape is not among them: it is the
    scene's 'pinShape', made anew as the game changes (the user,
    2026-11-16: a shape a pin drew is drawn by none made later)."""
    window = self.openWindow()
    view = window.view
    table = view.table
    self.assertEqual(table, CaromTable())
    self.assertAlmostEqual(view.sceneValue('tableLength'), 2840.0, 9)
    self.assertAlmostEqual(view.sceneValue('tableWidth'), 1420.0, 9)
    self.assertAlmostEqual(view.sceneValue('ballRadius'), 30.75, 9)
    self.assertEqual(view.balls, table.lagPosition())
    for ball in view.balls:
      place = view.sceneValue('%sPlace' % ball.name)
      wanted = view.scenePlace(ball.x, ball.y, table.radius)
      self.assertAlmostEqual(place.x(), wanted.x(), 3)
      self.assertAlmostEqual(place.y(), wanted.y(), 3)
      self.assertAlmostEqual(place.z(), wanted.z(), 3)
    self.assertEqual(len(view.sceneValue('diamondPlaces')), 20)
    self.assertAlmostEqual(view.sceneValue('cushionTop'), table.top, 9)
    shapes = view.sceneValue('shapes')
    self.assertEqual(sorted(shapes), [
      'apron', 'caromChairLeather', 'caromChairWood', 'corner',
      'cueButt', 'cueFerrule', 'cueShaft', 'cueTip',
      'cushionLong', 'cushionLongNotched', 'cushionShort',
      'cushionShortNotched', 'diamond', 'keglerChairLeather',
      'keglerChairWood', 'pedestal', 'pocketLeather', 'railLong',
      'railShort'])
    for shape in shapes.values():
      self.assertIsInstance(shape, Prism)
    first = view.sceneValue('pinShape')
    self.assertIsInstance(first, Prism)
    window.showKegler()
    second = view.sceneValue('pinShape')
    self.assertIsInstance(second, Prism)
    self.assertIsNot(second, first)
    window.close()

  def run_scene_turns(self) -> None:
    """Each ball's turn reaches the scene, the table's 'y' the scene's
    negative 'z', its up the scene's 'y'."""
    window = self.openWindow()
    view = window.view
    for ball in view.balls:
      turn = view.sceneValue('%sTurn' % ball.name)
      w, x, y, z = ball.turn
      self.assertAlmostEqual(turn.scalar(), w, 5)
      self.assertAlmostEqual(turn.x(), x, 5)
      self.assertAlmostEqual(turn.y(), z, 5)
      self.assertAlmostEqual(turn.z(), -y, 5)
    up = view.sceneTurn(turnOf(90.0, 0.0, 0.0, 1.0))
    turned = up.rotatedVector(QVector3D(1.0, 0.0, 0.0))
    self.assertAlmostEqual(turned.x(), 0.0, 5)
    self.assertAlmostEqual(turned.z(), -1.0, 5)
    window.close()

  def run_scene_place(self) -> None:
    """The cloth's middle is the origin, x across, the head end away,
    height up."""
    window = self.openWindow()
    view = window.view
    middle = view.scenePlace(710.0, 1420.0, 0.0)
    self.assertEqual((middle.x(), middle.y(), middle.z()), (0.0, 0.0, 0.0))
    head = view.scenePlace(0.0, 2840.0, 30.0)
    self.assertEqual((head.x(), head.y(), head.z()), (-710.0, 30.0, -1420.0))
    window.close()

  def settle(self, window: BilliardsWindow) -> None:
    """Shows the shot under way played out, all at rest."""
    window.finish()
    self.assertTrue(window.resting())

  def run_aiming(self) -> None:
    """Resting, the camera turns round the cue ball and the aim shows,
    the trenches with it, ball 1's at least (the user); aimed at red,
    red's too, each in its ball's tint, and a clear copy of the cue ball
    where it meets red (the user); in the sandbox,
    choosing yellow moves both to it; the camera faces down the table at
    first."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    self.assertTrue(panel.ready)
    self.assertTrue(view.sceneValue('aiming'))
    window.tick()
    self.assertTrue(view.sceneValue('trenchesShown'))
    self.assertGreaterEqual(len(view.sceneValue('trenchNames')), 1)
    red = {ball.name: ball for ball in view.balls}['red']
    radius = view.table.radius
    view.faceCamera(red.x - window.cueBall().x, red.y - window.cueBall().y)
    self.wait(50)
    window.tick()
    self.assertTrue(view.sceneValue('impactShown'))
    self.assertEqual(list(view.sceneValue('trenchNames'))[:2],
                     ['white', 'red'])
    impact = view.sceneValue('impactPlace')
    self.assertAlmostEqual(
      (impact - view.scenePlace(red.x, red.y, radius)).length(),
      2.0 * radius, 2)
    white = window.cueBall()
    focus = view.sceneValue('cameraFocus')
    self.assertAlmostEqual(focus.x(), white.x - 0.5 * view.table.width, 3)
    heading = view.cameraHeading()
    self.assertAlmostEqual(math.hypot(*heading), 1.0, 9)
    self.assertLess(heading[1], -0.9)
    self.click(window.toolBar.sandboxButton)
    self.click(panel.yellowButton)
    self.assertEqual(panel.cueName, 'yellow')
    self.assertTrue(panel.yellowButton.checked)
    self.assertFalse(panel.whiteButton.checked)
    yellow = window.cueBall()
    focus = view.sceneValue('cameraFocus')
    self.assertAlmostEqual(focus.x(), yellow.x - 0.5 * view.table.width,
                           3)
    window.close()

  def run_game(self) -> None:
    """A game opens on the lag, the cue ball fixed; white's lag shot is
    set, then yellow's strikes both; the winner chooses to break and plays
    white from spot 4 or 5; the user's first break is called a point and
    he plays on, the score shown. Should the lag name no winner (cloth
    and cushions are retuned now and then), the balls lie for the lag
    again and it is skipped, white's player breaking, so that the break
    and the point are played either way."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    self.assertEqual(window.mode(), 'game')
    self.assertEqual(window.match().phase, 'lag')
    self.assertFalse(panel.cueFree)
    self.assertEqual(view.balls, view.table.lagPosition())
    panel.picker.setHit(0.4, 0.0)
    panel.powerSlider.quantity = 1.6
    window.shoot(0.0, -1.0)
    self.assertEqual(panel.cueName, 'yellow')
    self.assertTrue(window.resting())
    panel.powerSlider.quantity = 1.5
    window.shoot(0.0, -1.0)
    self.assertFalse(window.resting())
    self.settle(window)
    match = window.match()
    self.assertIn(match.phase, ('choose', 'lag'))
    if match.phase == 'choose':
      self.assertIn('wins the lag', panel.callWords)
      self.assertTrue(panel.breakButton.isVisibleTo(panel))
      self.click(panel.breakButton)
    else:
      self.assertEqual(view.balls, view.table.lagPosition())
      self.assertEqual(panel.cueName, 'white')
      window.skipLag('white')
    match = window.match()
    self.assertEqual(match.phase, 'break')
    self.assertEqual(match.cueBall(), 'white')
    self.assertEqual(view.balls, view.table.openingFor('white', 4))
    self.click(panel.spotFiveButton)
    self.assertEqual(view.balls, view.table.openingFor('white', 5))
    self.click(panel.spotFourButton)
    white, yellow, red = view.balls
    panel.picker.setHit(0.38, -0.26)
    panel.powerSlider.quantity = 4.0
    window.shoot(*breakAim(white, red, view.table.radius,
                           LIFTED_BREAK_AIM))
    self.assertFalse(window.toolBar.replayButton.isEnabled())
    self.assertTrue(self.waitUntil(lambda: window.recording().over, 10000))
    called = 0.0
    while window.playing and not window.callShown and called < 30.0:
      window.advance(0.01)
      called += 0.01
    self.assertTrue(window.playing)
    self.assertIn('Point', panel.callWords)
    self.assertEqual(window.match().run, 0)
    self.settle(window)
    self.assertIn('Point', panel.callWords)
    match = window.match()
    self.assertEqual((match.phase, match.run), ('play', 1))
    self.assertEqual(panel.scoreRows[match.current][2], '1')
    window.close()

  def run_replay(self) -> None:
    """The last shot replays from the moment it was struck, the call
    cleared until it is made again; then the balls lie as they did; 'Replay'
    is greyed out while a shot is shown, and once the game, the mode or
    the kind the shot was played in is left: 'Reset', 'Game', 'Sandbox'
    and 'Kegler' each leave nothing to replay (the old shot was shown
    again on the new layout, its call left standing in the new game)."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel, bar = window.view, window.panel, window.toolBar
    self.click(bar.sandboxButton)
    self.assertFalse(bar.replayButton.isEnabled())
    panel.powerSlider.quantity = 2.0
    window.shoot(0.0, -1.0)
    self.settle(window)
    words, lying = panel.callWords, view.balls
    self.assertTrue(bar.replayButton.isEnabled())
    self.click(bar.replayButton)
    self.assertTrue(window.playing)
    self.assertFalse(bar.replayButton.isEnabled())
    self.assertEqual(panel.callWords, '')
    self.assertEqual(view.balls, window.recording().ballsAt(0.0))
    window.advance(0.5)
    self.assertNotEqual(view.balls, lying)
    window.finish()
    self.assertFalse(window.playing)
    self.assertEqual(view.balls, lying)
    self.assertEqual(panel.callWords, words)
    self.assertTrue(bar.replayButton.isEnabled())
    for leaving in (bar.resetButton, bar.gameButton, bar.sandboxButton,
                    bar.kegleButton):
      self.click(leaving)
      self.assertFalse(window.canReplay())
      self.assertFalse(bar.replayButton.isEnabled())
      window.replay()
      self.assertFalse(window.playing)
      self.assertEqual(panel.callWords, '')
      if window.mode() == 'game':
        window.skipLag('white')
        self.assertFalse(bar.replayButton.isEnabled())
      if not window.isKegler():
        window.shoot(0.0, -1.0)
        self.settle(window)
        self.assertTrue(bar.replayButton.isEnabled())
    window.close()

  def run_sandbox_mid_shot(self) -> None:
    """'Sandbox' pressed while a shot is shown lets the shot go: the
    balls lie at rest as before it and may be struck again, from the
    sandbox and from a game alike, in keglebillard the pins standing
    again (they stayed as last shown, mid-roll, their speeds and all,
    nothing to be struck, moved or taken back until 'Reset')."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel, bar = window.view, window.panel, window.toolBar
    self.click(bar.sandboxButton)
    self.click(bar.resetButton)
    panel.powerSlider.quantity = 3.0
    for mode in ('sandbox', 'game'):
      if mode == 'game':
        self.click(bar.gameButton)
        window.skipLag('white')
      before = view.balls
      window.shoot(0.3, -1.0)
      self.assertTrue(self.waitUntil(
        lambda: window.recording().count() > 300, 10000))
      window.advance(0.25)
      self.assertNotEqual(view.balls, before)
      self.click(bar.sandboxButton)
      self.assertEqual(window.mode(), 'sandbox')
      self.assertFalse(window.playing)
      self.assertEqual(view.balls, before)
      self.assertTrue(window.resting())
      self.assertTrue(panel.ready)
      window.shoot(0.0, -1.0)
      self.assertTrue(window.playing)
      self.settle(window)
    window.showKegler()
    before = view.balls
    red = before[2]
    x, y = KegleTable(view.table).pinSpots()[2]
    panel.picker.setHit(0.2, 0.0)
    window.shoot(x - red.x + 4.0, y - red.y)
    deadline = time.monotonic() + 90.0
    while window.playing and time.monotonic() < deadline:
      window.advance(0.05)
      if any(upOf(row) < 0.9 for row in view.__pin_rows__):
        break
      self.wait(5)
    self.assertTrue(window.playing)
    self.assertTrue(any(upOf(row) < 0.9 for row in view.__pin_rows__))
    self.click(bar.sandboxButton)
    self.assertFalse(window.playing)
    self.assertEqual(view.balls, before)
    self.assertEqual([upOf(row) for row in view.__pin_rows__], [1.0] * 5)
    self.assertTrue(window.resting())
    window.close()

  def run_sandbox_opens(self) -> None:
    """'Sandbox' chosen at a table in the room opens on the sandbox's
    own layout, whatever was played before: keglebillard's opening, red
    the cue ball; three-cushion's for the cue ball chosen (it opened on
    the lag's layout, white the cue ball, a game being what was left).
    The toolbar's 'Sandbox' leaves the balls as they lie, and coming
    from a keglebillard game makes red the cue ball, as nothing in the
    panel can."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel, bar = window.view, window.panel, window.toolBar
    table = view.table
    window.enterRoom()
    self.actionOf(window.startMenu('kegler'), 'Sandbox').trigger()
    self.assertFalse(window.walking)
    self.assertEqual((window.isKegler(), window.mode()), (True, 'sandbox'))
    self.assertEqual(view.balls, KegleTable(table).opening())
    self.assertEqual(panel.cueName, 'red')
    self.assertTrue(window.resting())
    self.actionOf(window.tableMenu(), 'Leave the table').trigger()
    self.actionOf(window.startMenu('carom'), 'Play a game').trigger()
    self.assertEqual((window.isKegler(), window.mode()), (False, 'game'))
    self.assertEqual(view.balls, table.lagPosition())
    self.actionOf(window.tableMenu(), 'Leave the table').trigger()
    self.actionOf(window.startMenu('carom'), 'Sandbox').trigger()
    self.assertEqual((window.isKegler(), window.mode()), (False, 'sandbox'))
    self.assertEqual(view.balls, table.openingFor(panel.cueName, 4))
    self.assertEqual(window.openingSpot(), 4)
    self.actionOf(window.tableMenu(), 'Leave the table').trigger()
    self.actionOf(window.startMenu('kegler'), 'Play a game').trigger()
    self.assertEqual((window.isKegler(), window.mode()), (True, 'game'))
    self.assertEqual(window.match().phase, 'lag')
    self.assertEqual(panel.cueName, 'white')
    lag = view.balls
    self.assertEqual(lag, table.lagPosition())
    self.click(bar.sandboxButton)
    self.assertEqual(window.mode(), 'sandbox')
    self.assertEqual(view.balls, lag)
    self.assertEqual(panel.cueName, 'red')
    window.close()

  def lagPlayed(self, window: BilliardsWindow) -> None:
    """Plays the lag of 'window's game out, both balls straight down
    the table, to where its winner is asked who breaks or lays out;
    should the lag name no winner (cloth and cushions are retuned now
    and then), white's player is given it, the lag there to be shown
    again all the same."""
    panel = window.panel
    panel.picker.setHit(0.4, 0.0)
    panel.powerSlider.quantity = 1.6
    window.shoot(0.0, -1.0)
    panel.powerSlider.quantity = 1.5
    window.shoot(0.0, -1.0)
    self.assertTrue(window.playing)
    self.assertTrue(panel.skipButton.isHidden())
    self.settle(window)
    if window.match().phase == 'lag' and window.isKegler():
      window.__kegle_game__ = window.kegleGame().lagged('white')
    elif window.match().phase == 'lag':
      window.__window_match__ = window.match().lagged('white')
    window.refresh()
    self.assertEqual(window.match().phase, 'choose')

  def run_choices_while_shown(self) -> None:
    """No choice is offered or taken while a shot or a replay is shown:
    'Skip lag' hides as the lag is struck; who breaks is asked once the
    lag rests, not while it is shown again, whatever has the panel shown
    anew meanwhile, and choosing then does nothing (the opening was laid
    under the replay, which put the lag's balls back over it, the break
    to be struck from there); in keglebillard, who lays out, the
    same."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    for kind in ('carom', 'kegler'):
      window.setKind(kind)
      self.assertEqual(window.match().phase, 'lag')
      self.assertFalse(panel.skipButton.isHidden())
      self.lagPlayed(window)
      self.assertTrue(panel.breakButton.isVisibleTo(panel))
      lying = view.balls
      window.replay()
      self.assertTrue(window.playing)
      self.assertFalse(panel.breakButton.isVisibleTo(panel))
      panel.chooseLook('red')
      self.assertFalse(panel.breakButton.isVisibleTo(panel))
      window.chooseBreak(True)
      self.assertEqual(window.match().phase, 'choose')
      window.finish()
      self.assertFalse(window.playing)
      self.assertEqual(view.balls, lying)
      self.assertTrue(panel.breakButton.isVisibleTo(panel))
      self.click(panel.breakButton)
      self.assertNotIn(window.match().phase, ('lag', 'choose'))
      self.assertNotEqual(view.balls, lying)
    window.close()

  def run_sandbox(self) -> None:
    """In the sandbox any ball is struck, the shot still called;
    'Mulligan' lays the balls as they were; 'Move balls' drags one frozen to
    another, and 'Respot' puts them on their spots, white on yellow's,
    spot 2, yellow lying on white's, spot 3."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel, bar = window.view, window.panel, window.toolBar
    self.click(bar.sandboxButton)
    self.assertEqual(window.mode(), 'sandbox')
    self.assertTrue(panel.cueFree)
    self.assertTrue(bar.mulliganButton.isEnabled())
    self.click(bar.resetButton)
    before = view.balls
    self.assertEqual(before, view.table.opening())
    panel.powerSlider.quantity = 2.0
    window.shoot(0.0, -1.0)
    self.settle(window)
    self.assertIn('missed', panel.callWords)
    self.click(bar.mulliganButton)
    self.assertEqual(view.balls, before)
    window.shoot(0.0, -1.0)
    window.advance(0.2)
    self.click(bar.mulliganButton)
    self.assertFalse(window.playing)
    self.assertEqual(view.balls, before)
    self.assertTrue(window.resting())
    self.click(bar.moveButton)
    self.assertTrue(window.moving)
    self.assertTrue(view.sceneValue('moving'))
    named = {ball.name: ball for ball in view.balls}
    white, red = named['white'], named['red']
    radius = view.table.radius
    window.grab(white.x + 5.0, white.y)
    window.drag(red.x + 2.0 * radius + 0.05, red.y)
    window.letGo()
    self.assertTrue(panel.respotButton.isVisibleTo(panel))
    self.click(panel.respotButton)
    named = {ball.name: ball for ball in view.balls}
    self.assertEqual((named['white'].x, named['white'].y),
                     view.table.spot(2))
    self.assertEqual((named['red'].x, named['red'].y), view.table.spot(1))
    self.click(bar.gameButton)
    self.assertFalse(window.moving)
    self.assertEqual(window.match().phase, 'lag')
    window.close()

  def run_look_and_mark(self) -> None:
    """Looking from the red, the camera turns round it and 'Mark' shows;
    marking leaves a ghost of the cue ball two radii behind the red,
    against the aim, in the cue ball's colour; looking from the cue ball
    again keeps it, 'Mark' hidden again; a tap near a ball
    looks from it, one far from all does nothing; the shot takes the
    mark away. A mark goes with the cue ball it was made for: another
    ball made the cue ball takes it away, the ghost no longer to be
    looked from (it stayed, in the old cue ball's colour, marked against
    the new cue ball itself), and a mulligan does not bring back the
    mark of a shot played with another cue ball."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    self.click(window.toolBar.sandboxButton)
    self.assertTrue(panel.markButton.isHidden())
    self.click(panel.lookRedButton)
    self.assertEqual(panel.lookName, 'red')
    self.assertEqual(panel.cueName, 'white')
    self.assertTrue(panel.marking())
    self.assertFalse(panel.markButton.isHidden())
    red = window.lookBall()
    focus = view.sceneValue('cameraFocus')
    wanted = view.scenePlace(red.x, red.y, view.table.radius)
    self.assertAlmostEqual(focus.x(), wanted.x(), 3)
    self.assertAlmostEqual(focus.z(), wanted.z(), 3)
    self.assertIsNone(window.markPlace())
    window.mark(0.6, 0.8)
    x, y = window.markPlace()
    apart = 2.0 * view.table.radius
    self.assertAlmostEqual(x, red.x - 0.6 * apart, 9)
    self.assertAlmostEqual(y, red.y - 0.8 * apart, 9)
    self.assertTrue(view.sceneValue('markShown'))
    self.assertEqual(view.sceneValue('markColor').name(), '#f2ecd9')
    self.assertFalse(window.playing)
    white = window.cueBall()
    window.tapTable(white.x + 10.0, white.y - 5.0)
    self.assertEqual(panel.lookName, 'white')
    self.assertTrue(panel.markButton.isHidden())
    self.assertEqual(window.markPlace(), (x, y))
    window.tapTable(white.x + 300.0, white.y)
    self.assertEqual(panel.lookName, 'white')
    window.mark(0.0, 1.0)
    self.assertEqual(window.markPlace(), (x, y))
    window.shoot(0.0, -1.0)
    self.assertIsNone(window.markPlace())
    self.assertFalse(view.sceneValue('markShown'))
    self.settle(window)
    for mulligan in (False, True):
      self.click(panel.whiteButton)
      self.click(panel.lookYellowButton)
      window.mark(0.0, -1.0)
      self.assertEqual(window.markBall(), 'yellow')
      self.assertTrue(view.sceneValue('markShown'))
      self.assertTrue(panel.lookGhostButton.isEnabled())
      if mulligan:
        self.click(panel.lookWhiteButton)
        window.shoot(0.0, 1.0)
        self.settle(window)
      self.click(panel.yellowButton)
      self.assertEqual(panel.cueName, 'yellow')
      if mulligan:
        self.click(window.toolBar.mulliganButton)
      self.assertIsNone(window.markPlace())
      self.assertEqual(window.markBall(), '')
      self.assertFalse(view.sceneValue('markShown'))
      self.assertFalse(panel.lookGhostButton.isEnabled())
    window.close()

  def run_look_from_off_the_table(self) -> None:
    """Looking from a ball that flew off the table, laid aside in no hole,
    the camera turns round the middle of the cloth, where it turned round
    the last of the holes; from one waiting in a hole, round that hole."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    self.click(window.toolBar.sandboxButton)
    self.assertEqual(panel.lookName, 'white')
    kegle = KegleTable(view.table)
    aside, down = kegle.parkedAt(0)
    for place, wanted in (((aside + 1000.0, down), kegle.middle()),
                          ((aside, down), kegle.holes()[0]),
                          (kegle.parkedAt(5), kegle.holes()[5])):
      view.balls = (Ball('white', *place), *view.balls[1:])
      ball = window.lookBall()
      self.assertEqual((ball.name, ball.x, ball.y), ('white', *wanted))
    window.close()

  def run_overhead(self) -> None:
    """'Top view' shows the table from straight above, lit, the corner
    hidden; again, back, the view from above in the corner; the view
    from above has the table's length across it and takes in all the
    table."""
    window = self.openWindow()
    view, bar = window.view, window.toolBar
    self.assertFalse(view.sceneValue('overhead'))
    forward = view.sceneValue('overheadForward')
    self.assertAlmostEqual(forward.y(), -1.0, 6)
    right = view.sceneValue('overheadRight')
    self.assertAlmostEqual(abs(right.z()), 1.0, 6)
    corner = view.sceneValue('overheadView')
    self.assertTrue(view.sceneValue('cornerShown'))
    self.click(bar.topButton)
    self.assertTrue(window.overhead)
    self.assertTrue(bar.topButton.checked)
    self.assertTrue(view.sceneValue('overhead'))
    self.assertFalse(view.sceneValue('cornerShown'))
    self.assertNotAlmostEqual(view.sceneValue('overheadView'), corner, 3)
    self.click(bar.topButton)
    self.assertFalse(window.overhead)
    self.assertFalse(bar.topButton.checked)
    self.assertFalse(view.sceneValue('overhead'))
    self.assertTrue(view.sceneValue('cornerShown'))
    window.close()

  def run_mulligan(self) -> None:
    """A mulligan lays the balls as they were before the shot and puts
    its mark back where it was, looking from the ghost possible again."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel, bar = window.view, window.panel, window.toolBar
    self.click(bar.sandboxButton)
    before = view.balls
    self.click(panel.lookRedButton)
    window.mark(0.0, 1.0)
    mark = window.markPlace()
    self.click(panel.lookWhiteButton)
    window.shoot(0.0, -1.0)
    self.assertIsNone(window.markPlace())
    self.assertFalse(panel.lookGhostButton.isEnabled())
    self.settle(window)
    self.click(bar.mulliganButton)
    self.assertEqual(view.balls, before)
    self.assertEqual(window.markPlace(), mark)
    self.assertEqual(window.markBall(), 'red')
    self.assertTrue(view.sceneValue('markShown'))
    self.assertTrue(panel.lookGhostButton.isEnabled())
    window.close()

  def tapKey(self, window: BilliardsWindow, key: Qt.Key) -> None:
    """Presses 'key' on 'window' as the keyboard would, so its shortcuts
    hear it, the window made active first, as shortcuts want."""
    window.activateWindow()
    QTest.qWaitForWindowActive(window, 1000)
    QTest.keyClick(window, key)
    self.wait(10)

  def run_aim_keys(self) -> None:
    """A and D turn the aim left and right, W and S tilt the camera up
    over the ball and down, by the aim step a press, never lower than 10
    degrees over the cloth, where the cue would hide the ball (the
    user); the step runs from 0.01 to 1 degree on a log scale, 0.1 at
    first."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, bar = window.view, window.toolBar
    step = bar.stepSlider
    self.assertTrue(step.logScale)
    self.assertAlmostEqual(step.quantity, 0.1, 9)
    self.assertEqual((step.low, step.high), (0.01, 1.0))
    start = view.sceneValue('cameraTurnNow')
    self.tapKey(window, Qt.Key.Key_A)
    turned = view.sceneValue('cameraTurnNow')
    self.assertAlmostEqual(turned.y() - start.y(), 0.1, 4)
    step.quantity = 5.0
    self.assertAlmostEqual(step.quantity, 1.0, 9)
    step.quantity = 0.5
    self.tapKey(window, Qt.Key.Key_D)
    self.tapKey(window, Qt.Key.Key_W)
    later = view.sceneValue('cameraTurnNow')
    self.assertAlmostEqual(later.y() - turned.y(), -0.5, 4)
    self.assertAlmostEqual(later.x() - turned.x(), -0.5, 4)
    self.tapKey(window, Qt.Key.Key_S)
    self.assertAlmostEqual(view.sceneValue('cameraTurnNow').x(),
                           turned.x(), 4)
    step.quantity = 1.0
    for _ in range(30):
      self.tapKey(window, Qt.Key.Key_S)
    self.assertAlmostEqual(view.sceneValue('cameraTurnNow').x(), -10.0, 4)
    window.close()

  def run_ghost_look(self) -> None:
    """Looking from the ghost is offered only once a mark is there; the
    camera then stands at the ghost, facing the way the cue ball leaves
    the marked ball after the hit, square to the line of their middles;
    turning the view chooses that way, and the ghost moves round the ball
    to the hit that gives it, two radii off, the cue ball coming at it;
    looking from a ball again leaves the ghost where it was."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    self.click(window.toolBar.sandboxButton)
    self.assertFalse(panel.lookGhostButton.isEnabled())
    self.click(panel.lookRedButton)
    window.mark(0.6, -0.8)
    mark = window.markPlace()
    self.assertTrue(panel.lookGhostButton.isEnabled())
    self.click(panel.lookGhostButton)
    self.assertTrue(window.ghosting)
    self.assertFalse(panel.markButton.isHidden())
    named = {ball.name: ball for ball in view.balls}
    red, cue = named['red'], named['white']
    apart = 2.0 * view.table.radius
    for turn in (0.0, 15.0, -40.0):
      window.turnAim(turn / window.toolBar.stepSlider.quantity, 0.0)
      x, y = window.markPlace()
      if not turn:
        self.assertAlmostEqual(x, mark[0], 3)
        self.assertAlmostEqual(y, mark[1], 3)
      hx, hy = view.cameraHeading()
      nx, ny = (red.x - x) / apart, (red.y - y) / apart
      self.assertAlmostEqual(math.hypot(nx, ny), 1.0, 4)
      self.assertAlmostEqual(nx * hx + ny * hy, 0.0, 4)
      dx, dy = x - cue.x, y - cue.y
      along = dx * nx + dy * ny
      self.assertGreater(along, 0.0)
      self.assertGreater((dx - along * nx) * hx + (dy - along * ny) * hy,
                         0.0)
    self.click(panel.lookWhiteButton)
    self.assertFalse(window.ghosting)
    self.assertFalse(view.sceneValue('ghostLook'))
    left = window.markPlace()
    self.assertAlmostEqual(left[0], x, 3)
    self.assertAlmostEqual(left[1], y, 3)
    window.turnAim(20.0, 0.0)
    self.assertEqual(window.markPlace(), left)
    window.close()

  def run_unfolded(self) -> None:
    """'Unfolded' shows the map beside the table, lit; resting, aimed
    from the cue ball, its arc leaves the cue ball along the camera's
    heading, straight without side, bending right with right English,
    an estimate while the engine works the shot out, the map saying so
    (the user: the shot is played the moment it changes); once the
    engine has played it the caption names the English, the game at its
    lag, where the referee calls no shot; again, it hides."""
    window = self.openWindow()
    bar, unfolded, panel = window.toolBar, window.unfoldedMap, window.panel
    self.assertFalse(unfolded.isVisible())
    self.click(bar.mapButton)
    self.assertTrue(window.unfolded)
    self.assertTrue(bar.mapButton.checked)
    self.assertTrue(unfolded.isVisible())
    self.assertTrue(self.waitUntil(lambda: unfolded.aim is not None, 3000))
    heading = window.view.cameraHeading()
    self.assertAlmostEqual(unfolded.aim[0], heading[0], 6)
    self.assertAlmostEqual(unfolded.aim[1], heading[1], 6)
    self.assertEqual(unfolded.cueName, panel.cueName)
    cue = unfolded.cueBall()
    arc = unfolded.arc()
    self.assertGreater(len(arc), 2)
    self.assertEqual(arc[0], (cue.x, cue.y))
    panel.picker.setHit(0.0, 0.4)
    self.assertTrue(self.waitUntil(lambda: unfolded.side > 0.0, 1000))
    arc = unfolded.arc()
    ax, ay = unfolded.aim
    end = arc[-1]
    left = ax * (end[1] - cue.y) - ay * (end[0] - cue.x)
    self.assertLess(left, 0.0)
    #  The arc above is the estimate: the frame taking the new side in
    #  has the engine play the shot, the caption 'Working ...' until its
    #  way is there.
    self.assertTrue(unfolded.working() or unfolded.engineWay() is not None)
    self.assertTrue(self.waitUntil(
      lambda: unfolded.engineWay() is not None, WORKED))
    self.assertEqual(window.match().phase, 'lag')
    self.assertNotIn('Working', unfolded.caption())
    self.assertIn('right English', unfolded.caption())
    self.click(bar.mapButton)
    self.assertFalse(window.unfolded)
    self.assertFalse(unfolded.isVisible())
    window.close()

  def run_full_map(self) -> None:
    """'Full map' shows 7 by 7 tables instead of the table, lit, every
    ball in every copy; resting, the arc leaves the cue ball; again, the
    table is back."""
    window = self.openWindow()
    bar, full, view = window.toolBar, window.fullMap, window.view
    self.assertFalse(full.isVisible())
    self.assertEqual((full.unfolded.across, full.unfolded.along), (3, 3))
    self.assertEqual(len(full.unfolded.copies()), 49)
    self.assertTrue(full.fanned)
    self.assertFalse(window.unfoldedMap.fanned)
    self.click(bar.fullButton)
    self.assertTrue(window.fullShown)
    self.assertTrue(bar.fullButton.checked)
    self.assertTrue(full.isVisible())
    self.assertFalse(view.isVisible())
    self.assertTrue(self.waitUntil(lambda: full.aim is not None, 3000))
    self.assertEqual(full.balls, view.balls)
    self.assertGreater(len(full.arc()), 2)
    self.click(bar.fullButton)
    self.assertFalse(window.fullShown)
    self.assertFalse(full.isVisible())
    self.assertTrue(view.isVisible())
    window.close()

  def run_map_drag(self) -> None:
    """A press on the full map leaves the aim as it is; a drag turns it
    about the cue ball by as much as the pointer turns about it from
    where it was pressed, the camera turning with it."""
    window = self.openWindow()
    bar, full, view = window.toolBar, window.fullMap, window.view
    self.click(bar.fullButton)
    self.assertTrue(self.waitUntil(lambda: full.aim is not None, 3000))
    cue = full.cueBall()

    def way() -> tuple[float, float]:
      aim = full.aim
      size = math.hypot(*aim)
      return aim[0] / size, aim[1] / size

    def angleAt(point) -> float:
      x, y = full.placeAt(QPointF(point))
      return math.atan2(y - cue.y, x - cue.x)

    before = way()
    press = full.pointOf(cue.x + 2000.0, cue.y).toPoint()
    drag = full.pointOf(cue.x + 2000.0, cue.y + 1200.0).toPoint()
    left, plain = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
    QTest.mousePress(full, left, plain, press)
    self.wait(300)
    after = way()
    self.assertLess(math.hypot(after[0] - before[0], after[1] - before[1]),
                    0.01)
    QTest.mouseMove(full, drag)
    QTest.mouseRelease(full, left, plain, drag)
    want = math.atan2(before[1], before[0]) + angleAt(drag) - angleAt(press)

    def aimed() -> bool:
      heading = view.cameraHeading()
      return heading is not None and math.hypot(
        heading[0] - math.cos(want), heading[1] - math.sin(want)) < 0.02

    self.assertTrue(self.waitUntil(aimed, 2000))
    window.close()

  def run_engine_way(self) -> None:
    """Aimed, the full map has the engine play the shot at once, saying
    so, and draws it as the engine plays it, the cue ball's way from the
    cue ball on, then the aim off to either side played too; turned, the
    old shot no longer shows, and the new one is played at once."""
    window = self.openWindow()
    full = window.fullMap
    self.click(window.toolBar.fullButton)
    self.assertTrue(self.waitUntil(lambda: full.aim is not None, 3000))
    self.assertTrue(self.waitUntil(
      lambda: full.engineWay() is not None or full.working(), 10000))
    self.assertTrue(self.waitUntil(lambda: full.engineWay() is not None,
                                   WORKED))
    cue = full.cueBall()
    self.assertEqual(full.arc()[0], (cue.x, cue.y))
    self.assertNotIn('Working', full.caption())
    self.assertTrue(self.waitUntil(lambda: len(full.runs()) == 3, WORKED))
    self.assertEqual(full.runs()[0].cue, cue.name)
    window.turnAim(1.0, 0.0)
    self.assertTrue(self.waitUntil(lambda: full.engineWay() is None,
                                   10000))
    self.assertIn('Working', full.caption())
    self.assertTrue(self.waitUntil(lambda: full.engineWay() is not None,
                                   WORKED))
    window.close()

  def run_overhead_and_count(self) -> None:
    """Struck, the shot is watched from above, the table shown in the
    full map's place; the cushions the cue ball meets counted over the
    view; once all rest, the view is as it was and the map is back; Top
    view chosen meanwhile stays. 'Sound' turns the sounds off and
    on."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel, bar = window.view, window.panel, window.toolBar
    self.click(bar.sandboxButton)
    self.click(bar.resetButton)
    self.click(bar.fullButton)
    self.assertFalse(view.isVisible())
    self.assertFalse(window.overhead)
    panel.powerSlider.quantity = 3.0
    window.shoot(0.0, -1.0)
    self.assertTrue(window.overhead)
    self.assertTrue(view.sceneValue('overhead'))
    self.assertFalse(view.sceneValue('cornerShown'))
    self.assertTrue(bar.topButton.checked)
    self.assertTrue(view.isVisible())
    self.assertFalse(window.fullMap.isVisible())
    self.assertTrue(self.waitUntil(
      lambda: window.recording().count() > 300, 10000))
    window.advance(0.3)
    self.assertTrue(view.sceneValue('counterShown'))
    self.assertIn('cushions', view.sceneValue('counterText'))
    self.settle(window)
    self.assertFalse(window.overhead)
    self.assertFalse(view.sceneValue('overhead'))
    self.assertTrue(view.sceneValue('cornerShown'))
    self.assertFalse(bar.topButton.checked)
    self.assertTrue(window.fullMap.isVisible())
    self.assertFalse(view.isVisible())
    self.click(bar.fullButton)
    window.shoot(0.0, 1.0)
    self.assertTrue(window.overhead)
    window.toggleOverhead()
    window.toggleOverhead()
    self.settle(window)
    self.assertTrue(window.overhead)
    self.assertTrue(window.sounds.enabled)
    self.click(bar.soundBox)
    self.assertFalse(window.sounds.enabled)
    self.click(bar.soundBox)
    self.assertTrue(window.sounds.enabled)
    window.close()

  def run_shot_from_above(self) -> None:
    """A shot struck otherwise than by the stroke ('shoot', tests) is
    watched from above, the table shown in the full map's place, the
    hand behind the cue ball, its cue following through as it meets the
    ball, drawn back the further the harder, never into the bridge; once
    all rest the view is as it was, the map back. 'Shoot' is gone: the
    stroke is the only way a shot is made (the user); the point struck
    and the power show in the panel, to be set, only while the full map
    shows; else they are gone from it (the user)."""
    window = self.openWindow()
    view, panel, bar = window.view, window.panel, window.toolBar
    self.click(bar.sandboxButton)
    self.click(bar.resetButton)
    self.assertFalse(panel.controlsLive())
    for part in (panel.picker, panel.centreButton, panel.powerSlider):
      self.assertTrue(part.isHidden())
    self.click(bar.fullButton)
    self.assertTrue(panel.controlsLive())
    for part in (panel.picker, panel.centreButton, panel.powerSlider):
      self.assertFalse(part.isHidden())
    heading = view.cameraHeading()
    self.assertIsNotNone(heading)
    panel.powerSlider.quantity = 2.0
    sent = window.cue.sent(window.cueBall(), *heading, 2000.0, panel.top,
                           panel.side, view.table.radius,
                           window.leastRise(heading))
    window.shoot(*heading)
    self.assertTrue(window.playing)
    self.assertTrue(window.overhead)
    self.assertTrue(view.isVisible())
    self.assertFalse(window.fullMap.isVisible())
    self.assertFalse(panel.controlsLive())
    self.assertFalse(panel.ready)
    self.assertFalse(view.sceneValue('aiming'))
    self.assertTrue(self.waitUntil(
      lambda: view.sceneValue('cueBack') < -20.0, 1000))
    self.assertEqual(window.backswingOf(1e6), STROKE_MOST)
    self.assertLess(window.backswingOf(1000.0), window.backswingOf(3000.0))
    self.assertTrue(self.waitUntil(
      lambda: window.recording().count() > 0, 5000))
    named = {ball.name: ball for ball in window.recording().ballsAt(0.0)}
    struck = named[panel.cueName]
    speed = math.hypot(struck.vx, struck.vy)
    #  The stick lies over the rail behind the ball, its butt lifted a
    #  little: the ball leaves a hair slower along the cloth.
    self.assertAlmostEqual(speed, math.hypot(sent.vx, sent.vy), 3)
    self.assertLess(2000.0 - speed, 5.0)
    self.assertAlmostEqual(struck.vx / speed, heading[0], 3)
    self.assertAlmostEqual(struck.vy / speed, heading[1], 3)
    self.settle(window)
    self.assertFalse(window.overhead)
    self.assertTrue(window.fullMap.isVisible())
    self.assertTrue(panel.controlsLive())
    self.assertTrue(list(view.sceneValue('trailNames')))
    self.assertFalse(hasattr(panel, 'shootButton'))
    window.close()

  def run_kegler_look(self) -> None:
    """Laid out for keglebillard, the second game: the cloth more cyan,
    the six holes and the five pins on their spots, three grooves round
    each, the whites on the layout spots, red the cue ball in hand at
    the head end. Red struck at the right pin knocks it over, the pins
    shown as the shot goes, keglebillard's referee calling it a foul,
    red's pin (5.8); once all rest the pins stand on their spots again
    (the user: they respawn before each shot); Reset lays it out so
    again."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, bar, panel = window.view, window.toolBar, window.panel
    self.assertFalse(view.sceneValue('kegler'))
    window.showKegler()
    kegle = KegleTable(view.table)
    self.assertTrue(view.sceneValue('kegler'))
    self.assertEqual(len(view.sceneValue('pinPlaces')), 5)
    self.assertEqual(len(view.sceneValue('pinTurns')), 5)
    self.assertEqual(list(view.sceneValue('pinShown')), [True] * 5)
    self.assertEqual(len(view.sceneValue('holePlaces')), 6)
    self.assertEqual(len(view.sceneValue('pinGrooves')), 3)
    self.assertEqual(view.balls, kegle.opening())
    self.assertEqual(panel.cueName, 'red')
    self.assertEqual([upOf(row) for row in view.__pin_rows__], [1.0] * 5)
    red = view.balls[2]
    x, y = kegle.pinSpots()[2]
    panel.picker.setHit(0.2, 0.0)
    panel.powerSlider.quantity = 3.0
    window.shoot(x - red.x + 4.0, y - red.y)
    window.finish()
    recording = window.recording()
    self.assertTrue(recording.over)
    self.assertEqual(len(recording.pinParts), len(recording.parts))
    fallen = window.recorderFor(recording.ballsAt(0.0)).fallenOf(recording)
    self.assertIn(2, [number for number, _ in fallen])
    self.assertIn(('pin', 'red', '2'), recording.touchesOf())
    self.assertLess(upOf(recording.lastPins()[2]), 0.5)
    self.assertIn('(5.8)', panel.callWords)
    self.assertEqual([upOf(row) for row in view.__pin_rows__], [1.0] * 5)
    self.click(bar.resetButton)
    self.assertEqual(view.balls, kegle.opening())
    self.assertEqual([upOf(row) for row in view.__pin_rows__], [1.0] * 5)
    window.close()

  def run_kegler_game(self) -> None:
    """A keglebillard game is a game loop of its own: 'Kegler' lays the
    table out for it at its lag, the distance stepped before it ('To
    400'); the lag skipped, the winner lays out, red in hand; 'Place red'
    lets a drag put red down only within a quarter of either short
    cushion; red struck at yellow scores nothing, the turn passes, the
    pins stand again; both object balls white, one marked (the user);
    'Three-cushion' plays three-cushion again."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, bar, panel = window.view, window.toolBar, window.panel
    window.setMode('game')
    self.click(bar.kegleButton)
    self.assertTrue(window.isKegler())
    self.assertTrue(view.sceneValue('kegler'))
    self.assertEqual(view.bodyOf('yellow'), view.bodyOf('white'))
    self.assertEqual(panel.yellowButton.text, 'Marked')
    self.assertEqual(panel.heading, 'Kegler to 400')
    self.assertEqual(window.match().phase, 'lag')
    self.assertEqual(view.balls, view.table.lagPosition())
    self.assertTrue(panel.distanceButton.isVisibleTo(panel))
    self.click(panel.distanceButton)
    self.assertEqual(window.match().distance, 500)
    self.assertEqual(panel.distanceButton.text, 'To 500')
    window.skipLag('white')
    match = window.match()
    self.assertEqual((match.phase, match.current), ('play', 0))
    self.assertTrue(match.inHand)
    self.assertEqual(panel.cueName, 'red')
    self.assertTrue(panel.redButton.isVisibleTo(panel))
    self.click(panel.redButton)
    red = {ball.name: ball for ball in view.balls}['red']
    window.grab(red.x, red.y)
    window.drag(300.0, 2600.0)
    window.drag(300.0, 1500.0)
    window.letGo()
    red = {ball.name: ball for ball in view.balls}['red']
    self.assertEqual((red.x, red.y), (300.0, 2600.0))
    yellow = {ball.name: ball for ball in view.balls}['yellow']
    panel.picker.setHit(0.0, 0.0)
    panel.powerSlider.quantity = 3.0
    window.shoot(yellow.x - red.x, yellow.y - red.y)
    window.finish()
    match = window.match()
    self.assertEqual((match.current, match.series[0]), (1, 1))
    self.assertIn('No score', panel.callWords)
    self.assertEqual([upOf(row) for row in view.__pin_rows__], [1.0] * 5)
    self.click(bar.caromButton)
    self.assertFalse(window.isKegler())
    self.assertEqual(panel.yellowButton.text, 'Yellow')
    self.assertEqual(panel.heading[:7], 'Game to')
    window.close()

  def run_stroke(self) -> None:
    """The stroke is a spring (the user): the right button pressed and
    the mouse pulled back draws the cue back, the speedometer over the
    ball showing how hard, the harder the further, the panel's least
    just past the least pull and its most at the reach; let go, the cue
    ball is struck that hard, W A S D moving the point struck meanwhile,
    not the aim (the user), the cue drawn in the scene while it is pulled
    back, gone as it strikes, the shot watched from where the player
    stands, not from above, the view widened to take in the whole table,
    back as it was once all rest (the user), the point struck the
    middle again; pulled back too little, or pushed back to where it was
    pressed, nothing is struck; a left click or Escape while pulling
    back calls it off, nothing struck as the right button is let go
    (the user). A new game, another mode or kind, E's menu at the table
    and standing up to walk the room call it off too (but for the last,
    the cue and the speedometer stayed over the new layout, the button
    let go then striking in it, or setting white's lag shot)."""
    window = self.openWindow()
    window.frameTimer.stop()
    panel = window.panel
    slider = panel.powerSlider
    window.setMode('sandbox')
    least, reach = window.__pull_least__, window.__pull_reach__
    self.assertAlmostEqual(window.springSpeed(least), slider.low, 9)
    self.assertAlmostEqual(window.springSpeed(reach), slider.high, 9)
    self.assertAlmostEqual(window.springSpeed(2.0 * reach), slider.high, 9)
    middle = window.springSpeed(0.5 * (least + reach))
    self.assertAlmostEqual(
      middle, slider.low + 0.25 * (slider.high - slider.low), 9)
    window.pullPressed(400.0, 300.0)
    window.pullMoved(400.0, 300.0 + 0.5 * least)
    window.pullReleased()
    self.assertFalse(window.playing)
    self.assertFalse(window.view.sceneValue('stickShown'))
    window.pullPressed(400.0, 300.0)
    window.pullMoved(400.0, 380.0)
    self.assertTrue(window.view.sceneValue('stickShown'))
    window.pullMoved(400.0, 290.0)
    window.pullReleased()
    self.assertFalse(window.playing)
    self.assertFalse(window.view.sceneValue('stickShown'))
    self.assertFalse(window.view.sceneValue('gaugeShown'))
    window.pullPressed(400.0, 300.0)
    window.pullMoved(400.0, 500.0)
    self.tapKey(window, Qt.Key.Key_Escape)
    self.assertFalse(window.view.sceneValue('stickShown'))
    self.assertFalse(window.view.sceneValue('gaugeShown'))
    window.pullReleased()
    self.assertFalse(window.playing)
    window.pullPressed(400.0, 300.0)
    window.pullMoved(400.0, 500.0)
    self.leftClickHolding(window)
    self.assertFalse(window.view.sceneValue('stickShown'))
    window.pullMoved(400.0, 520.0)
    self.assertFalse(window.view.sceneValue('stickShown'))
    window.pullReleased()
    self.assertFalse(window.playing)
    view = window.view.sceneValue('cameraView')
    window.pullPressed(400.0, 300.0)
    window.pullMoved(400.0, 380.0)
    self.assertTrue(window.view.sceneValue('stickShown'))
    turn = window.view.sceneValue('cameraTurnNow')
    step = window.__spin_step__
    self.tapKey(window, Qt.Key.Key_W)
    self.tapKey(window, Qt.Key.Key_D)
    self.assertAlmostEqual(panel.top, step, 9)
    self.assertAlmostEqual(panel.side, step, 9)
    self.assertEqual(window.view.sceneValue('cameraTurnNow'), turn)
    window.pullMoved(400.0, 500.0)
    self.assertTrue(window.view.sceneValue('gaugeShown'))
    speed = window.springSpeed(200.0)
    self.assertAlmostEqual(window.view.sceneValue('gaugeSpeed'), speed, 6)
    self.assertFalse(window.playing)
    window.pullReleased()
    self.assertFalse(window.view.sceneValue('stickShown'))
    self.assertFalse(window.view.sceneValue('gaugeShown'))
    self.assertTrue(window.playing)
    self.assertFalse(window.overhead)
    self.assertAlmostEqual(window.view.sceneValue('cameraView'), 60.0, 6)
    self.assertAlmostEqual(slider.quantity, speed, 1)
    window.finish()
    self.settle(window)
    self.assertAlmostEqual(window.view.sceneValue('cameraView'), view, 6)
    self.assertEqual((panel.top, panel.side), (0.0, 0.0))
    for restart in (window.newGame, lambda: window.setMode('game'),
                    lambda: window.setKind('carom'), window.useAsked,
                    window.enterRoom):
      window.setMode('sandbox')
      power = slider.quantity
      window.pullPressed(400.0, 300.0)
      window.pullMoved(400.0, 500.0)
      self.assertTrue(window.view.sceneValue('stickShown'))
      self.assertTrue(window.cancelKey.isEnabled())
      restart()
      self.assertFalse(window.view.sceneValue('stickShown'))
      self.assertFalse(window.view.sceneValue('gaugeShown'))
      self.assertFalse(window.cancelKey.isEnabled())
      self.assertAlmostEqual(slider.quantity, power, 9)
      window.pullReleased()
      self.assertFalse(window.playing)
      self.assertIsNone(window.__lag_first__)
      if window.__use_menu__ is not None:
        window.__use_menu__.hide()
    self.assertIsNotNone(window.__use_menu__)
    self.assertTrue(window.walking)
    window.close()

  def run_cue_rise(self) -> None:
    """The butt of the cue is lifted and lowered by Page Up and Page
    Down, or R and F, a degree a press, between level and the most
    (the user: cue inclination); Home lays it level. The panel says the
    rise with the point struck, the mark where the ball rolls at once
    sinks on the face, the map's shot is another with another rise, the
    cue drawn during a pull leans as far, and a shot struck so is the
    one 'Cue.sent' gives with that rise: struck to the side it leaves
    along the aim and is bent off it by the cloth. As the balls rest
    the cue is level again and the point struck the middle. The cue
    ball lies where the stick's butt reaches no rail, so nothing but
    the keys lifts it ('run_cue_over_cushion' has the cushions)."""
    window = self.openWindow()
    window.frameTimer.stop()
    window.setMode('sandbox')
    panel, view = window.panel, window.view
    view.balls = (Ball('white', 700.0, 1000.0),
                  Ball('yellow', 300.0, 2500.0),
                  Ball('red', 1000.0, 300.0))
    view.faceCamera(0.0, -1.0)
    self.assertEqual(window.leastRise(), 0.0)
    window.tick()
    self.assertEqual(panel.rise, 0.0)
    level = panel.hitWords()
    rolls = panel.picker.rollTop()
    self.tapKey(window, Qt.Key.Key_PageUp)
    self.assertEqual(panel.rise, window.__rise_step__)
    self.tapKey(window, Qt.Key.Key_R)
    self.assertEqual(panel.rise, 2.0 * window.__rise_step__)
    self.tapKey(window, Qt.Key.Key_F)
    self.tapKey(window, Qt.Key.Key_PageDown)
    self.tapKey(window, Qt.Key.Key_PageDown)
    self.assertEqual(panel.rise, 0.0)
    window.raiseBy(1000.0)
    self.assertEqual(panel.rise, window.__rise_most__)
    self.tapKey(window, Qt.Key.Key_Home)
    self.assertEqual(panel.rise, 0.0)
    self.assertEqual(panel.hitWords(), level)
    key = window.unfoldedMap.shotKey()
    window.toggleUnfolded()
    window.tick()
    key = window.unfoldedMap.shotKey()
    window.raiseBy(12.0)
    window.tick()
    self.assertNotEqual(window.unfoldedMap.shotKey(), key)
    self.assertEqual(window.unfoldedMap.rise, 12.0)
    window.toggleUnfolded()
    self.assertIn('12', panel.hitWords())
    self.assertNotEqual(panel.hitWords(), level)
    self.assertEqual(view.sceneValue('riseWords'), 'Butt up 12°')
    window.setLanguage('da')
    self.assertEqual(view.sceneValue('riseWords'), 'Bagenden løftet 12°')
    window.setLanguage('en')
    self.assertLess(panel.picker.rollTop(), rolls)
    window.pullPressed(400.0, 300.0)
    window.pullMoved(400.0, 420.0)
    self.assertTrue(view.sceneValue('stickShown'))
    up = QVector3D(0.0, 1.0, 0.0)
    leans = view.sceneValue('stickTurn').rotatedVector(up).y()
    self.assertAlmostEqual(leans, math.sin(math.radians(12.0)), 5)
    self.tapKey(window, Qt.Key.Key_PageUp)
    leans = view.sceneValue('stickTurn').rotatedVector(up).y()
    self.assertAlmostEqual(leans, math.sin(math.radians(13.0)), 5)
    self.tapKey(window, Qt.Key.Key_Home)
    leans = view.sceneValue('stickTurn').rotatedVector(up).y()
    self.assertAlmostEqual(leans, 0.0, 5)
    self.assertEqual(view.sceneValue('riseWords'), '')
    self.tapKey(window, Qt.Key.Key_Escape)
    window.pullReleased()
    self.assertFalse(window.playing)
    panel.picker.setHit(0.0, 0.4)
    window.raiseBy(10.0)
    before = {ball.name: ball for ball in view.balls}
    white = before[panel.cueName]
    window.shoot(0.0, -1.0)
    self.assertTrue(window.playing)
    self.assertTrue(self.waitUntil(
      lambda: window.recording().count() > 0, 60000))
    struck = {ball.name: ball
              for ball in window.recording().ballsAt(0.0)}[white.name]
    sent = window.cue.sent(white, 0.0, -1.0, panel.speed, 0.0, 0.4,
                           view.table.radius, 10.0)
    for name in ('vx', 'vy', 'wx', 'wy', 'wz'):
      self.assertAlmostEqual(getattr(struck, name), getattr(sent, name),
                             6)
    self.assertAlmostEqual(struck.vx, 0.0, 6)
    flat = window.cue.sent(white, 0.0, -1.0, panel.speed, 0.0, 0.4,
                           view.table.radius)
    self.assertLess(abs(struck.vy), abs(flat.vy))
    self.assertGreater(abs(struck.wy), abs(flat.wy) + 1.0)
    window.finish()
    self.assertFalse(window.playing)
    self.assertEqual(panel.picker.lifted, 0.0)
    self.assertEqual((panel.top, panel.side), (0.0, 0.0))
    window.enterRoom()
    self.assertFalse(window.raiseKey.isEnabled())
    self.assertFalse(window.lowerKey.isEnabled())
    self.assertFalse(window.levelKey.isEnabled())

  def run_cue_over_cushion(self) -> None:
    """The cue respects the cushions (the user: "if the cue ball is
    near the cushion and a shot happens perpendicularly from the
    cushion, the horizontal cue can impact only at the top of the cue
    ball. To make a 'center' shot in this position, the cue would have
    to be inclined"). Frozen to the foot cushion and aimed straight up
    the table, the butt is lifted as far as passes over the cushion
    ('Clearance.leastRise'): well up for the middle, more for a point
    below it, next to nothing for the top of what the chalk holds; the
    player lifted nothing, and the panel and the view say the cushion
    did, in the language spoken. R lifts on from where the stick lies
    and F lowers it no further than that; turned along the cushion it
    is the far rail across the table that lifts the stick, a little.
    The stick drawn during a pull leans so and
    comes down as the point is moved up; and a shot struck is the one
    'Cue.sent' gives with that rise."""
    window = self.openWindow()
    window.frameTimer.stop()
    window.setMode('sandbox')
    panel, view = window.panel, window.view
    picker, table = panel.picker, view.table
    reach = math.sqrt(table.radius ** 2
                      - (table.nose - table.radius) ** 2)
    white = Ball('white', 700.0, reach)
    view.balls = (white, Ball('yellow', 300.0, 2500.0),
                  Ball('red', 1000.0, 2000.0))
    view.faceCamera(0.0, 1.0)
    heading = view.cameraHeading()
    self.assertAlmostEqual(heading[1], 1.0, 6)
    clearance = Clearance(table)
    middle = clearance.leastRise(white, *heading, 0.0, 0.0)
    self.assertGreater(middle, 20.0)
    self.assertNotEqual(middle, round(middle))
    self.assertEqual(window.leastRise(), middle)
    self.assertEqual(window.leastRise((0.0, 1.0)), middle)
    window.tick()
    self.assertEqual(panel.rise, middle)
    self.assertEqual((picker.lifted, picker.least), (0.0, middle))
    self.assertTrue(picker.forced)
    said = 'butt up %.1f° over the cushion' % middle
    self.assertTrue(panel.hitWords().endswith(said), panel.hitWords())
    self.assertEqual(view.sceneValue('riseWords'),
                     said[:1].upper() + said[1:])
    window.setLanguage('da')
    self.assertEqual(
      view.sceneValue('riseWords'),
      'Bagenden løftet %s° over banden' % ('%.1f' % middle).replace(
        '.', ','))
    window.setLanguage('en')
    picker.setHit(-0.3, 0.0)
    window.tick()
    self.assertGreater(panel.rise, middle + 10.0)
    picker.setHit(1.0, 0.0)
    window.tick()
    self.assertEqual(panel.top, window.cue.limit)
    self.assertGreater(panel.rise, 0.0)
    self.assertLess(panel.rise, 4.0)
    picker.centre()
    window.tick()
    self.assertEqual(panel.rise, middle)
    self.tapKey(window, Qt.Key.Key_R)
    self.assertEqual(panel.rise, math.floor(middle) + 1.0)
    self.assertFalse(picker.forced)
    self.assertEqual(view.sceneValue('riseWords'),
                     'Butt up %d°' % (math.floor(middle) + 1))
    self.tapKey(window, Qt.Key.Key_R)
    self.assertEqual(panel.rise, math.floor(middle) + 2.0)
    self.tapKey(window, Qt.Key.Key_F)
    self.tapKey(window, Qt.Key.Key_F)
    self.assertEqual(panel.rise, middle)
    self.assertTrue(picker.forced)
    self.tapKey(window, Qt.Key.Key_F)
    self.assertEqual(panel.rise, middle)
    self.tapKey(window, Qt.Key.Key_R)
    self.assertEqual(panel.rise, math.floor(middle) + 1.0)
    self.tapKey(window, Qt.Key.Key_Home)
    self.assertEqual((panel.rise, picker.lifted), (middle, 0.0))
    view.faceCamera(1.0, 0.0)
    window.tick()
    across = clearance.leastRise(white, *view.cameraHeading(), 0.0, 0.0)
    self.assertLess(across, 3.0)
    self.assertEqual(panel.rise, across)
    view.faceCamera(0.0, 1.0)
    heading = view.cameraHeading()
    window.pullPressed(400.0, 300.0)
    window.pullMoved(400.0, 420.0)
    self.assertTrue(view.sceneValue('stickShown'))
    up = QVector3D(0.0, 1.0, 0.0)
    leans = view.sceneValue('stickTurn').rotatedVector(up).y()
    self.assertAlmostEqual(leans, math.sin(math.radians(middle)), 5)
    for _ in range(4):
      self.tapKey(window, Qt.Key.Key_W)
    self.assertAlmostEqual(panel.top, 4.0 * window.__spin_step__, 9)
    lower = clearance.leastRise(white, *heading, panel.top, 0.0)
    self.assertLess(lower, middle - 5.0)
    self.assertEqual(panel.rise, lower)
    leans = view.sceneValue('stickTurn').rotatedVector(up).y()
    self.assertAlmostEqual(leans, math.sin(math.radians(lower)), 5)
    self.tapKey(window, Qt.Key.Key_Escape)
    window.pullReleased()
    self.assertFalse(window.playing)
    picker.setHit(0.0, 0.3)
    rise = clearance.leastRise(white, *heading, 0.0, 0.3)
    self.assertGreater(rise, 20.0)
    window.shoot(*heading)
    self.assertTrue(window.playing)
    self.assertTrue(self.waitUntil(
      lambda: window.recording().count() > 0, 60000))
    struck = {ball.name: ball
              for ball in window.recording().ballsAt(0.0)}['white']
    sent = window.cue.sent(white, *heading, panel.speed, 0.0, 0.3,
                           table.radius, rise)
    flat = window.cue.sent(white, *heading, panel.speed, 0.0, 0.3,
                           table.radius)
    for name in ('vx', 'vy', 'wx', 'wy', 'wz'):
      self.assertAlmostEqual(getattr(struck, name), getattr(sent, name),
                             6)
    self.assertLess(abs(struck.vy), abs(flat.vy))
    self.assertGreater(abs(struck.wy), abs(flat.wy) + 1.0)
    window.finish()
    self.assertFalse(window.playing)
    self.assertEqual(picker.lifted, 0.0)

  def run_drawn_opening(self) -> None:
    """A three-cushion game may open as the Korean tours open theirs
    (the user: "from Korean broadcasts, I have seen a frankly more
    compelling initial shot ... make that be the default"): the menu
    'Opening' takes it and keeps it, and never told otherwise the
    entries take the formation the user showed from a broadcast, 2-4-8
    ('savedOpening'); a window opened bare keeps the fixed spots. Drawn,
    the balls lie as a formation of one spot of each three has them,
    the status tells its numbers, no side is offered, and the breaker
    may strike the other player's ball first, the foul it is from the
    fixed spots. The formation is kept for the match and drawn anew for
    the next; one told beforehand is laid at once; the sandbox draws at
    each 'New game'. Told, every match opens as the formation told,
    2-4-8 until another is. Keglebillard is laid out as ever."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel, table = window.view, window.panel, window.view.table
    self.assertEqual(window.opening(), 'fixed')
    self.assertIsNone(window.formation())
    self.assertEqual(savedOpening(), 'told')
    menu = self.actionOf(window.mainMenuBar, 'Opening').menu()
    self.assertEqual([action.text() for action in menu.actions()],
                     ['As on the Korean tour: 2-4-8',
                      'Drawn from nine spots for each match',
                      'The fixed spots, red first'])
    self.assertEqual([action.text() for action in menu.actions()
                      if action.isChecked()],
                     ['The fixed spots, red first'])
    window.skipLag('white')
    self.assertEqual(view.balls, table.openingFor('white', 4))
    self.assertFalse(panel.spotFiveButton.isHidden())
    with self.assertRaises(ValueError):
      window.setFormation(Formation(3, 4, 8))
    with self.assertRaises(ValueError):
      window.setOpening('scattered')
    self.actionOf(menu, 'Drawn from nine spots for each match').trigger()
    self.assertEqual(window.opening(), 'drawn')
    self.assertEqual(savedOpening(), 'drawn')
    self.assertEqual(QSettings(*SETTINGS).value('opening'), 'drawn')
    drawn = window.formation()
    self.assertIn(drawn, Formation.every())
    self.assertEqual(view.balls, drawn.ballsOn(table, 'white'))
    self.assertTrue(panel.status.endswith(
      'The opening is %s: either ball may be struck first.'
      % drawn.said()), panel.status)
    self.assertTrue(panel.spotFiveButton.isHidden())
    self.assertEqual(window.openingSpot(), 0)
    window.setFormation(Formation(3, 4, 8))
    self.assertEqual(window.formation(), Formation(3, 4, 8))
    self.assertEqual(view.balls, Formation(3, 4, 8).ballsOn(table, 'white'))
    self.assertIn('3-4-8', panel.status)
    window.setLanguage('da')
    self.assertIn('Udlægget er 3-4-8', panel.status)
    self.assertEqual(self.actionOf(window.mainMenuBar, 'Udlæg').menu(),
                     menu)
    window.setLanguage('en')
    white, yellow, red = view.balls
    window.shoot(yellow.x - white.x, yellow.y - white.y)
    self.assertTrue(window.playing)
    window.finish()
    self.assertNotIn('2.2.03', panel.callWords)
    self.assertEqual(window.formation(), Formation(3, 4, 8))
    self.assertEqual(panel.status.count('3-4-8'), 0)
    self.actionOf(menu, 'The fixed spots, red first').trigger()
    self.assertEqual((window.opening(), savedOpening()),
                     ('fixed', 'fixed'))
    self.assertIsNone(window.formation())
    window.newGame()
    window.skipLag('white')
    white, yellow, red = view.balls
    self.assertEqual(view.balls, table.openingFor('white', 4))
    window.shoot(yellow.x - white.x, yellow.y - white.y)
    window.finish()
    self.assertIn('2.2.03', panel.callWords)
    self.actionOf(menu, 'As on the Korean tour: 2-4-8').trigger()
    self.assertEqual((window.opening(), savedOpening()), ('told', 'told'))
    for _ in range(3):
      window.newGame()
      window.skipLag('white')
      self.assertEqual(window.formation(), Formation(2, 4, 8))
      self.assertEqual(view.balls,
                       Formation(2, 4, 8).ballsOn(table, 'white'))
      self.assertIn('The opening is 2-4-8', panel.status)
      self.assertTrue(panel.spotFiveButton.isHidden())
    white, yellow, red = view.balls
    window.shoot(yellow.x - white.x, yellow.y - white.y)
    window.finish()
    self.assertNotIn('2.2.03', panel.callWords)
    window.newGame()
    window.skipLag('yellow')
    self.assertEqual(view.balls, Formation(2, 4, 8).ballsOn(
      table, window.match().cueBall()))
    window.setFormation(Formation(1, 6, 8))
    self.assertEqual(view.balls, Formation(1, 6, 8).ballsOn(
      table, window.match().cueBall()))
    self.assertEqual(menu.actions()[0].text(),
                     'As on the Korean tour: 1-6-8')
    window.newGame()
    window.skipLag('white')
    self.assertEqual(window.formation(), Formation(1, 6, 8))
    window.chooseOpening('drawn')
    seen = set()
    for _ in range(12):
      window.newGame()
      self.assertIsNone(window.formation())
      window.skipLag('white')
      seen.add(window.formation())
      self.assertEqual(view.balls,
                       window.formation().ballsOn(table, 'white'))
    self.assertGreater(len(seen), 2)
    window.setMode('sandbox')
    window.newGame()
    self.assertEqual(view.balls, window.formation().ballsOn(
      table, panel.cueName))
    self.assertIn(window.formation().said(), panel.status)
    window.showKegler()
    self.assertIsNone(window.formation())
    self.assertEqual(view.balls, KegleTable(table).opening())
    window.close()
    other = self.openWindow()
    self.assertEqual(other.opening(), 'fixed')
    other.setOpening(savedOpening())
    self.assertEqual(other.opening(), 'drawn')
    other.close()

  def run_rules_choice(self) -> None:
    """Three-cushion is judged by the French rules unless told the
    Danish (the user: "Have the French rules be the default with Danish
    as an option"): the menu 'Rules' takes the rule book and keeps it
    ('savedRules'), the one in use ticked; the match under way and those
    to come are judged by it. By the Danish rules the opening shot from
    the fixed spots may reach red by a cushion first, the foul it is by
    the French, and the calls cite DDBU's paragraphs."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    self.assertEqual((window.rulesCode(), savedRules()), ('ffb', 'ffb'))
    self.assertEqual(window.match().rules.code, 'ffb')
    menu = self.actionOf(window.mainMenuBar, 'Rules').menu()
    self.assertEqual([(action.text(), action.isChecked())
                      for action in menu.actions()],
                     [("French, the FFB's Code sportif", True),
                      ("Danish, DDBU's Spilleregler", False)])
    window.skipLag('white')
    balls = view.balls
    cushionFirst = (Touch('cushion', 'white', 'foot'),
                    Touch('ball', 'white', 'red'))
    opening = Shot('white', 'white', balls, cushionFirst, balls, True,
                   0.0, -1.0, False, False)
    call = window.referee().call(opening)
    self.assertEqual((call.foul, call.article), (True, '2.2.03'))
    self.actionOf(menu, "Danish, DDBU's Spilleregler").trigger()
    self.assertEqual((window.rulesCode(), savedRules()), ('ddbu', 'ddbu'))
    self.assertEqual(QSettings(*SETTINGS).value('rules'), 'ddbu')
    self.assertEqual(window.match().rules.code, 'ddbu')
    self.assertEqual(window.match().phase, 'break')
    self.assertEqual(view.balls, balls)
    self.assertFalse(window.referee().call(opening).foul)
    white, yellow, red = view.balls
    window.shoot(yellow.x - white.x, yellow.y - white.y)
    window.finish()
    self.assertIn('§ 3.2', panel.callWords)
    window.newGame()
    self.assertEqual(window.match().rules.code, 'ddbu')
    window.setLanguage('da')
    self.assertEqual(self.actionOf(window.mainMenuBar, 'Regler').menu(),
                     menu)
    self.assertEqual([action.text() for action in menu.actions()
                      if action.isChecked()],
                     ["Danske, DDBU's spilleregler"])
    window.setLanguage('en')
    with self.assertRaises(ValueError):
      window.setRules('umb')
    self.actionOf(menu, "French, the FFB's Code sportif").trigger()
    self.assertEqual((window.rulesCode(), savedRules()), ('ffb', 'ffb'))
    self.assertEqual(window.match().rules.code, 'ffb')
    window.chooseRules('ddbu')
    window.close()
    other = self.openWindow()
    self.assertEqual(other.rulesCode(), 'ffb')
    other.setRules(savedRules())
    self.assertEqual(other.match().rules.code, 'ddbu')
    other.close()

  def madeReady(self, window: BilliardsWindow) -> None:
    """Has the game played by the new simulation and runs the window's
    frames until a worker has it ready for that game: compiled there, if
    this machine never did."""
    window.setPhysics('stepped')

    def ready() -> bool:
      window.tick()
      return window.gameKind() in window.__physics_ready__

    self.assertTrue(self.waitUntil(ready, WORKED))

  def assertPlayedBy(self, window: BilliardsWindow,
                     recorder: object) -> None:
    """Asserts that the shot last shown is the one 'recorder' plays of
    the balls it was struck with, sample for sample, and that the balls
    it left rest as they came to lie."""
    recording = window.recording()
    self.assertTrue(recording.over)
    self.assertEqual(recording, recorder.recorded(recording.ballsAt(0.0)))
    self.assertEqual(window.__play_recorder__, recorder)

  def run_physics_choice(self) -> None:
    """The games are played by the engine there was before unless
    told the new simulation (the user: "Give the billards game a
    selector between physics engine"): the menu 'Physics', beside
    'Rules', takes the engine and keeps it ('savedPhysics'), the one in
    use ticked, in every language; the balls lie as they lay, the match
    goes on. One choice serves both games (the user: "let's expand the
    simulation to cover the kegler game as well!"): taken at either
    table it holds at the other. A window opened by itself has the engine
    as before; an engine there is not raises."""
    window = self.openWindow()
    window.frameTimer.stop()
    self.assertEqual((window.physicsCode(), savedPhysics()),
                     ('classic', 'classic'))
    self.assertIs(window.engine(), window.motion)
    menu = self.actionOf(window.mainMenuBar, 'Physics').menu()

    def shown() -> list:
      """The menu's lines: the words, ticked or not, to be had or
      not."""
      return [(action.text(), action.isChecked(), action.isEnabled())
              for action in menu.actions() if action.isVisible()]

    self.assertEqual(shown(), [('As before', True, True),
                               ('The new simulation', False, True)])
    window.skipLag('white')
    match, balls = window.match(), window.view.balls
    self.actionOf(menu, 'The new simulation').trigger()
    self.assertEqual((window.physicsCode(), savedPhysics()),
                     ('stepped', 'stepped'))
    self.assertEqual(QSettings(*SETTINGS).value('physics'), 'stepped')
    self.assertIsInstance(window.engine(), SteppedMotion)
    self.assertEqual((window.match(), window.view.balls), (match, balls))
    self.assertEqual(shown(), [('As before', False, True),
                               ('The new simulation', True, True)])
    window.setLanguage('da')
    self.assertIs(self.actionOf(window.mainMenuBar, 'Fysik').menu(), menu)
    self.assertEqual(shown(), [('Som før', False, True),
                               ('Den nye simulering', True, True)])
    window.setLanguage('en')
    window.setKind('kegler')
    self.assertIsInstance(window.engine(), SteppedMotion)
    self.assertIsInstance(window.recorderFor(window.view.balls),
                          SteppedKegleRecorder)
    self.assertEqual(shown(), [('As before', False, True),
                               ('The new simulation', True, True)])
    self.actionOf(menu, 'As before').trigger()
    self.assertEqual((window.physicsCode(), savedPhysics()),
                     ('classic', 'classic'))
    self.assertIs(window.engine(), window.motion)
    self.assertIsInstance(window.recorderFor(window.view.balls),
                          KegleRecorder)
    self.assertEqual(shown(), [('As before', True, True),
                               ('The new simulation', False, True)])
    self.actionOf(menu, 'The new simulation').trigger()
    window.setKind('carom')
    self.assertIsInstance(window.engine(), SteppedMotion)
    self.assertEqual(shown(), [('As before', False, True),
                               ('The new simulation', True, True)])
    with self.assertRaises(ValueError):
      window.setPhysics('unreal')
    self.assertEqual(window.physicsCode(), 'stepped')
    window.close()
    other = self.openWindow()
    self.assertEqual(other.physicsCode(), 'classic')
    other.setPhysics(savedPhysics())
    self.assertEqual(other.physicsCode(), 'stepped')
    other.choosePhysics('classic')
    self.assertEqual((other.physicsCode(), savedPhysics()),
                     ('classic', 'classic'))
    other.close()

  def run_physics_strokes(self) -> None:
    """A stroke is played by the engine chosen, through to its call,
    sample for sample what that engine's own recorder plays; changed
    while balls roll, the stroke under way plays out by the one it was
    struck in and the next is the other's; 'Replay' shows the shot as
    it was played. The new simulation is made ready by a worker, the
    window going on, the status saying so till it is. The trenches and
    the maps are the engine's own, shown anew as it is changed. A ball
    the new simulation leaves pressed into a cushion by a hair lies at
    rest, to be struck again. Keglebillard's stroke is played by the
    engine chosen too."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    drawn, setTrenches = [], view.setTrenches

    def kept(trenches: tuple) -> None:
      """Keeps what is drawn, and draws it."""
      drawn.append(trenches)
      setTrenches(trenches)

    view.setTrenches = kept
    window.setMode('sandbox')
    white, yellow, red = view.balls
    aim = (red.x - white.x + 40.0, red.y - white.y)
    plain, stepped = Recorder(Motion()), SteppedRecorder(SteppedMotion())
    window.shoot(*aim)
    window.setPhysics('stepped')
    window.finish()
    self.assertPlayedBy(window, plain)
    self.assertTrue(window.callShown)
    window.mulligan()
    self.assertEqual(view.balls, (white, yellow, red))
    #  Made ready: not waited for, and said.
    self.assertFalse(window.__physics_ready__)
    before = time.monotonic()
    window.tick()
    self.assertLess(time.monotonic() - before, 0.5)
    self.assertIn('being made ready', panel.status)
    self.madeReady(window)
    self.assertNotIn('being made ready', panel.status)
    #  The trenches: the shot aimed, as the new simulation plays it.
    view.faceCamera(*aim)

    def trenched() -> bool:
      """Whether the trenches of the aim taken are drawn."""
      window.tick()
      shown = window.__trench_shown__
      heading = view.cameraHeading()
      return shown is not None and heading is not None and (
        shown[0][0].aimX, shown[0][0].aimY) == tuple(heading)

    self.assertTrue(self.waitUntil(trenched, WORKED))
    heading = view.cameraHeading()
    shot = SteppedTrenches(SteppedMotion(), window.cue, 'white', *heading,
                           panel.speed, panel.top, panel.side,
                           window.leastRise())
    self.assertEqual(drawn[-1], shot.trenchesOf(view.balls))
    #  The maps: the engine's own ways, and the other's once changed.
    window.toggleUnfolded()
    shownMap = window.unfoldedMap

    def ran() -> bool:
      """Whether the map shows the shot's three ways."""
      window.tick()
      return len(shownMap.runs()) == 3

    way = math.atan2(heading[1], heading[0])
    struck = SteppedTrenches(SteppedMotion(), window.cue, 'white',
                             math.cos(way), math.sin(way), panel.speed,
                             panel.top, panel.side,
                             window.leastRise()).struckOf(view.balls)
    ways = {}
    for code, recorder in (('stepped', SteppedRecorder(SteppedMotion(),
                                                       250.0)),
                           ('classic', Recorder(Motion(), 250.0))):
      window.setPhysics(code)
      self.assertTrue(self.waitUntil(ran, WORKED))
      played = recorder.recorded(struck)
      ways[code] = shownMap.runs()[0]
      self.assertEqual(ways[code], shownMap.unfolded.runOf(played))
      window.setPhysics('stepped' if code == 'classic' else 'classic')
      self.assertEqual(shownMap.runs(), ())
    self.assertNotEqual(ways['classic'], ways['stepped'])
    window.toggleUnfolded()
    #  The stroke, its call, its replay; then changed back mid-shot.
    window.setPhysics('stepped')
    window.shoot(*aim)
    window.setPhysics('classic')
    window.finish()
    self.assertPlayedBy(window, stepped)
    self.assertTrue(window.callShown)
    self.assertTrue(panel.callWords)
    self.assertTrue(window.resting())
    lying = view.balls
    window.replay()
    self.assertTrue(window.playing)
    window.finish()
    self.assertEqual(view.balls, lying)
    window.shoot(0.3, 1.0)
    window.finish()
    self.assertPlayedBy(window, plain)
    #  A game: the lag and the break by the new simulation, called.
    window.setPhysics('stepped')
    window.setMode('game')
    self.lagPlayed(window)
    self.assertPlayedBy(window, stepped)
    window.newGame()
    window.skipLag('white')
    white, yellow, red = view.balls
    window.shoot(yellow.x - white.x, yellow.y - white.y)
    window.finish()
    self.assertPlayedBy(window, stepped)
    self.assertIn('2.2.03', panel.callWords)
    self.assertEqual(window.match().cueBall(), 'yellow')
    #  Pressed by a hair, at rest: moved the hair, and struck again.
    reach = window.motion.reach()
    sunk = (Ball('white', reach - 2e-4, 700.0), *view.balls[1:])
    self.assertTrue(window.motion.inContact(sunk))
    self.assertTrue(stepped.resting(sunk))
    lain = window._laidStill(sunk)
    self.assertFalse(window.motion.inContact(lain))
    self.assertLess(abs(lain[0].x - sunk[0].x), 1e-3)
    self.assertEqual(lain[1:], tuple(
      Ball(ball.name, ball.x, ball.y, ball.turn) for ball in sunk[1:]))
    window.setMode('sandbox')
    window.setKind('kegler')
    for code, kind in (('stepped', SteppedKegleRecorder),
                       ('classic', KegleRecorder)):
      window.setPhysics(code)
      window.shoot(0.0, 1.0)
      recorder = window.recorderFor(window.__struck_balls__)
      self.assertIsInstance(recorder, kind)
      window.finish()
      self.assertPlayedBy(window, recorder)
      self.assertFalse(window.playing)
    window.close()

  def run_physics_opponent(self) -> None:
    """The computer imagines its strokes in the engine that will play
    them (its honesty): asked by the new simulation it thinks in that,
    in its lag as in its stroke, and the stroke it strikes is played by
    it; changed while it thinks, what it thought is dropped, its process
    told so and not waited for (the window stood still for up to a
    second), and it thinks anew by the other; in keglebillard it is the
    same. It is not asked before the new simulation is ready for the
    game played."""
    window = self.openWindow()
    window.frameTimer.stop()
    window.__computer_skill__ = Skill('quick', 0.1, 0.02, 0.02, 60, 12)
    window.__computer_seed__ = 40
    window.__turn_rate__ = 20.0
    window.setOpponent('club')
    window.newGame()
    noted = self.askedOf(window)
    window.setPhysics('stepped')
    window.skipLag('yellow')
    self.assertTrue(window.computerDue())
    cue = window.match().cueBall()
    window.tick()
    self.assertIsNone(window.computerThinking())
    self.madeReady(window)
    self.computerPlays(window)
    asked = [job for job, _ in self.strokesOf(noted)]
    self.assertEqual([job.kind for job in asked], ['carom'])
    self.assertIsInstance(asked[-1].motion, SteppedMotion)
    self.assertIsInstance(window.__play_recorder__, SteppedRecorder)
    self.assertIsNone(window.computerThinking())
    struck = {ball.name: ball for ball in window.recording().ballsAt(0.0)}
    self.assertGreater(math.hypot(struck[cue].vx, struck[cue].vy), 300.0)
    window.finish()
    self.assertEqual(window.match().innings[1], 1)
    #  Changed while it thinks.
    window.newGame()
    window.skipLag('yellow')
    window.tick()
    self.assertIsNotNone(window.computerThinking())
    process = window.opponentWorker.__shot_process__
    window.setPhysics('classic')
    self.assertIsNone(window.computerThinking())
    window.tick()
    self.assertIs(self.strokesOf(noted)[-1][0].motion, window.motion)
    self.assertIs(window.opponentWorker.__shot_process__, process)
    self.assertTrue(process.is_alive())
    #  The lag, and keglebillard.
    window.setPhysics('stepped')
    window.newGame()
    window.shoot(0.0, -1.0)
    self.computerPlays(window)
    lag = self.strokesOf(noted)[-1][0]
    self.assertEqual(lag.kind, 'lag')
    self.assertIsInstance(lag.motion, SteppedMotion)
    window.finish()
    self.assertIsInstance(window.__play_recorder__, SteppedRecorder)
    window.setKind('kegler')
    window.skipLag('yellow')
    window.tick()
    self.assertIsNone(window.computerThinking())
    self.madeReady(window)
    self.computerPlays(window)
    stroke = self.strokesOf(noted)[-1][0]
    self.assertEqual(stroke.kind, 'kegler')
    self.assertIsInstance(stroke.motion, SteppedMotion)
    self.assertIsInstance(window.__play_recorder__, SteppedKegleRecorder)
    window.newGame()
    window.setPhysics('classic')
    window.skipLag('yellow')
    window.tick()
    stroke = self.strokesOf(noted)[-1][0]
    self.assertEqual(stroke.kind, 'kegler')
    self.assertIs(stroke.motion, window.motion)
    window.close()
    self.assertFalse(window.opponentWorker.running)

  def run_physics_readying(self) -> None:
    """No stroke waits for the new simulation to be made ready but its
    own: while it is, the worker that plays the strokes is asked for
    none of it, no trenches either, the shadow showing alone; the engine
    as before chosen again plays its stroke at once, in either game; one
    of the new simulation's is asked of that worker, which then has it
    ready itself, for that game: each is made ready for by itself, the
    game sat down to at once, whatever else is being made ready. Once it is
    ready the trenches drawn are of the aim taken alone: none of an aim
    taken before another ball was looked from, or the engine as before
    was played by."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    window.setMode('sandbox')
    drawn, setTrenches = [], view.setTrenches
    asked, start = [], window.worker.start

    def kept(trenches: tuple) -> None:
      """Keeps what is drawn, and draws it."""
      drawn.append(trenches)
      setTrenches(trenches)

    def noted(shot: object, balls: tuple) -> None:
      """Notes what the worker is asked, and asks it."""
      asked.append(shot)
      start(shot, balls)

    view.setTrenches, window.worker.start = kept, noted
    #  One that has it ready never: whoever waited for it would wait on.
    readier, readied = window.previewerHigh, []
    readier.start = lambda shot, balls: readied.append(shot)
    readier.received = lambda: []
    aim = (0.3, -1.0)
    view.faceCamera(*aim)
    window.setPhysics('stepped')
    for _ in range(5):
      window.tick()
    self.assertEqual(readied, [SteppedRecorder(SteppedMotion())])
    self.assertIn('being made ready', panel.status)
    self.assertEqual((asked, drawn), ([], []))
    self.assertFalse(view.sceneValue('trenchesShown'))
    window.setPhysics('classic')
    window.tick()
    self.assertNotIn('being made ready', panel.status)
    window.shoot(*aim)
    self.settle(window)
    self.assertPlayedBy(window, Recorder(Motion()))
    window.setPhysics('stepped')
    window.setKind('kegler')
    window.tick()
    self.assertIsInstance(readied[-1], SteppedKegleRecorder)
    self.assertIn('being made ready', panel.status)
    window.setPhysics('classic')
    window.tick()
    self.assertNotIn('being made ready', panel.status)
    window.shoot(0.0, 1.0)
    self.settle(window)
    self.assertEqual([type(each) for each in asked],
                     [Recorder, KegleRecorder])
    self.assertFalse(window.__physics_ready__)
    window.setPhysics('stepped')
    for kind, way, due in (('kegler', (0.0, 1.0), SteppedKegleRecorder),
                           ('carom', aim, SteppedRecorder)):
      window.setKind(kind)
      window.shoot(*way)
      window.tick()
      #  Said, unless the shot has come already: the worker that has the
      #  one game's kernels is quick to have the other's.
      self.assertTrue('being made ready' in panel.status
                      or kind in window.__physics_ready__)
      self.settle(window)
      self.assertIsInstance(window.__play_recorder__, due)
      window.tick()
      self.assertIn(kind, window.__physics_ready__)
      self.assertNotIn('being made ready', panel.status)
    self.assertPlayedBy(window, SteppedRecorder(SteppedMotion()))

    def trenched(way: tuple) -> None:
      """Turns the aim 'way' and runs frames until trenches of that aim
      are drawn; till they have come those of the aim before may be, a
      frame or two old, and on a busy machine more."""
      drawn.clear()
      view.faceCamera(*way)
      wanted = math.atan2(way[1], way[0])

      def ran() -> bool:
        """Whether they are drawn, after another frame."""
        window.tick()
        if not drawn:
          return False
        (x, y), (toX, toY) = drawn[-1][0].points[:2]
        return abs(math.atan2(toY - y, toX - x) - wanted) < 0.005

      self.assertTrue(self.waitUntil(ran, WORKED))

    trenched((0.3, 1.0))
    panel.chooseLook('red')
    window.tick()
    view.faceCamera(-0.4, -1.0)
    panel.chooseLook('white')
    trenched((-0.4, -1.0))
    window.setPhysics('classic')
    window.tick()
    view.faceCamera(0.8, 0.6)
    window.setPhysics('stepped')
    trenched((0.8, 0.6))
    window.close()

  def run_physics_lacking(self) -> None:
    """The new simulation not to be had, its data file missing: chosen
    in the menu it raises, the engine as before ticked still, played by
    and kept, and the status says so till a stroke is struck, at either
    table; kept from the run before, the room opens
    all the same, what was raised printed, a game sat down to says so,
    and the choice stays kept: the file there again, it is taken."""
    window = self.openWindow()
    window.frameTimer.stop()
    window.setMode('sandbox')
    panel = window.panel
    actions = window.__physics_actions__
    made = SteppedMotion.__init__
    self.addCleanup(setattr, SteppedMotion, '__init__', made)

    def gone(*_) -> None:
      """Stands in for the engine with its data file missing."""
      raise FileNotFoundError('stepped_table.json')

    def asBefore() -> None:
      """Holds the window to the engine as before."""
      self.assertEqual(window.physicsCode(), 'classic')
      self.assertIs(window.engine(), window.motion)
      self.assertEqual([actions[code].isChecked() for code in (
        'classic', 'stepped')], [True, False])

    SteppedMotion.__init__ = gone
    actions['stepped'].setChecked(True)
    with self.assertRaises(FileNotFoundError):
      window.choosePhysics('stepped')
    asBefore()
    self.assertEqual(savedPhysics(), 'classic')
    window.tick()
    self.assertIn('not to be had', panel.status)
    window.setKind('kegler')
    window.tick()
    self.assertIn('not to be had', panel.status)
    window.setKind('carom')
    window.tick()
    self.assertIn('not to be had', panel.status)
    window.shoot(0.3, -1.0)
    window.finish()
    window.tick()
    self.assertNotIn('not to be had', panel.status)
    window.close()
    other = self.openWindow()
    other.frameTimer.stop()
    QSettings(*SETTINGS).setValue('physics', 'stepped')
    said = io.StringIO()
    with contextlib.redirect_stderr(said):
      other.resumePhysics(savedPhysics())
    self.assertIn('FileNotFoundError: stepped_table.json', said.getvalue())
    window, actions = other, other.__physics_actions__
    asBefore()
    other.enterRoom()
    other.sitDown('carom', 'game')
    other.tick()
    self.assertIn('not to be had', other.panel.status)
    self.assertIn('not to be had', other.boards()[0]['line'])
    self.assertEqual(savedPhysics(), 'stepped')
    with self.assertRaises(ValueError):
      other.resumePhysics('unreal')
    SteppedMotion.__init__ = made
    other.resumePhysics(savedPhysics())
    self.assertIsInstance(other.engine(), SteppedMotion)
    self.assertTrue(actions['stepped'].isChecked())
    other.tick()
    self.assertNotIn('not to be had', other.panel.status)
    other.close()

  def run_ball_design(self) -> None:
    """The balls carry the marks chosen (the user: "make the rotation
    indicators be customizable: no indicators, circular indicators,
    rectangular indicators. Then for either, have variable colour,
    shape, size and amount of indicators ... the default ... relatively
    large rectangular black indicators as in Korea"). Never told, they
    are the Korean tours': six long bars with round ends. The menu
    'Balls' changes one thing at a time, ticks what is in use, keeps
    the design for the next run ('savedBallDesign') and hands it to the
    scene and to the window of the colours, whose the colours are
    ('run_colour_window'): marks of each kind or none, their number,
    size and shape, sharp corners. Keglebillard's are its own (the user:
    "They have to be independently editable"), and chosen there leave
    these as they are."""
    window = self.openWindow()
    window.frameTimer.stop()
    view = window.view
    self.assertEqual(window.ballDesign(), BallDesign())
    self.assertEqual(savedBallDesign('carom'), BallDesign())
    self.assertEqual(view.sceneValue('dotCount'), 6)
    self.assertEqual((view.sceneValue('dotLong'),
                      view.sceneValue('dotWide'),
                      view.sceneValue('dotRound')), BallDesign().halves())
    menu = self.actionOf(window.mainMenuBar, 'Balls').menu()

    def ticked(title: str) -> list:
      """What is ticked in the submenu 'title' of the menu."""
      return [action.text() for action in self.actionOf(
        menu, title).menu().actions() if action.isChecked()]

    def take(title: str, entry: str) -> None:
      """Takes 'entry' of the submenu 'title'."""
      self.actionOf(self.actionOf(menu, title).menu(), entry).trigger()

    self.assertEqual(ticked('Marks'), ['Rectangles'])
    self.assertEqual(ticked('Marks a ball'), ['6'])
    self.assertEqual(ticked('Size'), ['Large'])
    self.assertEqual(ticked('Shape'), ['Long bar', 'Round corners'])
    take('Marks', 'Circles')
    design = window.ballDesign()
    self.assertEqual((design.marks(), design.halves()),
                     ('circles', (5.5, 5.5, 5.5)))
    self.assertEqual(savedBallDesign('carom'), design)
    self.assertEqual(view.sceneValue('dotLong'), 5.5)
    self.assertFalse(self.actionOf(menu, 'Shape').isEnabled())
    take('Size', 'Medium')
    self.assertEqual(window.ballDesign(), BallDesign.dotted())
    take('Marks a ball', '12')
    self.assertEqual(view.sceneValue('dotCount'), 12)
    self.assertEqual(ticked('Marks a ball'), ['12'])
    take('Marks', 'None')
    self.assertEqual(view.sceneValue('dotCount'), 0)
    self.assertFalse(self.actionOf(menu, 'Size').isEnabled())
    self.assertEqual(savedBallDesign('carom').marks(), 'none')
    window.colours.chooseThing('red')
    self.assertFalse(window.colours.second.isEnabled())
    take('Marks', 'Rectangles')
    self.assertTrue(window.colours.second.isEnabled())
    take('Marks a ball', '8')
    take('Size', 'Small')
    take('Shape', 'Square')
    take('Shape', 'Round corners')
    design = window.ballDesign()
    self.assertEqual((design.marks(), design.count(), design.length(),
                      design.width(), design.corners()),
                     ('rectangles', 8, 14.0, 14.0, 0.0))
    self.assertEqual((view.sceneValue('dotLong'),
                      view.sceneValue('dotWide'),
                      view.sceneValue('dotRound')), (7.0, 7.0, 0.0))
    self.assertEqual(ticked('Shape'), ['Square'])
    kept = window.ballDesign()
    self.assertEqual(savedBallDesign('carom'), kept)
    window.setLanguage('da')
    self.assertEqual(self.actionOf(window.mainMenuBar, 'Baller').menu(),
                     menu)
    self.assertEqual(ticked('Mærker'), ['Rektangler'])
    window.setLanguage('en')
    window.showKegler()
    self.assertEqual(window.ballDesign(), BallDesign())
    self.assertEqual(view.sceneValue('dotCount'), 6)
    self.assertEqual(ticked('Marks a ball'), ['6'])
    self.actionOf(menu, 'Six dots, as before').trigger()
    self.assertEqual(window.ballDesign(), BallDesign.dotted())
    self.assertEqual((savedBallDesign('kegler'), savedBallDesign('carom')),
                     (BallDesign.dotted(), kept))
    self.actionOf(menu, 'As on the Korean tour').trigger()
    self.assertEqual(savedBallDesign('kegler'), BallDesign())
    window.setKind('carom')
    self.assertEqual((window.ballDesign(), view.sceneValue('dotCount')),
                     (kept, 8))
    window.close()
    other = self.openWindow()
    self.assertEqual(other.ballDesign(), BallDesign())
    other.setBallDesign(kept)
    self.assertEqual(other.view.sceneValue('dotCount'), 8)
    other.close()

  def run_score_bar(self) -> None:
    """The score shows over the view as television shows it (the user:
    a more satisfactory GUI showing current score and run): a bar along
    the bottom with both players, lit for the one at the table, the run
    under way beside his points. It is fed the club board's own facts:
    at a lag it says so and lights no one; in play it lights the player
    at the table and counts his run; in keglebillard it knows pins may
    be due. A sandbox, a board without names, has no bar, and neither
    has the room while walking."""
    window = self.openWindow()
    window.frameTimer.stop()
    view = window.view
    bar = view.rootObject().findChild(QObject, 'scoreBar')
    self.assertIsNotNone(bar)
    window.setMode('game')
    window.newGame()
    self.assertTrue(bar.property('manned'))
    self.assertTrue(bar.property('visible'))
    self.assertTrue(bar.property('lagging'))
    self.assertEqual(bar.property('at'), -1)
    self.assertFalse(bar.property('kegler'))
    live = window.boards()[0]
    self.assertEqual(live['phase'], 'lag')
    self.assertEqual(live['lagLabel'], 'LAG')
    window.skipLag('white')
    self.assertFalse(bar.property('lagging'))
    self.assertEqual(bar.property('at'), window.match().current)
    self.assertEqual(bar.property('run'), 0)
    self.assertGreater(bar.property('width'), 300.0)
    self.assertEqual(bar.property('height'), 64.0)
    window.setKind('kegler')
    window.setMode('game')
    window.newGame()
    self.assertTrue(bar.property('kegler'))
    self.assertTrue(bar.property('visible'))
    self.assertFalse(window.boards()[0]['cushionDue'])
    self.assertEqual(window.boards()[0]['cushionLabel'], 'CUSHION DUE')
    window.setMode('sandbox')
    self.assertFalse(bar.property('manned'))
    self.assertFalse(bar.property('visible'))
    window.setMode('game')
    self.assertTrue(bar.property('visible'))
    window.enterRoom()
    self.assertFalse(bar.property('visible'))

  def computerPlays(self, window: BilliardsWindow) -> None:
    """Runs the window's frames until the computer has struck, the shot
    under way: its thinking polled as the frames would poll it."""
    def struck() -> bool:
      window.tick()
      return window.playing
    self.assertTrue(self.waitUntil(struck, 240000))
    self.assertTrue(self.waitUntil(
      lambda: window.recording().count() > 0, 120000))

  def run_computer_opponent(self) -> None:
    """The second player may be the computer (the user: "An AI
    opponent"), chosen in the menu 'Opponent' with its level: he is
    then called Computer, on the board and the score bar too. When it
    is his turn the player cannot strike for him; the computer has its
    stroke thought out in a process of its own, the status telling how
    far it is, turns the camera to its aim, shows the point struck and
    the power, and strikes: its own ball, a stroke the cue can strike,
    the game going on from it as from any shot. It lags once white's
    lag is set, and breaks when it wins the lag. A new game drops what
    it was thinking out; a person takes the seat again and the name
    goes with the computer."""
    window = self.openWindow()
    window.frameTimer.stop()
    panel = window.panel
    self.assertEqual(window.opponent(), '')
    self.assertFalse(window.computerDue())
    window.__computer_skill__ = Skill('quick', 0.1, 0.02, 0.02, 60, 12)
    window.__computer_seed__ = 40
    window.__turn_rate__ = 20.0
    window.setOpponent('club')
    self.assertEqual(window.opponent(), 'club')
    window.setMode('game')
    window.newGame()
    self.assertEqual(window.match().names, ('Player 1', 'Computer'))
    self.assertEqual(window.boards()[0]['names'][1], 'Computer')
    actions = window.__opponent_actions__
    self.assertTrue(actions['club'].isChecked())
    self.assertFalse(actions[''].isChecked())
    self.assertEqual(actions['master'].text(), 'Computer: master')
    #  The lag: white's is the player's to set, then the computer lags.
    self.assertFalse(window.computerDue())
    window.tick()
    self.assertIsNone(window.computerThinking())
    window.shoot(0.0, -1.0)
    self.assertFalse(window.playing)
    self.assertTrue(window.computerDue())
    self.computerPlays(window)
    moving = {ball.name for ball in window.recording().ballsAt(0.0)
              if math.hypot(ball.vx, ball.vy) > 0.0}
    self.assertEqual(moving, {'white', 'yellow'})
    window.finish()
    #  It breaks when it wins the lag: thinking, then its own stroke.
    window.newGame()
    window.skipLag('yellow')
    match = window.match()
    self.assertEqual((match.phase, match.current), ('break', 1))
    self.assertTrue(window.computerDue())
    before = window.view.balls
    window.shoot(0.0, -1.0)
    self.assertFalse(window.playing)
    self.assertEqual(window.view.balls, before)
    window.pullPressed(400.0, 300.0)
    window.pullMoved(400.0, 500.0)
    window.pullReleased()
    self.assertFalse(window.playing)
    window.tick()
    self.assertIsNotNone(window.computerThinking())
    self.assertIn('%', panel.status)
    self.assertTrue(window.opponentWorker.running)
    self.computerPlays(window)
    self.assertIsNone(window.computerThinking())
    cue = match.cueBall()
    struck = {ball.name: ball
              for ball in window.recording().ballsAt(0.0)}
    self.assertGreater(math.hypot(struck[cue].vx, struck[cue].vy), 300.0)
    others = [ball for name, ball in struck.items() if name != cue]
    self.assertTrue(all(ball.vx == 0.0 == ball.vy for ball in others))
    window.finish()
    after = window.match()
    self.assertEqual(after.innings[1], 1)
    #  A new game drops what it thinks out; a person takes the seat.
    window.newGame()
    window.skipLag('yellow')
    window.tick()
    self.assertIsNotNone(window.computerThinking())
    window.newGame()
    self.assertIsNone(window.computerThinking())
    worker = window.opponentWorker

    def letGo() -> bool:
      """Whether its process has heard that the stroke is dropped."""
      self.assertEqual(worker.received(), [])
      return worker.__shot_taken__ == worker.__shot_sent__

    self.assertTrue(self.waitUntil(letGo, WORKED))
    self.assertTrue(worker.running)
    window.setOpponent('')
    self.assertEqual(window.match().names, ('Player 1', 'Player 2'))
    self.assertFalse(window.computerDue())
    with self.assertRaises(ValueError):
      window.setOpponent('wizard')

  def run_computer_aim_locked(self) -> None:
    """While it is the computer's turn the aim is not the player's (the
    user: "when the computer is thinking, the user can still move his
    aim causing him to miss. It should be locked"): neither the keys
    nor a map's drag turn it, the point struck, the butt and the power
    stay, the view does not turn under the mouse; and whatever the
    panel is made to show, the stroke struck is the one it decided on.
    His own turn, all is his again."""
    window = self.openWindow()
    window.frameTimer.stop()
    panel, view = window.panel, window.view
    window.__computer_skill__ = Skill('quick', 0.1, 0.02, 0.02, 60, 12)
    window.__computer_seed__ = 40
    window.__turn_rate__ = 0.0
    window.setOpponent('club')
    window.setMode('game')
    window.newGame()
    window.skipLag('white')
    window.chooseBreak(True)
    window.tick()
    self.assertFalse(window.aimLocked())
    self.assertTrue(panel.picker.isEnabled())
    self.assertFalse(view.rootObject().property('aimLocked'))
    window.spinBy(1.0, 0.0)
    self.assertGreater(panel.picker.top, 0.0)

    def tried() -> None:
      """Has the player try to spoil it in every way he has."""
      window.spinBy(3.0, -3.0)
      window.raiseBy(4.0)
      window.turnAim(5.0, 0.0)
      window.aimFromMap(0.3, 0.7)
      window.centreHit()
      window.levelCue()

    window.newGame()
    window.skipLag('yellow')
    window.tick()
    self.assertTrue(window.computerDue())
    self.assertTrue(window.aimLocked())
    self.assertFalse(panel.picker.isEnabled())
    self.assertFalse(panel.powerSlider.isEnabled())
    self.assertTrue(view.rootObject().property('aimLocked'))
    heading, hit = view.cameraHeading(), (panel.top, panel.side)
    tried()
    self.assertEqual(view.cameraHeading(), heading)
    self.assertEqual((panel.top, panel.side), hit)
    self.assertEqual(panel.picker.lifted, 0.0)

    def decided() -> bool:
      """Whether it has decided and shows its stroke."""
      window.tick()
      return window.__computer_answer__ is not None

    self.assertTrue(self.waitUntil(decided, 240000))
    balls, answer, _ = window.__computer_answer__
    shown = (panel.top, panel.side, panel.speed)
    tried()
    self.assertEqual((panel.top, panel.side, panel.speed), shown)
    #  However the panel came to show something else, it strikes its own.
    panel.picker.setHit(-0.5, 0.3)
    panel.powerSlider.quantity = panel.powerSlider.low
    window.__turn_rate__ = 20.0
    self.computerPlays(window)
    self.assertFalse(window.aimLocked())
    self.assertEqual((panel.top, panel.side, panel.speed), shown)
    ball = {each.name: each for each in window.recording().ballsAt(0.0)}[
      window.match().cueBall()]
    self.assertAlmostEqual(0.001 * math.hypot(ball.vx, ball.vy),
                           0.001 * shown[2], 1)
    window.tick()
    self.assertTrue(panel.picker.isEnabled())
    self.assertFalse(view.rootObject().property('aimLocked'))

  def run_computer_keglebillard(self) -> None:
    """In keglebillard the computer lays out when it wins the lag, puts
    red in hand down where the rules let it, and strikes red: the shot
    is played and called as any, the series his."""
    window = self.openWindow()
    window.frameTimer.stop()
    window.__computer_skill__ = Skill('quick', 0.1, 0.02, 0.02, 60, 12)
    window.__computer_seed__ = 7
    window.__turn_rate__ = 20.0
    window.setOpponent('beginner')
    window.setKind('kegler')
    window.setMode('game')
    window.newGame()
    self.assertEqual(window.match().names[1], 'Computer')
    window.skipLag('yellow')
    match = window.match()
    self.assertEqual((match.phase, match.current), ('play', 1))
    self.assertTrue(window.computerDue())
    self.computerPlays(window)
    struck = {ball.name: ball
              for ball in window.recording().ballsAt(0.0)}
    self.assertGreater(math.hypot(struck['red'].vx, struck['red'].vy),
                       300.0)
    red = struck['red']
    game = window.kegleGame()
    lying = tuple(Ball(ball.name, ball.x, ball.y, ball.turn)
                  for ball in struck.values())
    if match.inHand:
      self.assertIsNotNone(game.redPlaced(lying, red.x, red.y))
    window.finish()
    self.assertFalse(window.playing)
    self.assertIn(window.match().phase, ('play', 'over'))

  def askedOf(self, window: BilliardsWindow) -> list:
    """The list every job the computer's process is asked goes into from
    now on, with the balls it is asked for; asked all the same."""
    asked, start = [], window.opponentWorker.start

    def noted(job: object, balls: tuple) -> None:
      """Notes what the computer is asked, and asks it."""
      asked.append((job, balls))
      start(job, balls)

    window.opponentWorker.start = noted
    return asked

  def strokesOf(self, asked: list) -> list:
    """The strokes among what the computer was 'asked', and the balls
    each was asked for: not to be ready."""
    return [each for each in asked if each[0].kind != 'ready']

  def quickly(self, window: BilliardsWindow, seed: int) -> None:
    """Has the computer think only a little way ahead, its hand's slips
    drawn from 'seed', and strike as soon as it may."""
    window.__computer_skill__ = Skill('quick', 0.1, 0.02, 0.02, 60, 12)
    window.__computer_seed__ = seed
    window.__turn_rate__ = 20.0

  def thinks(self, window: BilliardsWindow) -> None:
    """Gives the computer its turn over and over, the shot shown standing
    still meanwhile, until it has its stroke thought out."""
    def thought() -> bool:
      window._computerTurn(time.monotonic())
      return window.__computer_answer__ is not None
    self.assertTrue(self.waitUntil(thought, 240000))

  def rolledPast(self, window: BilliardsWindow) -> float:
    """Strikes the shot after which the computer plays yellow, which never
    moved, while red still rolls (as 'run_early_outcome' has it), and
    returns from when in it the next shot may be set up, shown so far as
    a moment before."""
    panel = window.panel
    window.newGame()
    window.skipLag('white')
    named = {ball.name: ball for ball in window.view.balls}
    white, red = named['white'], named['red']
    panel.picker.setHit(0.0, 0.0)
    panel.powerSlider.quantity = 0.8
    window.shoot(red.x - white.x, red.y - white.y)
    self.assertTrue(self.waitUntil(lambda: window.recording().over, WORKED))
    self.shownTo(window, 0.05)
    name, when = window.__early_at__
    self.assertEqual(name, 'yellow')
    self.assertLess(when, window.recording().known() - 0.3)
    self.shownTo(window, when - 0.02)
    return when

  def assertThinksEarly(self, window: BilliardsWindow, asked: list,
                        when: float) -> None:
    """Holds that the computer is asked for its stroke at 'when' in the
    shot shown, as the player could set up his, and no sooner; for the
    balls as they come to lie; that it strikes only once all rest; and
    that what it strikes is the very stroke it would have thought out
    with the balls at rest."""
    asked.clear()
    window._computerTurn(time.monotonic())
    self.assertEqual(self.strokesOf(asked), [])
    self.shownTo(window, when + 0.02)
    self.assertTrue(window.playing and window.settingUp())
    self.assertFalse(window.resting())
    self.assertTrue(window.computerDue())
    window._computerTurn(time.monotonic())
    (job, balls), = self.strokesOf(asked)
    self.assertIsNotNone(window.computerThinking())
    self.assertIn('%', window.panel.status)
    recording = window.recording()
    self.thinks(window)
    self.assertIsNone(window.computerThinking())
    self.assertNotIn('%', window.panel.status)
    for _ in range(5):
      window._computerTurn(time.monotonic())
    self.assertIs(window.recording(), recording)
    self.assertTrue(window.playing)
    self.assertFalse(window.aimLocked())
    window.finish()
    self.assertEqual(window.view.balls, balls)
    self.assertFalse(window.playing)
    answer = window.__computer_answer__[1]
    self.assertEqual(answer, job.answered(window.view.balls))
    self.computerPlays(window)
    self.assertEqual(len(self.strokesOf(asked)), 1)
    struck = {ball.name: ball for ball in window.recording().ballsAt(0.0)}
    ball = struck[job.cue]
    speed = math.hypot(ball.vx, ball.vy)
    self.assertAlmostEqual(ball.vx / speed, answer['aim'][0], 6)
    self.assertAlmostEqual(ball.vy / speed, answer['aim'][1], 6)

  def run_computer_thinks_early(self) -> None:
    """The computer begins to think as the player could set up his own
    next shot, the balls it does not play rolling on still, and strikes
    once all rest; its stroke is the one it would have come to with all
    at rest. So by either engine of three-cushion, and by the new one in
    keglebillard."""
    window = self.openWindow()
    window.frameTimer.stop()
    window.setOpponent('club')
    self.quickly(window, 40)
    asked = self.askedOf(window)
    self.assertThinksEarly(window, asked, self.rolledPast(window))
    self.madeReady(window)
    self.assertThinksEarly(window, asked, self.rolledPast(window))
    self.assertIsInstance(self.strokesOf(asked)[0][0].motion, SteppedMotion)
    window.setKind('kegler')
    self.madeReady(window)
    window.skipLag('white')
    game = window.kegleGame()
    window.__kegle_game__ = KegleGame(game.table, game.match._with(
      ('layout', False), ('inHand', False)))
    window.view.balls = (Ball('white', 1128.0, 764.0),
                         Ball('yellow', 872.0, 855.0),
                         Ball('red', 1317.0, 649.0))
    window.refresh()
    window.panel.picker.setHit(-0.1, 0.0)
    window.panel.powerSlider.quantity = 1.5
    window.shoot(1128.0 - 1317.0, 764.0 - 649.0)
    self.assertTrue(self.waitUntil(lambda: window.recording().over, WORKED))
    self.shownTo(window, 0.05)
    name, when = window.__early_at__
    self.assertEqual(name, 'red')
    self.shownTo(window, when - 0.02)
    self.assertThinksEarly(window, asked, when)
    job = self.strokesOf(asked)[0][0]
    self.assertEqual(job.kind, 'kegler')
    self.assertIsInstance(job.motion, SteppedMotion)

  def run_computer_early_changes(self) -> None:
    """What changes while the computer thinks and balls still roll: another
    hand or another engine drops the thought and has it think anew with
    that; a replay asked for is none, nor is a mulligan, in a game; a new
    game, the sandbox, the other game or a person in its seat drops it for
    good, nothing struck, its process there still."""
    window = self.openWindow()
    window.frameTimer.stop()
    window.setOpponent('club')
    self.quickly(window, 40)
    self.madeReady(window)
    asked = self.askedOf(window)

    def thinking() -> list:
      """Has the computer think while red rolls on, and returns the
      strokes it has been asked for since."""
      when = self.rolledPast(window)
      self.shownTo(window, when + 0.02)
      asked.clear()
      window._computerTurn(time.monotonic())
      self.assertIsNotNone(window.computerThinking())
      return self.strokesOf(asked)

    first, = thinking()
    window.replay()
    window.mulligan()
    window._computerTurn(time.monotonic())
    self.assertIsNotNone(window.computerThinking())
    self.assertEqual(self.strokesOf(asked), [first])
    window.__computer_skill__ = Skill('other', 0.2, 0.04, 0.04, 50, 12)
    window.setOpponent('master')
    self.assertIsNone(window.computerThinking())
    window._computerTurn(time.monotonic())
    window.setPhysics('classic')
    self.assertIsNone(window.computerThinking())
    window._computerTurn(time.monotonic())
    first, second, third = self.strokesOf(asked)
    self.assertEqual([job.skill.name for job, _ in (first, second, third)],
                     ['quick', 'other', 'other'])
    self.assertIsInstance(second[0].motion, SteppedMotion)
    self.assertIsInstance(third[0].motion, Motion)
    self.assertEqual(first[1], third[1])
    window.finish()
    self.assertEqual(window.view.balls, third[1])
    self.computerPlays(window)
    self.assertIsInstance(window.__play_recorder__, Recorder)
    self.assertEqual(len(self.strokesOf(asked)), 3)

    def seatTaken() -> None:
      """A person sits down in the computer's place."""
      window.setOpponent('')

    process = window.opponentWorker.__shot_process__
    for change in (window.newGame, lambda: window.setMode('sandbox'),
                   lambda: window.setKind('kegler'), seatTaken):
      window.setKind('carom')
      window.setMode('game')
      window.setOpponent('club')
      thinking()
      change()
      self.assertIsNone(window.computerThinking())
      asked.clear()
      for _ in range(3):
        window.tick()
      self.assertEqual(self.strokesOf(asked), [])
      self.assertIsNone(window.__computer_answer__)
      self.assertIs(window.opponentWorker.__shot_process__, process)
      self.assertTrue(process.is_alive())
    window.finish()

  def run_computer_ready(self) -> None:
    """With a computer opponent chosen its process is started and made
    ready before it is asked for any stroke, for the game played, the
    engine and its hand, and again as one of them changes, once for each;
    by the new simulation not before a worker has that ready; none is
    started for a person; and no frame waits for it."""
    window = self.openWindow()
    window.frameTimer.stop()
    asked = self.askedOf(window)
    for _ in range(3):
      window.tick()
    self.assertEqual(asked, [])
    self.assertFalse(window.opponentWorker.running)
    window.setOpponent('club')
    frames = []

    def ready(count: int) -> None:
      """Runs frames until the last job asked is done, the 'count'th."""
      def done() -> bool:
        began = time.monotonic()
        window.tick()
        frames.append(time.monotonic() - began)
        worker = window.opponentWorker
        return worker.__shot_taken__ == worker.__shot_sent__ > 0
      self.assertTrue(self.waitUntil(done, WORKED))
      for _ in range(3):
        window.tick()
      self.assertEqual([job.kind for job, _ in asked], ['ready'] * count)
      self.assertTrue(window.opponentWorker.running)
      self.assertIsNone(window.computerThinking())

    ready(1)
    self.assertIsNone(asked[-1][0].kegle)
    self.assertEqual(asked[-1][0].skill.name, 'club')
    window.setOpponent('master')
    ready(2)
    self.assertEqual(asked[-1][0].skill.name, 'master')
    window.setPhysics('stepped')
    if window._readying():
      window._readyOpponent()
      self.assertEqual(len(asked), 2)
    self.madeReady(window)
    ready(3)
    self.assertIsInstance(asked[-1][0].motion, SteppedMotion)
    window.setKind('kegler')
    self.madeReady(window)
    ready(4)
    self.assertIsNotNone(asked[-1][0].kegle)
    self.assertIsInstance(asked[-1][0].motion, SteppedMotion)
    self.assertLess(sorted(frames)[len(frames) // 2], 0.1)

  def thrownOff(self, window: BilliardsWindow, balls: tuple) -> None:
    """Has the next shot struck send 'balls' as they are, whatever is
    aimed: a ball thrown over a cushion, as no stroke of these can be
    held to for good."""
    struck = window._struckBalls

    def thrown(_: tuple) -> tuple:
      """The balls thrown, this once; asked twice of the computer's own
      stroke, its worker playing it beforehand."""
      if not window.computerDue() or window.__foretold__ is not None:
        window._struckBalls = struck
      return balls

    window._struckBalls = thrown

  def run_ball_off_the_table(self) -> None:
    """A ball that goes off the table is seen to fall over the rail to the
    room's floor, and heard striking it, the shot shown till it lies,
    while the balls the window counts with have it laid aside. In the
    sandbox it is put back where the French code has it, red the cue ball
    or not, and in a game so by the referee, who calls the foul; the
    replay shows it fall again and leaves the balls as they lie, and a
    mulligan takes the shot back. After a lag it lies on the floor till
    the opening is laid, and gone to the sandbox with it there, it is
    put back too."""
    window = self.openWindow()
    window.frameTimer.stop()
    self.madeReady(window)
    view, table = window.view, window.view.table
    heard = []
    window.sounds.dropped = heard.append
    window.setMode('sandbox')
    lying = (Ball('white', 100.0, 700.0), Ball('yellow', 900.0, 2100.0),
             Ball('red', 400.0, 2300.0))
    over = Ball('white', 100.0, 700.0, STILL, -3000.0, 0.0, 0.0, 0.0, 0.0,
                False, 120.0)
    floor = -table.bed + table.radius

    def off() -> list:
      """The balls laid aside, by name."""
      return [ball.name for ball in view.balls
              if isParked(ball.x, ball.y)]

    def falls(name: str) -> None:
      """Holds that the ball 'name', over the left cushion, falls to the
      floor and lies there, the shot shown till then."""
      place = '%sPlace' % name
      self.shownTo(window, 0.03)
      self.assertEqual(off(), [])
      self.shownTo(window, 0.2)
      self.assertEqual(off(), [name])
      first = view.sceneValue(place)
      self.assertLess(first.x(), -0.5 * table.width - 100.0)
      self.assertLess(first.y(), 60.0)
      self.assertGreater(first.y(), floor)
      self.assertEqual(heard, [])
      window.advance(0.3)
      self.assertTrue(window.playing)
      self.assertGreater(window.__play_time__, window.recording().known())
      self.assertLess(view.sceneValue(place).y(), first.y())
      self.assertLess(view.sceneValue(place).x(), first.x())
      lowest, frames = 0.0, 0
      while window.playing:
        window.advance(0.016)
        if window.playing:
          lowest = min(lowest, view.sceneValue(place).y())
        frames += 1
        self.assertLess(frames, 600)
      self.assertAlmostEqual(lowest, floor, 0)
      self.assertGreater(len(heard), 1)
      self.assertGreater(heard[0], 3000.0)
      heard.clear()

    view.balls = lying
    window.refresh()
    self.thrownOff(window, (over, *lying[1:]))
    window.shoot(-1.0, 0.0)
    self.assertTrue(self.waitUntil(lambda: window.recording().over, WORKED))
    falls('white')
    back = (Ball('white', *table.headSpot()), *lying[1:])
    self.assertEqual(view.balls, back)
    self.assertAlmostEqual(view.sceneValue('whitePlace').y(), table.radius,
                           3)
    self.assertIn('2.1.14', window.panel.callWords)
    self.assertTrue(window.resting() and window.settingUp())
    window.replay()
    self.assertTrue(window.playing)
    falls('white')
    self.assertEqual(view.balls, back)
    window.mulligan()
    self.assertEqual(view.balls, lying)
    #  Red the cue ball, which the code has no word for: yellow off.
    window.panel.chooseCue('red')
    other = Ball('yellow', *over[1:])
    view.balls = (Ball('white', *lying[1][1:]),
                  Ball('yellow', *over[1:4]), lying[2])
    window.refresh()
    self.thrownOff(window, (view.balls[0], other, view.balls[2]))
    window.shoot(1.0, 0.0)
    self.assertTrue(self.waitUntil(lambda: window.recording().over, WORKED))
    falls('yellow')
    self.assertEqual(off(), [])
    self.assertEqual(view.balls[1][1:3], table.centreSpot())
    window.mulligan()
    #  A shot let go while the ball falls.
    self.thrownOff(window, (view.balls[0], other, view.balls[2]))
    window.shoot(1.0, 0.0)
    self.assertTrue(self.waitUntil(lambda: window.recording().over, WORKED))
    self.shownTo(window, 0.4)
    self.assertEqual(off(), ['yellow'])
    window.mulligan()
    self.assertEqual((off(), window.playing), ([], False))
    heard.clear()
    #  A lag: it lies on the floor till the balls are laid anew.
    window.setMode('game')
    window.shoot(0.0, -1.0)
    laid = {ball.name: ball for ball in view.balls}
    self.thrownOff(window, (over, Ball('yellow', *laid['yellow'][1:4], 0.0,
                                       -2500.0), laid['red']))
    window.shoot(0.0, -1.0)
    window.finish()
    self.assertEqual(window.match().phase, 'choose')
    self.assertEqual(off(), ['white'])
    self.assertAlmostEqual(view.sceneValue('whitePlace').y(), floor, 0)
    for _ in range(3):
      window.tick()
    window.setMode('sandbox')
    self.assertEqual(off(), [])
    self.assertAlmostEqual(view.sceneValue('whitePlace').y(), table.radius,
                           3)

  def run_ball_off_in_a_game(self) -> None:
    """In a game against the computer a ball off the table is a foul,
    called, put back by the referee once it lies on the floor, and the
    turn passed on: sent off by the player, nothing is set up early and
    the computer thinks of the balls only as they are laid again; sent
    off by the computer's own stroke, the player has the table."""
    window = self.openWindow()
    window.frameTimer.stop()
    self.madeReady(window)
    window.setOpponent('club')
    self.quickly(window, 40)
    asked = self.askedOf(window)
    view, table = window.view, window.view.table
    window.newGame()
    window.skipLag('white')
    white, yellow, red = view.balls
    gone = Ball('white', 100.0, 700.0, STILL, -3000.0, 0.0, 0.0, 0.0, 0.0,
                False, 120.0)
    rolls = Ball('red', *red[1:4], 0.0, 900.0)
    self.thrownOff(window, (gone, yellow, rolls))
    window.shoot(-1.0, 0.0)
    self.assertTrue(self.waitUntil(lambda: window.recording().over, WORKED))
    asked.clear()
    while window.playing:
      window.advance(0.05)
      if window.playing:
        window._computerTurn(time.monotonic())
        self.assertFalse(window.settingUp())
        self.assertEqual(self.strokesOf(asked), [])
    self.assertIn('2.1.14', window.panel.callWords)
    match = window.match()
    self.assertEqual((match.current, match.scores), (1, (0, 0)))
    self.assertFalse(any(isParked(ball.x, ball.y) for ball in view.balls))
    self.assertTrue(window.computerDue())
    laid = view.balls
    window._computerTurn(time.monotonic())
    (job, balls), = self.strokesOf(asked)
    self.assertEqual((job.cue, balls), ('yellow', laid))
    over = Ball('yellow', *gone[1:])
    self.thrownOff(window, (*laid[:1], over, *laid[2:]))
    self.computerPlays(window)
    window.finish()
    self.assertIn('2.1.14', window.panel.callWords)
    self.assertEqual(window.match().current, 0)
    self.assertFalse(window.computerDue())
    self.assertFalse(any(isParked(ball.x, ball.y) for ball in view.balls))
    self.assertTrue(window.canReplay())
    window.replay()
    window.finish()
    self.assertTrue(window.resting())

  def run_early_setup(self) -> None:
    """The next shot may be set up as soon as the ball it is played with
    lies still and the outcome is settled, the others still rolling
    (the user): the view back from above, the aim round that ball; a
    stroke begun then is refused, a barrier flashed over the ball,
    nothing pulled back or struck; once all rest, the stroke strikes.
    In a game the shot is called and the game kept as that ball comes
    to lie still, no ball moving towards another: a miss, white rolling
    up and down the table past both balls, and the other player's ball,
    which never moved, is the cue ball while white still rolls; the
    table left for the room then, the shot is let go, nothing left
    playing or moving, and the game stays as it was kept, on the board
    of the table left too."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    window.setMode('sandbox')
    view.balls = (Ball('white', 700.0, 1200.0),
                  Ball('yellow', 1200.0, 2500.0),
                  Ball('red', 680.0, 1100.0))
    panel.powerSlider.quantity = 1.0
    window.refresh()
    window.shoot(0.0, -1.0)
    self.assertTrue(window.overhead)
    deadline = time.monotonic() + 60.0
    while time.monotonic() < deadline:
      window.advance(0.02)
      if window.playing and window.settingUp():
        break
      self.wait(5)
    self.assertTrue(window.playing and window.settingUp())
    self.assertFalse(window.resting())
    self.assertFalse(window.overhead)
    self.assertTrue(view.sceneValue('aiming'))
    count = view.sceneValue('barrierCount')
    recording = window.__shot_recording__
    window.pullPressed(400.0, 300.0)
    self.assertEqual(view.sceneValue('barrierCount'), count + 1)
    window.pullMoved(400.0, 500.0)
    self.assertFalse(view.sceneValue('stickShown'))
    window.pullReleased()
    self.assertIs(window.__shot_recording__, recording)
    self.settle(window)
    window.pullPressed(400.0, 300.0)
    window.pullMoved(400.0, 500.0)
    self.assertTrue(view.sceneValue('stickShown'))
    window.pullReleased()
    self.assertIsNot(window.__shot_recording__, recording)
    self.assertTrue(window.playing)
    self.assertEqual(view.sceneValue('barrierCount'), count + 1)
    window.setMode('game')
    window.skipLag('white')
    panel.powerSlider.quantity = 2.0
    window.shoot(0.0, -1.0)
    self.assertTrue(self.waitUntil(lambda: window.recording().over,
                                   60000))
    window.advance(0.05)
    self.assertTrue(window.playing and window.settingUp())
    self.assertFalse(window.resting())
    kept = window.match()
    self.assertEqual((kept.phase, kept.current, kept.innings),
                     ('play', 1, (1, 1)))
    self.assertEqual(panel.cueName, 'yellow')
    self.actionOf(window.tableMenu(), 'Leave the table').trigger()
    self.assertTrue(window.walking)
    self.assertFalse(window.playing)
    self.assertTrue(window.resting())
    self.assertFalse(panel.fastButton.isEnabled())
    self.assertEqual(window.match(), kept)
    board = window.boards()[0]
    self.assertEqual((board['at'], board['stats'][1][0]), (1, '1'))
    self.assertEqual(view.sceneValue('liveBoard')['at'], 1)
    for _ in range(3):
      window.tick()
    self.assertFalse(window.playing)
    window.close()

  def shownTo(self, window: BilliardsWindow, seconds: float) -> None:
    """Shows the shot under way, played out by its worker, as far as
    'seconds' into it."""
    window.advance(seconds - window.__play_time__)

  def assertHeads(self, window: BilliardsWindow, way: tuple) -> None:
    """Holds that the camera heads 'way' along the cloth, given a
    moment to have turned."""
    self.wait(50)
    heading = window.view.cameraHeading()
    size = math.hypot(*way)
    self.assertAlmostEqual(heading[0], way[0] / size, 3)
    self.assertAlmostEqual(heading[1], way[1] / size, 3)

  def run_early_outcome(self) -> None:
    """The next shot is not set up before the outcome of the shot shown
    is settled (the user: not while a ball moves towards a goal). In a
    game white, breaking softly, meets red late and misses yellow, which
    never moves and is the ball played next: it lay still from the
    start. Until white has met red, and while it rolls on after red,
    the view stays above, the game as it was and no call made; once
    white has stopped behind red the game is kept, yellow the cue ball,
    the call made, and the camera, turned aside before, heads at the
    nearest ball as the balls will lie, white, while red rolls on; it
    heads so still once all rest."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    window.skipLag('white')
    named = {ball.name: ball for ball in view.balls}
    white, red = named['white'], named['red']
    view.faceCamera(1.0, 0.0)
    self.assertHeads(window, (1.0, 0.0))
    panel.picker.setHit(0.0, 0.0)
    panel.powerSlider.quantity = 0.8
    window.shoot(red.x - white.x, red.y - white.y)
    self.assertTrue(self.waitUntil(lambda: window.recording().over,
                                   60000))
    recording = window.recording()
    met = [when for when, touch in recording.touches
           if touch.kind == 'ball']
    self.assertEqual(len(met), 1)
    self.assertGreater(met[0], 1.0)
    for upto in (0.05, 0.5 * met[0], met[0] - 0.05, met[0] + 0.05):
      self.shownTo(window, upto)
      self.assertTrue(window.playing)
      self.assertFalse(window.settingUp())
      self.assertTrue(window.overhead)
      self.assertFalse(window.callShown)
      self.assertEqual(panel.cueName, 'white')
      self.assertEqual(window.match().current, 0)
    name, when = window.__early_at__
    self.assertEqual(name, 'yellow')
    self.assertGreater(when, met[0] + 0.5)
    self.assertLess(when, recording.known() - 0.5)
    self.shownTo(window, when - 0.03)
    self.assertFalse(window.settingUp())
    self.assertHeads(window, (1.0, 0.0))
    self.shownTo(window, when + 0.03)
    self.assertTrue(window.playing and window.settingUp())
    self.assertFalse(window.resting())
    self.assertFalse(window.overhead)
    self.assertTrue(window.callShown)
    self.assertEqual(panel.cueName, 'yellow')
    self.assertEqual(window.match().current, 1)
    lain = {ball.name: ball for ball in recording.last()}
    moving = {ball.name: ball for ball in view.balls}
    self.assertGreater(math.hypot(moving['red'].vx, moving['red'].vy), 10.0)
    yellow, white, red = lain['yellow'], lain['white'], lain['red']
    self.assertLess(math.hypot(white.x - yellow.x, white.y - yellow.y),
                    math.hypot(red.x - yellow.x, red.y - yellow.y))
    way = (white.x - yellow.x, white.y - yellow.y)
    self.assertHeads(window, way)
    self.settle(window)
    self.assertHeads(window, way)
    self.assertEqual(window.match().current, 1)
    window.close()

  def run_early_at_a_pin(self) -> None:
    """The next shot is not set up while a ball rolls at a pin it stops
    short of (the user: a ball moving towards the pins is the outcome
    still open; turning away would tell it does not get there). In
    keglebillard's sandbox red, the cue ball, meets a white softly and
    stops soon; the white rolls on straight at a pin for over a second
    more and stops a hand short of it, touching no pin: all that while
    the view stays above and nothing is set up, though the ball played
    next has lain still long since; at rest the pins stand and the
    camera heads at the white."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    window.showKegler()
    kegle = KegleTable(view.table)
    x, y = kegle.pinSpots()[3]
    view.balls = (Ball('white', x, 900.0), Ball('yellow', 300.0, 2500.0),
                  Ball('red', x, 700.0))
    window.refresh()
    self.assertHeads(window, (0.0, -1.0))
    panel.picker.setHit(0.0, 0.0)
    panel.powerSlider.quantity = 0.45
    window.shoot(0.0, 1.0)
    self.assertTrue(self.waitUntil(lambda: window.recording().over,
                                   60000))
    recording = window.recording()
    self.assertEqual([touch.kind for touch in recording.touchesOf()],
                     ['ball'])
    white, red = recording.names.index('white'), recording.names.index('red')
    count = int(recording.known() * 100.0)
    shown = [recording.ballsAt(k / 100.0) for k in range(count + 1)]
    last = recording.last()
    redLies = max(k for k, balls in enumerate(shown) if math.hypot(
      balls[red].x - last[red].x, balls[red].y - last[red].y) > 0.01)
    rolls = max(k for k, balls in enumerate(shown)
                if balls[white].vy > 0.0)
    redLies, rolls = (redLies + 1) / 100.0, rolls / 100.0
    self.assertGreater(rolls, redLies + 1.0)
    short = y - last[white].y - view.table.radius - 0.5 * kegle.pinBody
    self.assertGreater(short, 80.0)
    self.assertAlmostEqual(last[white].x, x, 6)
    upto = 0.05
    while upto < rolls:
      self.shownTo(window, upto)
      self.assertTrue(window.playing)
      self.assertFalse(window.settingUp())
      self.assertTrue(window.overhead)
      self.assertFalse(view.sceneValue('aiming'))
      upto += 0.05
    self.assertGreaterEqual(window.__early_at__[1], rolls)
    self.settle(window)
    self.assertFalse(window.overhead)
    self.assertEqual([upOf(row) for row in view.__pin_rows__], [1.0] * 5)
    self.assertHeads(window, (0.0, 1.0))
    window.close()

  def pastPins(self, window: BilliardsWindow, way: tuple) -> float:
    """How near the middle of the cue ball of 'window', going straight
    along 'way' for ever from where it lies, comes to the nearest of
    keglebillard's pin spots."""
    own, size = window.cueBall(), math.hypot(*way)
    wayX, wayY = way[0] / size, way[1] / size
    out = math.inf
    for x, y in KegleTable(window.view.table).pinSpots():
      along = max((x - own.x) * wayX + (y - own.y) * wayY, 0.0)
      out = min(out, math.hypot(x - own.x - along * wayX,
                                y - own.y - along * wayY))
    return out

  def run_first_aim(self) -> None:
    """As the view comes back to the cue ball after a shot the camera
    heads at the nearest other ball no pin is in the way of (the user),
    only its heading changed, never its pitch. In three-cushion's
    sandbox at the nearest ball, after a shot watched from above and
    after a stroke, the view then gliding back from watching the whole
    table to the pitch it had; a replay and a mulligan leave the
    player's own heading. In keglebillard's sandbox, the nearest ball
    behind the cross, at the other, which no pin bars; both behind it,
    past the pins, the cue ball's strip half a ball clear of the nearest
    pin. In a keglebillard game after a shot without score at the
    nearest ball free, for the player whose turn it is; and red gone
    into a pocket, in hand, the camera stays as the player had it."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    radius = view.table.radius
    window.setMode('sandbox')
    yellow, red = Ball('yellow', 1000.0, 2400.0), Ball('red', 900.0, 900.0)
    view.balls = (Ball('white', 400.0, 600.0), yellow, red)
    window.refresh()
    view.faceCamera(0.0, 1.0)
    self.assertHeads(window, (0.0, 1.0))
    pitch = view.sceneValue('cameraTurnNow').x()
    panel.powerSlider.quantity = 0.3
    window.shoot(-1.0, 0.0)
    self.settle(window)
    white = window.cueBall()
    self.assertLess(white.x, 300.0)
    self.assertHeads(window, (red.x - white.x, red.y - white.y))
    self.assertAlmostEqual(view.sceneValue('cameraTurnNow').x(), pitch, 3)
    view.faceCamera(0.6, 0.8)
    self.assertHeads(window, (0.6, 0.8))
    window.replay()
    window.finish()
    self.assertHeads(window, (0.6, 0.8))
    window.mulligan()
    self.assertEqual(window.cueBall().x, 400.0)
    self.assertHeads(window, (0.6, 0.8))
    view.faceCamera(-1.0, 0.0)
    self.assertHeads(window, (-1.0, 0.0))
    window.pullPressed(400.0, 300.0)
    window.pullMoved(400.0, 300.0 + window.__pull_least__ + 60.0)
    window.pullReleased()
    self.assertTrue(window.playing)
    self.assertFalse(window.overhead)
    self.assertAlmostEqual(view.sceneValue('cameraView'), 60.0, 6)
    self.wait(900)
    watched = view.sceneValue('cameraTurnNow').x()
    self.assertGreater(abs(watched - pitch), 5.0)
    window.finish()
    self.assertTrue(self.waitUntil(
      lambda: not view.sceneValue('cameraGliding'), 5000))
    white = window.cueBall()
    self.assertNotEqual(white.x, 400.0)
    self.assertHeads(window, (red.x - white.x, red.y - white.y))
    self.assertAlmostEqual(view.sceneValue('cameraTurnNow').x(), pitch, 2)
    view.balls = (Ball('white', 700.0, 1200.0), yellow,
                  Ball('red', 680.0, 1100.0))
    window.refresh()
    view.faceCamera(0.0, -1.0)
    self.assertHeads(window, (0.0, -1.0))
    window.pullPressed(400.0, 300.0)
    window.pullMoved(400.0, 300.0 + window.__pull_least__ + 110.0)
    window.pullReleased()
    self.wait(900)
    self.assertTrue(self.waitUntil(lambda: window.recording().over,
                                   60000))
    while window.playing and not window.settingUp():
      window.advance(0.02)
    self.assertTrue(window.playing and window.settingUp())
    self.assertFalse(window.resting())
    self.assertTrue(self.waitUntil(
      lambda: not view.sceneValue('cameraGliding'), 5000))
    lain = {ball.name: ball for ball in window.recording().last()}
    white, near = lain['white'], lain['red']
    if math.hypot(yellow.x - white.x, yellow.y - white.y) < math.hypot(
        near.x - white.x, near.y - white.y):
      near = yellow
    self.assertHeads(window, (near.x - white.x, near.y - white.y))
    self.assertAlmostEqual(view.sceneValue('cameraTurnNow').x(), pitch, 2)
    self.settle(window)
    self.assertHeads(window, (near.x - white.x, near.y - white.y))
    self.assertTrue(self.waitUntil(
      lambda: not view.sceneValue('cameraGliding'), 5000))
    window.showKegler()
    kegle = KegleTable(view.table)
    clear = radius + 0.5 * kegle.pinBody + radius
    behind = Ball('white', 720.0, 2100.0)
    for other, barred in ((Ball('yellow', 150.0, 2400.0), False),
                          (Ball('yellow', 760.0, 2300.0), True)):
      view.balls = (behind, other, Ball('red', 710.0, 700.0))
      window.refresh()
      view.faceCamera(1.0, 0.0)
      self.assertHeads(window, (1.0, 0.0))
      panel.powerSlider.quantity = 0.3
      window.shoot(0.0, -1.0)
      self.settle(window)
      own = window.cueBall()
      self.assertEqual(own.name, 'red')
      self.assertLess(own.y, 500.0)
      self.assertAlmostEqual(own.x, 710.0, 6)
      if not barred:
        self.assertHeads(window, (other.x - own.x, other.y - own.y))
        self.assertGreater(self.pastPins(window, view.cameraHeading()),
                           clear + 50.0)
        continue
      self.wait(50)
      heading = view.cameraHeading()
      self.assertAlmostEqual(self.pastPins(window, heading), clear, 1)
      self.assertGreater(heading[0], 0.05)
      self.assertGreater(heading[1], 0.9)
      for ball in (behind, other):
        self.assertLess(self.pastPins(
          window, (ball.x - own.x, ball.y - own.y)), clear - radius)
    window.setMode('game')
    free = Ball('yellow', 150.0, 2400.0)
    self.keglerInPlay(window, (behind, free, Ball('red', 710.0, 700.0)))
    view.faceCamera(1.0, 0.0)
    self.assertHeads(window, (1.0, 0.0))
    panel.powerSlider.quantity = 0.3
    window.shoot(0.0, -1.0)
    self.settle(window)
    match = window.match()
    self.assertEqual((match.phase, match.current), ('play', 1))
    self.assertFalse(match.inHand or match.layout)
    own = window.cueBall()
    self.assertHeads(window, (free.x - own.x, free.y - own.y))
    view.balls = (behind, free, Ball('red', 200.0, 200.0))
    window.refresh()
    view.faceCamera(1.0, 0.0)
    self.assertHeads(window, (1.0, 0.0))
    panel.powerSlider.quantity = 1.0
    window.shoot(-1.0, -1.0)
    self.settle(window)
    self.assertIn(('pocket', 'red', 'foot left'),
                  window.recording().touchesOf())
    self.assertTrue(window.match().inHand)
    self.assertHeads(window, (1.0, 0.0))
    window.close()

  def run_foot_pitch(self) -> None:
    """Where the rules turn the camera to the foot it keeps its pitch,
    also while the view glides back from watching a stroke's shot
    whole: a lag played by two strokes, watched whole, and the camera
    turned to the foot as it ends, for the lag again or as the winner
    chooses to break, comes back to the pitch the player had, facing
    the foot (it stayed at the pitch the whole table was watched at)."""
    window = self.openWindow()
    window.frameTimer.stop()
    view = window.view
    self.assertEqual(window.match().phase, 'lag')
    self.assertHeads(window, (0.0, -1.0))
    window.turnAim(0.0, -40.0)
    self.wait(50)
    pitch = view.sceneValue('cameraTurnNow').x()
    for back in (165.0, 160.0):
      window.pullPressed(400.0, 300.0)
      window.pullMoved(400.0, 300.0 + back)
      window.pullReleased()
    self.assertTrue(window.playing)
    self.assertFalse(window.overhead)
    self.assertAlmostEqual(view.sceneValue('cameraView'), 60.0, 6)
    self.wait(900)
    watched = view.sceneValue('cameraTurnNow').x()
    self.assertGreater(abs(watched - pitch), 5.0)
    window.finish()
    if window.match().phase == 'choose':
      window.chooseBreak(True)
    self.assertIn(window.match().phase, ('lag', 'break'))
    self.assertTrue(self.waitUntil(
      lambda: not view.sceneValue('cameraGliding'), 5000))
    self.assertHeads(window, (0.0, -1.0))
    self.assertAlmostEqual(view.sceneValue('cameraTurnNow').x(), pitch, 2)
    window.close()

  def run_minimap_menu(self) -> None:
    """The last shot's ways stay on the corner till the next shot begins
    to be aimed (the user): the aim turned, the view pressed; the
    corner's menu (a right click on it) has 'Previous', bringing them
    back, 'Clear', 'Options', none yet, and 'History', each shot of this
    game, newest first, its ways shown when chosen; a new game begins
    a new history; the corner has no view cone (the user): the scene is
    handed no shape for one, nor how wide the camera sees."""
    window = self.openWindow()
    window.frameTimer.stop()
    view = window.view
    self.assertNotIn('wedge', view.sceneValue('shapes'))
    self.assertIsNone(view.sceneValue('cameraHalfAcross'))
    window.setMode('sandbox')
    menu = self.menuTexts(window.minimapMenu())
    self.assertEqual(list(menu), ['Previous', 'Clear', 'Options',
                                  'History'])
    self.assertFalse(menu['Previous'].isEnabled())
    self.assertEqual(self.menuTexts(menu['History'].menu()),
                     {'No shots yet': menu['History'].menu().actions()[0]})
    window.shoot(0.0, -1.0)
    self.settle(window)
    self.assertTrue(view.sceneValue('trailsShown'))
    window.turnAim(1.0, 0.0)
    self.assertFalse(view.sceneValue('trailsShown'))
    menu = self.menuTexts(window.minimapMenu())
    menu['Previous'].trigger()
    self.assertTrue(view.sceneValue('trailsShown'))
    self.assertIn('white', list(view.sceneValue('trailNames')))
    menu['Clear'].trigger()
    self.assertFalse(view.sceneValue('trailsShown'))
    options = menu['Options'].menu().actions()
    self.assertEqual([option.text() for option in options], ['None yet'])
    self.assertFalse(options[0].isEnabled())
    window.shoot(1.0, 0.0)
    self.settle(window)
    view.aimTouched.emit()
    self.assertFalse(view.sceneValue('trailsShown'))
    shots = window.minimapMenu().actions()[3].menu().actions()
    self.assertEqual(len(shots), 2)
    self.assertTrue(shots[0].text().startswith('2. '))
    self.assertTrue(shots[1].text().startswith('1. '))
    shots[1].trigger()
    self.assertTrue(view.sceneValue('trailsShown'))
    view.minimapMenuAsked.emit(20.0, 20.0)
    self.assertTrue(self.waitUntil(
      lambda: window.__minimap_menu__.isVisible(), 1000))
    window.__minimap_menu__.hide()
    self.click(window.toolBar.resetButton)
    shots = window.minimapMenu().actions()[3].menu().actions()
    self.assertEqual([shot.text() for shot in shots], ['No shots yet'])
    window.close()

  def menuTexts(self, menu: object) -> dict:
    """The actions of 'menu' by their words, in order."""
    return {action.text(): action for action in menu.actions()}

  def run_walking(self) -> None:
    """The game opens walking the billiard room (the user): the bar and
    the panel gone, the aiming keys the walker's, the mouse looking
    round, its pointer hidden; at the door near no table, both club
    boards free, E opens the inventory, the cue in it and in hand,
    choosing it putting it away and taking it again (the click itself
    is run_billiards_scene's), E closing it; Esc lets the mouse go;
    beside the kegler table E's menu has
    its name, 'Play a game', 'Sandbox' and 'Walk on'; playing a game
    sits down to kegler at its lag, the bar, the panel and the keys
    back, the room set round that table, its board live; at the table
    E's menu leaves it, the player standing at its foot, walking, the
    board of the table left still showing its game. (Before anyone sat
    down the three-cushion table's board showed a game to 40 between two
    players: only the other board was looked at here.)"""
    window = self.openWindow()
    window.frameTimer.stop()
    view = window.view
    window.enterRoom()
    self.assertTrue(window.walking)
    self.assertTrue(view.sceneValue('walking'))
    self.assertTrue(window.panel.isHidden())
    self.assertTrue(window.toolBar.isHidden())
    self.assertFalse(window.turnLeftKey.isEnabled())
    self.assertTrue(view.isLooking())
    self.assertEqual(view.cursor().shape(), Qt.CursorShape.BlankCursor)
    view.walkTo(*window.room.door, 0.0, -8.0)
    self.assertEqual(view.nearTable(), '')
    for board in window.boards():
      self.assertEqual(board['title'], 'FREE TABLE')
      self.assertEqual(list(board['names']), ['', ''])
    for name in ('liveBoard', 'idleBoard'):
      self.assertEqual(view.sceneValue(name)['title'], 'FREE TABLE')
    window.useAsked()
    self.assertTrue(view.sceneValue('inventoryOpen'))
    self.assertFalse(view.isLooking())
    self.assertEqual([item['name'] for item in view.sceneValue('inventory')],
                     ['cue'])
    self.assertEqual(view.sceneValue('held'), 'cue')
    view.itemChosen.emit('cue')
    self.assertEqual(view.sceneValue('held'), '')
    view.itemChosen.emit('cue')
    self.assertEqual(view.sceneValue('held'), 'cue')
    window.useAsked()
    self.assertFalse(view.sceneValue('inventoryOpen'))
    self.assertTrue(view.isLooking())
    view.escapeAsked.emit()
    self.assertFalse(view.isLooking())
    view.setLooking(True)
    view.walkTo(*window.room.beside('kegler'))
    self.assertEqual(view.nearTable(), 'kegler')
    menu = window.startMenu('kegler')
    self.assertEqual([action.text() for action in menu.actions()
                      if action.text()],
                     ['Kegler table', 'Play a game', 'Sandbox', 'Walk on'])
    self.actionOf(menu, 'Play a game').trigger()
    self.assertFalse(window.walking)
    self.assertTrue(window.isKegler())
    self.assertEqual(window.mode(), 'game')
    self.assertFalse(window.panel.isHidden())
    self.assertTrue(window.turnLeftKey.isEnabled())
    self.assertEqual(view.sceneValue('activeX'),
                     window.room.tableAt('kegler')[0])
    self.assertEqual(view.sceneValue('liveBoard')['title'], 'TO 400')
    self.actionOf(window.tableMenu(), 'Leave the table').trigger()
    self.assertTrue(window.walking)
    self.assertEqual(view.nearTable(), 'kegler')
    self.assertEqual(view.sceneValue('liveBoard')['title'], 'TO 400')
    self.assertEqual(view.sceneValue('idleBoard')['title'], 'FREE TABLE')
    window.close()

  def run_bare_table_left(self) -> None:
    """A table left that was never sat down to from the room, the
    window opened at it as these tests open it, still shows its game on
    its club board, the other board free (both would be free, the game
    left there shown nowhere, had leaving not counted as having sat)."""
    window = self.openWindow()
    window.frameTimer.stop()
    view = window.view
    self.assertFalse(window.walking)
    window.standUp()
    self.assertTrue(window.walking)
    live, idle = window.boards()
    self.assertEqual((live['title'], idle['title']),
                     ('TO 40', 'FREE TABLE'))
    self.assertEqual(live['names'], ['Player 1', 'Player 2'])
    self.assertEqual(view.sceneValue('liveBoard')['title'], 'TO 40')
    self.assertEqual(view.sceneValue('idleBoard')['title'], 'FREE TABLE')
    window.close()

  def actionOf(self, menu: object, text: str) -> object:
    """The action of 'menu' saying 'text'."""
    return next(action for action in menu.actions()
                if action.text() == text)

  def leftClickHolding(self, window: BilliardsWindow) -> None:
    """Clicks the left button on the view while the right is held, as
    a player calling a stroke off does."""
    at = QPointF(400.0, 500.0)
    held = Qt.MouseButton.LeftButton | Qt.MouseButton.RightButton
    for kind, buttons in ((QEvent.Type.MouseButtonPress, held),
                          (QEvent.Type.MouseButtonRelease,
                           Qt.MouseButton.RightButton)):
      event = QMouseEvent(kind, at, window.view.mapToGlobal(at),
                          Qt.MouseButton.LeftButton, buttons,
                          Qt.KeyboardModifier.NoModifier)
      QApplication.sendEvent(window.view, event)

  def run_spin_keys(self) -> None:
    """The arrow keys move the point struck, up and down for follow and
    draw, left and right for English, a step a press, never past where
    the cue would miscue; End takes the middle again."""
    window = self.openWindow()
    window.frameTimer.stop()
    panel = window.panel
    step = window.__spin_step__
    self.assertEqual((panel.top, panel.side), (0.0, 0.0))
    self.tapKey(window, Qt.Key.Key_Up)
    self.assertAlmostEqual(panel.top, step, 9)
    self.tapKey(window, Qt.Key.Key_Up)
    self.tapKey(window, Qt.Key.Key_Right)
    self.assertAlmostEqual(panel.top, 2.0 * step, 9)
    self.assertAlmostEqual(panel.side, step, 9)
    self.tapKey(window, Qt.Key.Key_Left)
    self.tapKey(window, Qt.Key.Key_Left)
    self.tapKey(window, Qt.Key.Key_Down)
    self.assertAlmostEqual(panel.top, step, 9)
    self.assertAlmostEqual(panel.side, -step, 9)
    self.tapKey(window, Qt.Key.Key_End)
    self.assertEqual((panel.top, panel.side), (0.0, 0.0))
    for _ in range(round(1.0 / step)):
      self.tapKey(window, Qt.Key.Key_Down)
    self.assertAlmostEqual(panel.top, -window.cue.limit, 9)
    self.assertAlmostEqual(panel.side, 0.0, 9)
    window.close()

  def run_fast_and_board(self) -> None:
    """'▸▸ Fast', after 'Mark' when it shows, is greyed out until a shot
    is under way; held down then, it plays the shot five times as fast,
    as long as it is held; let go, as it happened; once the balls rest
    it is greyed out again, let go. In a game the club board over the
    table shows both players, their points and the distance, the panel
    no longer (the user)."""
    window = self.openWindow()
    window.frameTimer.stop()
    panel, bar = window.panel, window.toolBar
    self.click(panel.lookRedButton)
    mark, fast = panel.markButton.geometry(), panel.fastButton.geometry()
    self.assertEqual(mark.top(), fast.top())
    self.assertGreater(fast.left(), mark.right())
    self.click(panel.lookWhiteButton)
    rows = panel.scoreRows
    self.assertEqual(len(rows), 2)
    self.assertEqual([row[6] for row in rows], ['white', 'yellow'])
    self.assertEqual([row[7] for row in rows], ['0', '0'])
    board = window.view.sceneValue('liveBoard')
    self.assertEqual(board['title'], 'TO %d' % window.match().rules.distance)
    self.assertEqual(list(board['points']), [0, 0])
    self.assertEqual(len(board['names']), 2)
    self.assertFalse(panel.fastButton.isEnabled())
    self.click(bar.sandboxButton)
    self.click(bar.resetButton)
    panel.powerSlider.quantity = 3.0
    window.shoot(0.0, -1.0)
    self.assertTrue(panel.fastButton.isEnabled())
    self.assertEqual(window.playRate(), 1.0)
    middle = panel.fastButton.rect().center()
    QTest.mousePress(panel.fastButton, Qt.MouseButton.LeftButton,
                     Qt.KeyboardModifier.NoModifier, middle)
    self.assertTrue(panel.fast)
    self.assertEqual(window.playRate(), window.__fast_rate__)
    QTest.mouseRelease(panel.fastButton, Qt.MouseButton.LeftButton,
                       Qt.KeyboardModifier.NoModifier, middle)
    self.assertFalse(panel.fast)
    self.assertEqual(window.playRate(), 1.0)
    QTest.mousePress(panel.fastButton, Qt.MouseButton.LeftButton,
                     Qt.KeyboardModifier.NoModifier, middle)
    self.settle(window)
    self.assertFalse(panel.fastButton.isEnabled())
    self.assertFalse(panel.fast)
    self.assertFalse(panel.fastButton.pressed)
    window.close()

  def run_skip_lag(self) -> None:
    """'Skip lag', beside '▸▸ Fast', shows while a game is at its lag;
    clicked, a coin decides who breaks and the winner breaks at once,
    playing white from the spot chosen, the camera facing the foot; then
    it hides; in the sandbox it never shows. The club board says the lag
    was skipped (the words went only to the panel, which paints none),
    until a new game; it shows each player beside the ball he plays, the
    breaker's the white, his figures in its colour (the second player
    breaking was shown with the yellow, the first with the white), the
    breaker at the table in the first inning (it said INNING 2)."""
    window = self.openWindow()
    panel = window.panel
    self.assertEqual(window.match().phase, 'lag')
    self.assertFalse(panel.skipButton.isHidden())
    fast, skip = panel.fastButton.geometry(), panel.skipButton.geometry()
    self.assertEqual(fast.top(), skip.top())
    self.assertGreater(skip.left(), fast.right())
    self.assertLessEqual(skip.right(), panel.width())
    self.click(panel.skipButton)
    match = window.match()
    self.assertEqual(match.phase, 'break')
    self.assertEqual(match.cueBall(), 'white')
    self.assertEqual(window.view.balls,
                     window.view.table.openingFor('white', 4))
    self.assertIn('Lag skipped', panel.callWords)
    self.assertTrue(panel.skipButton.isHidden())
    board = window.boards()[0]
    self.assertEqual((board['line'], board['tone']),
                     (panel.callWords, 'neutral'))
    self.assertEqual(window.view.sceneValue('liveBoard')['line'],
                     panel.callWords)
    white, yellow = ['#f2ecd9', '#f6f0e4'], ['#f5b21b', '#ffad2a']
    for ball, starter in (('yellow', 1), ('white', 0)):
      window.newGame()
      self.assertEqual(window.boards()[0]['line'], panel.status)
      self.assertNotIn('Lag skipped', panel.status)
      window.skipLag(ball)
      match = window.match()
      self.assertEqual((match.starter, match.current), (starter, starter))
      self.assertEqual(match.balls[starter], 'white')
      board = window.boards()[0]
      self.assertIn(match.names[starter], board['line'])
      colours = [white if name == 'white' else yellow
                 for name in match.balls]
      self.assertEqual(list(board['balls']), [pair[0] for pair in colours])
      self.assertEqual(list(board['leds']), [pair[1] for pair in colours])
      self.assertEqual((board['at'], board['round']), (starter, 1))
      self.assertEqual(board['stats'][starter][0], '1')
    self.click(window.toolBar.sandboxButton)
    self.assertTrue(panel.skipButton.isHidden())
    window.close()

  def run_aim_speed(self) -> None:
    """The aim line shows the shot's speed: the panel's power reaches the
    scene in mm/s, at once and whenever it changes."""
    window = self.openWindow()
    view, panel = window.view, window.panel
    self.assertAlmostEqual(view.sceneValue('aimSpeed'), panel.speed, 6)
    panel.powerSlider.quantity = 6.5
    self.assertAlmostEqual(view.sceneValue('aimSpeed'), 6500.0, 6)
    panel.powerSlider.quantity = 0.5
    self.assertAlmostEqual(view.sceneValue('aimSpeed'), 500.0, 6)
    window.close()

  def run_field_of_view(self) -> None:
    """The camera takes in 36 degrees at first; 'Field of view' sets
    it, 20 to 90."""
    window = self.openWindow()
    view, slider = window.view, window.toolBar.viewSlider
    self.assertAlmostEqual(view.sceneValue('cameraView'), 36.0, 6)
    slider.quantity = 60.0
    self.assertAlmostEqual(view.sceneValue('cameraView'), 60.0, 6)
    slider.quantity = 200.0
    self.assertAlmostEqual(view.sceneValue('cameraView'), 90.0, 6)
    window.close()

  def run_hit_picker(self) -> None:
    """In the regular view the face is not in the panel (the user);
    while the full map shows, a click on it chooses the point struck,
    said in words; past the cue's miscue limit it is drawn in to it;
    'Centre' takes the middle again; the power sets the speed."""
    window = self.openWindow()
    panel = window.panel
    picker = panel.picker
    self.assertTrue(picker.isHidden())
    self.click(window.toolBar.fullButton)
    self.assertFalse(picker.isHidden())
    self.click(picker, picker.pointOf(0.3, -0.2))
    self.assertAlmostEqual(panel.top, 0.3, 1)
    self.assertAlmostEqual(panel.side, -0.2, 1)
    self.assertIn('up', panel.hitWords())
    self.assertIn('left', panel.hitWords())
    self.click(picker, picker.pointOf(0.9, 0.0))
    self.assertLess(window.cue.limit, 0.9)
    self.assertAlmostEqual(panel.top, window.cue.limit, 2)
    self.assertAlmostEqual(panel.side, 0.0, 2)
    self.click(panel.centreButton)
    self.assertEqual((panel.top, panel.side), (0.0, 0.0))
    self.assertIn('middle', panel.hitWords())
    panel.powerSlider.quantity = 4.5
    self.assertAlmostEqual(panel.speed, 4500.0, 6)
    window.close()

  def run_new_balls(self) -> None:
    """New balls move in the scene."""
    window = self.openWindow()
    view = window.view
    view.balls = (Ball('white', 100.0, 200.0),
                  Ball('yellow', 700.0, 1400.0),
                  Ball('red', 1300.0, 2600.0))
    place = view.sceneValue('redPlace')
    self.assertAlmostEqual(place.x(), 590.0, 3)
    self.assertAlmostEqual(place.z(), -1180.0, 3)
    self.assertEqual(view.balls[0].name, 'white')
    window.close()

  def assertLaid(self, window: BilliardsWindow, balls: tuple) -> None:
    """The balls lie as 'balls' say, in the scene too."""
    view = window.view
    self.assertEqual(view.balls, balls)
    for ball in balls:
      place = view.sceneValue('%sPlace' % ball.name)
      wanted = view.scenePlace(ball.x, ball.y, view.table.radius)
      self.assertAlmostEqual(place.x(), wanted.x(), 3)
      self.assertAlmostEqual(place.z(), wanted.z(), 3)

  def run_trails(self) -> None:
    """Seen from above, a shot is drawn as it goes: the cue ball's way
    bold, the hand behind where it set off, pointing the way it went,
    lying over the balls, the cushions and the rails,
    a faint ball where it set off; once all rest the trails stay; 'Hand'
    hides the hand and shows it again; 'Reset' takes the trails away."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel, bar = window.view, window.panel, window.toolBar
    self.click(bar.sandboxButton)
    self.click(bar.resetButton)
    self.assertFalse(view.sceneValue('trailsShown'))
    self.assertTrue(bar.handBox.checked)
    self.assertTrue(view.sceneValue('handShown'))
    lift = view.sceneValue('handLift')
    self.assertGreater(lift, view.sceneValue('cushionTop'))
    self.assertGreater(lift, 2.0 * view.table.radius)
    white = window.cueBall()
    start = view.scenePlace(white.x, white.y, 0.0)
    panel.powerSlider.quantity = 3.0
    window.shoot(0.0, -1.0)
    self.assertTrue(self.waitUntil(
      lambda: window.recording().count() > 300, 10000))
    window.advance(0.3)
    self.assertTrue(view.sceneValue('trailsShown'))
    self.assertEqual(list(view.sceneValue('boldTrails')), ['white'])
    hands = view.sceneValue('hands')
    self.assertEqual(len(hands), 1)
    self.assertAlmostEqual(hands[0]['x'], start.x(), 3)
    self.assertAlmostEqual(hands[0]['z'], start.z(), 3)
    self.assertAlmostEqual(hands[0]['angle'], -90.0, 6)
    starts = view.sceneValue('trailStarts')
    self.assertEqual([place['color'] for place in starts], ['#f2ecd9'])
    self.assertAlmostEqual(starts[0]['z'], start.z(), 3)
    self.assertIsInstance(view.sceneValue('trailShapes')['white'], Prism)
    self.settle(window)
    self.assertTrue(view.sceneValue('trailsShown'))
    self.click(bar.handBox)
    self.assertFalse(bar.handBox.checked)
    self.assertFalse(view.sceneValue('handShown'))
    self.click(bar.handBox)
    self.assertTrue(view.sceneValue('handShown'))
    self.click(bar.resetButton)
    self.assertFalse(view.sceneValue('trailsShown'))
    window.close()

  def run_trails_cleared(self) -> None:
    """The next shot takes the last one's trails away as it is struck:
    every ball's way, the faint balls and the hands, the hand then
    behind where the cue ball sets off, pointing the way it goes; then
    it draws only the ways of the balls moving in it."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel, bar = window.view, window.panel, window.toolBar
    self.click(bar.sandboxButton)
    self.click(bar.resetButton)
    panel.powerSlider.quantity = 3.0
    window.shoot(0.0, -1.0)
    self.assertTrue(self.waitUntil(
      lambda: window.recording().count() > 300, 10000))
    window.advance(0.3)
    self.assertEqual(list(view.sceneValue('trailNames')), ['white'])
    self.settle(window)
    self.assertTrue(view.sceneValue('trailsShown'))
    panel.chooseCue('yellow')
    yellow = window.cueBall()
    window.shoot(0.0, 1.0)
    for name in ('trailNames', 'trailStarts'):
      self.assertEqual(list(view.sceneValue(name)), [])
    self.assertTrue(view.sceneValue('trailsShown'))
    hands = view.sceneValue('hands')
    self.assertEqual(len(hands), 1)
    start = view.scenePlace(yellow.x, yellow.y, 0.0)
    self.assertAlmostEqual(hands[0]['x'], start.x(), 3)
    self.assertAlmostEqual(hands[0]['z'], start.z(), 3)
    self.assertAlmostEqual(hands[0]['angle'], 90.0, 6)
    self.assertTrue(self.waitUntil(
      lambda: window.recording().count() > 300, 10000))
    window.advance(0.1)
    self.assertTrue(view.sceneValue('trailsShown'))
    self.assertEqual(list(view.sceneValue('trailNames')), ['yellow'])
    window.close()

  def run_opening_side(self) -> None:
    """While the balls lie as a game opens, 'Left spot' and 'Right spot'
    lay the cue ball on spot 4 or 5, the one it lies on lit; spot 5 is
    on the right of the head spot as the player breaking sees it, from
    the head end; 'Reset' keeps the side, and lays the opening for the
    cue ball chosen; once a shot is played the choice is gone."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel, bar = window.view, window.panel, window.toolBar
    table = view.table
    self.click(bar.sandboxButton)
    self.click(bar.resetButton)
    self.assertEqual(window.openingSpot(), 4)
    self.assertTrue(panel.spotFourButton.isVisibleTo(panel))
    self.assertEqual((panel.spotFourButton.text, panel.spotFiveButton.text),
                     ('Left spot', 'Right spot'))
    self.assertTrue(panel.spotFourButton.checked)
    self.click(panel.spotFiveButton)
    self.assertEqual(view.balls, table.openingFor('white', 5))
    self.assertTrue(panel.spotFiveButton.checked)
    self.assertFalse(panel.spotFourButton.checked)
    self.assertLess(window.cueBall().x, table.headSpot()[0])
    self.click(bar.resetButton)
    self.assertEqual(view.balls, table.openingFor('white', 5))
    self.click(panel.yellowButton)
    self.assertEqual(window.openingSpot(), 0)
    self.assertFalse(panel.spotFourButton.isVisibleTo(panel))
    self.click(bar.resetButton)
    self.assertEqual(view.balls, table.openingFor('yellow', 5))
    self.click(panel.spotFourButton)
    self.assertEqual(view.balls, table.openingFor('yellow', 4))
    panel.powerSlider.quantity = 1.0
    window.shoot(0.0, -1.0)
    self.assertFalse(panel.spotFourButton.isVisibleTo(panel))
    self.settle(window)
    self.assertEqual(window.openingSpot(), 0)
    self.assertFalse(panel.spotFourButton.isVisibleTo(panel))
    lying = view.balls
    window.chooseSpot(5)
    self.assertEqual(view.balls, lying)
    window.close()

  def run_new_game_running(self) -> None:
    """With the frames running, 'New game' in the middle of the lag lays
    the balls for the lag again, and in the sandbox 'Reset' in the middle
    of a shot lays them as a game opens, in the scene too; they stay so
    as the frames go on."""
    window = self.openWindow()
    view, panel, bar = window.view, window.panel, window.toolBar
    table = view.table
    window.shoot(0.0, -1.0)
    window.shoot(0.0, -1.0)
    self.assertTrue(window.playing)
    self.wait(300)
    self.click(bar.resetButton)
    self.assertFalse(window.playing)
    self.assertLaid(window, table.lagPosition())
    self.wait(600)
    self.assertLaid(window, table.lagPosition())
    self.click(bar.sandboxButton)
    self.click(bar.resetButton)
    panel.powerSlider.quantity = 3.0
    window.shoot(0.0, -1.0)
    self.wait(400)
    self.click(bar.resetButton)
    self.assertLaid(window, table.opening())
    self.wait(600)
    self.assertLaid(window, table.opening())
    window.close()

  def run_fling_mulligan(self) -> None:
    """A mulligan after a debug fling takes the last shot back and what
    came after it: the balls as before that shot, the shot and the fling
    both gone from the 'History' (the fling alone went, filed under the
    balls before the shot, and the shot taken back stayed)."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    window.showKegler()
    before = view.balls
    panel.powerSlider.quantity = 2.0
    window.shoot(0.0, -1.0)
    window.finish()
    self.assertTrue(window.resting())
    self.assertNotEqual(view.balls, before)
    window.setFlinging(True)
    window.flingPin(1)
    self.assertTrue(window.playing)
    window.finish()
    self.assertTrue(window.resting())
    labels = [entry[0] for entry in window.__shot_history__]
    self.assertEqual(len(labels), 2)
    self.assertIn('Debug', labels[1])
    self.click(window.toolBar.mulliganButton)
    self.assertEqual(view.balls, before)
    self.assertEqual(window.__shot_history__, [])
    window.close()

  def run_stepped_keglebillard(self) -> None:
    """Keglebillard by the new simulation (the user: "let's expand the
    simulation to cover the kegler game as well!"), in a game: red
    through the pins is played by it, called by the referee and shown
    again; the pins stand again after. Red into a pocket, and red over
    the rail, are the fouls they are, no ball lost. A pin flung is flung
    by it too. The engine changed at the table holds from the next
    stroke on."""
    window = self.openWindow()
    window.frameTimer.stop()
    window.setKind('kegler')
    self.madeReady(window)
    window.setMode('game')
    window.newGame()
    window.skipLag('white')
    view, panel = window.view, window.panel
    kegle = KegleTable(view.table)
    middle = kegle.middle()
    whites = (Ball('white', 200.0, 2300.0), Ball('yellow', 1200.0, 2300.0))

    def struck(red: tuple, aim: tuple, speed: float) -> object:
      """Lays the balls, no red in hand, strikes red and plays it out;
      returns what played it."""
      game = window.kegleGame()
      window.__kegle_game__ = KegleGame(game.table, game.match._with(
        ('layout', False), ('inHand', False)))
      view.balls = (*whites, Ball('red', *red))
      window.refresh()
      panel.powerSlider.quantity = speed
      window.shoot(*aim)
      window.finish()
      self.assertFalse(window.playing)
      self.assertFalse(any(isParked(ball.x, ball.y) for ball in view.balls))
      return window.__play_recorder__

    recorder = struck((middle[0] + 6.0, 2100.0), (0.0, -1.0), 2.5)
    self.assertIsInstance(recorder, SteppedKegleRecorder)
    recording = window.recording()
    self.assertGreater(len(recorder.fallenOf(recording)), 0)
    self.assertIn('5.8', panel.callWords)
    self.assertEqual(recording, recorder.recorded(recording.ballsAt(0.0)))
    lying = view.balls
    self.assertTrue(window.canReplay())
    window.replay()
    window.finish()
    self.assertEqual(view.balls, lying)
    x, y = kegle.holes()[0]
    struck((x + 400.0, y + 400.0), (-1.0, -1.0), 1.2)
    self.assertIn('pocket', [touch.kind for touch in
                             window.recording().touchesOf()])
    self.assertIn('5.7', panel.callWords)
    self.thrownOff(window, (*whites, Ball(
      'red', 150.0, 700.0, STILL, -4000.0, 0.0, 0.0, 0.0, 0.0, False,
      90.0)))
    struck((150.0, 700.0), (-1.0, 0.0), 4.0)
    self.assertEqual([touch.kind for touch in
                      window.recording().touchesOf()], ['off'])
    self.assertIn('11', panel.callWords)
    window.setFlinging(True)
    window.flingPin(1)
    self.assertIsInstance(window.__play_recorder__, SteppedKegleRecorder)
    self.assertEqual(len(window.__play_recorder__.flung), 1)
    window.finish()
    self.assertIn('evaporated', panel.callWords)
    window.setPhysics('classic')
    self.assertIsInstance(struck((middle[0] + 6.0, 2100.0), (0.0, -1.0),
                                 2.5), KegleRecorder)
    window.setPhysics('stepped')
    self.assertIsInstance(struck((middle[0] + 6.0, 2100.0), (0.0, -1.0),
                                 2.5), SteppedKegleRecorder)

  def run_shot_cut(self) -> None:
    """A shot the engine cuts at its limit, the balls still moving, ends
    with them stopped where they lie, and the next may be struck (they
    kept their speeds, never at rest again, nothing to be struck until a
    new game); one caught pressed into a cushion or another ball is
    moved the hair that frees it. In a game the same: the break cut,
    the balls lie stopped, the shot is called as far as it went and the
    game goes on from them, the next player's ball the cue ball, struck
    and played out (what a cut shot counts for is the user's to settle;
    this holds it as it is)."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel, motion = window.view, window.panel, window.motion
    window.setMode('sandbox')
    window.newGame()
    panel.powerSlider.quantity = 3.0
    window.recorderFor = lambda balls, rate=1000.0: Recorder(
      motion, rate, 50, 0.4)
    for along in (-1.0, 1.0):
      window.shoot(0.0, along)
      self.assertTrue(window.playing)
      window.finish()
      self.assertFalse(window.playing)
      last = window.__shot_recording__.last()
      self.assertFalse(Recorder(motion).resting(last))
      self.assertTrue(window.resting())
      self.assertTrue(panel.ready)
      self.assertEqual([(ball.name, ball.x, ball.y) for ball in view.balls],
                       [(ball.name, ball.x, ball.y) for ball in last])
    window.newGame()
    setting = (0.0, -1.0, panel.speed, panel.top, panel.side)
    when = None
    for stretch in Recorder(motion).stretches(window._struckBalls(setting)):
      if stretch.touches:
        when = stretch.touches[0][0]
        break
    self.assertIsNotNone(when)
    window.recorderFor = lambda balls, rate=1000.0: Recorder(
      motion, rate, 50, when + 0.002)
    window.shoot(0.0, -1.0)
    window.finish()
    last = window.__shot_recording__.last()
    self.assertTrue(motion.touching(Ball('white', last[0].x, last[0].y)))
    self.assertTrue(window.resting())
    self.assertAlmostEqual(view.balls[0].x, last[0].x, 9)
    self.assertAlmostEqual(view.balls[0].y, motion.reach(), 9)
    radius = view.table.radius
    lain = window._laidStill((
      Ball('white', 5.0, 5.0, STILL, 300.0, -200.0),
      Ball('yellow', 5.0 + radius, 5.0 + radius),
      Ball('red', 700.0, 1400.0)))
    self.assertFalse(motion.inContact(lain))
    self.assertTrue(Recorder(motion).resting(lain))
    self.assertEqual(lain[2], Ball('red', 700.0, 1400.0))
    self.assertLess(math.hypot(lain[0].x - 5.0, lain[0].y - 5.0), 80.0)
    window.setMode('game')
    window.skipLag('white')
    window.recorderFor = lambda balls, rate=1000.0: Recorder(
      motion, rate, 50, 0.4)
    window.shoot(0.0, -1.0)
    self.assertTrue(window.playing)
    window.finish()
    self.assertFalse(window.playing)
    last = window.__shot_recording__.last()
    self.assertFalse(Recorder(motion).resting(last))
    self.assertTrue(window.resting())
    self.assertEqual([(ball.name, ball.x, ball.y) for ball in view.balls],
                     [(ball.name, ball.x, ball.y) for ball in last])
    match = window.match()
    self.assertEqual(match.phase, 'play')
    self.assertEqual(panel.cueName, match.cueBall())
    self.assertTrue(panel.ready)
    self.assertTrue(panel.callWords)
    self.assertEqual(window.boards()[0]['line'], panel.callWords)
    del window.recorderFor
    window.shoot(0.0, -1.0)
    self.assertTrue(window.playing)
    self.settle(window)
    self.assertEqual(panel.cueName, window.match().cueBall())
    window.close()

  def run_engine_fault(self) -> None:
    """A shot the engine cannot play, failing in the worker and again
    played here, is let go once: what it raised is raised a single time,
    to be printed, the shot ended, the balls at rest as before it, the
    board's line saying it was not played, the frames going on in peace
    and the next shot played as ever (it was played again and raised
    again every frame, for ever, nothing to be struck until a new
    game). The worker's process prints its own traceback as it dies:
    that one, in this test's output, is the fault asked for. At a
    game's lag the same, the lag still to be played, white to set his
    shot anew, and the board's line saying the shot was not played (it
    said only who sets his shot, the failure told nowhere) until white
    has set it, when it tells who sets his shot again."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    window.setMode('sandbox')
    window.newGame()
    before = view.balls
    window.recorderFor = lambda balls, rate=1000.0: Recorder(None, rate)
    window.shoot(0.0, -1.0)
    self.assertTrue(window.playing)
    self.assertTrue(self.waitUntil(lambda: not window.worker.running,
                                   10000))
    with self.assertRaises((AttributeError, TypeError)):
      window.tick()
    self.assertFalse(window.playing)
    for _ in range(3):
      window.tick()
    self.assertEqual(view.balls, before)
    self.assertTrue(window.resting())
    self.assertTrue(panel.ready)
    self.assertFalse(window.canReplay())
    words = window.phrasebook().said('call.failed')
    self.assertEqual(panel.callWords, words)
    self.assertEqual(window.boards()[0]['line'], words)
    self.assertEqual(window.__shot_history__, [])
    window.shoot(0.0, -1.0)
    self.assertTrue(window.playing)
    with self.assertRaises((AttributeError, TypeError)):
      window.finish()
    self.assertFalse(window.playing)
    self.assertEqual(view.balls, before)
    del window.recorderFor
    window.shoot(0.0, -1.0)
    self.settle(window)
    self.assertNotEqual(view.balls, before)
    self.assertTrue(window.canReplay())
    window.setMode('game')
    self.assertEqual(window.match().phase, 'lag')
    before, book = view.balls, window.phrasebook()
    window.recorderFor = lambda balls, rate=1000.0: Recorder(None, rate)
    window.shoot(0.0, -1.0)
    self.assertEqual(panel.cueName, 'yellow')
    window.shoot(0.0, -1.0)
    self.assertTrue(window.playing)
    self.assertTrue(self.waitUntil(lambda: not window.worker.running,
                                   10000))
    with self.assertRaises((AttributeError, TypeError)):
      window.tick()
    self.assertFalse(window.playing)
    for _ in range(3):
      window.tick()
    self.assertEqual(window.match().phase, 'lag')
    self.assertEqual(view.balls, before)
    self.assertEqual(panel.cueName, 'white')
    self.assertEqual(panel.callWords, words)
    self.assertEqual(window.boards()[0]['line'], words)
    self.assertEqual(view.sceneValue('liveBoard')['line'], words)
    window.shoot(0.0, -1.0)
    self.assertFalse(window.playing)
    self.assertEqual(panel.cueName, 'yellow')
    line = window.boards()[0]['line']
    self.assertEqual(line, panel.status)
    self.assertIn(book.ball('yellow'), line)
    self.assertEqual(view.sceneValue('liveBoard')['line'], line)
    del window.recorderFor
    window.shoot(0.0, -1.0)
    self.assertTrue(window.playing)
    self.settle(window)
    window.close()

  def run_call_fault(self) -> None:
    """A shot the engine plays but the referee cannot call, a pin down
    credited to no ball (the engine's slip, which keglebillard's referee
    raises for), is let go once, as one the engine cannot play: what the
    call raised is raised a single time, to be printed, the shot ended,
    the balls at rest as before it, the game as it was, the board's line
    saying it was not played, the frames going on in peace and the next
    shot played and called as ever, in the sandbox and in a game (the
    call was asked for and raised again every frame, for ever, the shot
    never ending, nothing to be struck until a new game). With a map
    shown, the call on the shot aimed raises once for each shot aimed,
    the map handed the shot as played all the same (it raised every
    frame and the map never had it). The other map, switched on late
    for that same shot, asks for the call again: it is handed the shot
    as played and nothing is raised a second time. (That is what holds
    'once': the frames alone ask a second time only when a side run
    lands a frame after the run as aimed, so that a call raised at
    every asking was told from one raised once in some runs only.)"""
    window = self.openWindow()
    self.assertTrue(self.waitUntil(
      lambda: window.view.cameraHeading() is not None, 3000))
    window.frameTimer.stop()
    view, panel, side = window.view, window.panel, window.unfoldedMap
    full = window.fullMap
    plain = KegleRecorder.fallenOf
    self.addCleanup(setattr, KegleRecorder, 'fallenOf', plain)
    window.showKegler()
    panel.powerSlider.quantity = 1.0
    words = window.phrasebook().said('call.failed')
    for mode in ('sandbox', 'game'):
      if mode == 'game':
        window.setMode('game')
        window.skipLag('white')
      before, stood = view.balls, window.match()
      KegleRecorder.fallenOf = lambda recorder, recording: ((1, ''),)
      window.shoot(0.3, -1.0)
      self.assertTrue(window.playing)
      self.assertTrue(self.waitUntil(lambda: window.recording().over,
                                     60000))
      with self.assertRaises(ValueError):
        window.tick()
      self.assertFalse(window.playing, mode)
      for _ in range(3):
        window.tick()
      self.assertEqual(view.balls, before)
      self.assertTrue(window.resting())
      self.assertTrue(panel.ready)
      self.assertFalse(window.canReplay())
      self.assertEqual(window.match(), stood)
      self.assertEqual(window.boards()[0]['line'], words)
      self.assertEqual(window.__shot_history__, [])
      window.shoot(0.3, -1.0)
      self.assertTrue(window.playing)
      with self.assertRaises(ValueError):
        window.finish()
      self.assertFalse(window.playing, mode)
      self.assertEqual(view.balls, before)
      KegleRecorder.fallenOf = plain
      window.shoot(0.3, -1.0)
      self.settle(window)
      self.assertTrue(window.canReplay())
      self.assertTrue(panel.callWords)
      self.assertNotEqual(panel.callWords, words)
      self.assertEqual(len(window.__shot_history__), 1)
    window.showKegler()
    KegleRecorder.fallenOf = lambda recorder, recording: ((1, ''),)
    window.toggleUnfolded()
    for turned in (False, True):
      aimed, raised = side.shotKey(), 0
      if turned:
        window.turnAim(20.0, 0.0)
      deadline = time.monotonic() + 60.0
      while raised < 5 and time.monotonic() < deadline:
        try:
          window.tick()
        except ValueError:
          raised += 1
        self.wait(10)
        if len(side.runs()) == 3 and (side.shotKey() != aimed) == turned:
          break
      self.assertEqual(len(side.runs()), 3)
      self.assertEqual(side.shotKey() != aimed, turned)
      for _ in range(3):
        window.tick()
      self.assertEqual(raised, 1)
      self.assertIsNotNone(side.engineWay())
      again = 0
      for late in (window.toggleFullMap, window.tick, window.tick,
                   window.tick):
        try:
          late()
        except ValueError:
          again += 1
      self.assertTrue(window.fullShown)
      self.assertEqual(again, 0, turned)
      self.assertEqual(full.shotKey(), side.shotKey())
      self.assertEqual(len(full.runs()), 3)
      self.assertEqual(len(side.runs()), 3)
      window.toggleFullMap()
      self.assertFalse(window.fullShown)
    window.close()

  def whiteHeld(self, window: BilliardsWindow) -> None:
    """Has 'window' in three-cushion's sandbox, laid as it opens, 'Move
    balls' on and white held in a drag that has moved it, the button
    still down."""
    window.setKind('carom')
    window.setMode('sandbox')
    window.newGame()
    if not window.moving:
      self.click(window.toolBar.moveButton)
    white = window.view.balls[0]
    window.grab(white.x, white.y)
    window.drag(300.0, 1500.0)
    white = window.view.balls[0]
    self.assertEqual((white.name, white.x, white.y),
                     ('white', 300.0, 1500.0))

  def menuAsked(self, window: BilliardsWindow) -> None:
    """Has E's menu come up over 'window' at its table, as the key
    brings it, and puts it away again with nothing chosen, as Escape
    does."""
    window.useAsked()
    self.assertIsNotNone(window.__use_menu__)
    window.__use_menu__.hide()

  def markedOverPin(self, window: BilliardsWindow) -> list:
    """Has 'window' in keglebillard's sandbox, laid as it opens, 'Move
    balls' on and the marked white held in a drag that has taken it onto
    the middle pin's spot, the button still down, all five pins still
    shown. Returns, pin by pin, whether the balls so leave it room: the
    middle one not, the four round it."""
    window.showKegler()
    if not window.moving:
      self.click(window.toolBar.moveButton)
    view = window.view
    kegle = KegleTable(view.table)
    spot = kegle.pinSpots()[0]
    marked = {ball.name: ball for ball in view.balls}['yellow']
    window.grab(marked.x, marked.y)
    window.drag(*spot)
    marked = {ball.name: ball for ball in view.balls}['yellow']
    self.assertEqual((marked.x, marked.y), spot)
    self.assertEqual(list(view.sceneValue('pinShown')), [True] * 5)
    placed = kegle.pinsPlaced(view.balls)
    self.assertEqual(placed, (1, 2, 3, 4))
    return [number in placed for number in range(5)]

  def run_held_ball(self) -> None:
    """A ball held in a drag is let go of as the balls are laid anew,
    the mode or the kind changes or the table is left for the room, by
    'Reset', 'Game', 'Kegler' and E's 'New game' and 'Leave the table':
    the drag going on after it moves nothing, the button let go late
    changes nothing, and 'Replay' shows the next shot again (the ball
    stayed held: the drag moved a ball of the new layout, the late
    release took a later shot's ways and counter away, and until then
    'Replay' was lit and did nothing). 'Move balls' switched off with a
    ball held lets go of it as the button does, a white that waited for
    its spot back on it; 'Place red' switched off likewise, red staying
    where the rules let it be put; and red struck while still held is
    held no longer, the drag going on moving nothing while its shot is
    shown nor after it, and 'Replay' showing it again. E's menu coming
    up lets go of the ball as the button does, whatever is then chosen
    in it or nothing: the drag going on moves nothing and 'Replay' shows
    the last shot again (the menu takes the button's release, so under
    'Back to the table' or Escape the ball stayed held, 'Replay' lit and
    refused until a click on the cloth). A click on 'Replay' with a
    ball still held by the window, its button's release taken by
    whatever else, lets go of it and shows the shot (it was refused,
    without a word). And where the balls stay as they lie, the ball is
    let go of as the button does, not dropped without a word: the
    marked white dragged onto the middle pin's spot in keglebillard's
    sandbox, then E, 'Sandbox' or the table left, the pins shown are
    those the balls leave room for (all five showed, one of them inside
    the ball, the late release changing nothing)."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel, bar = window.view, window.panel, window.toolBar
    window.setMode('sandbox')
    window.newGame()
    window.shoot(0.0, -1.0)
    self.settle(window)
    self.click(bar.moveButton)
    self.assertTrue(window.moving)
    white = {ball.name: ball for ball in view.balls}['white']
    window.grab(white.x, white.y)
    window.drag(300.0, 1500.0)
    white = {ball.name: ball for ball in view.balls}['white']
    self.assertEqual((white.x, white.y), (300.0, 1500.0))
    self.menuAsked(window)
    lying = view.balls
    window.drag(500.0, 1900.0)
    self.assertEqual(view.balls, lying)
    self.assertTrue(bar.replayButton.isEnabled())
    self.click(bar.replayButton)
    self.assertTrue(window.playing)
    window.finish()
    self.assertFalse(window.playing)
    self.assertEqual(view.balls, lying)
    window.grab(300.0, 1500.0)
    window.drag(400.0, 1500.0)
    lying = view.balls
    white = {ball.name: ball for ball in lying}['white']
    self.assertEqual((white.x, white.y), (400.0, 1500.0))
    self.click(bar.replayButton)
    self.assertTrue(window.playing)
    window.finish()
    self.assertFalse(window.playing)
    self.assertEqual(view.balls, lying)
    window.drag(500.0, 1900.0)
    self.assertEqual(view.balls, lying)
    ends = (lambda: self.menuAsked(window),
            lambda: self.click(bar.sandboxButton), window.standUp)
    for index, end in enumerate(ends):
      room = self.markedOverPin(window)
      end()
      self.assertEqual(list(view.sceneValue('pinShown')), room, index)
      lying = view.balls
      window.drag(500.0, 1900.0)
      self.assertEqual(view.balls, lying, index)
      view.clothReleased.emit()
      self.assertEqual(list(view.sceneValue('pinShown')), room, index)
      self.assertEqual(view.balls, lying, index)
    self.assertTrue(window.walking)
    window.sitDown('carom', 'sandbox')
    leavings = (
      lambda: self.click(bar.resetButton),
      lambda: self.click(bar.gameButton),
      lambda: self.click(bar.kegleButton),
      lambda: self.actionOf(window.tableMenu(), 'New game').trigger(),
      lambda: self.actionOf(window.tableMenu(),
                            'Leave the table').trigger())
    for index, leave in enumerate(leavings):
      self.whiteHeld(window)
      leave()
      lying = view.balls
      window.drag(500.0, 1900.0)
      self.assertEqual(view.balls, lying, index)
    self.assertTrue(window.walking)
    window.sitDown('carom', 'game')
    window.skipLag('white')
    window.shoot(0.0, -1.0)
    self.settle(window)
    counter = view.sceneValue('counterText')
    self.assertTrue(counter)
    self.assertTrue(view.sceneValue('trailsShown'))
    self.assertTrue(bar.replayButton.isEnabled())
    view.clothReleased.emit()
    self.assertEqual(view.sceneValue('counterText'), counter)
    self.assertTrue(view.sceneValue('trailsShown'))
    self.click(bar.replayButton)
    self.assertTrue(window.playing)
    window.finish()
    self.assertFalse(window.playing)
    window.showKegler()
    kegle = KegleTable(view.table)
    _, head = kegle.spots()
    red = Ball('red', head[0] + 20.0, head[1] - 15.0)
    view.balls = (Ball('white', *kegle.parkedAt(4)),
                  Ball('yellow', 700.0, 600.0), red)
    window.refresh()
    self.click(bar.moveButton)
    self.assertTrue(window.moving)
    window.grab(red.x, red.y)
    window.drag(300.0, 300.0)
    self.click(bar.moveButton)
    self.assertFalse(window.moving)
    named = {ball.name: ball for ball in view.balls}
    self.assertEqual((named['red'].x, named['red'].y), (300.0, 300.0))
    self.assertEqual((named['white'].x, named['white'].y), head)
    lying = view.balls
    window.drag(500.0, 1900.0)
    self.assertEqual(view.balls, lying)
    window.setMode('game')
    window.skipLag('white')
    self.assertTrue(window.match().inHand)
    self.click(panel.redButton)
    red = {ball.name: ball for ball in view.balls}['red']
    window.grab(red.x, red.y)
    window.drag(300.0, 2600.0)
    placed = view.balls
    red = {ball.name: ball for ball in placed}['red']
    self.assertEqual((red.x, red.y), (300.0, 2600.0))
    self.click(panel.redButton)
    window.drag(700.0, 1900.0)
    self.assertEqual(view.balls, placed)
    self.click(panel.redButton)
    window.grab(300.0, 2600.0)
    window.drag(400.0, 2600.0)
    self.assertNotEqual(view.balls, placed)
    window.shoot(0.0, -1.0)
    self.assertTrue(window.playing)
    shown = view.balls
    window.drag(500.0, 2500.0)
    self.assertEqual(view.balls, shown)
    self.settle(window)
    lying = view.balls
    window.drag(500.0, 2500.0)
    self.assertEqual(view.balls, lying)
    self.assertTrue(bar.replayButton.isEnabled())
    self.click(bar.replayButton)
    self.assertTrue(window.playing)
    window.finish()
    window.close()

  def run_second_map(self) -> None:
    """A map switched on once the shot aimed has been played shows it as
    the engine played it at once, the aim untouched, the shot not played
    again: the full map after 'Unfolded', and 'Unfolded' after the full
    map (it stayed on its estimate until the shot changed); one switched
    on while the shot is still being played says so, as the other
    does."""
    window = self.openWindow()
    bar = window.toolBar
    side, full = window.unfoldedMap, window.fullMap
    self.assertTrue(self.waitUntil(
      lambda: window.view.cameraHeading() is not None, 3000))
    window.frameTimer.stop()
    self.click(bar.mapButton)
    self.assertTrue(side.working() or side.engineWay() is not None)
    self.click(bar.fullButton)
    self.assertTrue(full.working() or full.engineWay() is not None)
    self.click(bar.mapButton)
    self.click(bar.fullButton)
    window.turnAim(20.0, 0.0)
    window.frameTimer.start(window.__frame_ms__)
    for first, second in (((bar.mapButton, side), (bar.fullButton, full)),
                          ((bar.fullButton, full), (bar.mapButton, side))):
      self.click(first[0])
      self.assertTrue(self.waitUntil(lambda: len(first[1].runs()) == 3,
                                     15000))
      played = window.__preview_recordings__
      self.click(second[0])
      self.assertTrue(second[1].isVisible())
      self.assertTrue(self.waitUntil(
        lambda: second[1].engineWay() is not None, 3000))
      self.assertFalse(second[1].working())
      self.assertEqual(len(second[1].runs()), 3)
      self.assertEqual(second[1].shotKey(), first[1].shotKey())
      self.assertIs(window.__preview_recordings__, played)
      self.click(first[0])
      self.click(second[0])
      self.assertFalse(window.unfolded or window.fullShown)
      window.turnAim(20.0, 0.0)
    window.close()

  def run_languages(self) -> None:
    """The window speaks the language set (the user: English, Danish,
    French, Korean, Flemish): the menus, the toolbar, the panel, the
    scene's own words, the club board, the players' names; the
    languages in the menu 'Language' by their own names, the one spoken
    ticked; a call made in Danish is Danish; in French the walker walks
    and the aim turns by Z Q S D, AZERTY's places, and the words say so;
    English again, all as before, W A S D. Setting a language does not
    keep it for the next run: the settings, the test's own ('setUp'),
    hold no language before or after. The words of a lag skipped are
    said again in each language, on the panel and the board alike. Each
    of worQt's menus and actions carries its English title itself (they
    were remembered by 'id', which Qt's own actions change between two
    askings): a menu made by Qt alone is titled in each language and in
    English again, whatever is collected between."""
    window = self.openWindow()
    bar, panel, view = window.toolBar, window.panel, window.view
    self.assertFalse(QSettings(*SETTINGS).contains('language'))
    menus = [action.text() for action in window.mainMenuBar.actions()]
    self.assertEqual(menus[-8:], ['Debug', 'Opening', 'Balls', 'Colours',
                                  'Rules', 'Physics', 'Language',
                                  'Opponent'])
    against = [action.text() for action in
               window.mainMenuBar.actions()[-1].menu().actions()]
    self.assertEqual(against, ['Another player', 'Computer: beginner',
                               'Computer: club player',
                               'Computer: master'])
    window.setLanguage('da')
    self.assertEqual(window.language(), 'da')
    menus = [action.text() for action in window.mainMenuBar.actions()]
    self.assertEqual(menus, ['Filer', 'Rediger', 'Vis', 'Hjælp', 'Debug',
                             'Udlæg', 'Baller', 'Farver', 'Regler',
                             'Fysik', 'Sprog', 'Modstander'])
    names = [action.text() for action in
             window.mainMenuBar.actions()[-2].menu().actions()]
    self.assertEqual(names, ['English', 'Dansk', 'Français', '한국어',
                             'Vlaams'])
    self.assertTrue(window.mainMenuBar.actions()[-2].menu().actions()[
                      1].isChecked())
    against = [action.text() for action in
               window.mainMenuBar.actions()[-1].menu().actions()]
    self.assertEqual(against, ['En anden spiller', 'Computer: begynder',
                               'Computer: klubspiller',
                               'Computer: mester'])
    self.assertEqual(bar.resetButton.text, 'Nyt spil')
    self.assertEqual(panel.heading, 'Kamp til 40')
    self.assertEqual(window.match().names, ('Spiller 1', 'Spiller 2'))
    self.assertEqual(view.sceneValue('words')['room.inventory'],
                     'Inventar')
    self.assertEqual(window.boards()[0]['title'], 'TIL 40')
    window.skipLag('white')
    self.assertIn('Spiller 1', panel.callWords)
    skipped = panel.callWords
    self.assertEqual(window.boards()[0]['line'], skipped)
    window.setLanguage('ko')
    self.assertTrue(window.boards()[0]['dots'])
    self.assertTrue(hasHangul(panel.callWords))
    self.assertEqual(window.boards()[0]['line'], panel.callWords)
    window.setLanguage('da')
    self.assertEqual(panel.callWords, skipped)
    window.setLanguage('fr')
    self.assertEqual(window.aimKeys(), ('Z', 'Q', 'S', 'D'))
    self.assertEqual(view.walkKeys(), [Qt.Key.Key_Z.value,
                                       Qt.Key.Key_Q.value,
                                       Qt.Key.Key_S.value,
                                       Qt.Key.Key_D.value])
    self.assertEqual(view.sceneValue('walkKeys'), view.walkKeys())
    self.assertTrue(view.sceneValue('words')['room.look'].startswith(
      'Z Q S D'))
    self.assertIn('Z Q S D', panel.aimWords())
    window.setLanguage('en')
    self.assertEqual(window.aimKeys(), ('W', 'A', 'S', 'D'))
    self.assertTrue(view.sceneValue('words')['room.look'].startswith(
      'W A S D'))
    self.assertEqual(bar.resetButton.text, 'New game')
    self.assertEqual(window.match().names, ('Player 1', 'Player 2'))
    self.assertNotIn('dots', window.boards()[0])
    self.assertIn('Lag skipped: Player 1 breaks',
                  window.boards()[0]['line'])
    self.assertFalse(QSettings(*SETTINGS).contains('language'))
    bar = window.mainMenuBar
    bar.addMenu('Help')
    english = [action.text() for action in bar.actions()]
    self.assertEqual(english[-1], 'Help')
    danish = ['Filer', 'Rediger', 'Vis', 'Hjælp', 'Debug', 'Udlæg',
              'Baller', 'Farver', 'Regler', 'Fysik', 'Sprog', 'Modstander',
              'Hjælp']
    for language in ('da', 'fr', 'ko', 'da', 'nl-BE', 'en'):
      gc.collect()
      window.setLanguage(language)
      if language == 'da':
        self.assertEqual([action.text() for action in bar.actions()],
                         danish)
      kept = [action.property('englishTitle') for action in bar.actions()]
      self.assertEqual(kept, ['File', 'Edit', 'View', 'Help']
                     + [None] * 8 + ['Help'])
    gc.collect()
    self.assertEqual([action.text() for action in bar.actions()], english)
    window.close()

  def fouledBreak(self, window: BilliardsWindow) -> str:
    """Plays the break of 'window's three-cushion game into the yellow,
    a foul, the club board saying so in a foul's tone; the call's
    words."""
    self.assertEqual(window.match().phase, 'break')
    white, yellow, _ = window.view.balls
    window.panel.powerSlider.quantity = 2.0
    window.shoot(yellow.x - white.x, yellow.y - white.y)
    self.settle(window)
    board = window.boards()[0]
    self.assertIn('(2.2.03)', board['line'])
    self.assertEqual(board['tone'], 'foul')
    return board['line']

  def run_board_line(self) -> None:
    """The club board's line says what just happened, the last call in
    its tone, only until the game, the mode or the kind it was made in
    is left: 'Reset', 'New game', 'Game', 'Kegler' and 'Sandbox' each
    leave the board saying how things stand, in the neutral tone (the
    last call of the game before stayed there, a foul's tone with it,
    through the lag and the break of the new game, until its first shot
    was called); a lag skipped is said there, in keglebillard too. A lag
    to be played again, both balls struck so hard that each meets the
    far cushion twice, a fault, is said there as well, citing the FFB's
    article or DDBU's paragraph, until white's shot is set for the new
    lag; then the line is the status again, telling who sets his shot
    (at a lag it was always the status: the balls went back and nothing
    said why)."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel, bar = window.view, window.panel, window.toolBar
    free = window.phrasebook().said('board.sandboxline')
    self.click(bar.sandboxButton)
    self.click(bar.resetButton)
    self.assertEqual(window.boards()[0]['line'], free)
    panel.powerSlider.quantity = 2.0
    window.shoot(0.0, -1.0)
    self.settle(window)
    called = panel.callWords
    self.assertIn('missed', called)
    self.assertEqual(window.boards()[0]['line'], called)
    self.assertEqual(view.sceneValue('liveBoard')['line'], called)
    self.click(bar.resetButton)
    board = window.boards()[0]
    self.assertEqual((board['line'], board['tone']), (free, 'neutral'))
    self.assertEqual(view.sceneValue('liveBoard')['line'], free)
    window.shoot(0.0, -1.0)
    self.settle(window)
    self.assertEqual(window.boards()[0]['line'], called)
    for leaving in (bar.gameButton, bar.resetButton, bar.gameButton):
      self.click(leaving)
      self.assertEqual(window.match().phase, 'lag')
      board = window.boards()[0]
      self.assertEqual((board['line'], board['tone']),
                       (panel.status, 'neutral'))
      window.skipLag('white')
      board = window.boards()[0]
      self.assertIn('Lag skipped: Player 1 breaks', board['line'])
      self.assertEqual(board['tone'], 'neutral')
      self.assertEqual(view.sceneValue('liveBoard')['line'], board['line'])
      self.fouledBreak(window)
    self.click(bar.kegleButton)
    self.assertEqual(window.match().phase, 'lag')
    board = window.boards()[0]
    self.assertEqual((board['line'], board['tone']),
                     (panel.status, 'neutral'))
    window.skipLag('yellow')
    board = window.boards()[0]
    self.assertIn('Lag skipped: Player 2 lays out', board['line'])
    self.assertEqual(board['tone'], 'neutral')
    self.click(bar.caromButton)
    window.skipLag('white')
    self.fouledBreak(window)
    self.click(bar.sandboxButton)
    board = window.boards()[0]
    self.assertEqual((board['line'], board['tone']), (free, 'neutral'))
    self.assertEqual(view.sceneValue('liveBoard')['line'], free)
    for button, cited in ((bar.caromButton, '(2.1.02)'),
                          (bar.kegleButton, '(2.4)')):
      self.click(button)
      self.click(bar.gameButton)
      self.assertEqual(window.match().phase, 'lag')
      panel.powerSlider.quantity = 6.0
      window.shoot(0.0, -1.0)
      window.shoot(0.0, -1.0)
      self.settle(window)
      self.assertEqual(window.match().phase, 'lag')
      self.assertEqual(panel.cueName, 'white')
      board, again = window.boards()[0], panel.callWords
      self.assertIn(cited, again)
      self.assertNotEqual(again, panel.status)
      self.assertEqual((board['line'], board['tone']), (again, 'neutral'))
      self.assertEqual(view.sceneValue('liveBoard')['line'], again)
      window.shoot(0.0, -1.0)
      self.assertFalse(window.playing)
      board = window.boards()[0]
      self.assertEqual((board['line'], board['tone']),
                       (panel.status, 'neutral'))
      self.assertIn(window.phrasebook().ball('yellow'), board['line'])
      self.assertEqual(view.sceneValue('liveBoard')['line'], board['line'])
    window.close()

  def run_board_round(self) -> None:
    """The club board counts the inning or the series the player at the
    table is in, as his own figures beside it do, and lights him: the
    breaker's first inning is the first and so is the other's after it
    (it said INNING 2 in both), his second the second; in the equalizing
    inning the player playing it is lit, 'MATCH BALL' with him a point
    short (nobody was, the lamp dark); a match over lights nobody and
    marks who won. In keglebillard the series under way is one more than
    the player's own series ended, the second player's first the first
    (it said SERIES 2)."""
    window = self.openWindow()
    window.frameTimer.stop()
    panel = window.panel
    window.skipLag('white')
    match = window.match()
    distance = match.rules.distance
    self.assertEqual((match.phase, match.innings), ('break', (1, 0)))
    board = window.boards()[0]
    self.assertEqual((board['at'], board['round'], board['lampOn']),
                     (0, 1, False))
    self.assertEqual(board['roundLabel'], 'INNING')
    miss, point = (Call(False, False, '2.2.01', '', ()),
                   Call(True, False, '2.2.05', '', ()))
    for at, inning in ((1, 1), (0, 2), (1, 2)):
      window.__window_match__ = window.match().judged(miss)
      window.refresh()
      match = window.match()
      self.assertEqual((match.current, match.innings[at]), (at, inning))
      board = window.boards()[0]
      self.assertEqual((board['at'], board['round']), (at, inning))
      self.assertEqual(board['stats'][at][0], '%d' % inning)
    window.__window_match__ = None
    window.skipLag('white')
    short = window.match()._with(('scores', (distance - 1, distance - 1)))
    window.__window_match__ = short
    window.refresh()
    board = window.boards()[0]
    self.assertEqual((board['at'], board['lampOn']), (0, True))
    window.__window_match__ = short.judged(point)
    window.refresh()
    match = window.match()
    self.assertEqual((match.phase, match.current, match.final),
                     ('equalizing', 1, True))
    self.assertEqual([row[0] for row in panel.scoreRows], [False, True])
    board = window.boards()[0]
    self.assertEqual((board['at'], board['round'], board['lampOn']),
                     (1, 1, True))
    self.assertEqual(board['won'], -1)
    window.__window_match__ = match.judged(miss)
    window.refresh()
    self.assertEqual(window.match().phase, 'over')
    board = window.boards()[0]
    self.assertEqual((board['at'], board['round'], board['lampOn']),
                     (-1, 1, False))
    self.assertEqual(board['won'], 0)
    window.setKind('kegler')
    window.skipLag('white')
    game = window.kegleGame()
    self.assertEqual((game.match.phase, game.match.series),
                     ('play', (0, 0)))
    board = window.boards()[0]
    self.assertEqual((board['at'], board['round']), (0, 1))
    self.assertEqual(board['roundLabel'], 'SERIES')
    for at, ended, series in ((1, (1, 0), 1), (0, (1, 1), 2),
                              (1, (2, 1), 2)):
      stands = game.match._with(('series', ended), ('current', at))
      window.__kegle_game__ = KegleGame(game.table, stands)
      window.refresh()
      board = window.boards()[0]
      self.assertEqual((board['at'], board['round']), (at, series))
    over = game.match._with(('series', (2, 2)), ('phase', 'over'),
                            ('winner', 1))
    window.__kegle_game__ = KegleGame(game.table, over)
    window.refresh()
    board = window.boards()[0]
    self.assertEqual((board['at'], board['round'], board['won']),
                     (-1, 2, 1))
    window.close()

  def run_language_calls(self) -> None:
    """What was said before the language changed is said again in the
    one now spoken: the call kept of the last shot, on the panel, on the
    club board's line, after the counter over the view, in the 'History'
    of every shot, and as the shot is shown again. A line called in
    Korean is English under English, in the board's own letters, and
    Korean again, in dots, under Korean (it stayed as called: under a
    Latin language the board, having no such letters, showed blanks, and
    'Replay' announced the old words). A keglebillard game's call is
    made again as its series stood when it was made, the game having
    gone on; a lag skipped is said again too."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    window.setLanguage('ko')
    window.setMode('sandbox')
    window.newGame()
    panel.powerSlider.quantity = 2.0
    window.shoot(0.0, -1.0)
    self.settle(window)
    korean = panel.callWords
    self.assertTrue(hasHangul(korean))
    board = window.boards()[0]
    self.assertEqual(board['line'], korean)
    self.assertTrue(board['dots'])
    self.assertTrue(hasHangul(view.sceneValue('counterText')))
    self.assertIn(korean, window.__shot_history__[0][0])
    window.setLanguage('en')
    english = panel.callWords
    self.assertIn('missed', english)
    board = window.boards()[0]
    self.assertEqual(board['line'], english)
    self.assertNotIn('dots', board)
    self.assertEqual(view.sceneValue('liveBoard')['line'], english)
    counter = view.sceneValue('counterText')
    self.assertFalse(hasHangul(counter))
    self.assertIn('No point', counter)
    self.assertEqual(window.__shot_history__[0][0], '1. %s' % english)
    shots = window.minimapMenu().actions()[3].menu().actions()
    self.assertEqual([shot.text() for shot in shots], ['1. %s' % english])
    window.replay()
    self.assertEqual(panel.callWords, '')
    window.finish()
    self.assertEqual(panel.callWords, english)
    window.shoot(1.0, 0.0)
    self.settle(window)
    second = panel.callWords
    window.setLanguage('ko')
    labels = [entry[0] for entry in window.__shot_history__]
    self.assertIn(korean, labels[0])
    self.assertTrue(hasHangul(labels[1]))
    self.assertTrue(hasHangul(panel.callWords))
    self.assertEqual(window.boards()[0]['line'], panel.callWords)
    self.assertTrue(window.boards()[0]['dots'])
    window.setLanguage('en')
    self.assertEqual([entry[0] for entry in window.__shot_history__],
                     ['1. %s' % english, '2. %s' % second])
    self.assertEqual(panel.callWords, second)
    window.setMode('game')
    window.setKind('kegler')
    self.lagPlayed(window)
    lagged = panel.callWords
    self.assertEqual(window.__shot_history__[0][0], '1. Lag: %s' % lagged)
    window.setLanguage('da')
    self.assertNotEqual(panel.callWords, lagged)
    self.assertEqual(window.__shot_history__[0][0],
                     '1. Trilning: %s' % panel.callWords)
    self.assertEqual(window.boards()[0]['line'], panel.callWords)
    window.setLanguage('en')
    self.assertEqual(panel.callWords, lagged)
    window.newGame()
    window.skipLag('white')
    skipped = panel.callWords
    self.assertIn('Lag skipped: Player 1 lays out', skipped)
    self.assertEqual(window.boards()[0]['line'], skipped)
    window.setLanguage('da')
    self.assertIn('Spiller 1', panel.callWords)
    self.assertNotEqual(panel.callWords, skipped)
    self.assertEqual(window.boards()[0]['line'], panel.callWords)
    window.setLanguage('en')
    self.assertEqual(panel.callWords, skipped)
    self.click(panel.redButton)
    red = {ball.name: ball for ball in view.balls}['red']
    window.grab(red.x, red.y)
    window.drag(300.0, 2600.0)
    window.letGo()
    named = {ball.name: ball for ball in view.balls}
    red, yellow = named['red'], named['yellow']
    panel.powerSlider.quantity = 3.0
    window.shoot(yellow.x - red.x, yellow.y - red.y)
    window.finish()
    self.assertEqual(window.match().current, 1)
    called = panel.callWords
    self.assertIn('No score', called)
    self.assertEqual(window.boards()[0]['line'], called)
    window.setLanguage('da')
    danish = panel.callWords
    self.assertTrue(danish)
    self.assertNotEqual(danish, called)
    self.assertNotIn('{', danish)
    self.assertEqual(window.boards()[0]['line'], danish)
    self.assertEqual(window.__shot_history__[0][0], '1. %s' % danish)
    window.setLanguage('en')
    self.assertEqual(panel.callWords, called)
    self.assertEqual(window.boards()[0]['line'], called)
    window.close()

  def run_map_language(self) -> None:
    """The call under a map, the referee's on the shot aimed, is made
    again as the language or the mode changes, the aim untouched: a
    break aimed into the yellow is a foul in Danish as soon as Danish is
    spoken, and no break at all in the sandbox (the words under the map
    stayed as they were until the aim moved: English under Danish, a
    game's foul over the sandbox's balls). Each change is made only once
    the shot aimed has come whole, the runs off to either side as well:
    made while those were still on their way, their coming worded the
    caption anew by itself, whether or not the change asked for it."""
    window = self.openWindow()
    view, bar, side = window.view, window.toolBar, window.unfoldedMap
    self.assertTrue(self.waitUntil(
      lambda: view.cameraHeading() is not None, 3000))
    window.skipLag('white')
    white, yellow, _ = view.balls
    view.faceCamera(yellow.x - white.x, yellow.y - white.y)
    self.click(bar.mapButton)
    foul = 'Foul: the break must hit the red first (2.2.03)'
    self.assertTrue(self.waitUntil(lambda: side.caption() == foul, 20000))
    self.assertTrue(self.waitUntil(lambda: len(side.runs()) == 3, 20000))
    key = side.shotKey()
    window.setLanguage('da')
    self.assertTrue(self.waitUntil(
      lambda: '(2.2.03)' in side.caption() and side.caption() != foul,
      20000))
    self.assertTrue(self.waitUntil(lambda: len(side.runs()) == 3, 20000))
    self.assertEqual(side.shotKey(), key)
    self.assertEqual(side.caption(), window._previewWords(
      window.__preview_recordings__[0], side.aim))
    window.setLanguage('en')
    self.assertTrue(self.waitUntil(lambda: side.caption() == foul, 20000))
    self.assertTrue(self.waitUntil(lambda: len(side.runs()) == 3, 20000))
    self.click(bar.sandboxButton)
    self.assertEqual(window.mode(), 'sandbox')
    self.assertTrue(self.waitUntil(
      lambda: side.engineWay() is not None and side.caption() != foul,
      20000))
    self.assertEqual(side.shotKey(), key)
    self.assertNotIn('(2.2.03)', side.caption())
    self.assertEqual(side.caption(), window._previewWords(
      window.__preview_recordings__[0], side.aim))
    window.close()

  def run_status_lines(self) -> None:
    """The status reads as sentences in every language: how the match
    stands, a full stop, then who sets the lag's shot, or, in
    keglebillard, that red is in hand and how to place it (the setter
    came after a second colon, 'at once: White sets the shot.', the
    score of keglebillard read as the one setting it, '400: The marked
    white sets', and ran into 'Red in hand' with nothing between). The
    lag's status is the club board's line."""
    window = self.openWindow()
    window.frameTimer.stop()
    panel = window.panel
    for language in Phrasebook.languages():
      window.setLanguage(language)
      for kind in ('carom', 'kegler'):
        window.setKind(kind)
        for setter in ('white', 'yellow'):
          book = window.phrasebook()
          stands, status = window.match().said(book), panel.status
          self.assertEqual(window.match().phase, 'lag')
          self.assertTrue(status.startswith('%s. ' % stands),
                          (language, kind, status))
          rest = status[len(stands) + 2:]
          self.assertIn(book.ball(setter), rest, (language, kind))
          self.assertNotIn(':', rest, (language, kind, status))
          self.assertTrue(rest.endswith('.'), (language, kind, status))
          self.assertEqual(window.boards()[0]['line'], status)
          window.shoot(0.0, -1.0)
        self.assertTrue(window.playing)
        window.newGame()
      window.skipLag('white')
      match, book = window.match(), window.phrasebook()
      self.assertTrue(match.inHand)
      stands, status = match.said(book), panel.status
      self.assertTrue(status.startswith('%s. ' % stands),
                      (language, status))
      self.assertTrue(status.endswith('.'), (language, status))
      self.assertNotIn('{', status)
    window.close()

  def run_language_kept(self) -> None:
    """The menu 'Language' speaks the language chosen and keeps it for
    the next run: 'savedLanguage' says it, the settings, the test's own
    ('setUp'), hold it, and it alone is ticked; another chosen takes its
    place. A window opened bare still speaks English: the entry points
    ask 'savedLanguage'."""
    window = self.openWindow()
    self.assertFalse(QSettings(*SETTINGS).contains('language'))
    menu = window.mainMenuBar.actions()[-2].menu()
    self.assertEqual([action.text() for action in menu.actions()
                      if action.isChecked()], ['English'])
    for name, language, title in (('Dansk', 'da', '3-bande'),
                                  ('한국어', 'ko', '3쿠션'),
                                  ('English', 'en', 'Three-cushion')):
      self.actionOf(menu, name).trigger()
      self.assertEqual(window.language(), language)
      self.assertEqual(window.windowTitle(), title)
      self.assertEqual(QSettings(*SETTINGS).value('language'), language)
      self.assertEqual(savedLanguage(), language)
      self.assertEqual([action.text() for action in menu.actions()
                        if action.isChecked()], [name])
    self.actionOf(menu, 'Vlaams').trigger()
    self.assertEqual(savedLanguage(), 'nl-BE')
    self.assertEqual(window.windowTitle(), 'Driebanden')
    window.close()
    other = self.openWindow()
    self.assertEqual(other.language(), 'en')
    self.assertEqual(other.windowTitle(), 'Three-cushion')
    other.setLanguage(savedLanguage())
    self.assertEqual(other.language(), 'nl-BE')
    self.assertEqual(other.windowTitle(), 'Driebanden')
    other.close()

  def run_kegler_lag(self) -> None:
    """Keglebillard's lag is judged by keglebillard's own referee
    ('KegleReferee.lagCall'): its call cites DDBU's section 2, the
    nearest winning (2.1), played again (2.3) or a fault (2.4), never
    the FFB's article 2.1.02, which three-cushion's lag still cites;
    said again in another language, it is that referee's call there
    too."""
    window = self.openWindow()
    window.frameTimer.stop()
    panel = window.panel
    cited = {'carom': ('(2.1.02)',),
             'kegler': ('(2.1)', '(2.3)', '(2.4)')}
    words = ''
    for kind in ('carom', 'kegler'):
      window.setKind(kind)
      self.assertEqual(window.match().phase, 'lag')
      panel.picker.setHit(0.4, 0.0)
      panel.powerSlider.quantity = 1.6
      window.shoot(0.0, -1.0)
      panel.powerSlider.quantity = 1.5
      window.shoot(0.0, -1.0)
      self.settle(window)
      words = panel.callWords
      self.assertTrue(any(one in words for one in cited[kind]),
                      (kind, words))
    self.assertNotIn('2.1.02', words)
    recording = window.recording()
    touches, after = recording.touchesOf(), recording.last()
    for language in ('en', 'da'):
      window.setLanguage(language)
      referee = KegleReferee(window.kegleGame().table, window.phrasebook())
      self.assertEqual(panel.callWords,
                       referee.lagCall(touches, after)[1], language)
    self.assertNotEqual(panel.callWords, words)
    window.close()

  def keglerInPlay(self, window: BilliardsWindow, balls: tuple) -> None:
    """Has 'window' play a keglebillard game whose lag was skipped and
    in which white's player, having laid out, scored two with his first
    shot, a pin without a cushion: his series goes on, 'balls' lying at
    rest for his next shot."""
    window.setKind('kegler')
    window.skipLag('white')
    game = window.kegleGame()
    scored = KegleCall(2, False, '3.4', '1 pin: 2 points.', False, 1,
                       Streak(True, 0))
    window.__kegle_game__ = KegleGame(game.table,
                                      game.match.judged(scored))
    window.view.balls = balls
    window.refresh()

  def run_new_layout(self) -> None:
    """The right to a new layout is a choice of the player at the table
    of a keglebillard game (DDBU 7.3): while red rests frozen to a ball,
    the lag winner's two buttons show, worded 'New layout' and 'Play
    on', the status saying why and citing the paragraph, in every
    language; with the balls clear there is no such choice, and choosing
    all the same lays nothing anew (it laid the balls out). 'Play on'
    puts the choice away while the balls lie so, nothing else changed;
    lying otherwise, frozen again, it is back, and 'New layout' lays the
    whites on their spots, the pins up, red in hand for the same player,
    his series, its points and its streak going on. The sandbox gives no
    such right."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    kegle = KegleTable(view.table)
    apart = 2.0 * view.table.radius + 0.05
    _, head = kegle.spots()
    white, yellow = Ball('white', *head), Ball('yellow', 700.0, 600.0)
    clear = (white, yellow, Ball('red', 400.0, 900.0))
    frozen = (white, yellow, Ball('red', 700.0 + apart, 600.0))
    self.keglerInPlay(window, clear)
    match = window.match()
    self.assertEqual((match.phase, match.current, match.run),
                     ('play', 0, 2))
    self.assertFalse(match.inHand)
    self.assertEqual(window.layoutRight(), '')
    self.assertFalse(panel.breakButton.isVisibleTo(panel))
    window.chooseBreak(True)
    self.assertEqual(view.balls, clear)
    self.assertEqual(window.match(), match)
    view.balls = frozen
    window.refresh()
    self.assertEqual(window.layoutRight(), '7.3')
    self.assertTrue(panel.breakButton.isVisibleTo(panel))
    self.assertTrue(panel.passButton.isVisibleTo(panel))
    self.assertEqual((panel.breakButton.text, panel.passButton.text),
                     ('New layout', 'Play on'))
    for language in Phrasebook.languages():
      window.setLanguage(language)
      book = window.phrasebook()
      stands, status = window.match().said(book), panel.status
      self.assertEqual((panel.breakButton.text, panel.passButton.text),
                       (book.said('choose.anew'), book.said('choose.lie')),
                       language)
      self.assertTrue(status.startswith('%s. ' % stands),
                      (language, status))
      self.assertIn('(7.3)', status[len(stands):], language)
      self.assertTrue(status.endswith('.'), (language, status))
      self.assertNotIn('{', status)
    window.setLanguage('en')
    self.click(panel.passButton)
    self.assertEqual(window.layoutRight(), '')
    self.assertFalse(panel.breakButton.isVisibleTo(panel))
    self.assertEqual(panel.status, match.said(window.phrasebook()))
    self.assertEqual((view.balls, window.match()), (frozen, match))
    window.refresh()
    self.assertFalse(panel.breakButton.isVisibleTo(panel))
    view.balls = (Ball('white', 400.0 - apart, 900.0), yellow, clear[2])
    window.refresh()
    self.assertEqual(window.layoutRight(), '7.3')
    self.assertTrue(panel.breakButton.isVisibleTo(panel))
    self.click(panel.breakButton)
    after = window.match()
    self.assertEqual(
      (after.phase, after.current, after.run, after.scores, after.streak),
      (match.phase, match.current, match.run, match.scores, match.streak))
    self.assertTrue(after.layout and after.inHand)
    self.assertEqual(view.balls, kegle.opening())
    self.assertEqual([upOf(row) for row in view.__pin_rows__], [1.0] * 5)
    self.assertEqual(window.layoutRight(), '')
    self.assertFalse(panel.breakButton.isVisibleTo(panel))
    self.assertTrue(panel.redButton.isVisibleTo(panel))
    self.assertEqual((panel.breakButton.text, panel.passButton.text),
                     ('Lay out', 'Let the other lay out'))
    window.setMode('sandbox')
    view.balls = frozen
    window.refresh()
    self.assertEqual(window.layoutRight(), '')
    self.assertFalse(panel.breakButton.isVisibleTo(panel))
    window.close()

  def run_white_waiting(self) -> None:
    """In a keglebillard game a white gone into a pocket while red lies
    on its spot waits there, off the table (DDBU 9.2), and the window
    plays round it: it shows sunk in its hole; it is not looked from, a
    look chosen while it lay on the table going back to red, so that the
    camera stays at the table and nothing is marked against it (the
    camera went 20 m off); the player may ask for a new layout (9.1),
    or play on without a word: red rolled softly off the spot, a
    third of a metre down the table, touching nothing, the choice goes
    while the shot is shown, the counter counts, and once all rest the
    white is back on its spot, the pins up, no choice left."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel = window.view, window.panel
    kegle = KegleTable(view.table)
    radius = view.table.radius
    _, head = kegle.spots()
    yellow = Ball('yellow', 700.0, 600.0)
    red = Ball('red', head[0] + 20.0, head[1] - 15.0)
    self.keglerInPlay(window, (Ball('white', *head), yellow,
                               Ball('red', 400.0, 900.0)))
    panel.chooseLook('white')
    self.assertEqual(panel.lookName, 'white')
    view.balls = (Ball('white', *kegle.parkedAt(4)), yellow, red)
    window.mark(0.0, -1.0)
    self.assertIsNone(window.markPlace())
    window.refresh()
    atRed = view.scenePlace(red.x, red.y, radius)
    self.assertEqual(panel.lookName, 'red')
    self.assertEqual(view.sceneValue('cameraFocus'), atRed)
    self.assertEqual(
      view.sceneValue('whitePlace'),
      view.scenePlace(*kegle.holes()[4], radius - view.__sunk_depth__))
    panel.chooseLook('white')
    self.assertEqual(panel.lookName, 'red')
    self.assertFalse(panel.marking())
    self.assertEqual(view.sceneValue('cameraFocus'), atRed)
    window.markAlongCamera()
    self.assertIsNone(window.markPlace())
    self.assertEqual(window.layoutRight(), '9.1')
    self.assertTrue(panel.breakButton.isVisibleTo(panel))
    self.assertEqual((panel.breakButton.text, panel.passButton.text),
                     ('New layout', 'Play on'))
    self.assertIn('(9.1)', panel.status)
    self.assertEqual(window.boards()[0]['names'],
                     list(window.match().names))
    panel.powerSlider.quantity = 0.3
    window.shoot(0.3, -1.0)
    self.assertTrue(window.playing)
    self.assertEqual(window.layoutRight(), '')
    self.assertFalse(panel.breakButton.isVisibleTo(panel))
    self.assertTrue(self.waitUntil(lambda: window.recording().over, 60000))
    window.advance(0.5)
    self.assertIn('Pins down', view.sceneValue('counterText'))
    window.finish()
    self.assertFalse(window.playing)
    named = {ball.name: ball for ball in view.balls}
    self.assertGreater(math.hypot(named['red'].x - head[0],
                                  named['red'].y - head[1]), 100.0)
    self.assertEqual((named['white'].x, named['white'].y), head)
    self.assertEqual([upOf(row) for row in view.__pin_rows__], [1.0] * 5)
    self.assertEqual(window.layoutRight(), '')
    self.assertFalse(panel.breakButton.isVisibleTo(panel))
    window.close()

  def run_white_waiting_sandbox(self) -> None:
    """In keglebillard's sandbox, too, a white may wait in its pocket,
    red on its spot: red dragged off the spot ('Move balls'), the white
    is back on it (no drag reaches a ball in a pocket: it stayed there
    until a shot); and made the cue ball while it waits, it is not
    struck: the camera turns round the hole it shows in, no aim shown,
    a stroke refused, no shot of it previewed for a map."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, panel, bar = window.view, window.panel, window.toolBar
    self.assertTrue(self.waitUntil(
      lambda: view.cameraHeading() is not None, 3000))
    window.showKegler()
    kegle = KegleTable(view.table)
    radius = view.table.radius
    _, head = kegle.spots()
    red = Ball('red', head[0] + 20.0, head[1] - 15.0)
    waiting = (Ball('white', *kegle.parkedAt(4)),
               Ball('yellow', 700.0, 600.0), red)
    view.balls = waiting
    window.refresh()
    self.assertEqual(window.layoutRight(), '')
    self.assertFalse(panel.breakButton.isVisibleTo(panel))
    self.click(bar.moveButton)
    window.grab(red.x, red.y)
    window.drag(300.0, 300.0)
    window.letGo()
    named = {ball.name: ball for ball in view.balls}
    self.assertEqual((named['red'].x, named['red'].y), (300.0, 300.0))
    self.assertEqual((named['white'].x, named['white'].y), head)
    self.click(bar.moveButton)
    self.assertFalse(window.moving)
    view.balls = waiting
    panel.chooseCue('white')
    self.assertEqual((panel.cueName, panel.lookName), ('white', 'white'))
    self.assertTrue(window.resting())
    self.assertEqual(view.sceneValue('cameraFocus'),
                     view.scenePlace(*kegle.holes()[4], radius))
    self.assertFalse(view.sceneValue('aiming'))
    window.pullPressed(100.0, 100.0)
    self.assertIsNone(window.__pull_press__)
    window.shoot(0.0, -1.0)
    self.assertFalse(window.playing)
    self.assertEqual(view.balls, waiting)
    window.toggleUnfolded()
    window.tick()
    self.assertIsNone(window.unfoldedMap.aim)
    self.assertIsNone(window.__preview_key__)
    window.close()

  def run_ball_in_a_mouth(self) -> None:
    """A keglebillard ball come to rest in a corner pocket's mouth,
    where the cushions are cut away and three-cushion's table would
    have it pressed into them, rests: it is struck and plays; a ball
    truly pressed into a cushion does not rest."""
    window = self.openWindow()
    window.frameTimer.stop()
    view = window.view
    window.showKegler()
    kegle = KegleTable(view.table)
    white, yellow, _ = kegle.opening()
    mouth = (white, yellow, Ball('red', 24.783, 24.783))
    self.assertTrue(window.motion.inContact(mouth))
    self.assertEqual(kegle.pocketOf(mouth[2]), -1)
    view.balls = mouth
    window.refresh()
    self.assertTrue(window.resting())
    window.panel.powerSlider.quantity = 1.0
    window.shoot(2.0 / math.sqrt(5.0), 1.0 / math.sqrt(5.0))
    self.assertTrue(window.playing)
    window.finish()
    self.assertTrue(window.resting())
    red = {ball.name: ball for ball in view.balls}['red']
    self.assertGreater(math.hypot(red.x - 24.783, red.y - 24.783), 100.0)
    view.balls = (white, yellow, Ball('red', 20.0, 400.0))
    self.assertFalse(window.resting())
    window.close()

  def run_corner_strokes(self) -> None:
    """The cue ball dragged into a corner as far as a drag takes it,
    flush to both cushions, and stroked the way the camera faces as the
    balls are laid, along the one cushion into the other, softly and
    firmly: the shot is over in good time, the balls at rest (struck
    softly so, the ball once rode the cushion it lay flush to, nothing
    slowing it, until the engine cut the shot at its limit a minute
    on)."""
    window = self.openWindow()
    window.frameTimer.stop()
    view, bar = window.view, window.toolBar
    window.setMode('sandbox')
    recorder = Recorder(window.motion)
    reach = window.motion.reach()
    for back in (86.0, 200.0):
      window.newGame()
      self.click(bar.moveButton)
      self.assertTrue(window.moving)
      white = {ball.name: ball for ball in view.balls}['white']
      window.grab(white.x, white.y)
      window.drag(-50.0, -50.0)
      window.letGo()
      self.click(bar.moveButton)
      self.assertFalse(window.moving)
      white = {ball.name: ball for ball in view.balls}['white']
      self.assertEqual((white.x, white.y), (reach, reach))
      window.pullPressed(400.0, 300.0)
      window.pullMoved(400.0, 300.0 + back)
      window.pullReleased()
      self.assertTrue(window.playing, back)
      window.finish()
      self.assertFalse(window.playing, back)
      recording = window.recording()
      self.assertTrue(recording.over, back)
      self.assertLess(recording.known(), 30.0, back)
      self.assertTrue(recorder.resting(recording.last()), back)
      self.assertTrue(window.resting(), back)
    window.close()
