"""
ColourWindow subclasses 'AbstractWidget' and is the one window for all
the colours of the game played: its things in a picture, one of them
chosen, and that one's two colours beside each other; and for the marks
on the balls.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QWidget
from worktoy.core.sentinels import THIS
from worktoy.desc import AttriBox
from worktoy.dispatch import overload

from ....engineering.gui import CheckBox, ToolButton
from ....layouts import BaseLayout
from ....utils import Color
from ....widgets import AbstractWidget
from .. import BallDesign, Livery, LiveryHistory
from .._phrasebook import ENGLISH, Phrasebook
from ._colour_selector import ColourSelector
from ._livery_view import LiveryView
from ._mark_panel import MarkPanel

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from PySide6.QtGui import QHideEvent, QKeyEvent, QShowEvent

_MARGIN = 16  # pixels in from the window's edges, and between its parts
_FRAME = 40  # pixels a system's title bar and frame take, at most
_TELLING = 16  # milliseconds from telling of a drag to telling of it again
_UNDO, _REDO = QKeySequence.StandardKey.Undo, QKeySequence.StandardKey.Redo
#  The phrase that names the window in each game; the phrase each thing
#  of a livery goes by; and those of its two colours.
_GAME_WORDS = {'carom': 'colours.carom', 'kegler': 'colours.kegler'}
_THING_WORDS = {'table': 'colours.table', 'white': 'colours.white',
                'yellow': 'colours.yellow', 'red': 'colours.red',
                'pins': 'colours.pins'}
_FIRST_WORDS = {'table': 'colours.cloth', 'white': 'colours.ball',
                'yellow': 'colours.ball', 'red': 'colours.ball',
                'pins': 'colours.pins'}
_SECOND_WORDS = {'table': 'colours.cushions', 'white': 'colours.marks',
                 'yellow': 'colours.marks', 'red': 'colours.marks',
                 'pins': 'colours.rings'}
#  The colours ready to be taken (mine): for a cloth or cushions those
#  clubs clothe their tables in, tournament blue, keglebillard's cyan,
#  navy, two greens, burgundy, camel and slate; for a ball ivory, white,
#  yellow, orange, red, blue, green and black; for its marks black,
#  white, red, blue, gold, green, silver and brown; for pins maple as
#  they are made, beech, cherry, walnut, ebony, and painted white, red
#  and blue; and for their rings the dark brown they are made with,
#  black, gold, silver, red, blue, green and ivory.
_CLOTHS = ('#1593d2', '#12b3bf', '#1f4e96', '#1e7a3c', '#0f4f3a',
           '#7b1e33', '#b5905a', '#5c646c')
_BALLS = ('#f2ecd9', '#ffffff', '#f5b21b', '#e8731a', '#c4141b',
          '#1b4fc4', '#1f7a45', '#17181a')
_MARKS = ('#0e0e0e', '#f4f4f0', '#c4141b', '#1b4fc4', '#c9a23a',
          '#1f7a45', '#a9afb5', '#6b4526')
_PINS = ('#dcbf92', '#c99a66', '#a5623a', '#5f3d26', '#1a1817',
         '#f3efe6', '#b3202a', '#2456a6')
_RINGS = ('#5a3a20', '#0e0e0e', '#c9a23a', '#b9bec4', '#b3202a',
          '#2456a6', '#1f7a45', '#f2ecd9')
_READY = {'table': (_CLOTHS, _CLOTHS), 'white': (_BALLS, _MARKS),
          'yellow': (_BALLS, _MARKS), 'red': (_BALLS, _MARKS),
          'pins': (_PINS, _RINGS)}


class ColourWindow(AbstractWidget):
  """
  ColourWindow subclasses 'AbstractWidget' and is where all the colours
  of the game played are chosen (the user: "There should be *one* menu
  for all colours for each game ... one image always visible showing the
  cloth, cushions, the three balls and for kegler also the pins. Then
  you select which thing to edit. Then two colour selectors, primary and
  secondary would be permanently visible"). Top to bottom: the picture,
  'view', the things in their colours; a row of their names; the two
  selectors, 'first' and 'second', of the thing chosen: cloth and
  cushions, a ball and its marks, the pins and their rings; the kind,
  number, size and shape of the marks, 'marks', the same on all the
  balls of a game and so there whatever is chosen (the user: "The mark
  types/amounts must be in the colour menu as well"), each game's its
  own ("They have to be independently editable"); and at the bottom
  the way back, 'Undo' and 'Redo', and the default colours, of the
  thing chosen or of all. A thing is chosen by a click on it in the
  picture or on its name. Nothing moves as another is chosen; a thing
  without a second colour has that selector greyed out, saying why. A
  box beside the cushions' colour, ticked, keeps them in the same as the
  cloth. The window may be made larger, the picture and the selectors
  with it, and lower, down to where the picture still shows its things
  well.

  Every change kept can be undone and redone, by the buttons or the
  system's own keys, one of the marks too, and one of the menus',
  'takeDefaults' and 'takeDesign': each game by itself, for as long as
  the program runs ('LiveryHistory'). Escape
  gives up a drag under way, the colours as they were before it; with
  none it closes the window. Closed in a drag, the window gives that up
  too: what is shown is what is kept.

  It is a window beside the table, over it but not barring it: he plays
  on meanwhile, the table's keys his but while a colour is typed.
  'showGame' tells it the game's 'Livery', the balls' marks and the
  words. It changes nothing itself: 'liveryDragged' tells of the livery
  as it is with a colour on the way, once a frame however often the
  mouse tells, 'liveryTaken' of the one to keep, and 'designTaken' of
  the marks to keep.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Private Variables
  __shown_livery__: Livery = Livery()
  __shown_design__: BallDesign = BallDesign()
  __shown_book__: Phrasebook = ENGLISH
  __chosen_thing__: str = 'table'
  __dragged_from__: Livery | None = None  # the livery a drag began from
  __untold_livery__: Livery | None = None  # dragged since last told of
  __window_color__ = Color(37, 38, 42)

  #  Public Variables
  baseLayout = AttriBox[BaseLayout]()
  namesLayout = AttriBox[BaseLayout]()
  names = AttriBox[AbstractWidget](THIS)
  history = AttriBox[LiveryHistory]()
  tellTimer = AttriBox[QTimer](THIS)
  view = AttriBox[LiveryView](THIS)
  tableButton = AttriBox[ToolButton](THIS)
  whiteButton = AttriBox[ToolButton](THIS)
  yellowButton = AttriBox[ToolButton](THIS)
  redButton = AttriBox[ToolButton](THIS)
  pinsButton = AttriBox[ToolButton](THIS)
  first = AttriBox[ColourSelector](THIS)
  second = AttriBox[ColourSelector](THIS)
  marks = AttriBox[MarkPanel](THIS)
  defaultButton = AttriBox[ToolButton](THIS)
  undoButton = AttriBox[ToolButton](THIS)
  redoButton = AttriBox[ToolButton](THIS)
  allButton = AttriBox[ToolButton](THIS)

  #  Signals
  liveryDragged = Signal(object)
  liveryTaken = Signal(object)
  designTaken = Signal(object)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PySide6 API  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def showEvent(self, event: QShowEvent) -> None:
    """The keys are the window's own as it opens, no field's: a colour is
    typed after a click on it, and till then the table has its keys."""
    AbstractWidget.showEvent(self, event)
    self.setFocus()

  def hideEvent(self, event: QHideEvent) -> None:
    """A drag the window is closed in is given up."""
    self.dropDrag()
    AbstractWidget.hideEvent(self, event)

  def event(self, event: QEvent) -> bool:
    """The keys that undo and redo are this window's while it is the
    active one, not the table's menu's."""
    if event.type() == QEvent.Type.ShortcutOverride and (
        event.matches(_UNDO) or event.matches(_REDO)):
      event.accept()
      return True
    return AbstractWidget.event(self, event)

  def keyPressEvent(self, event: QKeyEvent) -> None:
    """Escape gives up a drag, or closes the window; and the keys that
    undo and redo anywhere do here."""
    if event.matches(_UNDO):
      self.undo()
    elif event.matches(_REDO):
      self.redo()
    elif event.key() != Qt.Key.Key_Escape:
      return AbstractWidget.keyPressEvent(self, event)
    elif not self.dropDrag():
      self.close()
    event.accept()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @overload(QWidget)
  def __init__(self, parent: QWidget) -> None:
    AbstractWidget.__init__(self, parent)

  @overload()
  def __init__(self, ) -> None:
    AbstractWidget.__init__(self, )

  @overload.finalize
  def __init__(self, *args) -> None:
    #  A tool window stays over the one it belongs to, and leaves that
    #  one's shortcuts working while it is the active one.
    self.setWindowFlag(Qt.WindowType.Tool, True)
    palette = self.palette()
    palette.setColor(self.backgroundRole(), self.__window_color__.Q)
    self.setPalette(palette)
    self.setAutoFillBackground(True)
    self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    self.tellTimer.setSingleShot(True)
    self.tellTimer.setInterval(_TELLING)
    self._arrange()
    self._connect()
    self._refresh()
    self.resize(self.sizeHint())

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def showGame(self, livery: Livery, design: BallDesign,
               book: Phrasebook) -> None:
    """The 'showGame' method shows the game of 'livery' in its colours,
    the balls with the marks of 'design', worded by 'book', which speaks
    of that game's balls; the thing chosen stays chosen, unless the game
    has none. A drag another game than it began in comes upon is given
    up."""
    if livery.game() != self.__shown_livery__.game():
      self.dropDrag()
    self.__shown_livery__ = livery
    self.__shown_design__ = design
    self.__shown_book__ = book
    if self.__chosen_thing__ not in livery.things():
      return self.chooseThing('table')
    self._refresh()

  def livery(self, ) -> Livery:
    """The 'livery' method returns the livery shown."""
    return self.__shown_livery__

  def design(self, ) -> BallDesign:
    """The 'design' method returns the design of the marks shown."""
    return self.__shown_design__

  def thing(self, ) -> str:
    """The 'thing' method returns the thing chosen."""
    return self.__chosen_thing__

  def chooseThing(self, thing: str) -> None:
    """The 'chooseThing' method chooses 'thing', its colours in the
    selectors; one the game has none of raises."""
    if thing not in self.__shown_livery__.things():
      raise ValueError('%s has no %r to colour' % (
        self.__shown_livery__.game(), thing))
    if thing != self.__chosen_thing__:
      self.__chosen_thing__ = thing
      self.first.begin(self.__shown_livery__.primaryOf(thing))
      if self.__shown_livery__.hasSecondary(thing):
        self.second.begin(self.__shown_livery__.secondaryOf(thing))
      self._refresh()

  def undo(self, ) -> None:
    """The 'undo' method gives the game the colours, or the balls the
    marks, they had before the last change, to be kept; or gives up a
    drag under way. With no change to undo it does nothing."""
    if not self.dropDrag() and self.history.canUndo(self.livery().game()):
      self._goBack(self.history.undone(self.livery(), self.design()))

  def redo(self, ) -> None:
    """The 'redo' method gives back the colours, or the marks, the
    last 'undo' took; with none taken it does nothing."""
    if not self.dropDrag() and self.history.canRedo(self.livery().game()):
      self._goBack(self.history.redone(self.livery(), self.design()))

  def takeDefaults(self, ) -> None:
    """The 'takeDefaults' method gives everything in the game shown the
    colours it was made in, to be kept, and to be undone."""
    self.dropDrag()
    self._take(Livery(self.livery().game()))

  def takeDesign(self, design: BallDesign) -> None:
    """The 'takeDesign' method has the balls carry the marks of
    'design', to be kept, and to be undone."""
    self.dropDrag()
    if design != self.design():
      self.history.changed(self.livery().game(), self.design())
    self._goBack(design)

  def dropDrag(self, ) -> bool:
    """The 'dropDrag' method gives up a drag under way, the colours as
    they were before it, and tells whether there was one."""
    before, self.__dragged_from__ = self.__dragged_from__, None
    if before is None:
      return False
    self.first.dropDrag()
    self.second.dropDrag()
    self.__untold_livery__ = None
    self.__shown_livery__ = before
    self._refresh()
    self.liveryDragged.emit(before)
    return True

  def buttons(self, ) -> dict:
    """The 'buttons' method returns the button of each thing there may
    be, by the thing."""
    return {'table': self.tableButton, 'white': self.whiteButton,
            'yellow': self.yellowButton, 'red': self.redButton,
            'pins': self.pinsButton}

  def standBeside(self, other: QWidget) -> None:
    """The 'standBeside' method puts the window beside 'other', at the
    side the screen has room, or, where it has none, over its right
    side, inside the screen, and no taller than fits there; a system that
    places its windows itself does as it likes."""
    room, frame = other.screen().availableGeometry(), other.frameGeometry()
    self.resize(self.width(), min(self.height(), room.height() - _FRAME))
    size = self.size()
    left = frame.right() + 8
    if left + size.width() > room.right():
      left = frame.left() - size.width() - 8
    if left < room.left():
      left = max(room.right() - size.width() - 8, room.left())
    top = min(frame.top() + _FRAME, room.bottom() - size.height() - _FRAME)
    self.move(QPoint(left, max(top, room.top())))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _arrange(self, ) -> None:
    """Lays the window out: what it is made taller by is the picture's,
    and what it is made wider by the two halves'."""
    layout, names = self.baseLayout, self.namesLayout
    layout.setContentsMargins(_MARGIN, _MARGIN, _MARGIN, _MARGIN)
    layout.setHorizontalSpacing(24)
    layout.setVerticalSpacing(12)
    names.setContentsMargins(0, 0, 0, 0)
    names.setHorizontalSpacing(8)
    for column, button in enumerate(self.buttons().values()):
      names.addWidget(button, 0, column)
    self.names.setLayout(names)
    layout.addWidget(self.view, 0, 0, 1, 2)
    layout.addWidget(self.names, 1, 0, 1, 2)
    layout.addWidget(self.first, 2, 0)
    layout.addWidget(self.second, 2, 1)
    layout.addWidget(self.marks, 3, 0, 1, 2)
    #  Two buttons share each half: 'Undo' and 'Redo' meet at the middle,
    #  where they stay however long the others' words are.
    left, right = Qt.AlignmentFlag.AlignLeft, Qt.AlignmentFlag.AlignRight
    for column, (outer, inner) in enumerate((
        (self.defaultButton, self.undoButton),
        (self.allButton, self.redoButton))):
      low = Qt.AlignmentFlag.AlignBottom
      layout.addWidget(outer, 4, column, low | (right if column else left))
      layout.addWidget(inner, 4, column, low | (left if column else right))
      layout.setColumnStretch(column, 1)
    layout.setRowStretch(0, 1)
    layout.setRowMinimumHeight(4, self.undoButton.sizeHint().height() + 8)
    self.setLayout(layout)

  def _connect(self, ) -> None:
    """Wires the picture, the names, the selectors, the marks and the
    ways back."""
    self.view.thingPicked.connect(self.chooseThing)
    for thing, button in self.buttons().items():
      button.clicked.connect(lambda thing=thing: self.chooseThing(thing))
    self.first.colourDragged.connect(
      lambda colour: self._drag(self._withFirst(colour)))
    self.first.colourTaken.connect(
      lambda colour: self._take(self._withFirst(colour)))
    self.second.colourDragged.connect(
      lambda colour: self._drag(self._withSecond(colour)))
    self.second.colourTaken.connect(
      lambda colour: self._take(self._withSecond(colour)))
    self.second.tie.toggled.connect(self._toggleTie)
    self.marks.designTaken.connect(self.takeDesign)
    self.tellTimer.timeout.connect(self._tellDragged)
    self.defaultButton.clicked.connect(lambda: self._take(
      self.livery().asMade(self.thing())))
    self.undoButton.clicked.connect(self.undo)
    self.redoButton.clicked.connect(self.redo)
    self.allButton.clicked.connect(self.takeDefaults)

  def _withFirst(self, colour: str) -> Livery:
    """Returns the livery with the first colour of the thing chosen made
    'colour'."""
    return self.livery().withPrimary(self.thing(), colour)

  def _withSecond(self, colour: str) -> Livery:
    """Returns the livery with the second colour of the thing chosen
    made 'colour'."""
    return self.livery().withSecondary(self.thing(), colour)

  def _toggleTie(self, ticked: bool) -> None:
    """Heeds the box by the second colour, 'ticked' or not: of the table
    it clothes the cushions in the same as the cloth, or keeps them the
    colour they are when the cloth is changed after; of the pins it has
    their rings glow, or not."""
    livery, thing = self.livery(), self.thing()
    if ticked == self._tied():
      return
    if livery.canGlow(thing):
      return self._take(livery.withGlow(thing, ticked))
    own = None if ticked else livery.secondaryOf(thing)
    self._take(livery.withSecondary(thing, own))

  def _tied(self, ) -> bool:
    """Returns whether the box by the second colour is to be ticked:
    the rings of the pins glow, the cushions go with the cloth."""
    livery, thing = self.livery(), self.thing()
    if livery.canGlow(thing):
      return livery.glows(thing)
    return livery.secondaryFollows(thing)

  def _drag(self, livery: Livery) -> None:
    """Shows 'livery', a colour of it on the way, and tells of it, at
    once or as soon as it is time again."""
    if self.__dragged_from__ is None:
      self.__dragged_from__ = self.__shown_livery__
    self.__shown_livery__ = self.__untold_livery__ = livery
    self._refresh()
    if not self.tellTimer.isActive():
      self._tellDragged()

  def _tellDragged(self, ) -> None:
    """Tells of the livery dragged to, if it was not told of yet, and
    of none for a while after."""
    livery, self.__untold_livery__ = self.__untold_livery__, None
    if livery is not None:
      self.tellTimer.start()
      self.liveryDragged.emit(livery)

  def _take(self, livery: Livery) -> None:
    """Shows 'livery', to be kept, remembers the one there was, before
    the drag that ends here if any, and tells of it."""
    before = self.__dragged_from__ or self.__shown_livery__
    self.__dragged_from__ = None
    if livery != before:
      self.history.changed(before.game(), before)
    self._goTo(livery)

  def _goBack(self, there: Livery | BallDesign) -> None:
    """Shows 'there', the colours or the marks, and tells of it, to be
    kept."""
    if isinstance(there, Livery):
      return self._goTo(there)
    self.__shown_design__ = there
    self._refresh()
    self.designTaken.emit(there)

  def _goTo(self, livery: Livery) -> None:
    """Shows 'livery' and tells of it, to be kept."""
    self.__untold_livery__ = None
    self.__shown_livery__ = livery
    self._refresh()
    self.liveryTaken.emit(livery)

  def _refresh(self, ) -> None:
    """Shows the livery, the thing chosen and the words as they are."""
    livery, book = self.__shown_livery__, self.__shown_book__
    thing = self.__chosen_thing__
    self.setWindowTitle(book.said(_GAME_WORDS[livery.game()]))
    self.view.showThings(livery, self.__shown_design__)
    self.view.chosen = thing
    for column, (name, button) in enumerate(self.buttons().items()):
      there = name in livery.things()
      button.setVisible(there)
      self.namesLayout.setColumnStretch(column, 1 if there else 0)
      if button.checked != (name == thing):
        button.checked = name == thing
        button.update()
      self._word(button, book.said(_THING_WORDS[name]))
    ready = _READY[thing]
    self.first.title = book.said(_FIRST_WORDS[thing])
    self.first.swatches.setColours(ready[0])
    self.first.colour = livery.primaryOf(thing)
    self.second.title = book.said(_SECOND_WORDS[thing])
    self.second.swatches.setColours(ready[1])
    self._showSecond()
    self._word(self.second.tie, book.said(
      'colours.glow' if livery.canGlow(thing) else 'colours.same'))
    self.second.tie.setVisible(thing == 'table' or livery.canGlow(thing))
    self.second.tie.checked = self._tied()
    self.marks.showDesign(self.design(), book)
    self._word(self.defaultButton, book.said(
      'colours.default', book.said(_THING_WORDS[thing])))
    self.defaultButton.setEnabled(not livery.isMade(thing))
    self._word(self.undoButton, book.said('menu.Undo'))
    self.undoButton.setEnabled(self.history.canUndo(livery.game()))
    self._word(self.redoButton, book.said('menu.Redo'))
    self.redoButton.setEnabled(self.history.canRedo(livery.game()))
    self._word(self.allButton, book.said('colours.defaults'))
    self.allButton.setEnabled(livery != Livery(livery.game()))

  def _showSecond(self, ) -> None:
    """Shows the second colour of the thing chosen, or why it has
    none: keglebillard's plain white, and any ball while the design
    shows no marks."""
    livery, book = self.__shown_livery__, self.__shown_book__
    thing = self.__chosen_thing__
    if not livery.hasSecondary(thing):
      return self.second.shut(book.said('colours.plain'))
    self.second.colour = livery.secondaryOf(thing)
    if thing in ('table', 'pins') or self.__shown_design__.shown():
      return self.second.open()
    self.second.shut(book.said('colours.markless'))

  @staticmethod
  def _word(widget: ToolButton | CheckBox, text: str) -> None:
    """Has 'widget' say 'text', if it does not already."""
    if widget.text != text:
      widget.text = text
