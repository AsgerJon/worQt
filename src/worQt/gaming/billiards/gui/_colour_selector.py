"""
ColourSelector subclasses 'PaintedWidget' and is where one colour is
chosen: by its shade and hue, as it is written, or from ready ones.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import colorsys
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QRectF, QSize, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget
from worktoy.core.sentinels import THIS
from worktoy.desc import AttriBox, Field
from worktoy.dispatch import overload

from ....engineering.gui import CheckBox
from ....paint_ops import AbstractPaintOp
from ....utils import Color, WFont
from ....utils.font_nums import FontWeightNum, GenericFamilyNum
from ....widgets import PaintedWidget
from ._colour_field import ColourField
from ._colour_swatches import ColourSwatches
from ._hex_field import HexField
from ._hue_slider import HueSlider

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from PySide6.QtCore import QEvent
  from PySide6.QtGui import QPaintEvent, QResizeEvent

  from ....utils import WPainter
  from ....utils.geom import Rect

_LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
_TITLE = 26  # pixels down the title takes
_SHADES = 172  # pixels down the field of shades and the strip of hues take
_HUES = 28  # pixels across the strip of hues takes
_ROW = 30  # pixels down each row under them takes
_GAP = 10  # pixels between the parts
_SWATCH = 56  # pixels across the colour itself is shown
#  A colour whose depth and light make no more than this, black, grey or
#  white to the eye, shows no hue; and how deep and how light one is that
#  shows its hue well.
_HUELESS = 0.05
_CLEAR = (0.80, 0.75)


class PaintColourSelector(AbstractPaintOp):
  """
  PaintColourSelector subclasses 'AbstractPaintOp' and paints a
  'ColourSelector's title and the colour itself, both dimmed while there
  is nothing to choose.
  """

  #  Annotations
  widget: ColourSelector

  def paint(self, painter: WPainter, rect: Rect, e: QPaintEvent) -> Rect:
    """The 'paint' method paints the title and the colour."""
    widget = self.widget
    painter.fillRect(rect.Q, widget.paddingsColor.fillBrush)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setFont(widget.font)
    if not widget.isEnabled():
      painter.setPen(widget.dimColor.Q)
    painter.drawText(QRectF(1.0, 0.0, widget.width() - 2.0, _TITLE - 4.0),
                     _LEFT, widget.title)
    painter.setPen(QPen(widget.frameColor.Q, 1.0))
    if widget.isEnabled():
      painter.setBrush(QBrush(QColor(widget.colour)))
    painter.drawRoundedRect(widget.swatchRect(), 4.0, 4.0)
    return rect


class ColourSelector(PaintedWidget):
  """
  ColourSelector subclasses 'PaintedWidget' and is where one 'colour',
  '#rrggbb', is chosen, always there, no dialog to open (the user: "two
  colour selectors, primary and secondary would be permanently
  visible"). Top to bottom: its 'title', what it colours; the field of
  shades, 'shades', and the strip of hues, 'hues', beside it; the colour
  itself and as it is written, 'written', to be typed over, and beside
  it, where the colour may go with another, a box to tick for that,
  'tie', hidden until shown and its owner's to word and to heed; and
  ready colours, 'swatches'.

  'colourDragged' tells of each colour on the way of a drag, and
  'colourTaken' of the one kept: as the button is let go, as a colour is
  typed whole, or as a ready one is clicked. Setting 'colour' shows it and
  tells of nothing; a colour without a hue, white, grey or black, leaves
  the strip at the hue it was at, and so does a drag through one; 'begin'
  shows the colour of another thing, one without a hue at red. A hue taken
  from the strip for a colour that shows none, black marks, comes in a
  clear shade: it would change nothing to see else. 'dropDrag' gives up a
  drag under way. 'shut' greys the selector out, saying why, and 'open' has
  it choose again: its parts stay where they are.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Fallback Variables
  __fallback_paddings_color__ = Color(37, 38, 42)
  __fallback_frame_color__ = Color(82, 86, 94)
  __fallback_dim_color__ = Color(120, 124, 132)

  #  Private Variables
  __chosen_colour__: str = '#ffffff'
  __chosen_shade__: tuple = (0.0, 0.0, 1.0)  # hue, depth, light
  __selector_title__: str = ''

  #  Public Variables
  selectorOp = PaintColourSelector()
  shades = AttriBox[ColourField](THIS)
  hues = AttriBox[HueSlider](THIS)
  written = AttriBox[HexField](THIS)
  tie = AttriBox[CheckBox](THIS)
  swatches = AttriBox[ColourSwatches](THIS)
  font = AttriBox[WFont](
      GenericFamilyNum.SANS,
      FontWeightNum.BOLD,
      11,
      Color(212, 212, 212),
  )

  #  Virtual Variables
  colour: Field[str] = Field()
  title: Field[str] = Field()
  frameColor: Field[Color] = Field()
  dimColor: Field[Color] = Field()

  #  Signals
  colourDragged = Signal(str)
  colourTaken = Signal(str)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @colour.GET
  def _getColour(self, ) -> str:
    """The 'colour' getter returns the colour chosen, '#rrggbb'."""
    return self.__chosen_colour__

  @title.GET
  def _getTitle(self, ) -> str:
    """The 'title' getter returns what the selector colours."""
    return self.__selector_title__

  @frameColor.GET
  def _getFrameColor(self, ) -> Color:
    return self.__fallback_frame_color__

  @dimColor.GET
  def _getDimColor(self, ) -> Color:
    return self.__fallback_dim_color__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  SETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @colour.SET
  def _setColour(self, colour: str) -> None:
    """The 'colour' setter shows 'colour', '#rrggbb', and tells of
    nothing; the one shown already leaves the strip and the ring just
    where the hand has them."""
    if colour == self.__chosen_colour__:
      return
    hue, depth, light = colorsys.rgb_to_hsv(
      *(int(colour[k:k + 2], 16) / 255.0 for k in (1, 3, 5)))
    kept, deep, _ = self.__chosen_shade__
    if light == 0.0:
      hue, depth = kept, deep
    elif depth == 0.0:
      hue = kept
    self.__chosen_shade__ = hue, depth, light
    self._show(colour)

  @title.SET
  def _setTitle(self, title: str) -> None:
    """The 'title' setter words what the selector colours."""
    if title != self.__selector_title__:
      self.__selector_title__ = title
      self.update()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PySide6 API  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def sizeHint(self, ) -> QSize:
    return QSize(368, _TITLE + _SHADES + 2 * (_ROW + _GAP))

  def minimumSizeHint(self, ) -> QSize:
    return self.sizeHint()

  def resizeEvent(self, event: QResizeEvent) -> None:
    PaintedWidget.resizeEvent(self, event)
    self._place()

  def changeEvent(self, event: QEvent) -> None:
    """Greying out paints the title anew."""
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
    self.shades.shadeMoved.connect(self._shadeMoved)
    self.shades.shadeLeft.connect(self._taken)
    self.hues.hueMoved.connect(self._hueMoved)
    self.hues.hueLeft.connect(self._taken)
    self.written.colourTyped.connect(self._given)
    self.swatches.colourPicked.connect(self._given)
    self.tie.hide()
    self._show(self.__chosen_colour__)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def begin(self, colour: str) -> None:
    """The 'begin' method shows 'colour', another thing's, and tells of
    nothing: no hue is left of the colour shown before."""
    self.__chosen_colour__ = ''
    self.__chosen_shade__ = 0.0, 0.0, 1.0
    self.colour = colour

  def dropDrag(self, ) -> None:
    """The 'dropDrag' method gives up a drag under way in the field or
    on the strip: nothing more is told of it."""
    self.shades.dropDrag()
    self.hues.dropDrag()

  def open(self, ) -> None:
    """The 'open' method has the selector choose."""
    self.shades.reason = ''
    self.setEnabled(True)

  def shut(self, reason: str) -> None:
    """The 'shut' method greys the selector out, 'reason' saying why
    where the shades were."""
    self.shades.reason = reason
    self.setEnabled(False)

  def swatchRect(self, ) -> QRectF:
    """The 'swatchRect' method returns where the colour itself is
    shown."""
    top = _TITLE + _SHADES + _GAP
    return QRectF(1.5, top + 1.5, _SWATCH - 3.0, _ROW - 3.0)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _place(self, ) -> None:
    """Places the parts, top to bottom."""
    wide, row = self.width(), _TITLE + _SHADES + _GAP
    self.shades.setGeometry(0, _TITLE, wide - _HUES - _GAP, _SHADES)
    self.hues.setGeometry(wide - _HUES, _TITLE, _HUES, _SHADES)
    self.written.setGeometry(_SWATCH + _GAP, row,
                             self.written.sizeHint().width(), _ROW)
    left = self.written.geometry().right() + 1 + 2 * _GAP
    self.tie.setGeometry(left, row, wide - left, _ROW)
    self.swatches.setGeometry(0, row + _ROW + _GAP, wide, _ROW)

  def _show(self, colour: str) -> None:
    """Shows 'colour' in all the parts, the ring and the strip where the
    shade kept has them."""
    self.__chosen_colour__ = colour
    hue, depth, light = self.__chosen_shade__
    self.shades.setShade(hue, depth, light)
    self.hues.setHue(hue)
    self.written.colour = colour
    self.swatches.colour = colour
    self.update(self.swatchRect().toAlignedRect())

  def _shadeMoved(self, depth: float, light: float) -> None:
    """The shade dragged in the field: the colour follows."""
    hue, _, _ = self.__chosen_shade__
    self._dragged(hue, depth, light)

  def _hueMoved(self, hue: float) -> None:
    """The hue dragged on the strip: the colour follows, one that shows
    no hue in a shade that does."""
    _, depth, light = self.__chosen_shade__
    if depth * light <= _HUELESS:
      depth, light = _CLEAR
    self._dragged(hue, depth, light)

  def _dragged(self, hue: float, depth: float, light: float) -> None:
    """Shows the shade told and tells of its colour."""
    self.__chosen_shade__ = hue, depth, light
    self.written.clearFocus()
    self._show('#%02x%02x%02x' % tuple(
      round(255.0 * part)
      for part in colorsys.hsv_to_rgb(hue, depth, light)))
    self.colourDragged.emit(self.colour)

  def _taken(self, ) -> None:
    """Tells of the colour kept, as the button is let go."""
    self.colourTaken.emit(self.colour)

  def _given(self, colour: str) -> None:
    """Shows a 'colour' typed or picked, and tells of it, kept."""
    self.colour = colour
    self.colourTaken.emit(colour)
