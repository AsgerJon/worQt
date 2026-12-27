"""
ColourSwatches subclasses 'PaintedWidget' and is a row of ready colours
to choose from.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QPointF, QRectF, QSize, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget
from worktoy.desc import Field
from worktoy.dispatch import overload

from ....paint_ops import AbstractPaintOp
from ....utils import Color
from ....widgets import PaintedWidget

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from PySide6.QtCore import QEvent
  from PySide6.QtGui import QMouseEvent, QPaintEvent

  from ....utils import WPainter
  from ....utils.geom import Rect


class PaintColourSwatches(AbstractPaintOp):
  """
  PaintColourSwatches subclasses 'AbstractPaintOp' and paints
  'ColourSwatches': each ready colour in a frame, the one in use in the
  accent's, set in from it so the frame shows round any colour, the one
  under the mouse in a light one; greyed out, the frames alone.
  """

  #  Annotations
  widget: ColourSwatches

  def paint(self, painter: WPainter, rect: Rect, e: QPaintEvent) -> Rect:
    """The 'paint' method paints the colours in their frames."""
    widget = self.widget
    painter.fillRect(rect.Q, widget.paddingsColor.fillBrush)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    for index, colour in enumerate(widget.colours()):
      box = widget.boxOf(index)
      if not widget.isEnabled():
        painter.setPen(QPen(widget.frameColor.Q, 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(box, 4.0, 4.0)
        continue
      if colour == widget.colour:
        painter.setPen(QPen(widget.chosenColor.Q, 2.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(box, 5.0, 5.0)
        painter.setPen(Qt.PenStyle.NoPen)
        box = box.adjusted(3.5, 3.5, -3.5, -3.5)
      elif index == widget.hovered:
        painter.setPen(QPen(widget.hoverColor.Q, 1.5))
      else:
        painter.setPen(QPen(widget.frameColor.Q, 1.0))
      painter.setBrush(QBrush(QColor(colour)))
      painter.drawRoundedRect(box, 4.0, 4.0)
    return rect


class ColourSwatches(PaintedWidget):
  """
  ColourSwatches subclasses 'PaintedWidget' and is a row of ready
  colours, 'setColours', each '#rrggbb'. A click on one takes it,
  'colourPicked'. The one that is the 'colour' in use is framed in the
  accent, and none is while the colour in use is none of them.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Fallback Variables
  __fallback_paddings_color__ = Color(37, 38, 42)
  __fallback_frame_color__ = Color(82, 86, 94)
  __fallback_hover_color__ = Color(212, 212, 212)
  __fallback_chosen_color__ = Color(229, 192, 123)
  __swatch_gap__ = 8.0  # pixels between two

  #  Private Variables
  __ready_colours__: tuple = ()
  __ready_colour__: str = ''
  __ready_hovered__: int = -1
  __ready_pressed__: int = -1

  #  Public Variables
  swatchesOp = PaintColourSwatches()

  #  Virtual Variables
  colour: Field[str] = Field()
  hovered: Field[int] = Field()
  frameColor: Field[Color] = Field()
  hoverColor: Field[Color] = Field()
  chosenColor: Field[Color] = Field()

  #  Signals
  colourPicked = Signal(str)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @colour.GET
  def _getColour(self, ) -> str:
    """The 'colour' getter returns the colour in use."""
    return self.__ready_colour__

  @hovered.GET
  def _getHovered(self, ) -> int:
    """The 'hovered' getter returns which colour is under the mouse, -1
    for none."""
    return self.__ready_hovered__

  @frameColor.GET
  def _getFrameColor(self, ) -> Color:
    return self.__fallback_frame_color__

  @hoverColor.GET
  def _getHoverColor(self, ) -> Color:
    return self.__fallback_hover_color__

  @chosenColor.GET
  def _getChosenColor(self, ) -> Color:
    return self.__fallback_chosen_color__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  SETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @colour.SET
  def _setColour(self, colour: str) -> None:
    """The 'colour' setter frames 'colour', if it is among them."""
    framed = (self.__ready_colour__, colour)
    self.__ready_colour__ = colour
    if framed[0] != colour and any(each in self.__ready_colours__
                                   for each in framed):
      self.update()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PySide6 API  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def sizeHint(self, ) -> QSize:
    return QSize(320, 30)

  def minimumSizeHint(self, ) -> QSize:
    return QSize(160, 24)

  def mousePressEvent(self, event: QMouseEvent) -> None:
    """A press is taken, so the release is the row's."""
    if event.button() != Qt.MouseButton.LeftButton:
      return event.ignore()
    self.__ready_pressed__ = self.indexAt(event.position())
    event.accept()

  def mouseReleaseEvent(self, event: QMouseEvent) -> None:
    """A click on a colour takes it."""
    if event.button() != Qt.MouseButton.LeftButton:
      return event.ignore()
    index, pressed = self.indexAt(event.position()), self.__ready_pressed__
    self.__ready_pressed__ = -1
    if index >= 0 and index == pressed:
      self.colourPicked.emit(self.colours()[index])
    event.accept()

  def mouseMoveEvent(self, event: QMouseEvent) -> None:
    """The colour under the mouse lights up."""
    self._hover(self.indexAt(event.position()))

  def leaveEvent(self, event: QEvent) -> None:
    self._hover(-1)

  def changeEvent(self, event: QEvent) -> None:
    """Greying out paints the row anew."""
    PaintedWidget.changeEvent(self, event)
    self.update()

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
    self.setCursor(Qt.CursorShape.PointingHandCursor)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def colours(self, ) -> tuple[str, ...]:
    """The 'colours' method returns the ready colours, left to right."""
    return self.__ready_colours__

  def setColours(self, colours: tuple) -> None:
    """The 'setColours' method offers 'colours', each '#rrggbb'."""
    if tuple(colours) != self.__ready_colours__:
      self.__ready_colours__ = tuple(colours)
      self.update()

  def boxOf(self, index: int) -> QRectF:
    """The 'boxOf' method returns where on the widget the colour 'index'
    is: all alike, and together as wide as it is."""
    count, gap = max(len(self.colours()), 1), self.__swatch_gap__
    wide = (self.width() - 3.0 - (count - 1) * gap) / count
    return QRectF(1.5 + index * (wide + gap), 1.5, wide,
                  self.height() - 3.0)

  def indexAt(self, point: QPointF) -> int:
    """The 'indexAt' method returns which colour is under 'point', -1
    for none."""
    for index in range(len(self.colours())):
      if self.boxOf(index).contains(point):
        return index
    return -1

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _hover(self, index: int) -> None:
    """Lights the colour 'index' up, or none for -1."""
    if index != self.__ready_hovered__:
      self.__ready_hovered__ = index
      self.update()
