"""
RunColourWindow covers the window of all the colours of a game (the
user: "There should be *one* menu for all colours for each game ... one
image always visible ... Then you select which thing to edit. Then two
colour selectors, primary and secondary would be permanently visible"),
'ColourWindow', by itself and beside the table. By itself: a thing
chosen by a click on it in the picture and on its name, both saying
which it is, nothing moving as another is, the colours left as they are
under the mouse; each selector set by its field, its strip, as written
and by a ready colour, telling of the colours on the way of a drag, once
a frame, and of the one kept as it is let go; a hue taken for black
marks; a drag given up by Escape, and by closing; the second selector
greyed out, saying why, for a ball without marks; the cushions in the
same as the cloth till they have their own; the default colours, and
every change undone and redone; the five languages, their words inside
their places; the window larger and lower, its first picture there at
once. Beside the table: the menu 'Colours', in the room for either
table; the colours of the scene's own materials, of the panel, both maps
and the boards following a colour as it is dragged, and it kept as it is
let go; each game's its own; a black ball's points to be read; what was
chosen before each game had colours of its own taken over, and what
cannot be read losing nothing else; the table's keys the table's, but
while a colour is typed; a shot rolling on and the game changed while
the window is open.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import json
import math
import tempfile
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QPointF, QSettings, Qt
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QWidget

from worQt.gaming.billiards import GAMES, BallDesign, Livery, Phrasebook
from worQt.gaming.billiards._colour_sums import contrastOf
from worQt.gaming.billiards.gui import BilliardsWindow, ColourSelector
from worQt.gaming.billiards.gui import ColourWindow
from worQt.gaming.billiards.gui import savedBallDesign, savedLiveries

from . import BilliardsWidgetTest

#  The names the billiards keep their settings under.
SETTINGS = ('worQt', 'billiards')
LEFT = Qt.MouseButton.LeftButton
#  Keglebillard dressed boldly, as nobody plays it.
BOLD = Livery('kegler', {'table': '#0f4f3a', 'pins': '#1a1817'},
              {'table': '#7b1e33', 'pins': '#c9a23a'})


class RunColourWindow(BilliardsWidgetTest):
  """Tests for 'ColourWindow', by itself and beside the table."""

  #  Twelve tests with the window by itself, some 2 s each, and nine with
  #  the billiards' window, 5 to 15 s each: offscreen some 90 s together
  #  on a busy machine (2026-12-27); the real display has not been timed.
  __time_out__ = 400.0

  #  The windows a test opened: 'tearDown' closes those it left showing.
  __opened_windows__ = ()

  def setUp(self) -> None:
    """The 'setUp' method keeps the settings in a folder of the test's
    own, the usual one put back after it: no test here reads or writes
    the user's."""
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
    """The 'tearDown' method closes the windows left showing."""
    opened, self.__opened_windows__ = self.__opened_windows__, ()
    try:
      for window in opened:
        if window.isVisible():
          window.close()
    finally:
      super().tearDown()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  DOMAIN SPECIFIC  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def openColours(self, livery: Livery,
                  design: BallDesign = BallDesign()) -> ColourWindow:
    """The window by itself, showing 'livery', its picture lit."""
    window = ColourWindow()
    self.__opened_windows__ = (*self.__opened_windows__, window)
    book = Phrasebook('en')
    window.showGame(livery, design,
                    book.kegler() if livery.game() == 'kegler' else book)
    self.showLive(window)
    self.assertTrue(self.waitUntil(window.view.isLit, 60000))
    return window

  def openWindow(self) -> BilliardsWindow:
    """The billiards' window, shown live, its scene loaded, its frames
    stopped."""
    window = BilliardsWindow()
    self.__opened_windows__ = (*self.__opened_windows__, window)
    self.showLive(window)
    self.assertTrue(self.waitUntil(lambda: window.view.loaded, 10000))
    window.frameTimer.stop()
    return window

  def placeOf(self, window: ColourWindow, thing: str) -> QPointF:
    """A place in the picture well inside 'thing'."""
    view = window.view
    for y in range(8, view.height() - 8, 6):
      for x in range(8, view.width() - 8, 6):
        if all(view.thingAt(x + dx, y + dy) == thing
               for dx, dy in ((0, 0), (5, 0), (-5, 0), (0, 5), (0, -5))):
          return QPointF(x, y)
    self.fail('no %s in the picture' % thing)

  def drag(self, widget: QWidget, *points: QPointF) -> None:
    """Presses the left button at the first of 'points' and drags on to
    the others, the button held at the last, till the last is told
    of."""
    self._sendMouse(widget, QEvent.Type.MouseButtonPress, points[0], LEFT,
                    LEFT)
    for point in points[1:]:
      self._sendMouse(widget, QEvent.Type.MouseMove, point,
                      Qt.MouseButton.NoButton, LEFT)
    self.wait(40)

  def letGo(self, widget: QWidget, point: QPointF) -> None:
    """Lets the left button go at 'point'."""
    self._sendMouse(widget, QEvent.Type.MouseButtonRelease, point, LEFT,
                    Qt.MouseButton.NoButton)

  def actionOf(self, menu: object, text: str) -> object:
    """The action of 'menu' saying 'text'."""
    return next(action for action in menu.actions()
                if action.text() == text)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  TESTS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def run_chosen(self) -> None:
    """A thing is chosen by a click on it in the picture and by its
    name, both saying which it is, the selectors titled with what they
    colour and showing its colours; the thing under the mouse has a line
    round it and its colours as they are; and nothing moves whatever is
    chosen. Three-cushion has no pins."""
    window = self.openColours(BOLD)
    view, buttons = window.view, window.buttons()
    self.assertEqual(window.windowTitle(), 'Colours of keglebillard')
    parts = (view, *buttons.values(), window.first, window.second,
             window.first.shades, window.second.written, window.marks,
             window.marks.kinds, *window.marks.shapes.buttons().values(),
             window.undoButton, window.redoButton, window.allButton)
    places = [part.geometry() for part in parts]
    titles = {'table': ('Cloth', 'Cushions'), 'white': ('Ball', 'Marks'),
              'yellow': ('Ball', 'Marks'), 'red': ('Ball', 'Marks'),
              'pins': ('Pins', 'Collar rings')}
    self.assertEqual(window.thing(), 'table')
    for take in (lambda thing: self.click(view, self.placeOf(window, thing)),
                 lambda thing: self.click(buttons[thing])):
      for thing in ('red', 'pins', 'white', 'yellow', 'table'):
        take(thing)
        self.wait(10)
        self.assertEqual((window.thing(), view.chosen), (thing, thing))
        self.assertEqual([name for name, button in buttons.items()
                          if button.checked], [thing])
        self.assertEqual((window.first.title, window.second.title),
                         titles[thing])
        self.assertEqual(window.first.colour, BOLD.primaryOf(thing))
        if BOLD.hasSecondary(thing):
          self.assertEqual(window.second.colour, BOLD.secondaryOf(thing))
        self.assertEqual([part.geometry() for part in parts], places)
    plain = view.grab().toImage()
    pin = self.placeOf(window, 'pins')
    self.move(view, pin)
    self.assertEqual(view.hovered, 'pins')
    under = view.grab().toImage()
    self.assertNotEqual(under, plain)
    self.assertEqual(under.pixelColor(pin.toPoint()),
                     plain.pixelColor(pin.toPoint()))
    view.leaveEvent(QEvent(QEvent.Type.Leave))
    self.assertEqual(view.grab().toImage(), plain)
    window.showGame(Livery(), BallDesign(), Phrasebook())
    self.assertEqual(window.windowTitle(), 'Colours of three-cushion')
    self.assertFalse(buttons['pins'].isVisible())
    self.assertTrue(self.waitUntil(view.isLit, 60000))
    self.assertEqual(window.first.colour, '#1593d2')
    with self.assertRaises(ValueError):
      window.chooseThing('pins')
    self.wait(10)
    self.assertEqual(window.first.geometry(), places[parts.index(
      window.first)])

  def run_dragged(self) -> None:
    """Both selectors follow the mouse in the field and on the strip: the
    colours on the way are told as dragged, once a frame, and the last as
    taken once the button is let go; past the edge it is held to it; a
    colour without a hue keeps the hue it was dragged from; a ready colour
    is taken by a click. The picture shows each at once."""
    window = self.openColours(Livery('kegler'))
    window.chooseThing('pins')
    dragged, taken = (self.spy(signal) for signal in (
      window.liveryDragged, window.liveryTaken))
    for selector, colourOf in ((window.first, Livery.primaryOf),
                               (window.second, Livery.secondaryOf)):
      shades, hues = selector.shades, selector.hues
      before = window.view.grab().toImage()
      told, kept = dragged.count, taken.count
      self.drag(shades, shades.pointOf(0.5, 0.5), shades.pointOf(0.7, 0.8),
                shades.pointOf(1.0, 1.0))
      #  On a busy machine several moves are told as one, the last always.
      self.assertTrue(self.waitUntil(
        lambda: dragged.args[0] == window.livery(), 2000))
      self.assertIn(dragged.count, (told + 1, told + 2, told + 3))
      self.assertEqual(taken.count, kept)
      livery = window.livery()
      hue = shades.hue
      self.assertEqual(dragged.args[0], livery)
      self.assertEqual(colourOf(livery, 'pins'), selector.colour)
      self.assertEqual(selector.written.colour, selector.colour)
      self.assertNotEqual(window.view.grab().toImage(), before)
      far = QPointF(shades.width() + 90.0, -60.0)
      told = dragged.count
      self.letGo(shades, far)
      self.wait(40)
      self.assertEqual((dragged.count, taken.count), (told, kept + 1))
      self.assertEqual(taken.args[0], livery)
      #  Down to black and along it, the hue stays; up again it is the
      #  same.
      self.drag(shades, shades.pointOf(1.0, 0.0), shades.pointOf(0.0, 0.0),
                shades.pointOf(1.0, 1.0))
      self.letGo(shades, shades.pointOf(1.0, 1.0))
      self.assertEqual(shades.hue, hue)
      self.assertEqual(window.livery(), livery)
      self.drag(hues, hues.pointOf(0.1), hues.pointOf(1.0 / 3.0))
      self.assertAlmostEqual(shades.hue, 1.0 / 3.0, 2)
      self.assertGreater(int(selector.colour[3:5], 16), 250)
      green = selector.colour
      self.letGo(hues, hues.pointOf(1.0 / 3.0))
      self.assertEqual(colourOf(taken.args[0], 'pins'), green)
      swatches = selector.swatches
      count = dragged.count
      self.click(swatches, swatches.boxOf(2).center().toPoint())
      self.assertEqual(selector.colour, swatches.colours()[2])
      self.assertEqual(swatches.colour, selector.colour)
      self.assertEqual(colourOf(taken.args[0], 'pins'), selector.colour)
      self.assertEqual(dragged.count, count)
    self.assertEqual(window.livery().things(), BOLD.things())
    #  A mouse that tells a thousand times a second is not told on.
    shades, count = window.first.shades, dragged.count
    self.drag(shades, *(shades.pointOf(0.004 * k, 0.5) for k in range(200)))
    self.assertLess(dragged.count - count, 40)
    self.assertEqual(dragged.args[0], window.livery())
    self.letGo(shades, shades.pointOf(0.796, 0.5))

  def run_typed(self) -> None:
    """A colour is read and typed as it is written: a click marks it, the
    first digit replaces it, the sixth takes it and leaves the field, the
    '#' may be left out; three and Enter take the short way; Escape and
    leaving give up what is no colour yet; what is no digit is not taken;
    copied and pasted as anywhere."""
    window = self.openColours(Livery())
    window.chooseThing('red')
    taken = self.spy(window.liveryTaken)
    for selector, colourOf in ((window.first, Livery.primaryOf),
                               (window.second, Livery.secondaryOf)):
      written, kept = selector.written, taken.count
      self.click(written)
      self.assertTrue(written.hasFocus())
      QTest.keyClicks(written, '1B4x')
      self.assertEqual(written.shownText, '1B4')
      self.assertEqual(taken.count, kept)
      QTest.keyClicks(written, 'fc4')
      self.assertEqual(selector.colour, '#1b4fc4')
      self.assertEqual(colourOf(taken.args[0], 'red'), '#1b4fc4')
      self.assertEqual((taken.count, written.shownText),
                       (kept + 1, '#1b4fc4'))
      self.assertFalse(written.hasFocus())
      self.click(written)
      QTest.keyClicks(written, '#0a0')
      QTest.keyClick(written, Qt.Key.Key_Return)
      self.assertEqual(selector.colour, '#00aa00')
      self.assertFalse(written.hasFocus())
      self.click(written)
      QTest.keyClicks(written, '123')
      QTest.keyClick(written, Qt.Key.Key_Backspace)
      self.assertEqual(written.shownText, '12')
      QTest.keyClick(written, Qt.Key.Key_Escape)
      self.assertEqual((selector.colour, written.shownText),
                       ('#00aa00', '#00aa00'))
      self.assertTrue(window.isVisible())
      self.click(written)
      QTest.keyClick(written, Qt.Key.Key_C,
                     Qt.KeyboardModifier.ControlModifier)
      self.assertEqual(QGuiApplication.clipboard().text(), '#00aa00')
      for text, colour in ((' #AABBCC\n', '#aabbcc'), ('no', '#aabbcc'),
                           ('123', '#112233')):
        QGuiApplication.clipboard().setText(text)
        self.click(written)
        QTest.keyClick(written, Qt.Key.Key_V,
                       Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(selector.colour, colour)
      self.click(written)
      QTest.keyClicks(written, 'ab')
      written.clearFocus()
      self.assertEqual(written.shownText, '#112233')
    with self.assertRaises(ValueError):
      window.first.written.colour = 'red'
    QTest.keyClick(window, Qt.Key.Key_Escape)
    self.assertFalse(window.isVisible())

  def run_no_second(self) -> None:
    """Keglebillard's plain white, and any ball while the balls carry no
    marks, has no second colour: its selector is there, greyed out,
    saying why, and takes nothing; the first is the ball's as ever."""
    window = self.openColours(Livery('kegler'))
    second, taken = window.second, self.spy(window.liveryTaken)
    self.assertTrue(second.isEnabled())
    window.chooseThing('white')
    self.assertTrue(second.isVisible())
    self.assertFalse(second.isEnabled())
    self.assertIn('plain white', second.shades.reason)
    self.assertEqual(second.title, 'Marks')
    place = second.shades.mapTo(window, second.shades.rect().center())
    QTest.mouseClick(window.windowHandle(), LEFT,
                     Qt.KeyboardModifier.NoModifier, place)
    self.assertEqual(taken.count, 0)
    self.click(window.first.swatches,
               window.first.swatches.boxOf(1).center().toPoint())
    self.assertEqual(window.livery().primaryOf('white'), '#ffffff')
    window.chooseThing('yellow')
    self.assertTrue(second.isEnabled())
    self.assertEqual(second.shades.reason, '')
    window.showGame(window.livery(), BallDesign.plain(),
                    Phrasebook().kegler())
    self.assertFalse(second.isEnabled())
    self.assertIn('menu Balls', second.shades.reason)
    window.chooseThing('pins')
    self.assertTrue(second.isEnabled())
    self.assertTrue(self.waitUntil(window.view.isLit, 60000))

  def run_cushions(self) -> None:
    """The cushions go with the cloth, the box beside them ticked, both
    selectors moving as one, until they are given their own colour or
    the box is cleared; ticked again they are the cloth's. The box is
    the table's alone."""
    window = self.openColours(Livery())
    first, second, tie = window.first, window.second, window.second.tie
    self.assertTrue(tie.isVisible() and tie.checked)
    shades = first.shades
    self.drag(shades, shades.pointOf(0.4, 0.4))
    self.assertEqual(second.colour, first.colour)
    self.assertTrue(tie.checked)
    self.letGo(shades, shades.pointOf(0.4, 0.4))
    cloth = first.colour
    self.click(tie)
    self.assertFalse(tie.checked)
    self.assertEqual(window.livery().secondaryOf('table'), cloth)
    self.click(first.swatches, first.swatches.boxOf(3).center().toPoint())
    self.assertEqual((first.colour, second.colour), ('#1e7a3c', cloth))
    self.click(tie)
    self.assertEqual(second.colour, '#1e7a3c')
    self.click(second.swatches, second.swatches.boxOf(5).center().toPoint())
    self.assertFalse(tie.checked)
    self.assertEqual(window.livery().saved(), [
      'carom', {'table': '#1e7a3c'}, {'table': '#7b1e33'}])
    window.chooseThing('red')
    self.assertFalse(tie.isVisible())

  def run_defaults(self) -> None:
    """One button gives the thing chosen its default colours, one all of
    them; each greyed out while there is nothing to change, the first
    naming the thing."""
    window = self.openColours(BOLD.withPrimary('red', '#1b4fc4'))
    default, every = window.defaultButton, window.allButton
    self.assertEqual((default.text, every.text),
                     ('Table: default colours', 'All default colours'))
    self.click(default)
    self.assertTrue(window.livery().isMade('table'))
    self.assertFalse(default.isEnabled())
    window.chooseThing('white')
    self.assertEqual(default.text, 'White ball: default colours')
    self.assertFalse(default.isEnabled())
    window.chooseThing('red')
    self.assertTrue(default.isEnabled())
    self.click(every)
    self.assertEqual(window.livery(), Livery('kegler'))
    self.assertFalse(default.isEnabled() or every.isEnabled())
    self.assertEqual(window.first.colour, '#c4141b')

  def run_undone(self) -> None:
    """Every change kept is undone and redone, by the buttons and by the
    keys, all the default colours in one click too, and is told as taken
    each time; a drag is one change; a new change ends the way forth; and
    each game goes its own ways."""
    window = self.openColours(BOLD)
    undo, redo = window.undoButton, window.redoButton
    taken, control = self.spy(window.liveryTaken), (
      Qt.KeyboardModifier.ControlModifier)
    self.assertFalse(undo.isEnabled() or redo.isEnabled())
    self.click(window.allButton)
    self.assertEqual(window.livery(), Livery('kegler'))
    self.click(undo)
    self.assertEqual((window.livery(), taken.args[0], taken.count),
                     (BOLD, BOLD, 2))
    self.assertFalse(undo.isEnabled())
    self.click(redo)
    self.assertEqual(window.livery(), Livery('kegler'))
    QTest.keyClick(window, Qt.Key.Key_Z, control)
    self.assertEqual(window.livery(), BOLD)
    shades = window.first.shades
    self.drag(shades, shades.pointOf(0.2, 0.5), shades.pointOf(0.6, 0.7),
              shades.pointOf(0.9, 0.9))
    self.letGo(shades, shades.pointOf(0.9, 0.9))
    red = window.livery()
    self.assertFalse(redo.isEnabled())
    self.click(window.first.swatches,
               window.first.swatches.boxOf(6).center().toPoint())
    self.click(undo)
    self.assertEqual(window.livery(), red)
    window.showGame(Livery(), BallDesign(), Phrasebook())
    self.assertFalse(undo.isEnabled() or redo.isEnabled())
    window.showGame(red, BallDesign(), Phrasebook().kegler())
    self.assertTrue(redo.isEnabled())
    self.click(undo)
    self.assertEqual(window.livery(), BOLD)
    self.assertEqual(window.first.colour, BOLD.primaryOf('table'))
    count = taken.count
    QTest.keyClick(window, Qt.Key.Key_Z, control)
    self.assertEqual((window.livery(), taken.count), (BOLD, count))

  def run_drag_given_up(self) -> None:
    """Escape in the middle of a drag gives it up: the colours are as
    before it, told so, nothing kept, and the mouse chooses nothing more
    till it is pressed again; the window stays. So does closing the
    window. Without a drag Escape closes it."""
    window = self.openColours(Livery())
    dragged, taken = (self.spy(signal) for signal in (
      window.liveryDragged, window.liveryTaken))
    for part, first, then in (
        (window.first.shades, (0.3, 0.3), (0.2, 0.9)),
        (window.second.hues, (0.2,), (0.4,))):
      self.drag(part, part.pointOf(*first), part.pointOf(*then))
      self.assertNotEqual(window.livery(), Livery())
      QTest.keyClick(window, Qt.Key.Key_Escape)
      self.assertTrue(window.isVisible())
      self.assertEqual((window.livery(), dragged.args[0]),
                       (Livery(), Livery()))
      self.assertEqual(window.first.colour, '#1593d2')
      self._sendMouse(part, QEvent.Type.MouseMove, part.pointOf(*first),
                      Qt.MouseButton.NoButton, LEFT)
      self.letGo(part, part.pointOf(*first))
      self.wait(40)
      self.assertEqual((window.livery(), taken.count), (Livery(), 0))
    self.assertFalse(window.undoButton.isEnabled())
    shades = window.first.shades
    self.drag(shades, shades.pointOf(0.3, 0.3))
    window.close()
    self.assertEqual((window.livery(), dragged.args[0], taken.count),
                     (Livery(), Livery(), 0))
    window.show()
    QTest.keyClick(window, Qt.Key.Key_Escape)
    self.assertFalse(window.isVisible())

  def run_hue_of_black(self) -> None:
    """The marks as made are black, a colour of no hue: the strip stands
    at red whatever was chosen before, and a hue taken from it comes in
    a shade that shows it, as deep and light from there on; a pale
    colour that shows its hue keeps its shade."""
    window = self.openColours(Livery())
    second = window.second
    self.assertGreater(second.hues.hue, 0.5)
    window.chooseThing('red')
    self.assertEqual((second.colour, second.hues.hue), ('#0e0e0e', 0.0))
    hues = second.hues
    self.drag(hues, hues.pointOf(0.1), hues.pointOf(1.0 / 3.0))
    red, green, blue = (int(second.colour[k:k + 2], 16) for k in (1, 3, 5))
    self.assertGreater(green, 2 * max(red, blue))
    depth, light = second.shades.depth, second.shades.light
    self.letGo(hues, hues.pointOf(1.0 / 3.0))
    self.drag(hues, hues.pointOf(0.6))
    self.assertEqual((second.shades.depth, second.shades.light),
                     (depth, light))
    self.letGo(hues, hues.pointOf(0.6))
    window.chooseThing('white')
    ivory = window.first.shades
    before = ivory.depth, ivory.light
    self.drag(window.first.hues, window.first.hues.pointOf(0.5))
    self.assertEqual((ivory.depth, ivory.light), before)
    self.letGo(window.first.hues, window.first.hues.pointOf(0.5))

  def run_any_size(self) -> None:
    """The window opens with a picture at once, a rough one till the
    whole is lit; made larger, the picture and both selectors are, and it
    is lit anew; made as low as it goes, everything is still there."""
    window = ColourWindow()
    self.__opened_windows__ = (*self.__opened_windows__, window)
    window.showGame(BOLD, BallDesign(), Phrasebook().kegler())
    window.show()
    self.assertFalse(window.view.isLit())
    self.assertEqual(len(window.view.images()), 1)
    self.assertTrue(self.waitUntil(window.view.isLit, 60000))
    self.assertEqual(len(window.view.images()), 2)
    wide, tall = window.width(), window.height()
    self.assertLessEqual(wide, 800)
    self.assertLessEqual(tall, 890)
    view, first = window.view.size(), window.first.width()
    window.resize(wide + 300, tall + 160)
    self.wait(20)
    self.assertTrue(self.waitUntil(window.view.isLit, 60000))
    self.assertEqual(window.view.height(), view.height() + 160)
    self.assertEqual(window.view.width(), view.width() + 300)
    self.assertEqual(window.first.width(), first + 150)
    self.assertEqual(window.first.width(), window.second.width())
    window.resize(10, 10)
    self.wait(20)
    self.assertTrue(self.waitUntil(window.view.isLit, 60000))
    self.assertLess(window.height(), 770)
    for thing in BOLD.things():
      self.click(window.view, self.placeOf(window, thing))
      self.assertEqual(window.thing(), thing)

  def run_worded(self) -> None:
    """The window speaks each language, every word inside its place,
    and nothing in it moves or grows with them."""
    window = self.openColours(BOLD)
    size, names = window.size(), {}
    for language in Phrasebook.languages():
      window.showGame(BOLD, BallDesign(), Phrasebook(language).kegler())
      for thing in BOLD.things():
        window.chooseThing(thing)
        self.wait(10)
        self.assertEqual(window.size(), size, (language, thing))
        ways = (window.defaultButton, window.undoButton,
                window.redoButton, window.allButton)
        for button in (*window.buttons().values(), *ways):
          self.assertGreaterEqual(button.width(),
                                  button.sizeHint().width() - 8,
                                  (language, button.text))
        for left, right in zip(ways, ways[1:]):
          self.assertLess(left.geometry().right(), right.geometry().left(),
                          (language, thing))
        self.assertGreaterEqual(window.second.tie.width(),
                                window.second.tie.sizeHint().width(),
                                language)
      marks = window.marks
      for row in (marks.kinds, marks.counts, marks.sizes, marks.shapes):
        for button in row.buttons().values():
          self.assertGreaterEqual(button.width(),
                                  button.sizeHint().width() - 20,
                                  (language, button.text))
        self.assertLessEqual(
          max(button.geometry().right() for button in
              row.buttons().values()), row.width())
      title = marks.shapes.font.metrics.horizontalAdvance(
        marks.shapes.title)
      self.assertLess(marks.shapes.x() + title + 8, marks.rounding.x(),
                      language)
      self.assertLess(marks.rounding.geometry().bottom(), marks.shapes.y()
                      + marks.shapes.buttons()[2].y())
      names[language] = (window.windowTitle(),
                         window.buttons()['yellow'].text)
    self.assertEqual(names, {
      'en': ('Colours of keglebillard', 'Marked white'),
      'da': ('Farver i keglebillard', 'Mærket hvid'),
      'fr': ('Couleurs du billard à quilles', 'Blanche pointée'),
      'ko': ('케글러 색상', '표시된 흰 공'),
      'nl-BE': ('Kleuren van kegelbiljart', 'Gemerkte witte')})

  def run_marks(self) -> None:
    """The marks on the balls are chosen here too (the user: "The mark
    types/amounts must be in the colour menu as well"): their kind, how
    many, their size and shape and round corners or sharp, whatever thing
    is chosen; what a kind has no use for greyed out; the choice in use
    lit; the picture showing it at once; circles made rectangles again
    are bars, not squares as round as circles; each choice told as taken
    once, undone and redone in its turn among the colours', these left
    alone."""
    window = self.openColours(Livery())
    marks = window.marks
    taken, colours = (self.spy(signal) for signal in (
      window.designTaken, window.liveryTaken))
    rows = marks.kinds, marks.counts, marks.sizes, marks.shapes

    def lit() -> tuple:
      """The choice lit in each row."""
      return tuple(next((key for key, button in row.buttons().items()
                         if button.checked), None) for row in rows)

    def usable() -> tuple:
      """Which rows, and the box, can be used."""
      return tuple(each.isEnabled() for each in (*rows, marks.rounding))

    def take(row: QWidget, key: object) -> BallDesign:
      """Clicks 'key' in 'row' and returns the design come of it, told
      of once."""
      count = taken.count
      self.click(row.buttons()[key])
      self.assertEqual((taken.count, taken.args[0]),
                       (count + 1, window.design()))
      return window.design()

    self.assertEqual(window.thing(), 'table')
    self.assertEqual(lit(), ('rectangles', 6, 2, 2))
    self.assertEqual((usable(), marks.rounding.checked), ((True,) * 5, True))
    before = window.view.grab().toImage()
    self.assertEqual(take(marks.counts, 12), BallDesign().withCount(12))
    self.assertTrue(self.waitUntil(window.view.isLit, 60000))
    self.assertNotEqual(window.view.grab().toImage(), before)
    self.assertEqual(take(marks.kinds, 'circles').halves(),
                     (5.5, 5.5, 5.5))
    self.assertEqual(usable(), (True, True, True, False, False))
    self.assertEqual(take(marks.sizes, 1).length(), 7.5)
    self.assertEqual(take(marks.kinds, 'none').shown(), 0)
    self.assertEqual(usable(), (True, False, False, False, False))
    window.chooseThing('red')
    self.assertFalse(window.second.isEnabled())
    bars = take(marks.kinds, 'rectangles')
    self.assertTrue(window.second.isEnabled())
    self.assertEqual((bars.length(), lit()),
                     (20.0, ('rectangles', 12, 1, 2)))
    self.assertEqual(take(marks.shapes, 0).width(), 20.0)
    self.click(marks.rounding)
    square = window.design()
    self.assertEqual((square.corners(), taken.args[0]), (0.0, square))
    self.click(window.first.swatches,
               window.first.swatches.boxOf(5).center().toPoint())
    blue = window.livery()
    self.assertEqual((colours.count, blue.primaryOf('red')),
                     (1, '#1b4fc4'))
    self.click(window.undoButton)
    self.assertEqual((window.livery(), window.design()),
                     (Livery(), square))
    self.click(window.undoButton)
    self.assertEqual(window.design(), square.withRound(True))
    self.assertTrue(marks.rounding.checked)
    self.click(window.undoButton)
    self.assertEqual((window.design(), taken.args[0]), (bars, bars))
    for _ in range(3):
      self.click(window.redoButton)
    self.assertEqual((window.livery(), window.design()), (blue, square))
    self.assertFalse(window.redoButton.isEnabled())
    count = taken.count
    window.showGame(blue, BallDesign.dotted(), Phrasebook('da'))
    self.assertEqual((lit(), marks.kinds.title, taken.count),
                     (('circles', 6, 1, None), 'Mærker', count))

  def run_marks_on_the_table(self) -> None:
    """Marks chosen in the window are on the balls on the table at once
    and kept for the next run, the menu 'Balls' ticks them, and one
    chosen in that menu is lit in the window and undone there."""
    window = self.openWindow()
    colours, view = window.colours, window.view
    window.showColours()
    self.assertTrue(self.waitUntil(colours.view.isLit, 60000))
    self.click(colours.marks.counts.buttons()[8])
    self.click(colours.marks.kinds.buttons()['circles'])
    design = BallDesign().withCount(8).withKind('circles')
    self.assertEqual((window.ballDesign(), savedBallDesign('carom')),
                     (design, design))
    self.assertEqual((view.sceneValue('dotCount'),
                      view.sceneValue('dotLong')), (8, 5.5))
    menu = self.actionOf(window.mainMenuBar, 'Balls').menu()
    sizes = self.actionOf(menu, 'Size').menu()
    self.assertEqual([action.text() for action in sizes.actions()
                      if action.isChecked()], ['Large'])
    self.actionOf(sizes, 'Small').trigger()
    self.assertEqual(view.sceneValue('dotLong'), 2.5)
    self.assertTrue(colours.marks.sizes.buttons()[0].checked)
    self.click(colours.undoButton)
    self.assertEqual((window.ballDesign(), savedBallDesign('carom')),
                     (design, design))
    self.assertEqual(view.sceneValue('dotLong'), 5.5)
    window.close()

  def run_marks_by_game(self) -> None:
    """Each game has marks of its own (the user: "They have to be
    independently editable"): those chosen for one are on its balls, kept
    for the next run and undone, and the other's stay as they are; in the
    room too, where the menu 'Balls' says whose they are. Marks kept
    before each game had its own were both games'."""
    window = self.openWindow()
    colours, view = window.colours, window.view

    def found() -> tuple:
      """Both games' marks, as they are and as they are kept."""
      now = tuple(window.ballDesign(game) for game in GAMES)
      self.assertEqual(tuple(savedBallDesign(game) for game in GAMES), now)
      return now

    window.showColours()
    self.assertTrue(self.waitUntil(colours.view.isLit, 60000))
    self.click(colours.marks.counts.buttons()[12])
    many, made = BallDesign().withCount(12), BallDesign()
    self.assertEqual(found(), (many, made))
    self.assertEqual(view.sceneValue('dotCount'), 12)
    window.setKind('kegler')
    self.assertEqual(colours.design(), made)
    self.assertTrue(colours.marks.counts.buttons()[6].checked)
    self.assertEqual(view.sceneValue('dotCount'), 6)
    self.click(colours.marks.kinds.buttons()['circles'])
    round_ = made.withKind('circles')
    self.assertEqual(found(), (many, round_))
    self.assertEqual(view.sceneValue('dotRound'), round_.halves()[2])
    window.setKind('carom')
    self.assertEqual((colours.design(), view.sceneValue('dotCount')),
                     (many, 12))
    self.click(colours.undoButton)
    self.assertEqual(found(), (made, round_))
    self.assertFalse(colours.history.canUndo('carom'))
    self.assertTrue(colours.history.canUndo('kegler'))
    self.click(colours.redoButton)
    window.enterRoom()
    for game, title in (('kegler', 'Balls (Kegler)'),
                        ('carom', 'Balls (Three-cushion)')):
      window.showColours(game)
      menu = self.actionOf(window.mainMenuBar, title).menu()
      self.actionOf(self.actionOf(menu, 'Size').menu(), 'Small').trigger()
    self.assertEqual(found(), (many.withSize(0), round_.withSize(0)))
    settings = QSettings(*SETTINGS)
    settings.setValue('marks', json.dumps(many.saved()))
    settings.sync()
    self.assertEqual([savedBallDesign(game) for game in GAMES],
                     [many, many])
    window.close()

  def run_selector_alone(self) -> None:
    """A selector shows a colour told and tells of nothing; white, grey
    and black leave the hue where it was."""
    selector = ColourSelector()
    self.__opened_windows__ = (*self.__opened_windows__, selector)
    self.showLive(selector)
    told = [self.spy(signal) for signal in (selector.colourDragged,
                                            selector.colourTaken)]
    selector.colour = '#2040ff'
    hue = selector.shades.hue
    for colour in ('#808080', '#000000', '#ffffff'):
      selector.colour = colour
      self.assertEqual(selector.written.colour, colour)
      self.assertEqual(selector.shades.hue, hue)
    self.assertEqual((selector.shades.depth, selector.shades.light),
                     (0.0, 1.0))
    self.assertEqual([each.count for each in told], [0, 0])

  def run_menu(self) -> None:
    """The menu 'Colours' opens the window of the game played, beside
    the table and not barring it, and undoes all its colours; the menu
    'Table' is gone, and the colours from the menu 'Balls'. The window
    changes with the game, and closes with the table's."""
    window = self.openWindow()
    bar, colours = window.mainMenuBar, window.colours
    titles = [action.text() for action in bar.actions()]
    self.assertIn('Colours', titles)
    self.assertNotIn('Table', titles)
    balls = self.actionOf(bar, 'Balls').menu()
    self.assertEqual([action.text() for action in balls.actions()
                      if not action.isSeparator()],
                     ['As on the Korean tour', 'Six dots, as before',
                      'Marks', 'Marks a ball', 'Size', 'Shape'])
    menu = self.actionOf(bar, 'Colours').menu()
    self.assertFalse(colours.isVisible())
    self.assertFalse(self.actionOf(menu, 'All default colours')
                     .isEnabled())
    self.actionOf(menu, 'Colours of three-cushion').trigger()
    self.assertTrue(colours.isVisible() and colours.isWindow())
    self.assertFalse(colours.isModal())
    self.assertTrue(self.waitUntil(colours.view.isLit, 60000))
    colours.first.written.colourTyped.emit('#1e7a3c')
    default = self.actionOf(menu, 'All default colours')
    self.assertTrue(default.isEnabled())
    window.setKind('kegler')
    self.assertEqual(colours.windowTitle(), 'Colours of keglebillard')
    self.assertEqual(colours.livery(), Livery('kegler'))
    self.assertTrue(colours.buttons()['pins'].isVisible())
    self.assertFalse(default.isEnabled())
    self.assertEqual([action.text() for action in menu.actions()
                      if action.isVisible() and not action.isSeparator()],
                     ['Colours of keglebillard', 'All default colours'])
    window.setKind('carom')
    self.assertEqual(colours.first.colour, '#1e7a3c')
    default.trigger()
    self.assertEqual(colours.first.colour, '#1593d2')
    self.assertEqual(savedLiveries(), (Livery(), Livery('kegler')))
    self.click(colours.undoButton)
    self.assertEqual(savedLiveries()[0].primaryOf('table'), '#1e7a3c')
    self.click(colours.redoButton)
    window.setLanguage('da')
    self.assertEqual(menu.title(), 'Farver')
    self.assertEqual(colours.windowTitle(), 'Farver i 3-bande')
    window.close()
    self.assertFalse(colours.isVisible())

  def run_room(self) -> None:
    """Walking the room, where both tables stand, the menu has the
    colours of either, whichever was played last, the window staying with
    the one chosen; its colours show on that table and are kept. At a
    table again the menu and the window are its game's."""
    window = self.openWindow()
    view, colours = window.view, window.colours
    menu = self.actionOf(window.mainMenuBar, 'Colours').menu()

    def offered() -> list:
      """What the menu offers."""
      return [action.text() for action in menu.actions()
              if action.isVisible() and not action.isSeparator()]

    window.enterRoom()
    self.assertEqual(offered(), ['Colours of three-cushion',
                                 'Colours of keglebillard'])
    self.actionOf(menu, 'Colours of keglebillard').trigger()
    self.assertEqual(colours.windowTitle(), 'Colours of keglebillard')
    self.assertEqual(colours.buttons()['yellow'].text, 'Marked white')
    colours.chooseThing('pins')
    self.click(colours.first.swatches,
               colours.first.swatches.boxOf(4).center().toPoint())
    self.assertEqual(colours.livery().game(), 'kegler')
    self.assertEqual(view.sceneValue('pinWood').name(), '#1a1817')
    self.assertEqual(savedLiveries()[1].primaryOf('pins'), '#1a1817')
    window.setBallDesign(BallDesign.dotted())
    self.assertEqual(colours.livery().game(), 'kegler')
    self.actionOf(menu, 'Colours of three-cushion').trigger()
    self.assertEqual(colours.livery(), Livery())
    window.sitDown('kegler', 'sandbox')
    self.assertEqual(offered(), ['Colours of keglebillard',
                                 'All default colours'])
    self.assertEqual(colours.livery().game(), 'kegler')
    window.sitDown('carom', 'sandbox')
    self.assertEqual(colours.livery(), Livery())
    self.assertEqual(offered()[0], 'Colours of three-cushion')

  def run_scene_materials(self) -> None:
    """The scene's own materials have the colours, not its properties
    alone: with no two things alike, each game's bed, cushions, balls,
    marks, pins and rings are found on as many pieces as there are of
    them, both tables' whichever is played, and none of the balls of the
    other game."""
    window = self.openWindow()
    view, names = window.view, {}
    for shade, game in enumerate(GAMES, 1):
      livery = Livery(game)
      for index, thing in enumerate(livery.things(), 1):
        for part, change in ((1, Livery.withPrimary),
                             (2, Livery.withSecondary)):
          if part == 1 or livery.hasSecondary(thing):
            colour = '#%02x%02x%02x' % (
              16 * shade + 120 * (index % 2), 50 * index, 90 * part)
            livery = change(livery, thing, colour)
            names[colour] = (game, thing, part)
      window.setLivery(livery)

    def worn() -> dict:
      """How many of the scene's pieces have each colour, by what it
      is of and the property it is in."""
      found = {}
      for piece in view.rootObject().findChildren(QObject):
        for name in ('baseColor', 'body', 'dots', 'tint'):
          colour = piece.property(name)
          of = names.get(colour.name()) if isinstance(
            colour, QColor) else None
          if of is not None:
            found[*of, name] = found.get((*of, name), 0) + 1
      return found

    for game in GAMES:
      window.setKind(game)
      self.wait(100)
      found = worn()
      other = 'carom' if game == 'kegler' else 'kegler'
      for table in GAMES:
        for part in (1, 2):
          self.assertEqual(found.get((table, 'table', part, 'baseColor')),
                           1, (game, table, part))
      #  Five pins stand somewhere in the room, three rings round each.
      for part, least in ((1, 5), (2, 15)):
        count = found.get(('kegler', 'pins', part, 'baseColor'), 0)
        self.assertGreaterEqual(count, least)
        self.assertEqual(count % least, 0)
      for name in ('white', 'yellow', 'red'):
        self.assertEqual(found.get((game, name, 1, 'body')), 1, name)
        self.assertEqual(found.get((game, name, 1, 'tint')), 1, name)
        self.assertNotIn((other, name, 1, 'body'), found)
        if window.livery().hasSecondary(name):
          self.assertEqual(found.get((game, name, 2, 'dots')), 1, name)

  def run_everywhere(self) -> None:
    """A colour dragged shows at once in the scene, on both maps as they
    are painted, in the panel and on the boards; it is kept only as it is
    let go. As made, everything has the colours it always had."""
    window = self.openWindow()
    view, colours = window.view, window.colours

    def scene(*names: str) -> list:
      """The scene's colours 'names'."""
      return [view.sceneValue(name).name() for name in names]

    def clothOf(shown: QWidget) -> str:
      """The colour of the table itself on a map, by a pixel of it."""
      shown.resize(480, 900)
      unfolded = shown.unfolded
      table = unfolded.table
      for share in (0.31, 0.37, 0.43):
        point = shown.pointOf(share * table.width, share * table.length)
        colour = shown.grab().toImage().pixelColor(point.toPoint()).name()
        if colour == shown.clothColor.Q.name():
          return colour
      return colour

    self.assertEqual(
      scene('caromCloth', 'caromCushion', 'caromBounce', 'keglerCloth',
            'keglerCushion', 'keglerBounce', 'pinWood', 'pinRing'),
      ['#1593d2', '#1593d2', '#3fb4ea', '#12b3bf', '#12b3bf', '#3fd2dc',
       '#dcbf92', '#5a3a20'])
    self.assertEqual(
      scene('whiteBody', 'yellowBody', 'redBody', 'whiteTint',
            'yellowTint', 'redTint', 'whiteDots', 'yellowDots', 'redDots'),
      ['#f2ecd9', '#f5b21b', '#c4141b', '#f2ecd9', '#f5b21b', '#e0262d']
      + ['#0e0e0e'] * 3)
    self.assertEqual(clothOf(window.unfoldedMap), '#1593d2')
    self.assertEqual(window.unfoldedMap.copyColor.Q.name(), '#0e4c6e')
    window.skipLag('white')
    window.showColours()
    #  The cloth and its cushions.
    shades = colours.first.shades
    self.drag(shades, shades.pointOf(0.3, 0.3), shades.pointOf(0.6, 0.4))
    cloth = colours.first.colour
    self.assertEqual(scene('caromCloth', 'caromCushion'), [cloth] * 2)
    self.assertEqual(scene('clothBounce'), scene('caromBounce'))
    self.assertEqual(clothOf(window.unfoldedMap), cloth)
    self.assertEqual(clothOf(window.fullMap), cloth)
    self.assertFalse(QSettings(*SETTINGS).contains('colours'))
    self.letGo(shades, shades.pointOf(0.6, 0.4))
    self.assertEqual(savedLiveries()[0], window.livery())
    self.assertEqual(window.livery().primaryOf('table'), cloth)
    #  A ball and its marks, and its ghost.
    colours.chooseThing('white')
    view.setMark(400.0, 900.0, 'white')
    self.drag(shades, shades.pointOf(0.8, 0.7))
    white = colours.first.colour
    self.assertEqual(scene('whiteBody', 'whiteTint', 'markColor'),
                     [white] * 3)
    self.assertEqual(view.bodyOf('white'), white)
    self.assertEqual(window.panel.picker.ballColor.Q.name(), white)
    for shown in (window.unfoldedMap, window.fullMap):
      self.assertEqual(shown.colorOf('white').Q.name(), white)
    self.assertEqual(window.boards()[0]['balls'], [white, '#f5b21b'])
    self.letGo(shades, shades.pointOf(0.8, 0.7))
    marks = colours.second.hues
    self.click(colours.second.swatches,
               colours.second.swatches.boxOf(2).center().toPoint())
    self.assertEqual(scene('whiteDots', 'yellowDots'),
                     ['#c4141b', '#0e0e0e'])
    self.drag(marks, marks.pointOf(0.5))
    self.assertEqual(scene('whiteDots'), [colours.second.colour])
    self.letGo(marks, marks.pointOf(0.5))
    self.assertEqual(savedLiveries()[0], window.livery())
    window.close()
    #  The next window, told what was kept, has it all.
    other = self.openWindow()
    for livery in savedLiveries():
      other.setLivery(livery)
    self.assertEqual(other.view.sceneValue('whiteBody').name(), white)
    self.assertEqual(other.view.sceneValue('caromCloth').name(), cloth)

  def run_each_game(self) -> None:
    """Each game has colours of its own: the balls, the maps, the panel
    and the boards take on the game's as it changes, both tables in the
    room keep theirs; keglebillard's marked white is told from the white
    where it is flat; its pins are its livery's."""
    window = self.openWindow()
    view, panel = window.view, window.panel
    window.setLivery(BOLD.withPrimary('red', '#1b4fc4'))
    self.assertEqual(view.sceneValue('keglerCloth').name(), '#0f4f3a')
    self.assertEqual(view.sceneValue('keglerCushion').name(), '#7b1e33')
    self.assertEqual(view.sceneValue('pinWood').name(), '#1a1817')
    self.assertEqual(view.sceneValue('pinRing').name(), '#c9a23a')
    self.assertEqual(view.sceneValue('redBody').name(), '#c4141b')
    self.assertEqual(panel.colourOf('red').Q.name(), '#e0262d')
    self.assertEqual(window.livery(), Livery())
    window.setKind('kegler')
    self.assertEqual(window.livery().primaryOf('red'), '#1b4fc4')
    self.assertEqual(view.sceneValue('redBody').name(), '#1b4fc4')
    self.assertEqual(panel.colourOf('red').Q.name(), '#1b4fc4')
    self.assertEqual(view.sceneValue('yellowBody').name(), '#f2ecd9')
    self.assertEqual(view.sceneValue('yellowTint').name(), '#cfcfcf')
    self.assertEqual(panel.colourOf('yellow').Q.name(), '#f2ecd9')
    shown = window.unfoldedMap
    self.assertEqual(shown.colorOf('yellow').Q.name(), '#cfcfcf')
    self.assertEqual(shown.clothColor.Q.name(), '#0f4f3a')
    self.assertEqual(window.boards()[0]['balls'], ['#f2ecd9', '#e9e6df'])
    self.assertEqual(view.sceneValue('clothBounce').name(),
                     window.livery().bounce())
    window.setLivery(window.livery().withPrimary('yellow', '#17181a'))
    self.assertEqual(view.sceneValue('yellowTint').name(), '#17181a')
    self.assertEqual(window.boards()[0]['balls'], ['#f2ecd9', '#17181a'])
    self.assertEqual(view.sceneValue('caromCloth').name(), '#1593d2')
    window.setKind('carom')
    self.assertEqual(view.sceneValue('redBody').name(), '#c4141b')
    self.assertEqual(view.sceneValue('yellowTint').name(), '#f5b21b')
    self.assertEqual(shown.clothColor.Q.name(), '#1593d2')
    self.assertEqual(window.boards()[0]['balls'], ['#f2ecd9', '#f5b21b'])
    #  Keglebillard as made is drawn in its own cyan on the maps, its
    #  copies the darker (the user: "Let the initial colour be cyan").
    window.setLivery(Livery('kegler'))
    window.setKind('kegler')
    self.assertEqual(shown.clothColor.Q.name(), '#12b3bf')
    self.assertLess(shown.copyColor.Q.lightness(),
                    shown.clothColor.Q.lightness())
    self.assertEqual(view.sceneValue('keglerCloth').name(), '#12b3bf')
    window.setLivery(Livery('kegler').withPrimary('table', '#12b3bf'))
    self.assertEqual(shown.clothColor.Q.name(), '#12b3bf')

  def run_glowing_rings(self) -> None:
    """The rings of the pins may glow, in the colour they are given (the
    user: "Let them be optionally glowing with some colour. Visual
    only"): the box by the second selector says so while the pins are
    chosen, where the cushions have theirs; the scene and the picture
    follow, it is kept, undone, and off again with the default colours;
    no pin falls or stands otherwise for it."""
    window = self.openWindow()
    window.frameTimer.stop()
    window.setKind('kegler')
    window.showColours()
    colours, view = window.colours, window.view
    tie = colours.second.tie
    colours.chooseThing('table')
    self.assertEqual(tie.text, 'Same as the cloth')
    self.assertTrue(tie.checked)
    colours.chooseThing('red')
    self.assertFalse(tie.isVisibleTo(colours))
    colours.chooseThing('pins')
    self.assertTrue(tie.isVisibleTo(colours))
    self.assertEqual((tie.text, tie.checked), ('Glowing', False))
    self.assertFalse(view.sceneValue('pinGlow'))
    names = tuple(ball.name for ball in view.balls)
    pins = window.recorderFor(view.balls).fieldOf().rows(names)
    tie.toggled.emit(True)
    self.assertTrue(tie.checked)
    self.assertTrue(window.livery().glows('pins'))
    self.assertTrue(view.sceneValue('pinGlow'))
    self.assertTrue(savedLiveries()[1].glows('pins'))
    colours.second.colourTaken.emit('#20ff60')
    self.assertEqual(view.sceneValue('pinRing').name(), '#20ff60')
    self.assertTrue(view.sceneValue('pinGlow'))
    after = window.recorderFor(view.balls).fieldOf().rows(names)
    self.assertEqual([list(row) for row in after],
                     [list(row) for row in pins])
    colours.undo()
    colours.undo()
    self.assertFalse(view.sceneValue('pinGlow'))
    self.assertFalse(tie.checked)
    colours.redo()
    self.assertTrue(view.sceneValue('pinGlow'))
    colours.takeDefaults()
    self.assertFalse(view.sceneValue('pinGlow'))
    self.assertFalse(savedLiveries()[1].glows('pins'))

  def run_dark_balls(self) -> None:
    """Whatever colour a player's ball has, his points are written on it
    in what can be read there, his figures on the dark board too, and a
    ball too dark for the boards has a paler rim; as made, they are as
    they were. The marked white's dot on the bar is its marks'."""
    window = self.openWindow()
    window.skipLag('white')

    def board() -> tuple:
      """What the boards draw the players' balls with."""
      told = window.boards()[0]
      return tuple(told[key] for key in ('balls', 'leds', 'inks', 'rims'))

    self.assertEqual(board(), (
      ['#f2ecd9', '#f5b21b'], ['#f6f0e4', '#ffad2a'], ['#15181c'] * 2,
      ['#f2ecd9', '#f5b21b']))
    self.assertEqual(window.boards()[0]['dot'], '#101010')
    for colour in ('#17181a', '#1b4fc4', '#7b1e33', '#ffffff', '#c4141b',
                   '#808080', '#000000'):
      window.setLivery(Livery().withPrimary('white', colour)
                       .withPrimary('yellow', colour))
      balls, leds, inks, rims = board()
      self.assertEqual(balls, [colour] * 2)
      for ball, led, ink, rim in zip(balls, leds, inks, rims):
        self.assertGreater(contrastOf(ink, ball), 3.9, colour)
        self.assertGreaterEqual(contrastOf(led, '#15181c'), 4.5, colour)
        self.assertGreaterEqual(contrastOf(rim, '#15181c'), 1.8, colour)
    window.setKind('kegler')
    window.setLivery(Livery('kegler').withSecondary('yellow', '#c4141b'))
    self.assertEqual(window.boards()[0]['dot'], '#c4141b')

  def run_taken_over(self) -> None:
    """What was chosen before each game had colours of its own is taken
    over: the balls' and their marks' by both games, the tables' each by
    its own, and the marks' kind and size; kept anew under names of
    their own, what was kept before left as it was. What is no colours
    is as made."""
    balls = ['circles', 8, '#f0f0f0', 11.0, 11.0, 1.0,
             ['#f2ecd9', '#20a060', '#1b4fc4']]
    table = [{'carom': '#1e7a3c'}, {'kegler': '#7a1e1e'}]
    settings = QSettings(*SETTINGS)
    self.assertEqual(savedLiveries(), tuple(Livery(game) for game in GAMES))
    settings.setValue('balls', json.dumps(balls))
    settings.setValue('table', json.dumps(table))
    settings.sync()
    carom, kegler = savedLiveries()
    self.assertEqual(
      carom, Livery().withOlderBalls(balls).withOlderTable(table))
    self.assertEqual((carom.primaryOf('yellow'), carom.primaryOf('table'),
                      carom.secondaryOf('red')),
                     ('#20a060', '#1e7a3c', '#f0f0f0'))
    self.assertEqual((kegler.primaryOf('yellow'), kegler.primaryOf('red'),
                      kegler.primaryOf('table'),
                      kegler.secondaryOf('table')),
                     ('#f2ecd9', '#1b4fc4', '#12b3bf', '#7a1e1e'))
    for game in GAMES:
      self.assertEqual(savedBallDesign(game),
                       BallDesign('circles', 8, 11.0, 11.0, 1.0))
    window = self.openWindow()
    window.setBallDesign(savedBallDesign('carom'))
    for livery in savedLiveries():
      window.setLivery(livery)
    #  A change of one game's keeps the other's, taken over, too.
    window.chooseBallDesign(BallDesign.dotted())
    window.chooseLivery(window.livery().withPrimary('white', '#ffffff'))
    self.assertEqual(savedLiveries(),
                     (carom.withPrimary('white', '#ffffff'), kegler))
    self.assertEqual(savedBallDesign('carom'), BallDesign.dotted())
    settings.sync()
    self.assertEqual(json.loads(str(settings.value('balls'))), balls)
    for nonsense in ('', 'xx', '7', '[]', '[7]', '[["snooker", {}, {}]]'):
      settings.setValue('colours', nonsense)
      settings.sync()
      self.assertEqual(savedLiveries(),
                       tuple(Livery(game) for game in GAMES))
    #  What cannot be read loses nothing else.
    settings.setValue('colours', json.dumps(
      [['carom', {'red': 'blue'}, {}], BOLD.saved(), 7]))
    settings.sync()
    self.assertEqual(savedLiveries(), (Livery(), BOLD))
    settings.remove('colours')
    tables = tuple(Livery(game).withOlderTable(table) for game in GAMES)
    for nonsense in ('["circles"]', 'xx'):
      settings.setValue('balls', nonsense)
      settings.sync()
      self.assertEqual(savedLiveries(), tables)
    settings.setValue('balls', json.dumps(balls))
    settings.setValue('table', '[{}, 7]')
    settings.sync()
    self.assertEqual(savedLiveries(), tuple(
      Livery(game).withOlderBalls(balls) for game in GAMES))

  def run_keys(self) -> None:
    """While the window is open, and the active one, the table's keys are
    the table's: the aim turns by them. Only while a colour is typed are
    'a' and 'd' its digits; once it is whole they are the table's again,
    and no ball takes their colour."""
    window = self.openWindow()
    view, colours = window.view, window.colours
    self.assertEqual(window.aimKeys()[1], 'A')
    window.showColours()
    self.assertTrue(self.waitUntil(colours.isActiveWindow, 5000))

    def turned(key: str) -> bool:
      """Whether 'key', pressed in the window, turns the aim."""
      before = view.cameraHeading()
      QTest.keyClick(colours.windowHandle(), key)
      self.wait(20)
      return math.dist(before, view.cameraHeading()) > 1e-6

    self.assertTrue(turned('a'))
    written = colours.first.written
    self.click(written)
    before = view.cameraHeading()
    for key in 'adadad':
      QTest.keyClick(colours.windowHandle(), key)
    self.wait(20)
    self.assertEqual(view.cameraHeading(), before)
    told = window.livery()
    self.assertEqual(told.primaryOf('table'), '#adadad')
    self.assertTrue(turned('d'))
    colours.chooseThing('red')
    for _ in range(6):
      self.assertTrue(turned('a'))
    self.assertEqual(window.livery(), told)

  def run_shot_rolling(self) -> None:
    """The window opens while a shot rolls and the shot rolls on, the
    picture lit in between; colours chosen meanwhile show on the balls
    under way and their trails, and the shot is played to its end; the
    game changed with the window open, a shot rolling or not, changes
    what it shows."""
    window = self.openWindow()
    view, colours = window.view, window.colours
    window.setMode('sandbox')
    window.frameTimer.start(16)
    window.panel.powerSlider.quantity = 2.0
    window.shoot(0.0, -1.0)
    self.assertTrue(self.waitUntil(
      lambda: window.__play_time__ > 0.2, 60000))
    window.showColours()
    begun = window.__play_time__
    self.assertTrue(self.waitUntil(colours.view.isLit, 60000))
    self.assertTrue(window.playing)
    self.assertTrue(self.waitUntil(
      lambda: window.__play_time__ > begun, 5000))
    colours.chooseThing('white')
    shades = colours.first.shades
    self.drag(shades, shades.pointOf(0.2, 0.9), shades.pointOf(0.9, 0.7))
    self.wait(60)
    self.letGo(shades, shades.pointOf(0.9, 0.7))
    white = colours.first.colour
    self.assertEqual(view.sceneValue('whiteBody').name(), white)
    starts = view.sceneValue('trailStarts')
    if hasattr(starts, 'toVariant'):
      starts = starts.toVariant()
    self.assertIn(white, [start['color'].lower() for start in starts])
    window.finish()
    self.assertTrue(window.resting())
    window.shoot(0.0, -1.0)
    self.assertTrue(self.waitUntil(
      lambda: window.__play_time__ > 0.1, 60000))
    window.setKind('kegler')
    self.assertEqual(colours.livery().game(), 'kegler')
    self.assertEqual(colours.thing(), 'white')
    self.assertTrue(self.waitUntil(colours.view.isLit, 60000))
    colours.chooseThing('pins')
    self.click(colours.first.swatches,
               colours.first.swatches.boxOf(4).center().toPoint())
    self.assertEqual(view.sceneValue('pinWood').name(), '#1a1817')
    window.setKind('carom')
    self.assertEqual(colours.thing(), 'table')
    self.assertTrue(colours.view.isLit())
