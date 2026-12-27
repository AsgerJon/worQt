"""
ColourField subclasses 'PaintedWidget' and is a field of all the shades
of one hue, chosen from with the mouse.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QPointF, QRectF, QSize, Signal
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainterPath, QPen
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QWidget
from worktoy.desc import AttriBox, Field
from worktoy.dispatch import overload

from ....paint_ops import AbstractPaintOp
from ....utils import Color, WFont
from ....utils.font_nums import FontWeightNum, GenericFamilyNum
from ....widgets import PaintedWidget

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from PySide6.QtCore import QEvent
  from PySide6.QtGui import QMouseEvent, QPaintEvent

  from ....utils import WPainter
  from ....utils.geom import Rect

_WORDS = Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap


class PaintColourField(AbstractPaintOp):
  """
  PaintColourField subclasses 'AbstractPaintOp' and paints a
  'ColourField': its hue, paler to the left and darker downwards, a ring
  round the shade chosen; greyed out, the field in the dark and the words
  that say why.
  """

  #  Annotations
  widget: ColourField

  def paint(self, painter: WPainter, rect: Rect, e: QPaintEvent) -> Rect:
    """The 'paint' method paints the field, then the ring or the
    words."""
    widget = self.widget
    painter.fillRect(rect.Q, widget.paddingsColor.fillBrush)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    box = widget.fieldRect()
    path = QPainterPath()
    path.addRoundedRect(box, 4.0, 4.0)
    if not widget.isEnabled():
      painter.fillPath(path, widget.shutColor.fillBrush)
      painter.setPen(QPen(widget.frameColor.Q, 1.0))
      painter.drawPath(path)
      painter.setFont(widget.font)
      painter.setPen(widget.font.color.Q)
      painter.drawText(box.adjusted(24.0, 12.0, -24.0, -12.0), _WORDS,
                       widget.reason)
      return rect
    pale = QLinearGradient(box.topLeft(), box.topRight())
    pale.setColorAt(0.0, QColor(255, 255, 255))
    pale.setColorAt(1.0, QColor.fromHsvF(widget.hue, 1.0, 1.0))
    painter.fillPath(path, QBrush(pale))
    dark = QLinearGradient(box.topLeft(), box.bottomLeft())
    dark.setColorAt(0.0, QColor(0, 0, 0, 0))
    dark.setColorAt(1.0, QColor(0, 0, 0, 255))
    painter.fillPath(path, QBrush(dark))
    painter.setPen(QPen(widget.frameColor.Q, 1.0))
    painter.drawPath(path)
    spot = widget.pointOf(widget.depth, widget.light)
    #  At the edges the ring stays whole.
    spot = QPointF(min(max(spot.x(), box.left() + 8.0), box.right() - 8.0),
                   min(max(spot.y(), box.top() + 8.0), box.bottom() - 8.0))
    painter.setPen(QPen(QColor(0, 0, 0, 170), 4.0))
    painter.drawEllipse(spot, 7.0, 7.0)
    painter.setPen(QPen(QColor(255, 255, 255), 2.0))
    painter.drawEllipse(spot, 7.0, 7.0)
    return rect


class ColourField(PaintedWidget):
  """
  ColourField subclasses 'PaintedWidget' and is a field of all the
  shades of one 'hue', as drawing programs have it: pale at the left and
  deep at the right, 'depth', dark at the bottom and light at the top,
  'light', each nought to one. A press or a drag chooses the shade under
  the pointer, held to the field's edges: 'shadeMoved' tells of each on
  the way, depth first, and 'shadeLeft' as the button is let go; a drag
  given up, 'dropDrag', tells of neither till the next press.
  'setShade' shows another and tells of nothing. Greyed out it shows no
  shades but its 'reason', in words.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Fallback Variables
  __fallback_paddings_color__ = Color(37, 38, 42)
  __fallback_frame_color__ = Color(70, 74, 80)
  __fallback_shut_color__ = Color(43, 45, 49)

  #  Private Variables
  __field_hue__: float = 0.0
  __field_depth__: float = 0.0
  __field_light__: float = 1.0
  __field_reason__: str = ''
  __field_held__: bool = False

  #  Public Variables
  fieldOp = PaintColourField()
  font = AttriBox[WFont](
      GenericFamilyNum.SANS,
      FontWeightNum.NORMAL,
      10,
      Color(168, 172, 180),
  )

  #  Virtual Variables
  hue: Field[float] = Field()
  depth: Field[float] = Field()
  light: Field[float] = Field()
  reason: Field[str] = Field()
  frameColor: Field[Color] = Field()
  shutColor: Field[Color] = Field()

  #  Signals
  shadeMoved = Signal(float, float)
  shadeLeft = Signal()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @hue.GET
  def _getHue(self, ) -> float:
    """The 'hue' getter returns the hue shown, nought to one round the
    colours from red to red."""
    return self.__field_hue__

  @depth.GET
  def _getDepth(self, ) -> float:
    """The 'depth' getter returns how deep the shade chosen is, nought
    white or grey, one the hue itself."""
    return self.__field_depth__

  @light.GET
  def _getLight(self, ) -> float:
    """The 'light' getter returns how light the shade chosen is, nought
    black."""
    return self.__field_light__

  @reason.GET
  def _getReason(self, ) -> str:
    """The 'reason' getter returns why the field is greyed out, in
    words."""
    return self.__field_reason__

  @frameColor.GET
  def _getFrameColor(self, ) -> Color:
    return self.__fallback_frame_color__

  @shutColor.GET
  def _getShutColor(self, ) -> Color:
    return self.__fallback_shut_color__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  SETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @reason.SET
  def _setReason(self, reason: str) -> None:
    """The 'reason' setter words why the field is greyed out."""
    if reason != self.__field_reason__:
      self.__field_reason__ = reason
      self.update()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PySide6 API  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def sizeHint(self, ) -> QSize:
    return QSize(320, 170)

  def minimumSizeHint(self, ) -> QSize:
    return QSize(120, 80)

  def mousePressEvent(self, event: QMouseEvent) -> None:
    """A press chooses the shade under it."""
    if event.button() != Qt.MouseButton.LeftButton:
      return event.ignore()
    self.__field_held__ = True
    self._choose(event.position())
    event.accept()

  def mouseMoveEvent(self, event: QMouseEvent) -> None:
    """A drag takes the shade along."""
    if not self.__field_held__:
      return event.ignore()
    self._choose(event.position())
    event.accept()

  def mouseReleaseEvent(self, event: QMouseEvent) -> None:
    """The button let go keeps the shade."""
    if event.button() != Qt.MouseButton.LeftButton:
      return event.ignore()
    if self.__field_held__:
      self.__field_held__ = False
      self.shadeLeft.emit()
    event.accept()

  def changeEvent(self, event: QEvent) -> None:
    """Greying out paints the field anew."""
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
    self.setCursor(Qt.CursorShape.CrossCursor)
    self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def setShade(self, hue: float, depth: float, light: float) -> None:
    """The 'setShade' method shows the hue and rings the shade told, and
    tells of nothing."""
    self.__field_hue__ = hue
    self.__field_depth__, self.__field_light__ = depth, light
    self.update()

  def dropDrag(self, ) -> None:
    """The 'dropDrag' method gives up the drag under way, if any: what
    the mouse does till the button is pressed again chooses nothing."""
    self.__field_held__ = False

  def fieldRect(self, ) -> QRectF:
    """The 'fieldRect' method returns where the shades are, inside the
    frame."""
    return QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)

  def pointOf(self, depth: float, light: float) -> QPointF:
    """The 'pointOf' method returns where on the widget the shade so
    deep and so light is."""
    box = self.fieldRect()
    return QPointF(box.left() + depth * box.width(),
                   box.bottom() - light * box.height())

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _choose(self, point: QPointF) -> None:
    """Chooses the shade under 'point', or the nearest there is, and
    tells of it."""
    box = self.fieldRect()
    depth = (point.x() - box.left()) / box.width()
    light = (box.bottom() - point.y()) / box.height()
    self.setShade(self.hue, min(max(depth, 0.0), 1.0),
                  min(max(light, 0.0), 1.0))
    self.shadeMoved.emit(self.depth, self.light)
