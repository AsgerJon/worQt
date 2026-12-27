"""
ChoiceRow subclasses 'PaintedWidget' and is a title over a row of
buttons, one of them the choice in use.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtWidgets import QWidget
from worktoy.desc import AttriBox, Field
from worktoy.dispatch import overload

from ....engineering.gui import ToolButton
from ....paint_ops import AbstractPaintOp
from ....utils import Color, WFont
from ....utils.font_nums import FontWeightNum, GenericFamilyNum
from ....widgets import PaintedWidget

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from PySide6.QtGui import QPaintEvent, QResizeEvent

  from ....utils import WPainter
  from ....utils.geom import Rect

_LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
_TITLE = 26  # pixels down the title takes
_ROW = 30  # pixels down the buttons take
_GAP = 6  # pixels between two buttons
_WIDE = 368  # pixels across a row asks for, a 'ColourSelector's


class PaintChoiceRow(AbstractPaintOp):
  """
  PaintChoiceRow subclasses 'AbstractPaintOp' and paints a 'ChoiceRow's
  title, dimmed while there is nothing to choose.
  """

  #  Annotations
  widget: ChoiceRow

  def paint(self, painter: WPainter, rect: Rect, e: QPaintEvent) -> Rect:
    """The 'paint' method paints the title."""
    widget = self.widget
    painter.fillRect(rect.Q, widget.paddingsColor.fillBrush)
    painter.setFont(widget.font)
    if not widget.isEnabled():
      painter.setPen(widget.dimColor.Q)
    painter.drawText(QRectF(1.0, 0.0, widget.width() - 2.0, _TITLE - 4.0),
                     _LEFT, widget.title)
    return rect


class ChoiceRow(PaintedWidget):
  """
  ChoiceRow subclasses 'PaintedWidget' and offers a few choices side by
  side, a button each, under the 'title' that says what is chosen; the
  one in use has an accented frame. 'offer' tells it the keys the choices
  go by, once, 'wordChoices' what the title and the buttons say, and
  'showChoice' the key in use, none lit for one it does not offer. A
  click changes nothing itself: 'choiceTaken' tells of the key, and the
  owner shows what came of it.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Fallback Variables
  __fallback_paddings_color__ = Color(37, 38, 42)
  __fallback_dim_color__ = Color(120, 124, 132)

  #  Private Variables
  __choice_buttons__: dict | None = None  # by key, as offered
  __row_title__: str = ''

  #  Public Variables
  rowOp = PaintChoiceRow()
  font = AttriBox[WFont](
      GenericFamilyNum.SANS,
      FontWeightNum.BOLD,
      11,
      Color(212, 212, 212),
  )

  #  Virtual Variables
  title: Field[str] = Field()
  dimColor: Field[Color] = Field()

  #  Signals
  choiceTaken = Signal(object)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @title.GET
  def _getTitle(self, ) -> str:
    """The 'title' getter returns what is chosen here."""
    return self.__row_title__

  @dimColor.GET
  def _getDimColor(self, ) -> Color:
    return self.__fallback_dim_color__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PySide6 API  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def sizeHint(self, ) -> QSize:
    return QSize(_WIDE, _TITLE + _ROW)

  def minimumSizeHint(self, ) -> QSize:
    return self.sizeHint()

  def resizeEvent(self, event: QResizeEvent) -> None:
    PaintedWidget.resizeEvent(self, event)
    self._place()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @overload(QWidget)
  def __init__(self, parent: QWidget) -> None:
    PaintedWidget.__init__(self, parent)

  @overload()
  def __init__(self, ) -> None:
    PaintedWidget.__init__(self, )

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def offer(self, keys: tuple) -> None:
    """The 'offer' method gives the row a button for each of 'keys', in
    their order; a row that has its buttons raises."""
    if self.__choice_buttons__ is not None:
      raise RuntimeError('the row offers %r already' % (
        tuple(self.__choice_buttons__),))
    self.__choice_buttons__ = {key: ToolButton(self) for key in keys}
    for key, button in self.__choice_buttons__.items():
      button.clicked.connect(lambda key=key: self.choiceTaken.emit(key))
    self._place()

  def buttons(self, ) -> dict:
    """The 'buttons' method returns the button of each choice, by its
    key."""
    return dict(self.__choice_buttons__ or {})

  def wordChoices(self, title: str, words: dict) -> None:
    """The 'wordChoices' method has the row say 'title', and the button
    of each key what 'words' has for it."""
    if title != self.__row_title__:
      self.__row_title__ = title
      self.update()
    changed = False
    for key, button in self.buttons().items():
      if button.text != words[key]:
        button.text, changed = words[key], True
    if changed:
      self._place()

  def showChoice(self, choice: object) -> None:
    """The 'showChoice' method shows the key 'choice' as the one in
    use."""
    for key, button in self.buttons().items():
      if button.checked != (key == choice):
        button.checked = key == choice
        button.update()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _place(self, ) -> None:
    """Lays the buttons side by side over the whole width, each as wide
    as its words ask and as much wider, or narrower, as the others."""
    buttons = tuple(self.buttons().values())
    if not buttons:
      return
    asked = [button.sizeHint().width() for button in buttons]
    room = self.width() - _GAP * (len(buttons) - 1)
    more, left = (room - sum(asked)) / len(buttons), 0.0
    for button, wide in zip(buttons, asked):
      right = left + wide + more
      button.setGeometry(round(left), _TITLE,
                         round(right) - round(left), _ROW)
      left = right + _GAP
