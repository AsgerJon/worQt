"""
HexField subclasses 'PaintedWidget' and holds a colour as it is written,
'#rrggbb', to be read and typed over.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import re
from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QGuiApplication, QKeySequence
from PySide6.QtWidgets import QWidget
from worktoy.desc import AttriBox, Field
from worktoy.dispatch import overload

from ....engineering.gui._paint_field import PaintFieldBox
from ....paint_ops import AbstractPaintOp
from ....utils import Color, WFont
from ....utils.font_nums import FontWeightNum, GenericFamilyNum
from ....widgets import PaintedWidget

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from PySide6.QtGui import QFocusEvent, QKeyEvent, QMouseEvent
  from PySide6.QtGui import QPaintEvent

  from ....utils import WPainter
  from ....utils.geom import Rect

_CENTRE = Qt.AlignmentFlag.AlignCenter
_DIGITS = '0123456789abcdefABCDEF'
#  A colour written whole, with its '#' or without; and the short way,
#  each digit meant twice.
_WHOLE = re.compile('#?([0-9a-fA-F]{6})')
_SHORT = re.compile('#?([0-9a-fA-F]{3})')


class PaintHexField(AbstractPaintOp):
  """
  PaintHexField subclasses 'AbstractPaintOp' and paints a 'HexField's
  text, centred, marked while the next key replaces it all, a caret
  after it while it is typed.
  """

  #  Annotations
  widget: HexField

  def paint(self, painter: WPainter, rect: Rect, e: QPaintEvent) -> Rect:
    """The 'paint' method paints the text, its mark or its caret."""
    widget, box = self.widget, QRectF(rect.Q)
    if not widget.isEnabled():
      return rect
    text = widget.shownText
    wide = widget.font.metrics.horizontalAdvance(text)
    left = box.center().x() - 0.5 * wide
    if widget.hasFocus() and widget.typed is None:
      painter.fillRect(QRectF(left - 3.0, box.top() + 5.0, wide + 6.0,
                              box.height() - 10.0),
                       widget.markColor.fillBrush)
    painter.setFont(widget.font)
    painter.drawText(box, _CENTRE, text)
    if widget.typed is not None:
      x = left + wide + 1.5
      painter.drawLine(QPointF(x, box.top() + 6.0),
                       QPointF(x, box.bottom() - 6.0))
    return rect


class HexField(PaintedWidget):
  """
  HexField subclasses 'PaintedWidget' and holds a 'colour' as it is
  written, '#rrggbb' in small letters. A click marks it, and the first
  digit typed replaces it; the '#' may be left out. The sixth digit takes
  the colour, 'colourTyped', and so does Enter after three of the short
  way, '#abc' for '#aabbcc', and a colour pasted; Escape, or leaving the
  field, gives up what is no colour yet. A colour taken, Enter and Escape
  leave the field. While it is typed in, its keys are its own and no
  shortcut's; once it is left they are not: 'a' and 'd' turn the aim at the
  table again. Setting 'colour' shows it, gives up what is typed and tells
  of nothing.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Fallback Variables
  __fallback_face_color__ = Color(30, 31, 34)
  __fallback_shut_color__ = Color(43, 45, 49)
  __fallback_frame_color__ = Color(70, 74, 80)
  __fallback_hover_frame_color__ = Color(110, 115, 125)
  __fallback_focus_frame_color__ = Color(229, 192, 123)
  __fallback_mark_color__ = Color(61, 111, 180)

  #  Private Variables
  __field_colour__: str = '#ffffff'
  __field_typed__: str | None = None

  #  Public Variables
  boxOp = PaintFieldBox()
  hexOp = PaintHexField()
  font = AttriBox[WFont](
      GenericFamilyNum.MONO,
      FontWeightNum.NORMAL,
      11,
      Color(212, 212, 212),
  )
  hovered = AttriBox[bool](False)

  #  Virtual Variables
  colour: Field[str] = Field()
  typed: Field[str] = Field()
  shownText: Field[str] = Field()
  faceColor: Field[Color] = Field()
  frameColor: Field[Color] = Field()
  markColor: Field[Color] = Field()

  #  Signals
  colourTyped = Signal(str)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @colour.GET
  def _getColour(self, ) -> str:
    """The 'colour' getter returns the colour held, '#rrggbb'."""
    return self.__field_colour__

  @typed.GET
  def _getTyped(self, ) -> str | None:
    """The 'typed' getter returns what is typed so far, or 'None' while
    nothing is."""
    return self.__field_typed__

  @shownText.GET
  def _getShownText(self, ) -> str:
    """The 'shownText' getter returns what the field shows: what is
    typed, else the colour."""
    if self.__field_typed__ is not None:
      return self.__field_typed__
    return self.__field_colour__

  @faceColor.GET
  def _getFaceColor(self, ) -> Color:
    if self.isEnabled():
      return self.__fallback_face_color__
    return self.__fallback_shut_color__

  @frameColor.GET
  def _getFrameColor(self, ) -> Color:
    """The frame is accented while the field is typed in, lighter under
    the mouse."""
    if self.isEnabled() and self.hasFocus():
      return self.__fallback_focus_frame_color__
    if self.isEnabled() and self.hovered:
      return self.__fallback_hover_frame_color__
    return self.__fallback_frame_color__

  @markColor.GET
  def _getMarkColor(self, ) -> Color:
    return self.__fallback_mark_color__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  SETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @colour.SET
  def _setColour(self, colour: str) -> None:
    """The 'colour' setter shows 'colour', '#rrggbb', giving up what is
    typed, and tells of nothing; what is no colour raises."""
    whole = _WHOLE.fullmatch(colour)
    if whole is None:
      raise ValueError("a colour is '#rrggbb', not %r" % (colour,))
    self.__field_colour__ = '#%s' % whole.group(1).lower()
    self.__field_typed__ = None
    self.update()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PySide6 API  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def sizeHint(self, ) -> QSize:
    metrics = self.font.metrics
    return QSize(metrics.horizontalAdvance('#000000') + 32,
                 metrics.height() + 12)

  def minimumSizeHint(self, ) -> QSize:
    return self.sizeHint()

  def event(self, event: QEvent) -> bool:
    """The keys typed here are the field's, before any shortcut of the
    window's: 'a' and 'd' are digits of a colour, and turn the aim at the
    table."""
    if event.type() == QEvent.Type.ShortcutOverride:
      event.accept()
      return True
    return PaintedWidget.event(self, event)

  def mousePressEvent(self, event: QMouseEvent) -> None:
    """A click marks the colour, to be typed over."""
    self.setFocus()
    self.__field_typed__ = None
    self.update()
    event.accept()

  def focusInEvent(self, event: QFocusEvent) -> None:
    PaintedWidget.focusInEvent(self, event)
    self.update()

  def focusOutEvent(self, event: QFocusEvent) -> None:
    """Leaving the field gives up what is no colour yet."""
    self.__field_typed__ = None
    PaintedWidget.focusOutEvent(self, event)
    self.update()

  def enterEvent(self, event: QEvent) -> None:
    self.hovered = True
    self.update()

  def leaveEvent(self, event: QEvent) -> None:
    self.hovered = False
    self.update()

  def changeEvent(self, event: QEvent) -> None:
    """Greying out paints the field anew."""
    PaintedWidget.changeEvent(self, event)
    self.update()

  def keyPressEvent(self, event: QKeyEvent) -> None:
    """Keys type a colour, take it, give it up, copy or paste it."""
    key, text = event.key(), event.text()
    if event.matches(QKeySequence.StandardKey.Copy):
      QGuiApplication.clipboard().setText(self.colour)
    elif event.matches(QKeySequence.StandardKey.Paste):
      self._paste(QGuiApplication.clipboard().text())
    elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
      self._enter()
    elif key == Qt.Key.Key_Escape:
      self.clearFocus()
    elif key == Qt.Key.Key_Backspace:
      self.__field_typed__ = (self.typed or '')[:-1]
      self.update()
    elif text and (text in _DIGITS or (text == '#' and not self.typed)):
      self._type(text)
    else:
      return event.ignore()
    event.accept()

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
    self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    self.setCursor(Qt.CursorShape.IBeamCursor)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _type(self, text: str) -> None:
    """Types 'text' after what is typed, and takes the colour once it is
    whole."""
    self.__field_typed__ = (self.typed or '') + text
    self.update()
    whole = _WHOLE.fullmatch(self.typed)
    if whole is not None:
      self._take(whole.group(1))

  def _enter(self, ) -> None:
    """Takes a colour written the short way, and leaves the field."""
    short = _SHORT.fullmatch(self.typed or '')
    if short is not None:
      self._take(''.join(2 * digit for digit in short.group(1)))
    self.clearFocus()

  def _paste(self, text: str) -> None:
    """Takes the colour 'text' writes, if it writes one."""
    text = text.strip()
    whole, short = _WHOLE.fullmatch(text), _SHORT.fullmatch(text)
    if whole is not None:
      self._take(whole.group(1))
    elif short is not None:
      self._take(''.join(2 * digit for digit in short.group(1)))

  def _take(self, digits: str) -> None:
    """Holds the colour of six 'digits', leaves the field, the keys no
    longer its own, and tells of the colour."""
    self.colour = '#%s' % digits
    self.clearFocus()
    self.colourTyped.emit(self.colour)
