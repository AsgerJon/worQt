"""
RunBilliardsScene covers the scene of the 'TableView', 'carom.qml', as
the player's own keys and mouse reach it: real key and mouse events sent
to the view, what they did read back from the scene (the walker's place
'lastWalk', its walked way 'stride', its head's 'walkerTurn', the
camera's 'cameraPlace'). Walking, the language's keys and the arrows
walk the room, Shift hurrying. A double click, a click taking the mouse
back and clicks in the open inventory leave the keys the walker's;
looking round, the scene hears no click at all. A key held lets go by
itself when its release can no longer reach the scene: E's menu up, the
view's focus lost, another language chosen, the player sat down; E's
menu gone, by Esc or by a choice in it, the keys are the walker's
again. At the table a drag still turns the camera once the room was
walked, and a drag with Ctrl held leaves the camera following the ball
aimed from. Where the system moves no pointer the hidden pointer is
followed through the middle of the view and goes on turning the head at
its sides; where it does, the move it makes is no look, however late it
comes.

What the tests take from the desktop they run on. The system's pointer
is the test's own ('pointerAsked'): the user's is never moved. The
user's own mouse is kept out of the window's view ('handOut'), so it
may move, click and scroll over the window meanwhile; a view shown by
itself, as in the last tests, still hears it. The keys cannot be told
from the user's: on a real display the window must be the active one,
or no key reaches the scene and 'walkIn' fails saying so, and the
keyboard must be left alone while they run. Without a display, where
nothing hands a window the keys back once a menu over it is gone, the
tests do that much themselves ('menuGone'); on a real display the
system must, and only there is it shown that it does.

The rest of the scene: a club board ('ClubBoard.qml', by itself) paints
its dot-matrix strip only as what it shows changes, types a line on
anew only as the line changes, and gives its small figures the places
they need. The cue carried is drawn in its slot; near a table the
words over the hotbar stand clear of it; a tap on the corner is the
corner's alone; a pin evaporates once, never again as the table is laid
out. A scene that cannot be made, or whose pictures cannot be written,
raises and is not reported loaded; the pictures lie in the user's own
folder; a shape's box is its triangles'.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
import os
import shutil
import sys
import tempfile
import time
from functools import partial
from pathlib import Path

import numpy
from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QSettings, Qt
from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QColor, QCursor, QGuiApplication, QImage
from PySide6.QtGui import QMouseEvent, QQuaternion, QVector3D
from PySide6.QtQml import QQmlComponent
from PySide6.QtQuick import QQuickItem, QQuickView
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMenu, QWidget

from worQt.gaming.billiards import ENGLISH, KeglePin, KegleTable
from worQt.gaming.billiards.gui import BilliardsWindow, Prism, TableView

from . import BilliardsWidgetTest

_LEFT = Qt.MouseButton.LeftButton
_NONE = Qt.MouseButton.NoButton
_PLAIN = Qt.KeyboardModifier.NoModifier
_CTRL = Qt.KeyboardModifier.ControlModifier
#  The club board's face, shown by itself in the boards' tests.
_BOARD_FILE = Path(TableView.__scene_file__).with_name('ClubBoard.qml')
#  Lines for a board's strip: one that fits it, one too long to.
_SHORT_LINE = 'POINT! THREE CUSHIONS'
_LONG_LINE = 'FREE TABLE · WALK UP AND PRESS E TO PLAY'


class RunBilliardsScene(BilliardsWidgetTest):
  """Tests for the scene of 'TableView' under real keys and clicks."""

  #  Sixteen windows, each loading its scene and spawning its workers,
  #  the walker walking a few seconds in most; and nine views and
  #  boards by themselves.
  __time_out__ = 420.0

  __scene_window__: BilliardsWindow | None = None
  __system_refuses__: bool = False
  __system_waits__: bool = False
  __system_owes__: QPoint | None = None
  __board_parts__: tuple | None = None
  __scene_views__: list | None = None
  __scratch_folder__: str = ''

  def setUp(self) -> None:
    """Whatever the window keeps, it keeps in a temporary folder, never
    among the user's own settings; and the pointer the view asks the
    system to move is the test's ('pointerAsked'), never the user's
    own."""
    super().setUp()
    folder = tempfile.mkdtemp('', 'worQt-billiards-scene-')
    self.addCleanup(shutil.rmtree, folder, True)
    self.__scratch_folder__ = folder
    self.__scene_views__ = []
    user = QSettings.Scope.UserScope
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, user, folder)
    QSettings.setPath(QSettings.Format.NativeFormat, user, folder)
    real = QCursor.setPos
    QCursor.setPos = staticmethod(self.pointerAsked)
    self.addCleanup(setattr, QCursor, 'setPos', real)

  @staticmethod
  def cacheBack(cache: str | None) -> None:
    """Names the folder of the user's cached files as it was named
    before the test, 'cache'; not at all for 'None'."""
    if cache is None:
      os.environ.pop('XDG_CACHE_HOME', None)
    else:
      os.environ['XDG_CACHE_HOME'] = cache

  def pointerAsked(self, target: QPoint) -> None:
    """Stands in for the system as the view asks it to put the pointer
    at 'target' on the screen. Unless it refuses ('__system_refuses__'),
    it answers as a system does: a moment later, by a move of the mouse
    landing there ('pointerPut'); or, while it is slow
    ('__system_waits__'), only as the test has it answer
    ('systemAnswers'), whatever the hand did meanwhile heard first. So
    the same holds on every platform, and the user's own pointer stays
    where it is."""
    if self.__system_refuses__:
      return
    if self.__system_waits__:
      self.__system_owes__ = QPoint(target)
      return
    QTimer.singleShot(0, partial(self.pointerPut, target))

  def systemAnswers(self) -> None:
    """The slow system's answer, late: the pointer is put where the
    view last asked for it, which it must have."""
    target, self.__system_owes__ = self.__system_owes__, None
    self.assertIsNotNone(target, 'The view asked for no pointer put!')
    self.pointerPut(target)

  def pointerPut(self, target: QPoint) -> None:
    """The system's answer: the view hears the pointer moved to 'target'
    on the screen."""
    window = self.__scene_window__
    if window is not None:
      at = window.view.mapFromGlobal(target)
      self.pointerTo(window.view, at.x(), at.y())

  def tearDown(self) -> None:
    """The window a test opened is closed, its workers and its sounds
    with it, whether the test passed or not."""
    window, self.__scene_window__ = self.__scene_window__, None
    parts, self.__board_parts__ = self.__board_parts__, None
    views, self.__scene_views__ = self.__scene_views__ or [], None
    try:
      if window is not None:
        window.close()
      if parts is not None:
        parts[0].close()
      for view in views:
        view.close()
    finally:
      super().tearDown()

  @staticmethod
  def handOut(view: TableView) -> None:
    """Keeps the user's own hand out of 'view', a view in a window:
    whatever the mouse does over it on a real display, moves, presses,
    the wheel, comes through the window from the system and now passes
    the view by, to whatever lies under it. The test's own events are
    sent to the view itself and reach it as before. A view that is its
    own window cannot be kept so."""
    view.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

  def openWindow(self) -> BilliardsWindow:
    """The window, shown live, its scene loaded without errors and up:
    the camera has glided to the ball it looks from, so what moves in
    the scene moves; the user's own hand kept out of its view
    ('handOut'). Closed again by 'tearDown'."""
    window = BilliardsWindow()
    self.__scene_window__ = window
    self.handOut(window.view)
    self.showLive(window)
    view = window.view
    self.assertTrue(self.waitUntil(lambda: view.loaded, 30000))
    self.assertEqual(view.problems, ())
    self.assertTrue(self.waitUntil(lambda: self.cameraOff(
      view, view.sceneValue('cameraFocus')) < 0.05, 30000))
    return window

  def walkIn(self, window: BilliardsWindow) -> TableView:
    """The view of 'window', the player walking the room and looking
    round, standing clear in the aisle between the tables, the keys the
    view's as on an active window."""
    window.enterRoom()
    window.activateWindow()
    QTest.qWaitForWindowActive(window, 1000)
    view = window.view
    view.setFocus()
    self.standClear(view)
    self.assertTrue(view.hasFocus(), 'The window must be the active one '
                    'and the view have the keys: else none reach the scene.')
    self.assertTrue(view.isLooking())
    self.assertEqual(view.nearTable(), '')
    self.assertIn('WasdController', self.focusName(view))
    return view

  def standClear(self, view: TableView) -> None:
    """Stands the walker in the aisle between the tables, facing the
    head wall: room to walk every way, near no table."""
    view.walkTo(0.0, 3000.0, 0.0, 0.0)
    self.wait(30)

  @staticmethod
  def focusName(view: TableView) -> str:
    """The kind of the item of the scene the keys go to; empty for
    none."""
    item = view.quickWindow().activeFocusItem()
    return '' if item is None else item.metaObject().className()

  def menuUp(self, window: BilliardsWindow) -> QMenu:
    """E pressed on the view of 'window': the menu it opens, up. Where
    a menu shown takes the keys of the whole application, as offscreen,
    it has them as this returns, as it has long before a hand can
    choose in it."""
    QTest.keyClick(window.view, Qt.Key.Key_E)
    menu = QApplication.activePopupWidget()
    self.assertIsInstance(menu, QMenu)
    handle = window.windowHandle()
    self.waitUntil(lambda: QGuiApplication.focusWindow() != handle, 500)
    return menu

  def choose(self, menu: QMenu, key: str) -> None:
    """Clicks, as the mouse would, the entry of 'menu' that says the
    phrase 'key': the menu goes, and what the entry does is done."""
    words = ENGLISH.said(key)
    entries = [entry for entry in menu.actions() if entry.text() == words]
    self.assertEqual(len(entries), 1)
    self.click(menu, menu.actionGeometry(entries[0]).center())
    self.assertFalse(menu.isVisible())

  def menuGone(self, window: BilliardsWindow) -> None:
    """Stands in for the window system once a menu of 'window' is gone,
    where the test must: offscreen every window shown is given the keys
    of the application, a menu too, and nothing hands them back as it
    goes, which every window system does. So here the window is given
    them back, also in a run that takes no focus on a real display, and
    no more: that its view and the walker then hear the keys again is
    the window's own to do. On a real display nothing is done here: the
    system hands them back itself, or its menus never took them."""
    if QGuiApplication.platformName() != 'offscreen':
      return
    handle = window.windowHandle()
    flags = handle.flags()
    handle.setFlags(flags & ~Qt.WindowType.WindowDoesNotAcceptFocus)
    handle.requestActivate()
    handle.setFlags(flags)
    self.assertTrue(self.waitUntil(
      lambda: QGuiApplication.focusWindow() == handle, 2000))

  def hearsAgain(self, view: TableView) -> bool:
    """Tells whether the keys come back to the walker of 'view', within
    three seconds: its controller is the one the scene sends them to."""
    return self.waitUntil(
      lambda: 'WasdController' in self.focusName(view), 3000)

  @staticmethod
  def placeOf(view: TableView) -> tuple[float, float]:
    """Where the walker stands in the room, 'x' across and 'z' along."""
    at = view.sceneValue('lastWalk')
    return float(at.x()), float(at.y())

  def wayFrom(self, view: TableView, place: tuple[float, float]) -> float:
    """How far the walker stands from 'place' in the room, in mm."""
    x, z = self.placeOf(view)
    return math.hypot(x - place[0], z - place[1])

  def wentIn(self, view: TableView, ms: int) -> float:
    """How far the walker goes in 'ms' with no key touched, in mm."""
    began = self.placeOf(view)
    self.wait(ms)
    return self.wayFrom(view, began)

  def walksOn(self, view: TableView) -> bool:
    """Tells whether the walker is walking: it goes 50 mm on from where
    it is, within three seconds."""
    began = self.placeOf(view)
    return self.waitUntil(lambda: self.wayFrom(view, began) > 50.0, 3000)

  def stepBy(self, view: TableView, key: Qt.Key,
             ms: int) -> tuple[float, float]:
    """The way the walker goes while 'key' is held on the view, as the
    keyboard would hold it, until it has gone 150 mm, 'ms' at most:
    across and along the room, in mm."""
    began = self.placeOf(view)
    QTest.keyPress(view, key)
    self.waitUntil(lambda: self.wayFrom(view, began) > 150.0, ms)
    QTest.keyRelease(view, key)
    self.wait(40)
    x, z = self.placeOf(view)
    return x - began[0], z - began[1]

  def walkedBy(self, view: TableView, key: Qt.Key) -> float:
    """How far the walker goes while 'key' is held until it has gone
    150 mm, three seconds at most, in mm."""
    return math.hypot(*self.stepBy(view, key, 3000))

  def speedBy(self, view: TableView, key: Qt.Key) -> float:
    """How fast the walker goes while 'key' is held, in mm/s, over the
    800 mm after its first 50."""
    began = self.placeOf(view)
    QTest.keyPress(view, key)
    self.assertTrue(self.waitUntil(
      lambda: self.wayFrom(view, began) > 50.0, 3000))
    first, clock = self.wayFrom(view, began), time.monotonic()
    self.assertTrue(self.waitUntil(
      lambda: self.wayFrom(view, began) > 850.0, 3000))
    went = self.wayFrom(view, began) - first
    took = time.monotonic() - clock
    QTest.keyRelease(view, key)
    self.wait(40)
    return went / took

  @staticmethod
  def mouseSent(view: TableView, kind: QEvent.Type, x: float, y: float,
                button: Qt.MouseButton, buttons: Qt.MouseButton,
                modifiers: Qt.KeyboardModifier) -> None:
    """Sends the view one event of the mouse at 'x', 'y' on it."""
    at = QPointF(x, y)
    there = QPointF(view.mapToGlobal(at.toPoint()))
    event = QMouseEvent(kind, at, there, button, buttons, modifiers)
    QApplication.sendEvent(view, event)

  def pointerTo(self, view: TableView, x: float, y: float) -> None:
    """Tells the view the pointer moved to 'x', 'y' on it, no button
    held, as the player's hand moves it."""
    self.mouseSent(view, QEvent.Type.MouseMove, x, y, _NONE, _NONE, _PLAIN)

  def dragOn(self, view: TableView,
             modifiers: Qt.KeyboardModifier) -> None:
    """Drags the left button 120 pixels right and 60 down over the
    view, 'modifiers' held, the frames running between the moves."""
    x, y = 0.4 * view.width(), 0.6 * view.height()
    press, move = QEvent.Type.MouseButtonPress, QEvent.Type.MouseMove
    self.mouseSent(view, press, x, y, _LEFT, _LEFT, modifiers)
    self.wait(30)
    for k in range(1, 11):
      self.mouseSent(view, move, x + 12.0 * k, y + 6.0 * k, _NONE, _LEFT,
                     modifiers)
      self.wait(30)
    self.mouseSent(view, QEvent.Type.MouseButtonRelease, x + 120.0,
                   y + 60.0, _LEFT, _NONE, modifiers)
    self.wait(100)

  @staticmethod
  def itemsOf(item: QQuickItem) -> list[QQuickItem]:
    """The item 'item' of the scene and every item drawn in it."""
    found, left = [], [item]
    while left:
      item = left.pop()
      found.append(item)
      left.extend(item.childItems())
    return found

  def heldSlot(self, view: TableView) -> QPoint:
    """The middle, on the view, of the slot shown that holds the item
    in hand."""
    for item in self.itemsOf(view.rootObject()):
      if item.property('chosen') is True and item.isVisible():
        middle = QPointF(0.5 * item.width(), 0.5 * item.height())
        return item.mapToScene(middle).toPoint()
    raise AssertionError('No slot shown holds the item in hand!')

  def tapsHeard(self, view: TableView) -> int:
    """How many taps in a row the walker's controller has heard from
    the mouse, nought before any."""
    item = view.quickWindow().activeFocusItem()
    self.assertIn('WasdController', self.focusName(view))
    handlers = [child for child in item.findChildren(QObject)
                if 'TapHandler' in child.metaObject().className()]
    self.assertEqual(len(handlers), 1)
    return int(handlers[0].property('tapCount'))

  @staticmethod
  def cameraOff(view: TableView, focus: QVector3D) -> float:
    """How far the table's camera stands from where its turn and its
    distance put it round 'focus', in mm: nought once it has glided
    there."""
    turn = view.sceneValue('cameraTurnNow')
    turned = QQuaternion.fromEulerAngles(turn.x(), turn.y(), turn.z())
    back = QVector3D(0.0, 0.0, float(view.sceneValue('cameraDistanceNow')))
    there = focus + turned.rotatedVector(back)
    return (view.sceneValue('cameraPlace') - there).length()

  @staticmethod
  def yawOf(view: TableView) -> float:
    """How the walker's head is turned about the vertical, in
    degrees."""
    return float(view.sceneValue('walkerTurn').y())

  def run_hand_kept_out(self) -> None:
    """The user's own hand is kept out of these tests ('handOut'): a
    move of the mouse that comes through the window from the system,
    as the user's would on a real display, turns no head, and a click
    so come takes no mouse back; the test's own, sent to the view, do
    both."""
    window = self.openWindow()
    window.frameTimer.stop()
    view = self.walkIn(window)
    perPixel = float(view.sceneValue('lookSpeed'))
    midX, midY = view.width() // 2, view.height() // 2
    self.pointerTo(view, midX, midY)
    began = self.yawOf(view)
    handle = window.windowHandle()
    there = view.mapTo(window, QPoint(midX + 50, midY))
    QTest.mouseMove(handle, there)
    self.wait(30)
    self.assertAlmostEqual(self.yawOf(view), began, 6)
    self.pointerTo(view, midX + 50, midY)
    self.assertAlmostEqual(self.yawOf(view) - began, -perPixel * 50, 6)
    QTest.keyClick(view, Qt.Key.Key_Escape)
    self.assertFalse(view.isLooking())
    QTest.mouseClick(handle, _LEFT, _PLAIN, there)
    self.wait(30)
    self.assertFalse(view.isLooking())
    self.click(view, QPoint(midX + 50, midY))
    self.assertTrue(view.isLooking())

  def run_walks_by_keys(self) -> None:
    """Walking, W, A, S and D held on the view walk forward, left, back
    and right, the arrows alike, the way walked counted in 'stride';
    Shift hurries; let go, the walker stands."""
    view = self.walkIn(self.openWindow())
    stride = view.sceneValue('stride')
    for keys, across, along in (
        ((Qt.Key.Key_W, Qt.Key.Key_Up), 0.0, -1.0),
        ((Qt.Key.Key_S, Qt.Key.Key_Down), 0.0, 1.0),
        ((Qt.Key.Key_A, Qt.Key.Key_Left), -1.0, 0.0),
        ((Qt.Key.Key_D, Qt.Key.Key_Right), 1.0, 0.0)):
      for key in keys:
        self.standClear(view)
        dx, dz = self.stepBy(view, key, 3000)
        self.assertGreater(dx * across + dz * along, 100.0)
        self.assertLess(abs(dx * along) + abs(dz * across), 1.0)
        self.assertLess(self.wentIn(view, 100), 1.0)
    self.assertGreater(view.sceneValue('stride') - stride, 100.0)
    self.standClear(view)
    plain = self.speedBy(view, Qt.Key.Key_W)
    self.standClear(view)
    QTest.keyPress(view, Qt.Key.Key_Shift)
    hurried = self.speedBy(view, Qt.Key.Key_W)
    QTest.keyRelease(view, Qt.Key.Key_Shift)
    self.assertGreater(hurried, 1.5 * plain)

  def run_keys_survive_clicks(self) -> None:
    """A double click while looking round, a double click taking the
    mouse back after Esc, and clicks in the open inventory, on the cue's
    slot (putting it away, taking it again) and beside the grid, all
    leave the keys with the walker: W and the arrow still walk. A drag
    there turns no camera at the table left behind."""
    window = self.openWindow()
    view = self.walkIn(window)
    middle = view.rect().center()
    self.assertGreater(self.walkedBy(view, Qt.Key.Key_W), 100.0)
    self.doubleClick(view, middle)
    self.wait(50)
    self.assertTrue(view.isLooking())
    self.assertIn('WasdController', self.focusName(view))
    self.assertGreater(self.walkedBy(view, Qt.Key.Key_W), 100.0)
    QTest.keyClick(view, Qt.Key.Key_Escape)
    self.assertFalse(view.isLooking())
    self.doubleClick(view, middle)
    self.wait(50)
    self.assertTrue(view.isLooking())
    self.assertIn('WasdController', self.focusName(view))
    self.standClear(view)
    self.assertGreater(self.walkedBy(view, Qt.Key.Key_W), 100.0)
    QTest.keyClick(view, Qt.Key.Key_E)
    self.assertTrue(view.sceneValue('inventoryOpen'))
    self.assertFalse(view.isLooking())
    self.assertEqual(view.sceneValue('held'), 'cue')
    slot = self.heldSlot(view)
    self.click(view, slot)
    self.wait(50)
    self.assertEqual(view.sceneValue('held'), '')
    self.assertEqual(window.heldItem(), '')
    self.click(view, slot)
    self.wait(50)
    self.assertEqual(view.sceneValue('held'), 'cue')
    self.click(view, QPoint(40, view.height() // 2))
    self.wait(50)
    self.assertTrue(view.sceneValue('inventoryOpen'))
    turn = view.sceneValue('cameraTurnNow')
    self.dragOn(view, _PLAIN)
    self.assertEqual(view.sceneValue('cameraTurnNow'), turn)
    QTest.keyClick(view, Qt.Key.Key_E)
    self.assertFalse(view.sceneValue('inventoryOpen'))
    self.assertTrue(view.isLooking())
    self.assertIn('WasdController', self.focusName(view))
    self.standClear(view)
    self.assertGreater(self.walkedBy(view, Qt.Key.Key_W), 100.0)
    self.assertGreater(self.walkedBy(view, Qt.Key.Key_Up), 100.0)

  def run_looking_hears_no_click(self) -> None:
    """Looking round, the mouse is the walker's head: the scene hears
    neither a click nor the second press of a double click."""
    view = self.walkIn(self.openWindow())
    middle = view.rect().center()
    self.assertEqual(self.tapsHeard(view), 0)
    self.click(view, middle)
    self.wait(30)
    self.assertEqual(self.tapsHeard(view), 0)
    self.doubleClick(view, middle)
    self.wait(30)
    self.assertTrue(view.isLooking())
    self.assertEqual(self.tapsHeard(view), 0)

  def run_keys_let_go_by_menu(self) -> None:
    """W held as E opens a table's menu, and let go while the menu has
    the keys: the walker stands, the menu up and once Esc has sent it
    away. Then the keys are the walker's again: W walks."""
    window = self.openWindow()
    view = self.walkIn(window)
    x, z, _, _ = window.room.beside('kegler')
    view.walkTo(x, z, 90.0, 0.0)
    self.wait(30)
    self.assertEqual(view.nearTable(), 'kegler')
    QTest.keyPress(view, Qt.Key.Key_W)
    self.assertTrue(self.walksOn(view))
    self.assertEqual(view.nearTable(), 'kegler')
    QTest.keyClick(view, Qt.Key.Key_E)
    menu = QApplication.activePopupWidget()
    self.assertIsInstance(menu, QMenu)
    self.assertFalse(view.isLooking())
    QTest.keyRelease(menu, Qt.Key.Key_W)
    self.assertLess(self.wentIn(view, 300), 1.0)
    QTest.keyClick(menu, Qt.Key.Key_Escape)
    self.assertFalse(menu.isVisible())
    self.menuGone(window)
    self.assertTrue(self.hearsAgain(view), 'E\'s menu gone, the walker '
                    'does not get the keys back: it hears none.')
    self.assertTrue(view.isLooking())
    self.assertLess(self.wentIn(view, 300), 1.0)
    self.standClear(view)
    self.assertGreater(self.walkedBy(view, Qt.Key.Key_W), 100.0)

  def run_keys_back_after_menus(self) -> None:
    """E's menu gone by a choice made in it, the keys are the walker's
    again. By a table, 'Walk on' chosen: W walks. Sat down by the
    menu's 'Sandbox' and up again by the table's own menu, 'Leave the
    table': W walks the room, the mouse looking round."""
    window = self.openWindow()
    view = self.walkIn(window)
    x, z, _, _ = window.room.beside('kegler')
    view.walkTo(x, z, 90.0, 0.0)
    self.wait(30)
    self.assertEqual(view.nearTable(), 'kegler')
    self.choose(self.menuUp(window), 'use.walk')
    self.menuGone(window)
    self.assertTrue(self.hearsAgain(view), 'After \'Walk on\' the '
                    'walker does not get the keys back: it hears none.')
    self.assertTrue(view.isLooking())
    self.assertTrue(view.sceneValue('walking'))
    self.standClear(view)
    self.assertGreater(self.walkedBy(view, Qt.Key.Key_W), 100.0)
    view.walkTo(x, z, 90.0, 0.0)
    self.wait(30)
    self.choose(self.menuUp(window), 'use.sandbox')
    self.menuGone(window)
    self.assertFalse(view.sceneValue('walking'))
    self.assertTrue(window.isKegler())
    self.choose(self.menuUp(window), 'use.leave')
    self.menuGone(window)
    self.assertTrue(view.sceneValue('walking'))
    self.assertTrue(self.hearsAgain(view), 'After \'Leave the table\' '
                    'the walker does not get the keys: it hears none.')
    self.assertTrue(view.isLooking())
    self.standClear(view)
    self.assertGreater(self.walkedBy(view, Qt.Key.Key_W), 100.0)

  def run_keys_let_go_by_focus(self) -> None:
    """W and Shift held as the view loses the keys, and let go
    elsewhere: the mouse is let go and the walker stands, also once the
    keys are back, when W walks no faster than it did."""
    window = self.openWindow()
    view = self.walkIn(window)
    plain = self.speedBy(view, Qt.Key.Key_W)
    self.standClear(view)
    QTest.keyPress(view, Qt.Key.Key_Shift)
    QTest.keyPress(view, Qt.Key.Key_W)
    self.assertTrue(self.walksOn(view))
    view.clearFocus()
    QTest.keyRelease(window, Qt.Key.Key_W)
    QTest.keyRelease(window, Qt.Key.Key_Shift)
    self.assertFalse(view.isLooking())
    self.assertLess(self.wentIn(view, 300), 1.0)
    view.setFocus()
    self.wait(50)
    self.assertIn('WasdController', self.focusName(view))
    self.assertLess(self.wentIn(view, 300), 1.0)
    self.standClear(view)
    again = self.speedBy(view, Qt.Key.Key_W)
    self.assertGreater(again, 0.5 * plain)
    self.assertLess(again, 1.5 * plain)

  def run_keys_let_go_by_language(self) -> None:
    """W held as French is chosen, whose keys are Z Q S D: let go, the
    walker stands; Z walks and W does not, till English is back."""
    window = self.openWindow()
    view = self.walkIn(window)
    QTest.keyPress(view, Qt.Key.Key_W)
    self.assertTrue(self.walksOn(view))
    window.setLanguage('fr')
    self.assertEqual(view.walkKeys()[0], int(Qt.Key.Key_Z.value))
    QTest.keyRelease(view, Qt.Key.Key_W)
    self.assertLess(self.wentIn(view, 300), 1.0)
    self.standClear(view)
    self.assertGreater(self.walkedBy(view, Qt.Key.Key_Z), 100.0)
    self.assertLess(math.hypot(*self.stepBy(view, Qt.Key.Key_W, 300)), 1.0)
    window.setLanguage('en')
    self.standClear(view)
    self.assertGreater(self.walkedBy(view, Qt.Key.Key_W), 100.0)

  def run_keys_let_go_sitting_down(self) -> None:
    """W held as the player sits down at a table: the walker stands
    where it stood, behind the table played at and once the player
    stands up again; then W walks as before."""
    window = self.openWindow()
    view = self.walkIn(window)
    QTest.keyPress(view, Qt.Key.Key_W)
    self.assertTrue(self.walksOn(view))
    window.sitDown('carom', 'sandbox')
    self.assertFalse(view.sceneValue('walking'))
    QTest.keyRelease(view, Qt.Key.Key_W)
    self.assertLess(self.wentIn(view, 300), 1.0)
    window.standUp()
    self.wait(50)
    self.assertTrue(view.sceneValue('walking'))
    self.assertIn('WasdController', self.focusName(view))
    self.assertLess(self.wentIn(view, 300), 1.0)
    self.standClear(view)
    self.assertGreater(self.walkedBy(view, Qt.Key.Key_W), 100.0)

  def run_table_drag_after_walking(self) -> None:
    """Sat down at a table after walking the room, a drag turns the
    camera round the ball as it did."""
    window = self.openWindow()
    self.walkIn(window)
    window.sitDown('carom', 'sandbox')
    window.frameTimer.stop()
    view = window.view
    before = view.sceneValue('cameraTurnNow')
    self.dragOn(view, _PLAIN)
    after = view.sceneValue('cameraTurnNow')
    self.assertGreater(abs(after.y() - before.y()), 1.0)

  def run_camera_follows_after_ctrl_drag(self) -> None:
    """A drag with Ctrl held (Command on a Mac) neither turns nor moves
    the camera, which goes on following the ball aimed from: from white
    it glides to stand round red as it stood round white; a plain drag
    turns it still."""
    window = self.openWindow()
    window.frameTimer.stop()
    view = window.view
    balls = {ball.name: ball for ball in view.balls}
    radius = view.table.radius
    white = view.scenePlace(balls['white'].x, balls['white'].y, radius)
    red = view.scenePlace(balls['red'].x, balls['red'].y, radius)
    self.assertGreater((red - white).length(), 100.0)
    view.aimAt(balls['white'])
    self.assertTrue(self.waitUntil(
      lambda: self.cameraOff(view, white) < 0.05, 5000))
    turn = view.sceneValue('cameraTurnNow')
    self.dragOn(view, _CTRL)
    self.assertEqual(view.sceneValue('cameraTurnNow'), turn)
    self.assertLess(self.cameraOff(view, white), 0.05)
    view.aimAt(balls['red'])
    self.waitUntil(lambda: self.cameraOff(view, red) < 0.05, 5000)
    self.assertLess(self.cameraOff(view, red), 0.05)
    self.dragOn(view, _PLAIN)
    turned = view.sceneValue('cameraTurnNow')
    self.assertGreater(abs(turned.y() - turn.y()), 1.0)
    self.assertLess(self.cameraOff(view, red), 0.05)

  def run_look_without_warp(self) -> None:
    """Where the system moves no pointer, the hidden pointer is
    followed as it is: resting at the side it turns the head, once the
    system has had its quarter second to put it back; brought back
    through the very middle of the view every move still turns the
    head, and resting at the side again it goes on turning it. Whether
    the system moves it is found out each time the mouse is taken: here
    it did, until Esc let the mouse go."""
    window = self.openWindow()
    window.frameTimer.stop()
    view = self.walkIn(window)
    perPixel = float(view.sceneValue('lookSpeed'))
    midX, midY = view.width() // 2, view.height() // 2
    side = view.width() - 10
    self.pointerTo(view, side, midY)
    self.wait(30)
    began = self.yawOf(view)
    view.turnAtEdge(0.5)
    self.pointerTo(view, midX + 30, midY)
    self.assertAlmostEqual(self.yawOf(view) - began, -perPixel * 30, 6)
    QTest.keyClick(view, Qt.Key.Key_Escape)
    self.assertFalse(view.isLooking())
    self.__system_refuses__ = True
    self.click(view, QPoint(midX + 40, midY))
    self.assertTrue(view.isLooking())
    out = [*range(midX + 40, side, 40), side]
    self.pointerTo(view, out[0], midY)
    began = self.yawOf(view)
    for x in out[1:]:
      self.pointerTo(view, x, midY)
    self.wait(30)
    there = self.yawOf(view)
    self.assertAlmostEqual(there - began, -perPixel * (side - out[0]), 6)
    view.turnAtEdge(0.1)
    view.turnAtEdge(0.1)
    self.assertAlmostEqual(self.yawOf(view), there, 6)
    view.turnAtEdge(0.1)
    turned = self.yawOf(view)
    self.assertLess(turned, there - 1.0)
    for x in (*reversed(out[:-1]), midX):
      self.pointerTo(view, x, midY)
    self.assertAlmostEqual(self.yawOf(view) - turned,
                           perPixel * (side - midX), 6)
    for x in out:
      self.pointerTo(view, x, midY)
    there = self.yawOf(view)
    view.turnAtEdge(0.1)
    self.assertLess(self.yawOf(view), there - 1.0)

  def run_look_with_warp(self) -> None:
    """Where the system does move the pointer, the move back to the
    middle is no look: the head stays as the player turned it, and the
    next moves turn it on from there; nor is it one as a click near the
    middle takes the mouse back, the hand still moving. A click near a
    side turns no head either, neither while the system's answer is
    under way nor after it."""
    window = self.openWindow()
    window.frameTimer.stop()
    view = self.walkIn(window)
    perPixel = float(view.sceneValue('lookSpeed'))
    midX, midY = view.width() // 2, view.height() // 2
    self.pointerTo(view, midX, midY)
    began = self.yawOf(view)
    quarter = view.width() // 4
    for x in (*range(midX + 40, midX + quarter, 40), midX + quarter + 20):
      self.pointerTo(view, x, midY)
      self.assertAlmostEqual(self.yawOf(view) - began,
                             -perPixel * (x - midX), 6)
    turned = self.yawOf(view)
    self.wait(30)
    self.assertAlmostEqual(self.yawOf(view), turned, 6)
    self.pointerTo(view, midX + 30, midY)
    self.assertAlmostEqual(self.yawOf(view) - turned, -perPixel * 30, 6)
    QTest.keyClick(view, Qt.Key.Key_Escape)
    self.assertFalse(view.isLooking())
    turned = self.yawOf(view)
    self.press(view, QPoint(midX + 60, midY))
    self.pointerTo(view, midX + 63, midY)
    self.release(view, QPoint(midX + 63, midY))
    self.assertTrue(view.isLooking())
    self.wait(30)
    self.assertAlmostEqual(self.yawOf(view), turned, 6)
    self.pointerTo(view, midX - 20, midY)
    self.assertAlmostEqual(self.yawOf(view) - turned, perPixel * 20, 6)
    QTest.keyClick(view, Qt.Key.Key_Escape)
    side = view.width() - 10
    turned = self.yawOf(view)
    self.press(view, QPoint(side, midY))
    self.pointerTo(view, side - 2, midY)
    self.release(view, QPoint(side - 2, midY))
    view.turnAtEdge(0.016)
    view.turnAtEdge(0.016)
    self.assertAlmostEqual(self.yawOf(view), turned, 6)
    self.wait(30)
    view.turnAtEdge(0.5)
    self.assertAlmostEqual(self.yawOf(view), turned, 6)
    self.pointerTo(view, midX - 20, midY)
    self.assertAlmostEqual(self.yawOf(view) - turned, perPixel * 20, 6)

  def run_look_with_late_warp(self) -> None:
    """Where the system moves the pointer and has shown so, its move
    back to the middle is no look however late it comes: the hand's own
    moves heard before it are looks, whether they went on outward or
    came most of the way back to the middle, at once or in steps; the
    answer itself turns no head, and the next moves turn it on from the
    middle. Before the system has shown it, a late answer to the click
    that took the mouse is none either, the hand come a third of the
    way back."""
    window = self.openWindow()
    window.frameTimer.stop()
    view = self.walkIn(window)
    perPixel = float(view.sceneValue('lookSpeed'))
    midX, midY = view.width() // 2, view.height() // 2
    stray = view.width() // 4 + 20
    self.pointerTo(view, midX, midY)
    self.pointerTo(view, midX + stray, midY)
    self.wait(30)
    self.__system_waits__ = True
    #  The scene keeps the head's turn in single precision: four places
    #  hold here, where the turns are no whole numbers of degrees.
    for backs in ((stray + 40, stray + 70), (round(0.55 * stray), ),
                  (round(0.45 * stray), ), (stray // 3, ),
                  (stray - 60, stray - 170, stray // 3)):
      began = self.yawOf(view)
      self.pointerTo(view, midX + 200, midY)
      self.pointerTo(view, midX + stray, midY)
      for back in backs:
        self.pointerTo(view, midX + back, midY)
      self.systemAnswers()
      self.assertAlmostEqual(self.yawOf(view) - began,
                             -perPixel * backs[-1], 4)
      self.pointerTo(view, midX + 15, midY)
      self.assertAlmostEqual(self.yawOf(view) - began,
                             -perPixel * (backs[-1] + 15), 4)
      self.pointerTo(view, midX, midY)
    QTest.keyClick(view, Qt.Key.Key_Escape)
    self.assertFalse(view.isLooking())
    began = self.yawOf(view)
    self.press(view, QPoint(midX + 300, midY))
    self.pointerTo(view, midX + 310, midY)
    self.release(view, QPoint(midX + 310, midY))
    self.assertTrue(view.isLooking())
    self.pointerTo(view, midX + 200, midY)
    self.systemAnswers()
    self.assertAlmostEqual(self.yawOf(view) - began, perPixel * 110, 4)
    self.pointerTo(view, midX - 20, midY)
    self.assertAlmostEqual(self.yawOf(view) - began, perPixel * 130, 4)

  def openBoard(self) -> QQuickItem:
    """A club board, 'ClubBoard.qml', by itself in a window of its own,
    shown and painting, nothing on it yet. Its face is compiled before
    it is made, as the scene is ('TableView.load'). Closed again by
    'tearDown'."""
    quick = QQuickView()
    mode = QQmlComponent.CompilationMode.Asynchronous
    url = QUrl.fromLocalFile(str(_BOARD_FILE))
    component = QQmlComponent(quick.engine(), url, mode)
    self.assertTrue(self.waitUntil(
      lambda: not component.isLoading(), 30000))
    self.assertEqual([error.toString() for error in component.errors()],
                     [])
    board = component.create()
    self.__board_parts__ = (quick, component, board)
    board.setParentItem(quick.contentItem())
    quick.resize(1200, 540)
    quick.show()
    self.assertTrue(QTest.qWaitForWindowExposed(quick, 5000))
    self.wait(200)
    return board

  @staticmethod
  def boardInfo(line: str, tone: str, points: list) -> dict:
    """What a board shows, as 'TableView.setBoards' takes it: a game
    under way, its line 'line' in 'tone', the players at 'points'."""
    return {'title': 'TO 40', 'names': ['Player 1', 'Player 2'],
            'points': list(points), 'line': line, 'tone': tone,
            'stats': [['7', '0.428', '2'], ['7', '0.714', '3']],
            'at': 0, 'won': -1, 'run': 2, 'beads': 2, 'round': 8}

  def stripOf(self, board: QQuickItem) -> QQuickItem:
    """The dot-matrix strip of 'board': the item that types its line
    on."""
    strips = [item for item in self.itemsOf(board)
              if item.property('reveal') is not None]
    self.assertEqual(len(strips), 1)
    return strips[0]

  def stripTicks(self, strip: QQuickItem) -> bool:
    """Tells whether the clock of 'strip' runs: the timer that types
    its line on, scrolls it and cycles its colours."""
    clocks = [child for child in strip.findChildren(QObject)
              if 'Timer' in child.metaObject().className()]
    self.assertEqual(len(clocks), 1)
    return True if clocks[0].property('running') else False

  @staticmethod
  def stripAt(strip: QQuickItem, name: str) -> int:
    """The count 'name' of 'strip': 'reveal', how many columns of its
    line are typed on, or 'offset', how far it has scrolled."""
    return int(strip.property(name))

  def run_board_strip_rests(self) -> None:
    """A club board's dot-matrix strip is painted only as what it shows
    changes. A line that fits is typed on, then the strip rests: its
    clock stopped, not one paint in a second. Its tone changed, it is
    painted once more and rests on. A line too long to fit scrolls,
    the clock running, painted as it goes; a short line after it rests
    again. In the rainbow, tone 'best', the clock runs on, cycling the
    colours. The dots not lit, under the lit ones, are painted through
    none of it: only as the strip gets other rows, for a line given as
    dots."""
    board = self.openBoard()
    strip = self.stripOf(board)
    paints = self.spy(strip.painted)
    grids = [item for item in strip.childItems()
             if 'Canvas' in item.metaObject().className()]
    self.assertEqual(len(grids), 1)
    unlit = self.spy(grids[0].painted)
    board.setProperty('info', self.boardInfo(_SHORT_LINE, 'neutral', [3, 5]))
    self.assertTrue(self.stripTicks(strip))
    self.assertTrue(self.waitUntil(
      lambda: not self.stripTicks(strip), 10000))
    self.assertEqual(self.stripAt(strip, 'reveal'), 6 * len(_SHORT_LINE))
    self.assertGreater(paints.count, 10)
    self.wait(400)
    rested, under = paints.count, unlit.count
    self.wait(1000)
    self.assertEqual(paints.count, rested)
    board.setProperty('info', self.boardInfo(_SHORT_LINE, 'foul', [3, 5]))
    self.assertTrue(self.waitUntil(
      lambda: paints.count == rested + 1, 2000))
    self.wait(300)
    self.assertEqual(paints.count, rested + 1)
    self.assertFalse(self.stripTicks(strip))
    self.assertEqual(self.stripAt(strip, 'reveal'), 6 * len(_SHORT_LINE))
    board.setProperty('info', self.boardInfo(_LONG_LINE, 'neutral', [3, 5]))
    self.assertTrue(self.stripTicks(strip))
    self.assertTrue(self.waitUntil(
      lambda: self.stripAt(strip, 'offset') > 10, 5000))
    self.assertGreater(paints.count, rested + 10)
    self.assertTrue(self.stripTicks(strip))
    board.setProperty('info', self.boardInfo(_SHORT_LINE, 'neutral', [3, 5]))
    self.assertEqual(self.stripAt(strip, 'offset'), 0)
    self.assertTrue(self.waitUntil(
      lambda: not self.stripTicks(strip), 10000))
    board.setProperty('info', self.boardInfo(_SHORT_LINE, 'best', [3, 5]))
    self.assertTrue(self.stripTicks(strip))
    hue = int(strip.property('hue'))
    self.assertTrue(self.waitUntil(
      lambda: int(strip.property('hue')) != hue, 2000))
    self.assertTrue(self.stripTicks(strip))
    self.assertEqual(unlit.count, under)
    dotted = self.boardInfo('X', 'neutral', [3, 5])
    dotted['dots'] = [0x0ff0, 0x1248, 0x0a5a, 0] * 15
    dotted['dotRows'] = 13
    board.setProperty('info', dotted)
    self.assertTrue(self.waitUntil(
      lambda: not self.stripTicks(strip), 10000))
    self.wait(400)
    self.assertEqual(unlit.count, under + 1)

  def run_board_line_kept(self) -> None:
    """A board's line is typed on anew only as the line changes: the
    same line pushed with other points, as the window does when the
    balls rest after a call, stays as far typed on as it was, a
    scrolling line as far scrolled, a line given as dots too, none of
    them painted again; another line starts from nothing."""
    board = self.openBoard()
    strip = self.stripOf(board)
    whole = 6 * len(_SHORT_LINE)
    board.setProperty('info', self.boardInfo(_SHORT_LINE, 'point', [3, 5]))
    self.assertTrue(self.waitUntil(
      lambda: self.stripAt(strip, 'reveal') >= whole, 10000))
    self.wait(400)
    paints = self.spy(strip.painted)
    board.setProperty('info', self.boardInfo(_SHORT_LINE, 'point', [4, 5]))
    self.assertGreaterEqual(self.stripAt(strip, 'reveal'), whole)
    self.wait(300)
    self.assertGreaterEqual(self.stripAt(strip, 'reveal'), whole)
    self.assertEqual(paints.count, 0)
    board.setProperty('info', self.boardInfo(_LONG_LINE, 'neutral', [4, 5]))
    self.assertEqual(self.stripAt(strip, 'offset'), 0)
    self.assertTrue(self.waitUntil(
      lambda: self.stripAt(strip, 'offset') >= 20, 10000))
    board.setProperty('info', self.boardInfo(_LONG_LINE, 'neutral', [5, 5]))
    self.assertGreaterEqual(self.stripAt(strip, 'offset'), 20)
    dotted = self.boardInfo('X', 'neutral', [5, 5])
    dotted['dots'] = [0x0ff0, 0x1248, 0x0a5a, 0] * 15
    dotted['dotRows'] = 13
    board.setProperty('info', dict(dotted))
    self.assertEqual(self.stripAt(strip, 'reveal'), 0)
    self.assertTrue(self.waitUntil(
      lambda: self.stripAt(strip, 'reveal') >= 60, 10000))
    dotted['points'] = [6, 5]
    board.setProperty('info', dict(dotted))
    self.assertGreaterEqual(self.stripAt(strip, 'reveal'), 60)
    board.setProperty('info', self.boardInfo('FOUL', 'foul', [6, 5]))
    self.assertEqual(self.stripAt(strip, 'reveal'), 0)
    self.assertTrue(self.waitUntil(
      lambda: self.stripAt(strip, 'reveal') >= 24, 10000))

  def run_board_figures_whole(self) -> None:
    """A board's small figures show every digit of theirs: innings or
    a best series past 99 and an average past 99.99 get the places
    they need, still inside their player's side; figures that fit keep
    the two, four and two places they had."""
    board = self.openBoard()
    sides = [item for item in self.itemsOf(board)
             if item.property('mirrored') is not None]
    self.assertEqual(len(sides), 2)
    for stats, places in (
        ([['7', '0.428', '2'], ['12', '33.25', '98']],
         [[2, 4, 2], [2, 4, 2]]),
        ([['105', '12.000', '12'], ['3', '133.33', '204']],
         [[3, 5, 2], [2, 5, 3]])):
      info = self.boardInfo(_SHORT_LINE, 'neutral', [3, 5])
      info['stats'] = stats
      board.setProperty('info', info)
      self.wait(100)
      for side in sides:
        index = int(side.property('index'))
        figures = [item for item in self.itemsOf(side)
                   if item.property('cells') is not None
                   and abs(item.height() - 40.0) < 0.5]
        figures = {str(item.property('text')): item for item in figures}
        self.assertEqual(sorted(figures), sorted(stats[index]))
        for figure, cells in zip(stats[index], places[index]):
          item = figures[figure]
          self.assertEqual(int(item.property('cells')), cells)
          self.assertGreaterEqual(cells, len(figure.replace('.', '')))
          self.assertAlmostEqual(item.width(), cells * 40.0 * 0.58, 6)
          left = side.mapFromItem(item, QPointF(0.0, 0.0)).x()
          self.assertGreaterEqual(left, 0.0)
          self.assertLessEqual(left + item.width(), side.width())

  def sceneCopy(self, swaps: tuple) -> Path:
    """A copy of the scene in the test's own folder, 'carom.qml' with
    the board's face and the shaders beside it, each of 'swaps' made in
    it: the text 'old', which must be there, put as 'new' wherever it
    stands. Returns where the copy's 'carom.qml' is."""
    source = Path(TableView.__scene_file__)
    folder = Path(tempfile.mkdtemp('', 'scene-', self.__scratch_folder__))
    for name in os.listdir(source.parent):
      if name.endswith(('.qml', '.vert', '.frag')):
        shutil.copy(source.parent / name, folder / name)
    text = source.read_text()
    for old, new in swaps:
      self.assertIn(old, text)
      text = text.replace(old, new)
    copy = folder / source.name
    copy.write_text(text)
    return copy

  def sceneView(self, scene: Path | None) -> TableView:
    """A view by itself, no window round it, not yet shown: of the
    scene at 'scene', the view's own for 'None'. Closed again by
    'tearDown'."""
    view = TableView()
    if scene is not None:
      view.__scene_file__ = scene
    view.resize(1200, 800)
    self.__scene_views__.append(view)
    return view

  def sceneUp(self, view: TableView) -> TableView:
    """Shows 'view' live and returns it once its scene is in, without
    errors."""
    self.showLive(view)
    self.assertTrue(self.waitUntil(lambda: view.loaded, 30000))
    self.assertEqual(view.problems, ())
    self.wait(100)
    return view

  def raisedBy(self, view: TableView, most: int) -> tuple:
    """Shows 'view' live and returns what its loading raised, the
    error's kind and the error, within 'most' ms: raised in a slot, an
    error goes to Python's hook for errors no one caught, which prints
    it, and is the test's own meanwhile."""
    caught = []
    hook = sys.excepthook
    sys.excepthook = partial(self.errorKept, caught)
    try:
      self.showLive(view)
      self.waitUntil(lambda: True if caught or view.loaded else False,
                     most)
      self.wait(100)
    finally:
      sys.excepthook = hook
    self.assertEqual(len(caught), 1)
    return caught[0]

  @staticmethod
  def errorKept(caught: list, kind: type, error: BaseException,
                trace: object) -> None:
    """Keeps an error no one caught, its 'kind' and the 'error', in
    'caught'."""
    caught.append((kind, error))

  def hotbarOf(self, view: TableView) -> QQuickItem:
    """The hotbar of 'view', shown: the row of nine slots along the
    bottom."""
    for item in view.rootObject().childItems():
      slots = [child for child in item.childItems()
               if child.property('chosen') is not None]
      if len(slots) == 9 and item.isVisible():
        return item
    raise AssertionError('No hotbar is shown!')

  def shaftSeen(self, view: TableView, at: QPoint) -> int:
    """How many pixels of the view as it is drawn, in the slot whose
    middle is 'at', inside its rim, have the colour of the cue's maple
    shaft, clear or through a slot not wholly solid."""
    image = QWidget.grab(view).toImage()
    self.assertEqual(image.width(), view.width())
    count = 0
    for x in range(at.x() - 21, at.x() + 22):
      for y in range(at.y() - 21, at.y() + 22):
        colour = QColor(image.pixel(x, y))
        red, green, blue = colour.red(), colour.green(), colour.blue()
        if red > 180 and green > 150 and 80 < blue < 190 \
            and red - blue > 50:
          count += 1
    return count

  def pinSlots(self, view: TableView) -> list[QObject]:
    """The five places of the pins on the keglebillard table of 'view',
    each with its pin and the ghost that evaporates, by number."""
    slots = [child for child in view.rootObject().findChildren(QObject)
             if child.property('ghostAt') is not None]
    self.assertEqual(len(slots), 5)
    return slots

  @staticmethod
  def pinRows(view: TableView, gone: tuple) -> list:
    """The five pins standing on their spots, as a sample holds them
    ('TableView.setPins'), those numbered in 'gone' flown over a
    cushion and off the table."""
    kegle, pin = KegleTable(view.table), KeglePin()
    return [(k, x, y, pin.centre(), 1.0, 0.0, 0.0, 0.0,
             2.0 if k in gone else 0.0, -1.0)
            for k, (x, y) in enumerate(kegle.pinSpots())]

  def run_inventory_shows_cue(self) -> None:
    """The cue carried is drawn in its slot: in the hotbar's first slot
    while walking, and in the same slot of the open inventory; put
    away, its slot is no longer lit, the cue still drawn in it."""
    window = self.openWindow()
    view = self.walkIn(window)
    self.assertEqual(view.sceneValue('held'), 'cue')
    self.wait(100)
    slot = self.heldSlot(view)
    self.assertGreater(self.shaftSeen(view, slot), 30)
    QTest.keyClick(view, Qt.Key.Key_E)
    self.assertTrue(view.sceneValue('inventoryOpen'))
    self.wait(50)
    slot = self.heldSlot(view)
    self.assertGreater(self.shaftSeen(view, slot), 30)
    self.assertEqual(self.shaftSeen(view, slot + QPoint(62, 0)), 0)
    self.click(view, slot)
    self.wait(50)
    self.assertEqual(view.sceneValue('held'), '')
    self.assertGreater(self.shaftSeen(view, slot), 30)

  def run_hint_clear_of_hotbar(self) -> None:
    """Near a table, what E does there is said over the hotbar, clear
    of it: the words end above the slots, at either table."""
    window = self.openWindow()
    view = self.walkIn(window)
    for kind in ('kegler', 'carom'):
      x, z, _, _ = window.room.beside(kind)
      view.walkTo(x, z, 90.0, 0.0)
      self.wait(50)
      self.assertEqual(view.nearTable(), kind)
      words = ENGLISH.said('room.%s' % kind)
      hints = [item for item in view.rootObject().childItems()
               if item.property('text') == words and item.isVisible()]
      self.assertEqual(len(hints), 1)
      hint, hotbar = hints[0], self.hotbarOf(view)
      self.assertGreater(hint.height(), 20.0)
      foot = hint.mapToScene(QPointF(0.0, hint.height())).y()
      top = hotbar.mapToScene(QPointF(0.0, 0.0)).y()
      self.assertLessEqual(foot, top)
      self.assertGreater(foot, top - 40.0)
      self.assertAlmostEqual(
        hint.mapToScene(QPointF(0.5 * hint.width(), 0.0)).x(),
        0.5 * view.width(), 0)

  def run_corner_keeps_its_tap(self) -> None:
    """A tap on the corner, the table from above, is the corner's
    alone: it tells once where on the table, and the view behind the
    corner is asked for nothing under it, no ball hidden there taking
    the tap; a tap beside the corner is the view's still. Held on a
    copy of the scene in which every look for what lies under a point
    of the view ('View3D.pick') is counted, 'picks'."""
    counted = ('  signal pinTapped(int number)\n'
               '  property int picks: 0\n'
               '  function pickedAt(x, y) {\n'
               '    picks += 1\n'
               '    return view.pick(x, y)\n'
               '  }\n')
    view = self.sceneUp(self.sceneView(self.sceneCopy((
      ('view.pick(', 'root.pickedAt('),
      ('  signal pinTapped(int number)\n', counted)))))
    self.assertTrue(view.sceneValue('cornerShown'))
    corners = [item for item in view.rootObject().childItems()
               if item.isVisible() and any(
                 'Viewport' in child.metaObject().className()
                 for child in item.childItems())]
    self.assertEqual(len(corners), 1)
    corner = corners[0]
    self.assertGreater(corner.width(), 100.0)
    middle = corner.mapToScene(QPointF(
      0.5 * corner.width(), 0.5 * corner.height())).toPoint()
    taps = self.spy(view.tableTapped)
    self.click(view, middle)
    self.wait(100)
    self.assertEqual(taps.count, 1)
    x, y = taps.args
    self.assertAlmostEqual(x, 0.5 * view.table.width, -1)
    self.assertAlmostEqual(y, 0.5 * view.table.length, -1)
    self.assertEqual(int(view.sceneValue('picks')), 0)
    self.click(view, QPoint(view.width() // 3, 2 * view.height() // 3))
    self.wait(100)
    self.assertEqual(int(view.sceneValue('picks')), 1)

  def run_no_old_evaporation(self) -> None:
    """A pin flown over a cushion evaporates once, as it goes: its
    ghost fades and is gone. The game left and taken up again, the
    table laid out anew, all five pins stand and nothing evaporates;
    the same game set again leaves the pins as they lie. Nor does a
    pin evaporate that is off already as the scene is made."""
    view = self.sceneUp(self.sceneView(None))
    view.setKegler(True)
    self.wait(50)
    for slot in self.pinSlots(view):
      self.assertEqual(float(slot.property('fizzle')), 1.0)
    view.setPins(self.pinRows(view, ()))
    view.setPins(self.pinRows(view, (3, )))
    slots = self.pinSlots(view)
    fading = [slot for slot in slots if slot.property('off')]
    self.assertEqual(len(fading), 1)
    self.assertLess(float(fading[0].property('fizzle')), 0.5)
    self.assertTrue(self.waitUntil(
      lambda: float(fading[0].property('fizzle')) == 1.0, 10000))
    self.assertEqual(list(view.sceneValue('pinGone')),
                     [False, False, False, True, False])
    view.setKegler(True)
    self.assertEqual(list(view.sceneValue('pinGone')),
                     [False, False, False, True, False])
    view.setKegler(False)
    view.setKegler(True)
    self.wait(50)
    self.assertEqual(list(view.sceneValue('pinGone')), [False] * 5)
    self.assertEqual(list(view.sceneValue('pinShown')), [True] * 5)
    for slot in self.pinSlots(view):
      self.assertFalse(slot.property('off'))
      self.assertEqual(float(slot.property('fizzle')), 1.0)
    late = self.sceneView(None)
    late.setKegler(True)
    late.setPins(self.pinRows(late, (1, )))
    self.sceneUp(late)
    off = [slot for slot in self.pinSlots(late) if slot.property('off')]
    self.assertEqual(len(off), 1)
    self.assertEqual(float(off[0].property('fizzle')), 1.0)
    self.wait(300)
    self.assertEqual(float(off[0].property('fizzle')), 1.0)

  def run_broken_scene_is_loud(self) -> None:
    """A scene that cannot be made, here for a module it asks for that
    is not there, is not reported loaded: its loading raises, naming
    the scene's file and what Qt met; 'loaded' stays 'False' and
    'sceneLoaded' is not sent."""
    scene = self.sceneCopy((
      ('import QtQuick3D.Helpers\n',
       'import QtQuick3D.Helpers\nimport NoSuch.Module\n'), ))
    view = self.sceneView(scene)
    told = self.spy(view.sceneLoaded)
    kind, error = self.raisedBy(view, 30000)
    self.assertIs(kind, RuntimeError)
    self.assertIn(str(scene), str(error))
    self.assertIn('NoSuch.Module', str(error))
    self.assertNotEqual(view.problems, ())
    self.assertIsNone(view.rootObject())
    self.assertFalse(view.loaded)
    self.assertEqual(told.count, 0)

  def run_pictures_kept_apart(self) -> None:
    """The room's light and the hand's two pictures are written, whole,
    to the view's own folder among the user's cached files, and the
    scene reads them there: not to names every user of the machine
    shares in the temporary folder. A file that cannot be written
    raises, naming it, and the view is not reported loaded."""
    home = os.environ.get('XDG_CACHE_HOME')
    cache = os.path.join(self.__scratch_folder__, 'cache')
    os.environ['XDG_CACHE_HOME'] = cache
    self.addCleanup(self.cacheBack, home)
    view = self.sceneUp(self.sceneView(None))
    folder = view.pictureFolder()
    if sys.platform.startswith('linux'):
      self.assertEqual(folder.parent, Path(cache))
    self.assertNotEqual(folder, Path(tempfile.gettempdir()))
    names = (TableView.__room_name__, TableView.__hand_name__,
             TableView.__cue_name__)
    written = os.listdir(folder)
    for name in names:
      self.assertIn(name, written)
      self.assertNotIn('%s.%d' % (name, os.getpid()), written)
    for name in ('roomLight', 'handPicture', 'cuePicture'):
      path = Path(view.sceneValue(name).toLocalFile())
      self.assertEqual(path.parent, folder)
      self.assertGreater(path.stat().st_size, 1000)
    light = (folder / TableView.__room_name__).read_bytes()
    self.assertTrue(light.startswith(b'#?RADIANCE'))
    columns, rows = TableView.__room_size__
    self.assertEqual(len(light) - light.index(b'\n\n-Y'),
                     len(b'\n\n-Y %d +X %d\n' % (rows, columns))
                     + 4 * rows * columns)
    for name in (TableView.__hand_name__, TableView.__cue_name__):
      picture = QImage(str(folder / name))
      self.assertFalse(picture.isNull())
      self.assertGreater(picture.width(), 500)
    blocked = Path(self.__scratch_folder__) / 'blocked'
    blocked.write_text('a file where the folder would be')
    barred = self.sceneView(None)
    barred.pictureFolder = partial(Path, blocked)
    self.assertRaises(OSError, barred.roomFile)
    self.assertRaises(OSError, barred.handFile)
    self.assertRaises(OSError, barred.cueFile)
    told = self.spy(barred.sceneLoaded)
    kind, error = self.raisedBy(barred, 30000)
    self.assertTrue(issubclass(kind, OSError))
    self.assertIn(str(blocked), str(error))
    self.assertFalse(barred.loaded)
    self.assertEqual(told.count, 0)

  def run_shape_box(self) -> None:
    """A shape handed to the scene, 'Prism', tells the box round its
    triangles, the least and the most of each of 'x', 'y' and 'z'; one
    of no triangles a box of nothing, and no bytes."""
    rows = numpy.array([[k * 7.0 % 13.0 - 6.0, 5.0 - k, k * k % 11.0,
                         0.0, 1.0, 0.0] for k in range(30)])
    shape = Prism(rows)
    self.assertEqual(shape.boundsMin(), QVector3D(-6.0, -24.0, 0.0))
    self.assertEqual(shape.boundsMax(), QVector3D(6.0, 5.0, 9.0))
    self.assertEqual(shape.vertexData().size(), 30 * 24)
    shape.setMesh(numpy.zeros((0, 6)))
    self.assertEqual(shape.boundsMin(), QVector3D(0.0, 0.0, 0.0))
    self.assertEqual(shape.boundsMax(), QVector3D(0.0, 0.0, 0.0))
    self.assertEqual(shape.vertexData().size(), 0)
