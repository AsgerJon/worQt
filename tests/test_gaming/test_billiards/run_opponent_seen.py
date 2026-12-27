"""
RunOpponentSeen covers the computer's turn as the player sees it (the
user: "it should force the user away from the table a bit and then show
an 3d model of an opponent take a shot"): the player's eye draws back
from the table by itself and comes home once the turn is his again, his
aim locked all the while; the opponent comes, thinks, bends and strokes,
and the ball sets off as his tip meets it; quicker while 'Fast' is held;
what comes in the middle of it, a new game, another opponent, the table
left; the view from above, kept; keglebillard's red, in his hand and put
down; the lag; and out of the player's way when the table is the
player's. Seen too: a ball going to the floor.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import time

from worQt.gaming.billiards import STILL, Ball, Skill
from worQt.gaming.billiards.gui import BilliardsWindow

from . import BilliardsWidgetTest

FRAME = 0.02  # s a frame of these tests lasts
WORKED = 240000  # ms a worker may take, its kernels compiled first


class RunOpponentSeen(BilliardsWidgetTest):
  """Tests for the opponent seen at the table, 'OpponentPresence' in
  'BilliardsWindow'."""

  __opened_windows__: tuple = ()

  @classmethod
  def getTimeout(cls) -> float:
    """Its workers may have to compile first."""
    return 600.0

  def tearDown(self) -> None:
    """Closes the windows, their workers with them."""
    for window in self.__opened_windows__:
      window.close()
    self.__opened_windows__ = ()
    super().tearDown()

  def openWindow(self, kind: str = 'carom') -> BilliardsWindow:
    """The window at a game against the computer, which never thinks for
    itself here: 'answered' tells it its stroke; the frames run by
    hand."""
    window = BilliardsWindow()
    self.__opened_windows__ = (*self.__opened_windows__, window)
    self.showLive(window)
    self.assertTrue(self.waitUntil(lambda: window.view.loaded, 20000))
    window.frameTimer.stop()
    window.__computer_skill__ = Skill('quick', 0.1, 0.02, 0.02, 60, 12)
    window._readyOpponent = lambda: None
    window._computerAsks = lambda balls: None
    window.setOpponent('club')
    window.setKind(kind)
    window.setMode('game')
    window.newGame()
    return window

  def frames(self, window: BilliardsWindow, seconds: float) -> None:
    """Runs the window's frames for so many seconds of the game."""
    for _ in range(round(seconds / FRAME)):
      self.frame(window)

  def frame(self, window: BilliardsWindow) -> None:
    """One frame, 'FRAME' long; a shot under way, or one of his asked for
    beforehand, first let come from its worker, which has no such short
    turns to keep up with."""
    foretold = window.__foretold__
    if foretold is not None and not foretold[1]:
      def come() -> bool:
        """Whether all of it is there."""
        foretold[1].extend(window.worker.received())
        return any(stretch.over for stretch in foretold[1])
      self.assertTrue(self.waitUntil(come, WORKED))
    if window.playing and window.__play_kind__ == 'shot':
      self.assertTrue(self.waitUntil(lambda: window._received().over,
                                     WORKED))
    window.__frame_clock__ = time.monotonic() - FRAME
    window.tick()

  def answered(self, window: BilliardsWindow, aim: tuple, speed: float,
               place: tuple = None) -> None:
    """Has the computer come to its stroke, along 'aim' at 'speed'
    mm/s."""
    long = math.hypot(*aim)
    answer = {'aim': (aim[0] / long, aim[1] / long), 'speed': speed,
              'top': 0.2, 'side': 0.1}
    if place is not None:
      answer['place'] = place
    window.__computer_answer__ = window._nextLie(), answer, None

  def share(self, window: BilliardsWindow) -> float:
    """How much of the way back from the table the scene's eye is."""
    return window.view.sceneValue('watchShare')

  def struck(self, window: BilliardsWindow, seconds: float) -> list:
    """Runs the frames until the computer's ball is off, 'seconds' at the
    most, and returns what each frame showed: the share, the aim locked,
    his phase."""
    seen = []
    for _ in range(round(seconds / FRAME)):
      self.frame(window)
      seen.append((self.share(window), window.aimLocked(),
                   window.opponentPhase()))
      if window.playing:
        return seen
    self.fail('not struck in %.0f s: %s' % (seconds,
                                            window.opponentPhase()))

  def run_turn_seen(self) -> None:
    """His turn, from the player's eye to and fro: drawn back smoothly
    within a second and a half, he thinks at the table till he knows
    his stroke, walks, bends, feathers; all the while the aim is locked
    and no aim drawn; the tip meets the ball in the frame that has it
    set off, the ball as far on as the tip; and once the balls lie and
    the turn is the player's the eye comes home, and the view is the
    table's own again, no hair off."""
    window = self.openWindow()
    view, presence = window.view, window._presence()
    window.skipLag('yellow')
    self.assertTrue(window.computerDue())
    self.assertEqual(self.share(window), 0.0)
    self.frames(window, 1.5)
    self.assertEqual(self.share(window), 1.0)
    self.assertTrue(view.sceneValue('watching'))
    self.assertFalse(view.sceneValue('aiming'))
    self.assertEqual(window.opponentPhase(), 'thinking')
    self.assertEqual(view.sceneValue('opponentSolid'), 1.0)
    self.assertIsNotNone(view.sceneValue('opponentBody'))
    white = view.balls[0]
    red = next(ball for ball in view.balls if ball.name == 'red')
    aim = red.x - white.x + 20.0, red.y - white.y
    self.answered(window, aim, 2400.0)
    seen = self.struck(window, 9.0)
    phases = [phase for *_, phase in seen]
    for phase in ('walking', 'bending', 'feathering', 'drawing'):
      self.assertIn(phase, phases)
    self.assertTrue(all(share == 1.0 for share, *_ in seen))
    self.assertTrue(all(locked for _, locked, _ in seen[:-1]))
    #  The frame in which the tip met the ball: how far on each is.
    adversary = presence.adversary
    since = adversary.clock - adversary.struckAt
    self.assertTrue(0.0 <= since <= FRAME, since)
    self.assertAlmostEqual(window.__play_time__, since, 3)
    tip = adversary.joints()['tip']
    place = view.scenePlace(white.x, white.y, view.table.radius)
    apart = math.dist(tip, (place.x(), place.y(), place.z()))
    self.assertLess(apart, 31.5 + 2400.0 * FRAME)
    #  No drawn hand behind the ball he struck with his own.
    self.assertEqual(view.sceneValue('hands').toVariant()
                     if hasattr(view.sceneValue('hands'), 'toVariant')
                     else view.sceneValue('hands'), [])
    self.assertFalse(window.aimLocked())
    window.finish()
    self.frames(window, 0.1)
    if window.computerDue():  # it scored: he goes on, watched still
      self.assertEqual(self.share(window), 1.0)
      window.__window_match__ = window.match()._replace(current=0)
      window.refresh()
    self.frames(window, 3.0)
    self.assertEqual(self.share(window), 0.0)
    self.assertFalse(view.sceneValue('watching'))
    self.assertTrue(view.sceneValue('aiming'))
    self.assertFalse(window.aimLocked())
    self.assertFalse(window.panel.fastButton.isEnabled())
    self.assertIn(window.opponentPhase(), ('watching', 'leaving'))

  def run_eye_glides(self) -> None:
    """On its way back and home the eye never jumps: frame by frame, the
    share of the way changes by little."""
    window = self.openWindow()
    window.skipLag('yellow')
    shares = []
    for _ in range(80):
      self.frame(window)
      shares.append(self.share(window))
    window.skipLag('white') if window.match().phase == 'lag' else None
    window.__window_match__ = window.match()._replace(current=0)
    window.refresh()
    for _ in range(80):
      self.frame(window)
      shares.append(self.share(window))
    self.assertEqual((max(shares), shares[-1]), (1.0, 0.0))
    self.assertTrue(all(abs(b - a) < 0.06 for a, b
                        in zip(shares, shares[1:])))

  def run_hurried(self) -> None:
    """While 'Fast' is held on his turn he goes three times as fast; let
    go, as a person does."""
    window = self.openWindow()
    window.skipLag('yellow')
    self.frames(window, 0.2)
    button = window.panel.fastButton
    self.assertTrue(button.isEnabled())
    adversary = window._presence().adversary
    before = adversary.clock
    self.frames(window, 0.4)
    self.assertAlmostEqual(adversary.clock - before, 0.4, delta=0.03)
    button.pressed = True
    before = adversary.clock
    self.frames(window, 0.4)
    self.assertAlmostEqual(adversary.clock - before, 1.2, delta=0.09)
    button.pressed = False

  def run_interrupted(self) -> None:
    """In the middle of his way to the ball: a new game has him leave,
    and come again as his turn does; another opponent, the same; nobody
    in his place, he is gone for good and the eye home; and the table
    left for the room, he is gone at once and the room is the walker's,
    and there again as the game is sat down to."""
    window = self.openWindow()
    view, presence = window.view, window._presence()

    def walking() -> None:
      """Has him on his way to a stroke."""
      window.skipLag('yellow')
      self.frames(window, 1.4)
      self.answered(window, (0.2, -1.0), 2000.0)
      self.frames(window, 0.4)
      self.assertTrue(presence.told)
      self.assertEqual(view.sceneValue('opponentSolid'), 1.0)

    walking()
    window.newGame()
    self.assertFalse(presence.told)
    self.assertFalse(window.computerDue())
    self.frames(window, 1.5)
    self.assertEqual(self.share(window), 0.0)
    self.assertEqual(window.opponentPhase(), 'away')
    self.assertEqual(view.sceneValue('opponentSolid'), 0.0)
    walking()
    window.setOpponent('master')
    self.assertFalse(presence.told)
    self.assertTrue(window.computerDue())
    self.frames(window, 1.6)
    self.assertEqual(self.share(window), 1.0)
    self.assertEqual(window.opponentPhase(), 'thinking')
    window.setOpponent('')
    self.frames(window, 1.5)
    self.assertEqual((window.opponentPhase(), self.share(window)),
                     ('away', 0.0))
    window.setOpponent('club')
    window.newGame()
    walking()
    window.enterRoom()
    self.frame(window)
    self.assertEqual(window.opponentPhase(), 'away')
    self.assertEqual(self.share(window), 0.0)
    self.assertFalse(view.sceneValue('watching'))
    self.assertEqual(view.sceneValue('opponentSolid'), 0.0)
    window.sitDown('kegler', 'game')
    window.skipLag('yellow')
    self.frames(window, 1.6)
    self.assertEqual(presence.kind, 'kegler')
    self.assertEqual(self.share(window), 1.0)
    #  The other table under him: he does not go on at a place that is
    #  another's now.
    window.setKind('carom')
    self.frame(window)
    self.assertEqual(self.share(window), 0.0)
    self.assertEqual(window.opponentPhase(), 'away')

  def run_from_above(self) -> None:
    """Looking from above, the player goes on looking from above, the
    opponent on the scene; the corner view shows him too."""
    window = self.openWindow()
    view = window.view
    window.toggleOverhead()
    window.skipLag('yellow')
    self.frames(window, 1.5)
    self.assertTrue(window.overhead)
    self.assertTrue(view.sceneValue('overhead'))
    self.assertFalse(view.sceneValue('watching'))
    self.assertEqual(view.sceneValue('opponentSolid'), 1.0)
    self.answered(window, (0.2, -1.0), 2000.0)
    self.struck(window, 9.0)
    self.assertTrue(window.overhead)
    window.finish()
    self.frames(window, 0.5)
    self.assertTrue(window.overhead)
    window.toggleOverhead()

  def run_red_in_hand(self) -> None:
    """Keglebillard, red in hand: gone from the table while he thinks, in
    his open hand as he walks, on the cloth where he chose before his
    stick feathers, struck from there."""
    window = self.openWindow('kegler')
    view, presence = window.view, window._presence()
    window.skipLag('yellow')
    self.assertTrue(window.match().inHand)
    self.frames(window, 1.5)
    self.assertLess(view.sceneValue('redPlace').y(), -1000.0)
    place = (600.0, 2380.0)
    self.answered(window, (0.1, -1.0), 2000.0, place)
    lies = view.scenePlace(*place, view.table.radius)
    inHand = 0
    for _ in range(450):
      self.frame(window)
      if window.playing:
        break
      red, left = view.sceneValue('redPlace'), presence.strikesIn()
      if 2.2 < left < 100.0:
        joints = presence.adversary.joints()
        hands = [math.dist((red.x(), red.y(), red.z()), joints[name])
                 for name in ('leftHand', 'rightHand')]
        self.assertLess(min(hands), 110.0)
        inHand += 1
      elif left < 1.6:
        self.assertLess(red.distanceToPoint(lies), 0.01)
    self.assertTrue(window.playing)
    self.assertGreater(inHand, 10)
    red = {ball.name: ball for ball in window.recording().ballsAt(0.0)}[
      'red']
    self.assertAlmostEqual(red.x, place[0], 3)
    self.assertAlmostEqual(red.y, place[1], 3)

  def run_lag_seen(self) -> None:
    """At the lag, white's shot set, he is seen to strike yellow; both
    balls set off as his tip meets it, and only white has a drawn
    hand."""
    window = self.openWindow()
    window.shoot(0.0, -1.0)
    self.assertFalse(window.playing)
    self.assertTrue(window.computerDue())
    self.frames(window, 1.5)
    self.assertEqual(self.share(window), 1.0)
    self.answered(window, (0.0, -1.0), 2600.0)
    self.struck(window, 9.0)
    moving = {ball.name for ball in window.recording().ballsAt(0.0)
              if math.hypot(ball.vx, ball.vy) > 0.0}
    self.assertEqual(moving, {'white', 'yellow'})
    _, _, hands = window._trailsOf(window.recording(), 0.1)
    self.assertEqual(len(hands), 1)

  def run_early_on_his_way(self) -> None:
    """While a ball the computer does not play rolls on he is there and
    thinking already, and told his stroke he is not at the ball before
    all rest: his hand is off the cloth, the tip not at the ball."""
    window = self.openWindow()
    presence, table = window._presence(), window.view.table
    window.__window_match__ = window.match()._replace(phase='play',
                                                      current=0)
    window.view.balls = (Ball('white', 350.0, 2200.0),
                         Ball('yellow', 900.0, 900.0),
                         Ball('red', 500.0, 1500.0))
    window.refresh()
    window.panel.powerSlider.quantity = 2.2
    window.shoot(0.08, -1.0)
    self.assertTrue(window.playing)
    while not window.computerDue():
      self.frame(window)
    self.assertTrue(window.playing)
    self.frame(window)
    self.assertEqual(window.opponentPhase(), 'thinking')
    self.answered(window, (0.4, 1.0), 2400.0)
    rolled = 0
    while window.playing:
      self.frame(window)
      if presence.told and window.playing:
        rolled += 1
        joints = presence.adversary.joints()
        self.assertGreater(presence.strikesIn(), 1.5)
        x, y, z = joints['tip']
        white = window.view.scenePlace(350.0, 2200.0, table.radius)
        self.assertGreater(math.dist((x, y, z), (white.x(), white.y(),
                                                 white.z())), 40.0)
    self.assertGreater(rolled, 5)
    self.struck(window, 9.0)

  def run_out_of_the_way(self) -> None:
    """On the player's turn he is seen only out of the way: wherever the
    player turns to, no one stands before his eye or between it and the
    table."""
    window = self.openWindow()
    view, presence = window.view, window._presence()
    window.skipLag('yellow')
    self.frames(window, 1.4)
    window.__window_match__ = window.match()._replace(current=0)
    window.refresh()
    self.frames(window, 2.0)
    self.assertEqual(self.share(window), 0.0)
    solids = set()
    for turn in range(24):
      window.turnAim(15.0, 0.0)
      self.frames(window, 0.4)
      solid = view.sceneValue('opponentSolid')
      solids.add(solid)
      him = presence.adversary.joints()['pelvis']
      eye = view.sceneValue('cameraPlace')
      if math.hypot(him[0] - eye.x(), him[2] - eye.z()) < 990.0:
        self.assertEqual(solid, 0.0)
    self.assertIn(1.0, solids)

  def run_fall_watched(self) -> None:
    """A ball sent over the rail has the player step back to see it fall,
    with an opponent or none: the eye is away from the table while it
    lies on the floor, and home once it is put back."""
    window = self.openWindow()
    window.setOpponent('')
    window.setMode('sandbox')
    window.setPhysics('stepped')

    def ready() -> bool:
      window.tick()
      return window.__physics_ready__

    self.assertTrue(self.waitUntil(ready, WORKED))
    white, *others = window.view.balls
    gone = Ball('white', 200.0, 1400.0, STILL, -3600.0, 0.0, 0.0, 0.0, 0.0,
                False, 60.0, 900.0)
    struck = window._struckBalls
    window._struckBalls = lambda setting: (gone, *others)
    window.panel.powerSlider.quantity = 3.0
    window.strikeAt(3.0)
    window._struckBalls = struck
    self.assertTrue(window.playing)
    self.frames(window, 0.8)
    self.assertTrue(window.playing)
    self.assertEqual(self.share(window), 1.0)
    ball = window.view.sceneValue('whitePlace')
    eye = window.view.sceneValue('cameraPlace')
    self.assertLess(ball.y(), 0.0)
    self.assertGreater(math.hypot(ball.x() - eye.x(), ball.z() - eye.z()),
                       500.0)
    window.finish()
    self.frames(window, 1.5)
    self.assertEqual(self.share(window), 0.0)
