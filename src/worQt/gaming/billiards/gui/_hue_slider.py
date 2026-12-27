"""
HueSlider subclasses 'PaintedWidget' and is a strip of all the hues,
chosen from with the mouse.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QPointF, QRectF, QSize, Signal
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter
from PySide6.QtGui import QPainterPath, QPen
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


class PaintHueSlider(AbstractPaintOp):
  """
  PaintHueSlider subclasses 'AbstractPaintOp' and paints a 'HueSlider':
  the hues from red at the top round to red again, a frame across the
  one chosen; greyed out, the strip in the dark.
  """

  #  Annotations
  widget: HueSlider

  def paint(self, painter: WPainter, rect: Rect, e: QPaintEvent) -> Rect:
    """The 'paint' method paints the strip and the frame."""
    widget = self.widget
    painter.fillRect(rect.Q, widget.paddingsColor.fillBrush)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    box = widget.stripRect()
    path = QPainterPath()
    path.addRoundedRect(box, 4.0, 4.0)
    if widget.isEnabled():
      hues = QLinearGradient(box.topLeft(), box.bottomLeft())
      for k in range(7):
        hues.setColorAt(k / 6.0, QColor.fromHsvF(k % 6 / 6.0, 1.0, 1.0))
      painter.fillPath(path, QBrush(hues))
    else:
      painter.fillPath(path, widget.shutColor.fillBrush)
    painter.setPen(QPen(widget.frameColor.Q, 1.0))
    painter.drawPath(path)
    if not widget.isEnabled():
      return rect
    #  At the ends the frame stays whole.
    middle = min(max(widget.pointOf(widget.hue).y(), box.top() + 5.5),
                 box.bottom() - 5.5)
    handle = QRectF(1.5, middle - 4.0, widget.width() - 3.0, 8.0)
    painter.setBrush(QBrush(QColor.fromHsvF(widget.hue, 1.0, 1.0)))
    painter.setPen(QPen(QColor(0, 0, 0, 170), 4.0))
    painter.drawRoundedRect(handle, 3.0, 3.0)
    painter.setPen(QPen(QColor(255, 255, 255), 2.0))
    painter.drawRoundedRect(handle, 3.0, 3.0)
    return rect


class HueSlider(PaintedWidget):
  """
  HueSlider subclasses 'PaintedWidget' and is a strip of all the hues,
  red at the top, down through yellow, green, blue and violet to red
  again. A press or a drag chooses the 'hue' under the pointer, nought
  to one, held to the strip's ends: 'hueMoved' tells of each on the way
  and 'hueLeft' as the button is let go; a drag given up, 'dropDrag',
  tells of neither till the next press. 'setHue' shows another and tells
  of nothing.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Fallback Variables
  __fallback_paddings_color__ = Color(37, 38, 42)
  __fallback_frame_color__ = Color(70, 74, 80)
  __fallback_shut_color__ = Color(43, 45, 49)

  #  Private Variables
  __slider_hue__: float = 0.0
  __slider_held__: bool = False

  #  Public Variables
  stripOp = PaintHueSlider()

  #  Virtual Variables
  hue: Field[float] = Field()
  frameColor: Field[Color] = Field()
  shutColor: Field[Color] = Field()

  #  Signals
  hueMoved = Signal(float)
  hueLeft = Signal()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @hue.GET
  def _getHue(self, ) -> float:
    """The 'hue' getter returns the hue chosen, nought to one."""
    return self.__slider_hue__

  @frameColor.GET
  def _getFrameColor(self, ) -> Color:
    return self.__fallback_frame_color__

  @shutColor.GET
  def _getShutColor(self, ) -> Color:
    return self.__fallback_shut_color__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PySide6 API  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def sizeHint(self, ) -> QSize:
    return QSize(26, 170)

  def minimumSizeHint(self, ) -> QSize:
    return QSize(26, 80)

  def mousePressEvent(self, event: QMouseEvent) -> None:
    """A press chooses the hue under it."""
    if event.button() != Qt.MouseButton.LeftButton:
      return event.ignore()
    self.__slider_held__ = True
    self._choose(event.position())
    event.accept()

  def mouseMoveEvent(self, event: QMouseEvent) -> None:
    """A drag takes the hue along."""
    if not self.__slider_held__:
      return event.ignore()
    self._choose(event.position())
    event.accept()

  def mouseReleaseEvent(self, event: QMouseEvent) -> None:
    """The button let go keeps the hue."""
    if event.button() != Qt.MouseButton.LeftButton:
      return event.ignore()
    if self.__slider_held__:
      self.__slider_held__ = False
      self.hueLeft.emit()
    event.accept()

  def changeEvent(self, event: QEvent) -> None:
    """Greying out paints the strip anew."""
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
    self.setCursor(Qt.CursorShape.PointingHandCursor)
    self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def setHue(self, hue: float) -> None:
    """The 'setHue' method frames 'hue', and tells of nothing."""
    if hue != self.__slider_hue__:
      self.__slider_hue__ = hue
      self.update()

  def dropDrag(self, ) -> None:
    """The 'dropDrag' method gives up the drag under way, if any: what
    the mouse does till the button is pressed again chooses nothing."""
    self.__slider_held__ = False

  def stripRect(self, ) -> QRectF:
    """The 'stripRect' method returns where the hues are, inside the
    frame, the one chosen standing out a little to either side."""
    return QRectF(self.rect()).adjusted(3.5, 0.5, -3.5, -0.5)

  def pointOf(self, hue: float) -> QPointF:
    """The 'pointOf' method returns where on the widget 'hue' is."""
    box = self.stripRect()
    return QPointF(box.center().x(), box.top() + hue * box.height())

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _choose(self, point: QPointF) -> None:
    """Chooses the hue under 'point', or the nearest end's, and tells of
    it."""
    box = self.stripRect()
    hue = (point.y() - box.top()) / box.height()
    self.setHue(min(max(hue, 0.0), 1.0))
    self.hueMoved.emit(self.hue)
