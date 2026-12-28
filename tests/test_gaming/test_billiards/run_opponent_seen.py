"""
RunOpponentSeen covers the computer's turn as the player sees it (the
user: "it should force the user away from the table a bit and then show
an 3d model of an opponent take a shot"): the player's eye draws back
from the table by itself and comes home once the turn is his again, his
aim locked all the while; the opponent comes, thinks, bends and strokes,
and the ball sets off as his tip meets it; quicker while 'Fast' is held;
what comes in the middle of it, a new game, another opponent, the table
left, a replay asked for; the view from above, kept; keglebillard's red, in
his hand and put down; the lag, for which he comes up beside the table
while the player still aims; the same lie begun anew as he has just struck;
and out of the player's way when the table is the player's. Seen too: a
ball going to the floor, and after it the opponent again.

And in his chair by the wall (the user: "when it's not his turn, he should
sit in a chair"): there from the start of a game, at either table; up as
his turn comes and down in it again after his run, whatever he is at as
either comes, with no jump; an empty chair where nobody plays the second
seat; out of the player's way, he and the chair as one; and in the room,
where he is not, the chairs solid, the walker kept out of them.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import time

from PySide6.QtCore import Q_ARG, Q_RETURN_ARG, QMetaObject, Qt
from PySide6.QtGui import QVector3D

from worQt.gaming.billiards import STILL, Ball, Room, Skill
from worQt.gaming.billiards._person._onlooker import steppedBack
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
    within a second and a half, he up from his chair by then, he thinks
    till he knows his stroke, walks, bends, feathers; all the while the
    aim is locked and no aim drawn; the tip meets the ball in the frame
    that has it set off, the ball as far on as the tip; and once the balls
    lie and the turn is the player's the eye comes home, the view is the
    table's own again, no hair off, and he goes back to his chair and
    sits down in it."""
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
    self.assertEqual(window.opponentPhase(), 'returning')
    self.sitsAgain(window)

  def sitsAgain(self, window: BilliardsWindow) -> list:
    """Runs the frames until he sits in his chair, twenty seconds at the
    most, and returns his words on the way there: walking there and
    sitting down, in that order."""
    words = []
    for _ in range(round(20.0 / FRAME)):
      phase = window.opponentPhase()
      if not words or words[-1] != phase:
        words.append(phase)
      if phase == 'seated':
        break
      self.stepped(window, FRAME)
    self.assertEqual(words[-2:], ['sitting down', 'seated'])
    return words

  def assertStill(self, before: dict, after: dict,
                  seconds: float = FRAME) -> None:
    """No joint of him goes further in a frame, so many 'seconds' of his
    long, than one that walks, no hand than one that takes hold of a
    stick."""
    for name, fast in (('pelvis', 3000.0), ('neck', 3000.0),
                       ('head', 3000.0), ('leftAnkle', 6500.0),
                       ('rightAnkle', 6500.0), ('leftHand', 7000.0),
                       ('rightHand', 7000.0)):
      gone = math.dist(before[name], after[name])
      self.assertLess(gone, fast * max(seconds, FRAME), name)

  def handedOver(self, window: BilliardsWindow, current: int) -> None:
    """Has the game be the first player's to go on, nought, or his,
    one."""
    if window.isKegler():
      game = window.kegleGame()
      window.__kegle_game__ = game._replace(match=game.match._replace(
        phase='play', current=current, inHand=False, layout=False))
    else:
      window.__window_match__ = window.match()._replace(phase='play',
                                                        current=current)
    window.refresh()

  def run_seated_from_the_start(self) -> None:
    """At either table he sits in his chair from the first frame of a game
    on, before anybody has struck, solid and drawn; he follows the balls
    and stays there as the player looks about; the eye is the player's
    own."""
    for kind in ('carom', 'kegler'):
      window = self.openWindow(kind)
      view, presence = window.view, window._presence()
      self.frame(window)
      self.assertEqual(window.opponentPhase(), 'seated')
      self.assertEqual(presence.kind, kind)
      self.frames(window, 0.6)
      self.assertEqual(view.sceneValue('opponentSolid'), 1.0)
      self.assertEqual(view.sceneValue('chairSolid'), 1.0)
      chair = presence.adversary.geometry.chair
      hips = presence.adversary.joints()['pelvis']
      self.assertLess(math.dist((hips[0], hips[2]), (chair.x, chair.z)),
                      200.0)
      for _ in range(12):
        view.turnCamera(30.0, 0.0)
        self.frames(window, 0.1)
        self.assertEqual(window.opponentPhase(), 'seated')
      self.assertIsNotNone(view.sceneValue('opponentBody'))
      self.assertEqual(self.share(window), 0.0)
      self.assertFalse(window.aimLocked())
      window.close()

  def run_up_and_down_again(self) -> None:
    """His turn may come while he is seated, on his way to the chair or
    sitting down in it, and be over while he gets up or thinks: he goes on
    from where he is, no joint jumping, and sits again in the end."""
    for kind in ('carom', 'kegler'):
      window = self.openWindow(kind)
      window.skipLag('white')
      self.handedOver(window, 0)
      self.frames(window, 0.4)
      adversary = window._presence().adversary
      self.assertEqual(window.opponentPhase(), 'seated')

      def waits(*phases) -> None:
        """Runs the frames until he is at one of 'phases'."""
        for _ in range(round(20.0 / FRAME)):
          if window.opponentPhase() in phases:
            return
          self.stepped(window, FRAME)
        self.fail('never %s' % (phases,))

      for since, till in (('seated', 'getting up'), ('getting up', 'seated'),
                          ('seated', 'thinking'), ('thinking', 'returning'),
                          ('returning', 'thinking'),
                          ('thinking', 'sitting down'),
                          ('sitting down', 'thinking')):
        self.assertEqual(window.opponentPhase(), since)
        his = till in ('getting up', 'thinking')
        self.handedOver(window, 1 if his else 0)
        waits(till)
        self.frames(window, 0.3)
        waits(till)
      self.handedOver(window, 0)
      self.sitsAgain(window)
      self.assertIs(window._presence().adversary, adversary)
      window.close()

  def run_new_game_at_any_moment(self) -> None:
    """A new game while he thinks, walks, bends, feathers or has just
    struck: he plays no stroke of the game before, does not vanish or
    jump, and comes up beside the table for the lag; that over, he goes to
    his chair and sits. 'Mulligan', which a game has not, changes nothing
    of what he is at."""
    for word in ('thinking', 'walking', 'bending', 'feathering', 'following',
                 'returning'):
      window = self.openWindow()
      presence = window._presence()
      window.skipLag('yellow')
      if word != 'thinking':
        self.frames(window, 0.4)
        self.answered(window, (0.2, -1.0), 2000.0)
      for _ in range(round(15.0 / FRAME)):
        if window.opponentPhase() == word:
          break
        self.frame(window)
        if word == 'returning' and window.playing:
          window.finish()
          self.handedOver(window, 0)
      self.assertEqual(window.opponentPhase(), word)
      told = presence.told
      window.mulligan()
      self.assertEqual((window.opponentPhase(), presence.told), (word, told))
      window.newGame()
      self.assertFalse(presence.told)
      adversary = presence.adversary
      self.stepped(window, 9.0)
      self.assertEqual(window.opponentPhase(), 'thinking')
      self.assertBeside(adversary)
      self.assertFalse(window.playing)
      self.assertEqual(window.match().phase, 'lag')
      self.assertEqual(self.share(window), 0.0)
      window.skipLag('white')
      self.handedOver(window, 0)
      self.sitsAgain(window)
      self.assertIs(presence.adversary, adversary)
      window.close()

  def stepped(self, window: BilliardsWindow, seconds: float) -> None:
    """Runs the frames of so many seconds, no joint of him jumping."""
    adversary = window._presence().adversary
    for _ in range(round(seconds / FRAME)):
      before, clock = adversary.joints(), adversary.clock
      self.frame(window)
      self.assertStill(before, adversary.joints(),
                       adversary.clock - clock)

  def assertBeside(self, adversary: object) -> None:
    """He stands beside the long rail on his chair's side."""
    x, _, z = adversary.joints()['pelvis']
    geometry = adversary.geometry
    self.assertAlmostEqual(geometry.outOf(x, z), 330.0, delta=80.0)
    self.assertGreater(x * geometry.chair.x, 0.0)
    self.assertLess(abs(z), geometry.outerZ)

  def run_nobody_in_the_chair(self) -> None:
    """Nobody chosen for the second seat, or the sandbox, he fades out of
    his chair and the chair stays; chosen in the middle of a game he fades
    in seated, and is up at once if the turn is the second player's."""
    window = self.openWindow()
    view = window.view
    self.frames(window, 0.6)

    def gone() -> None:
      """He is out of his chair, gradually; it stands there."""
      self.frame(window)
      self.assertTrue(0.0 < view.sceneValue('opponentSolid') < 1.0)
      self.frames(window, 0.6)
      self.assertEqual((window.opponentPhase(),
                        view.sceneValue('opponentSolid'),
                        view.sceneValue('chairSolid')), ('away', 0.0, 1.0))

    window.setOpponent('')
    gone()
    window.setOpponent('master')
    self.frame(window)
    self.assertEqual(window.opponentPhase(), 'seated')
    self.assertTrue(0.0 < view.sceneValue('opponentSolid') < 1.0)
    self.frames(window, 0.6)
    self.assertEqual(view.sceneValue('opponentSolid'), 1.0)
    window.setMode('sandbox')
    gone()
    window.setOpponent('')
    window.setMode('game')
    window.skipLag('yellow')
    self.frames(window, 0.3)
    self.assertEqual(window.opponentPhase(), 'away')
    window.setOpponent('club')
    self.frames(window, 0.1)
    self.assertEqual(window.opponentPhase(), 'getting up')

  def run_replays_and_falls(self) -> None:
    """While he sits, a shot shown again has him look on from his chair,
    his face after the ball without a jump; and a ball the player sends
    over the rail is watched to the floor, by him too, though he has had
    no turn yet."""
    window = self.openWindow()
    window._earlyAt = lambda recording: ('', math.inf)  # his turn is not it
    window.skipLag('white')
    self.handedOver(window, 0)
    self.frames(window, 0.4)
    window.panel.powerSlider.quantity = 2.4
    window.shoot(0.1, -1.0)
    adversary = window._presence().adversary

    def looks(seconds: float) -> float:
      """How far his face turns in so many seconds, degrees; never much in
      a frame."""
      ways = []
      for _ in range(round(seconds / FRAME)):
        self.frame(window)
        joints = adversary.joints()
        ways.append(tuple((a - b) / 95.0 for a, b
                          in zip(joints['eyes'], joints['head'])))
      turns = [math.degrees(2.0 * math.asin(min(0.5 * math.dist(a, b), 1.0)))
               for a, b in zip(ways, ways[1:])]
      self.assertLess(max(turns), 9.0)
      return sum(turns)

    self.assertGreater(looks(1.6), 5.0)
    window.finish()
    self.handedOver(window, 0)
    looks(0.6)
    window.replay()
    self.assertTrue(window.playing)
    self.assertGreater(looks(1.6), 5.0)
    self.assertEqual(window.opponentPhase(), 'seated')
    self.assertEqual(self.share(window), 0.0)
    window.finish()
    looks(0.6)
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
    window.strikeAt(3.0)
    window._struckBalls = struck
    self.assertTrue(window.playing)
    looks(0.8)
    self.assertEqual(self.share(window), 1.0)
    self.assertEqual(window.opponentPhase(), 'seated')

  def run_chairs_in_the_room(self) -> None:
    """In the room he is not there, the chairs are, solid at once though
    one was out of the way at the table, and the scene keeps the walker
    out of them, the tables and the walls where 'Room.kept' does. Sitting
    down at the other table he is in the chair there at once."""
    window = self.openWindow()
    view, presence, room = window.view, window._presence(), Room()
    self.frames(window, 0.6)
    presence._chairSolid = 0.0
    presence._scene.seated(0.0)
    window.enterRoom()
    self.frame(window)
    self.assertEqual((window.opponentPhase(), view.sceneValue('chairSolid'),
                      view.sceneValue('opponentSolid')), ('away', 1.0, 0.0))
    root = view.rootObject()
    for k in range(-13, 14):
      for n in range(-11, 12):
        x, z = 400.0 * k + 17.0, 420.0 * n + 11.0
        kept = QMetaObject.invokeMethod(
          root, 'keptInRoom', Qt.ConnectionType.DirectConnection,
          Q_RETURN_ARG('QVariant'), Q_ARG('QVariant', x),
          Q_ARG('QVariant', z))
        wanted = room.kept(x, z)
        self.assertAlmostEqual(kept.x(), wanted[0], 2)
        self.assertAlmostEqual(kept.y(), wanted[1], 2)
    window.sitDown('kegler', 'game')
    self.frame(window)
    self.assertEqual((window.opponentPhase(), presence.kind),
                     ('seated', 'kegler'))
    self.assertEqual(view.sceneValue('opponentSolid'), 1.0)

  def run_eye_glides(self) -> None:
    """On its way back and home the eye never jumps: frame by frame, the
    share of the way changes by little; and it goes where 'Onlooker'
    reckons with, who keeps it off the opponent's way: the scene's own
    sums."""
    window = self.openWindow()
    view = window.view
    window.skipLag('yellow')
    shares = []
    for _ in range(80):
      self.frame(window)
      shares.append(self.share(window))
      table, place, eye = (view.sceneValue(name) for name in (
        'tableEye', 'watchPlace', 'cameraPlace'))
      if shares[-1] > 0.0:
        wanted = steppedBack((table.x(), table.y(), table.z()),
                             (place.x(), place.y(), place.z()), shares[-1])
        self.assertLess(math.dist(wanted, (eye.x(), eye.y(), eye.z())), 1.0)
    window.skipLag('white') if window.match().phase == 'lag' else None
    window.__window_match__ = window.match()._replace(current=0)
    window.refresh()
    for _ in range(80):
      self.frame(window)
      shares.append(self.share(window))
    self.assertEqual((max(shares), shares[-1]), (1.0, 0.0))
    self.assertTrue(all(abs(b - a) < 0.06 for a, b
                        in zip(shares, shares[1:])))

  def run_glide_told(self) -> None:
    """Where the table's camera is going is told beforehand, by which the
    opponent keeps out of its way: gliding to another turn and distance,
    with what it turns round moved alone, and at rest."""
    window = self.openWindow()
    view = window.view

    def eye() -> tuple:
      """Where the table's camera is."""
      place = view.sceneValue('tableEye')
      return place.x(), place.y(), place.z()

    self.frames(window, 0.1)
    self.assertTrue(self.waitUntil(
      lambda: math.dist(view.tableGlide()(1.0), eye()) < 0.01, 5000))
    self.assertLess(math.dist(view.tableGlide()(0.2), eye()), 0.01)
    glides = (lambda: view.glideCamera(QVector3D(300.0, 30.75, 500.0),
                                       QVector3D(-30.0, 70.0, 0.0), 2600.0,
                                       50.0),
              lambda: view.rootObject().setProperty(
                'cameraFocus', QVector3D(-500.0, 30.75, -900.0)))
    for glide in glides:
      before = eye()
      glide()
      told = view.tableGlide()
      self.assertLess(math.dist(told(0.0), before), 1.0)
      ends = told(1.0)
      self.assertGreater(math.dist(before, ends), 700.0)
      self.assertGreater(math.dist(told(0.3), ends), 200.0)
      self.assertTrue(self.waitUntil(
        lambda: math.dist(eye(), ends) < 1.0, 5000))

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
    """In the middle of his way to the ball: a new game has him stop, and
    go to the ball again as his turn comes; another opponent has him stop
    and think again; nobody in his place, he is gone for good and the eye
    home; and the table left for the room, he is gone at once and the room
    is the walker's, and he in his chair again as the game is sat down
    to."""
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
    self.assertEqual(window.opponentPhase(), 'thinking')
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
    #  another's now, but sits there.
    window.setKind('carom')
    self.frame(window)
    self.assertEqual(self.share(window), 0.0)
    self.assertEqual((window.opponentPhase(), presence.kind),
                     ('seated', 'carom'))

  def run_same_lie_again(self) -> None:
    """The same lie begun anew right after his stroke, as a new game told
    who breaks has it: he gets up first, and begins again; no joint jumps,
    then nor as another new game comes on top of it, and he strikes again
    as his turn comes."""
    window = self.openWindow()
    presence = window._presence()

    def breaks() -> None:
      """Has him break, down to the tip at the ball."""
      self.stepped(window, 0.4)
      self.answered(window, (0.05, -1.0), 2400.0)
      for _ in range(round(14.0 / FRAME)):
        if window.playing:
          return
        self.stepped(window, FRAME)
        if window.__computer_answer__ is None:
          self.answered(window, (0.05, -1.0), 2400.0)
      self.fail('not struck: %s' % window.opponentPhase())

    self.frames(window, 0.4)
    window.skipLag('yellow')
    breaks()
    lie = presence._lie
    self.stepped(window, 0.2)
    window.newGame()
    window.skipLag('yellow')
    self.stepped(window, 0.1)
    self.assertFalse(presence.told)
    breaks()
    self.assertEqual(presence._lie, lie)
    self.stepped(window, 0.3)
    window.newGame()
    window.skipLag('yellow')
    self.stepped(window, 0.3)
    window.newGame()
    self.stepped(window, 9.0)
    self.assertFalse(presence.told)
    self.assertBeside(presence.adversary)
    window.skipLag('white')
    self.handedOver(window, 0)
    self.sitsAgain(window)
    self.assertFalse(presence.told)
    self.handedOver(window, 1)
    breaks()

  def run_replay_on_his_turn(self) -> None:
    """A replay asked for as he feathers: he gets up from his stroke and
    looks on; after it he goes down to it anew and strikes."""
    window = self.openWindow()
    window._earlyAt = lambda recording: ('', math.inf)
    window.skipLag('white')
    self.handedOver(window, 0)
    self.frames(window, 0.4)
    window.panel.powerSlider.quantity = 2.4
    window.shoot(0.1, -1.0)
    window.finish()
    self.handedOver(window, 1)
    self.frames(window, 1.5)
    self.answered(window, (0.05, -1.0), 2000.0)
    for _ in range(round(12.0 / FRAME)):
      if window.opponentPhase() == 'feathering':
        break
      self.stepped(window, FRAME)
    self.assertEqual(window.opponentPhase(), 'feathering')
    window.replay()
    self.assertTrue(window.playing)
    self.stepped(window, 1.4)
    self.assertTrue(window.playing)
    self.assertEqual(window.opponentPhase(), 'watching')
    self.assertGreater(window._presence().adversary.joints()['head'][1],
                       700.0)
    window.finish()
    self.assertFalse(window.playing)
    self.struck(window, 9.0)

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
    """At the lag he is seen in his chair, gets up and comes up beside the
    table while the player still aims, whose eye and aim stay the player's,
    he not in the way; white's shot set, he is seen to strike yellow, some
    five seconds after; both balls set off as his tip meets it, and only
    white has a drawn hand."""
    window = self.openWindow()
    adversary = None
    for kind in ('kegler', 'carom'):
      window.setKind(kind)
      self.frames(window, 1.0)
      adversary = window._presence().adversary
      self.assertEqual(window.opponentPhase(), 'seated')
      for _ in range(round(8.0 / FRAME)):
        self.frame(window)
        self.assertEqual(self.share(window), 0.0)
      self.assertEqual(window.opponentPhase(), 'thinking')
      self.assertBeside(adversary)
      self.assertFalse(window.aimLocked())
      self.assertEqual(window.view.sceneValue('opponentSolid'), 1.0)
    window.shoot(0.0, -1.0)
    self.assertFalse(window.playing)
    self.assertTrue(window.computerDue())
    self.frames(window, 1.5)
    self.assertEqual(self.share(window), 1.0)
    self.answered(window, (0.0, -1.0), 2600.0)
    self.assertLess(FRAME * len(self.struck(window, 9.0)), 5.0)
    moving = {ball.name for ball in window.recording().ballsAt(0.0)
              if math.hypot(ball.vx, ball.vy) > 0.0}
    self.assertEqual(moving, {'white', 'yellow'})
    _, _, hands = window._trailsOf(window.recording(), 0.1)
    self.assertEqual(len(hands), 1)

  def run_early_on_his_way(self) -> None:
    """While a ball the computer does not play rolls on he is getting up
    from his chair already, and told his stroke he is not at the ball before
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
    self.assertEqual(window.opponentPhase(), 'getting up')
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
    player turns to, nobody and no chair is before his eye or between it
    and the table; on his way to the chair, and in it, where he and the
    chair are there, or not, as one."""
    window = self.openWindow()
    view, presence = window.view, window._presence()
    window.skipLag('yellow')
    self.frames(window, 1.4)
    window.__window_match__ = window.match()._replace(current=0)
    window.refresh()
    self.frames(window, 2.0)
    self.assertEqual(self.share(window), 0.0)
    #  From so far off that the eye comes to where he sits.
    view.rootObject().setProperty('cameraDistance', 4300.0)
    self.assertGreater(view.sceneValue('tableEye').length(), 3000.0)
    solids = set()
    for turn in range(108):
      if turn == 36 and window.opponentPhase() != 'seated':
        self.sitsAgain(window)
      view.turnCamera(5.0, 0.0)
      self.frames(window, 0.4)
      solid = view.sceneValue('opponentSolid')
      him = presence.adversary.joints()['pelvis']
      eye = view.sceneValue('cameraPlace')
      if math.hypot(him[0] - eye.x(), him[2] - eye.z()) < 700.0:
        self.assertEqual(solid, 0.0)
      if turn >= 36:
        self.assertEqual(window.opponentPhase(), 'seated')
        self.assertEqual(solid, view.sceneValue('chairSolid'))
        solids.add(solid)
    self.assertEqual(solids, {0.0, 1.0})

  def run_his_turn_after_a_fall(self) -> None:
    """The player's ball goes off the table, and the turn is the
    opponent's: the ball lying, the player's eye turns to him, and as he
    strikes his head and the ball he plays are in the picture."""
    window = self.openWindow()
    window.skipLag('white')
    self.handedOver(window, 0)
    window.setPhysics('stepped')

    def ready() -> bool:
      """Whether the new simulation is there to play."""
      window.tick()
      return window.__physics_ready__

    self.assertTrue(self.waitUntil(ready, WORKED))
    white, *others = window.view.balls
    gone = Ball('white', 200.0, 1400.0, STILL, -3600.0, 0.0, 0.0, 0.0, 0.0,
                False, 60.0, 900.0)
    struck = window._struckBalls
    window._struckBalls = lambda setting: (gone, *others)
    window.strikeAt(3.0)
    window._struckBalls = struck
    presence = window._presence()
    self.frames(window, 0.8)
    self.assertIsNotNone(presence._fall)
    window.finish()
    self.handedOver(window, 1)
    self.frames(window, 0.4)
    self.assertIsNone(presence._fall)
    lie = {ball.name: ball for ball in window.view.balls}
    cue, red = lie[presence.cueName], lie['red']
    self.answered(window, (red.x - cue.x + 20.0, red.y - cue.y), 2000.0)
    self.struck(window, 12.0)
    view = window.view
    eye = view.sceneValue('cameraPlace')
    way = view.sceneValue('watchTowards') - eye
    wide = math.degrees(math.atan(math.tan(math.radians(
      0.5 * view.sceneValue('watchView'))) * view.width() / view.height()))
    ball = view.scenePlace(cue.x, cue.y, view.table.radius)
    head = presence.adversary.joints()['head']
    for x, z in ((ball.x(), ball.z()), (head[0], head[2])):
      off = math.degrees(math.atan2(x - eye.x(), z - eye.z())
                         - math.atan2(way.x(), way.z()))
      self.assertLess(abs((off + 180.0) % 360.0 - 180.0), wide)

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
