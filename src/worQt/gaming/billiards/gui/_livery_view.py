"""
LiveryView subclasses 'PaintedWidget' and shows a game's things in its
colours, one of them chosen by a click on it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

import numpy
from PySide6.QtCore import QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QImage, QPainter, QPen
from PySide6.QtWidgets import QWidget
from worktoy.core.sentinels import THIS
from worktoy.desc import AttriBox, Field
from worktoy.dispatch import overload

from ....paint_ops import AbstractPaintOp
from ....utils import Color
from ....widgets import PaintedWidget
from .. import BallDesign, Livery
from ._still_life import StillLife

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from PySide6.QtCore import QEvent
  from PySide6.QtGui import QMouseEvent, QPaintEvent, QResizeEvent
  from PySide6.QtGui import QShowEvent

  from ....utils import WPainter
  from ....utils.geom import Rect


class PaintLiveryView(AbstractPaintOp):
  """
  PaintLiveryView subclasses 'AbstractPaintOp' and paints a
  'LiveryView': the picture; a white line round the thing under the
  mouse; and a gold one round the one chosen. Both are dark on either
  side, so they show on any colour, and leave the colours as they are.
  """

  #  Annotations
  widget: LiveryView

  def paint(self, painter: WPainter, rect: Rect, e: QPaintEvent) -> Rect:
    """The 'paint' method paints the picture and what is marked in
    it."""
    widget, box = self.widget, QRectF(rect.Q)
    painter.fillRect(box, widget.paddingsColor.fillBrush)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    for image in widget.images():
      painter.drawImage(box, image)
    painter.setPen(QPen(widget.frameColor.Q, 1.0))
    painter.drawRect(box.adjusted(0.5, 0.5, -0.5, -0.5))
    return rect


class LiveryView(PaintedWidget):
  """
  LiveryView subclasses 'PaintedWidget' and shows what a game is played
  with, table, balls with their marks and keglebillard's pins, in the
  colours of a livery ('StillLife'; the user: "one image always visible
  showing the cloth, cushions, the three balls and for kegler also the
  pins"). 'showThings' tells the livery and the balls' marks. The thing
  'chosen' has a gold line round it and the one under the mouse,
  'hovered', a white one: the colours themselves are never lit up, as
  they are there to be judged. A click on a thing tells of it,
  'thingPicked'.

  The picture is lit a piece at a time, between whatever else there is
  to do: a shot rolling on the table rolls on. Till it is lit the view
  shows the last one of the same game, or a rough one, small and soon
  lit, in the colours as they are. A change of colours alone needs no
  new light. What was lit is kept for both games. The view may be of
  any size from its least on, all the things in it.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Fallback Variables
  __fallback_paddings_color__ = Color(12, 12, 14)
  __fallback_frame_color__ = Color(58, 61, 65)
  __fallback_chosen_color__ = Color(229, 192, 123)
  __fallback_hover_color__ = Color(255, 255, 255)
  __fallback_wide__ = 760  # pixels across
  __fallback_tall__ = 330  # pixels down
  __least_tall__ = 200  # pixels down it still shows its things well in
  __line_near__ = 2.0  # pixels off its thing the line round it begins
  __line_far__ = 5.0  # and ends
  __hover_far__ = 3.5  # and the thinner one round the thing hovered
  __rough_share__ = 0.25  # how large the rough picture is, of the whole
  #  ms from one piece lit to the next: nought is only ever its turn when
  #  there is nothing else to do, which on a busy machine is never.
  __light_every__ = 4

  #  Private Variables
  __view_livery__: Livery | None = None
  __view_design__: BallDesign | None = None
  __view_chosen__: str = 'table'
  __view_hovered__: str = ''
  __view_lives__: dict | None = None  # what each game's shows, and it
  __view_life__: StillLife | None = None  # the one shown
  __view_lighting__: tuple | None = None  # the one being lit, its pieces
  __view_picture__: tuple | None = None  # the livery painted, its image
  __view_marks__: dict | None = None  # the images of the lines, by thing

  #  Public Variables
  viewOp = PaintLiveryView()
  lightTimer = AttriBox[QTimer](THIS)

  #  Virtual Variables
  chosen: Field[str] = Field()
  hovered: Field[str] = Field()
  frameColor: Field[Color] = Field()
  chosenColor: Field[Color] = Field()
  hoverColor: Field[Color] = Field()

  #  Signals
  thingPicked = Signal(str)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @chosen.GET
  def _getChosen(self, ) -> str:
    """The 'chosen' getter returns the thing with the line round it."""
    return self.__view_chosen__

  @hovered.GET
  def _getHovered(self, ) -> str:
    """The 'hovered' getter returns the thing under the mouse, an empty
    string for none."""
    return self.__view_hovered__

  @frameColor.GET
  def _getFrameColor(self, ) -> Color:
    return self.__fallback_frame_color__

  @chosenColor.GET
  def _getChosenColor(self, ) -> Color:
    return self.__fallback_chosen_color__

  @hoverColor.GET
  def _getHoverColor(self, ) -> Color:
    return self.__fallback_hover_color__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  SETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @chosen.SET
  def _setChosen(self, thing: str) -> None:
    """The 'chosen' setter draws the line round 'thing', and tells of
    nothing."""
    if thing != self.__view_chosen__:
      self.__view_chosen__ = thing
      self.update()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PySide6 API  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def sizeHint(self, ) -> QSize:
    return QSize(self.__fallback_wide__, self.__fallback_tall__)

  def minimumSizeHint(self, ) -> QSize:
    return QSize(self.__fallback_wide__, self.__least_tall__)

  def resizeEvent(self, event: QResizeEvent) -> None:
    """A picture of the new size is lit."""
    PaintedWidget.resizeEvent(self, event)
    self._light()

  def showEvent(self, event: QShowEvent) -> None:
    """Nothing is lit before the view is shown."""
    PaintedWidget.showEvent(self, event)
    self._light()

  def mousePressEvent(self, event: QMouseEvent) -> None:
    """A press on a thing chooses it."""
    if event.button() != Qt.MouseButton.LeftButton:
      return event.ignore()
    thing = self.thingAt(event.position().x(), event.position().y())
    if thing:
      self.thingPicked.emit(thing)
    event.accept()

  def mouseMoveEvent(self, event: QMouseEvent) -> None:
    """The thing under the mouse has a white line round it."""
    self._hover(self.thingAt(event.position().x(), event.position().y()))

  def leaveEvent(self, event: QEvent) -> None:
    self._hover('')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @overload(QWidget)
  def __init__(self, parent: QWidget) -> None:
    PaintedWidget.__init__(self, parent)

  @overload()
  def __init__(self, ) -> None:
    PaintedWidget.__init__(self, )

  @overload.finalize
  def __init__(self, *args) -> None:
    self.setMouseTracking(True)
    self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
    self.lightTimer.setInterval(self.__light_every__)
    self.lightTimer.timeout.connect(self._lightOn)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def showThings(self, livery: Livery, design: BallDesign) -> None:
    """The 'showThings' method shows the things of 'livery's game in its
    colours, the balls with the marks of 'design'."""
    if (livery, design) == (self.__view_livery__, self.__view_design__):
      return
    self.__view_livery__, self.__view_design__ = livery, design
    self._light()
    self.update()

  def isLit(self, ) -> bool:
    """The 'isLit' method tells whether the picture shown is the one
    asked for, lit whole."""
    if self.__view_livery__ is None or self.__view_life__ is None:
      return False
    asked = self._asked()
    kept = (self.__view_lives__ or {}).get(asked[0])
    return True if kept == (asked, self.__view_life__) else False

  def thingAt(self, x: float, y: float) -> str:
    """The 'thingAt' method returns the thing shown 'x' and 'y' pixels
    from the view's corner, an empty string where there is none."""
    if not self.isLit():
      return ''
    ratio = self.devicePixelRatioF()
    return self.__view_life__.thingAt(x * ratio, y * ratio)

  def images(self, ) -> tuple[QImage, ...]:
    """The 'images' method returns what is painted, one over the other:
    the picture in its colours, and, once it is the one asked for, the
    lines round the thing under the mouse and round the one chosen; none
    before anything is lit."""
    livery, life = self.__view_livery__, self.__view_life__
    if life is None or life.game() != livery.game():
      return ()
    kept = self.__view_picture__
    if kept is None or kept[0] != (livery, life):
      self.__view_picture__ = ((livery, life),
                               self._imageOf(life.coloured(livery)))
    marks = []
    if self.isLit():
      if self.hovered and self.hovered != self.chosen:
        marks.append(self._mark(self.hovered, False))
      marks.append(self._mark(self.chosen, True))
    return self.__view_picture__[1], *marks

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _asked(self, ) -> tuple:
    """Returns what the picture is to show: the game, the marks and how
    many of the screen's pixels it is across and down."""
    ratio = self.devicePixelRatioF()
    return (self.__view_livery__.game(), self.__view_design__,
            round(self.width() * ratio), round(self.height() * ratio))

  def _light(self, ) -> None:
    """Has the picture asked for shown if it is lit, and else lit, a
    piece at a time, while the view shows; till then, with none of the
    game to show, a rough one."""
    if self.__view_livery__ is None or not self.isVisible():
      return
    asked = self._asked()
    kept = (self.__view_lives__ or {}).get(asked[0])
    if kept is not None and kept[0] == asked:
      self.__view_lighting__ = None
      self.lightTimer.stop()
      self._showLife(kept[1])
    elif (self.__view_lighting__ or (None,))[0] != asked:
      game, design, wide, tall = asked
      shown, share = self.__view_life__, self.__rough_share__
      if shown is None or shown.game() != game:
        self._showLife(StillLife(game, design, round(share * wide),
                                 round(share * tall)).lit())
      life = StillLife(*asked)
      self.__view_lighting__ = asked, life, life.pieces()
      self.lightTimer.start()

  def _lightOn(self, ) -> None:
    """Lights the next piece; after the last, shows the picture and
    keeps it, one for each game."""
    asked, life, pieces = self.__view_lighting__
    if next(pieces, None) is not None:
      return
    self.lightTimer.stop()
    self.__view_lighting__ = None
    self.__view_lives__ = {**(self.__view_lives__ or {}),
                           asked[0]: (asked, life)}
    self._showLife(life)

  def _showLife(self, life: StillLife) -> None:
    """Shows the picture 'life'."""
    if life is not self.__view_life__:
      self.__view_life__, self.__view_marks__ = life, {}
      self.__view_hovered__ = ''
      self.setCursor(Qt.CursorShape.ArrowCursor)
    self.update()

  def _hover(self, thing: str) -> None:
    """Has a white line drawn round 'thing', or none for an empty
    string."""
    if thing == self.__view_hovered__:
      return
    self.__view_hovered__ = thing
    self.setCursor(Qt.CursorShape.PointingHandCursor if thing
                   else Qt.CursorShape.ArrowCursor)
    self.update()

  def _mark(self, thing: str, chosen: bool) -> QImage:
    """Returns the image of the line round 'thing', made the first time:
    the gold one of the thing 'chosen', or the white one of the thing
    under the mouse."""
    kept, life = self.__view_marks__, self.__view_life__
    if (thing, chosen) not in kept:
      ratio = self.devicePixelRatioF()
      near = self.__line_near__ * ratio
      far = (self.__line_far__ if chosen else self.__hover_far__) * ratio
      line = life.outlineOf(thing, near, far)
      edge = life.outlineOf(thing, near - 1.5 * ratio, far + 2.0 * ratio)
      tint = self.chosenColor if chosen else self.hoverColor
      kept[thing, chosen] = self._imageOf(_tinted(line, tuple(
        part / 255.0 for part in (tint.red, tint.green, tint.blue)),
        0.75 * edge))
    return kept[thing, chosen]

  def _imageOf(self, pixels: numpy.ndarray) -> QImage:
    """Returns 'pixels', a number each, as an image of its own."""
    tall, wide = pixels.shape
    form = QImage.Format.Format_ARGB32_Premultiplied
    return QImage(pixels.astype(numpy.uint32).tobytes(), wide, tall,
                  4 * wide, form).copy()


def _tinted(shape: numpy.ndarray, tint: tuple,
            shadow: numpy.ndarray) -> numpy.ndarray:
  """Returns the pixels of 'shape', how much of each is covered, in
  'tint', red, green and blue, over a black 'shadow'."""
  cover = shape + shadow * (1.0 - shape)
  alpha, red, green, blue = (
    (255.0 * numpy.clip(part, 0.0, 1.0) + 0.5).astype(numpy.uint32)
    for part in (cover, *(shape * strength for strength in tint)))
  return (alpha << 24) | (red << 16) | (green << 8) | blue
