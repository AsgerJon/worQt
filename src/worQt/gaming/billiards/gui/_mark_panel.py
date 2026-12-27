"""
MarkPanel subclasses 'AbstractWidget' and is where the marks on the
balls are chosen: their kind, how many, their size and their shape.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QSize, Signal
from PySide6.QtWidgets import QWidget
from worktoy.core.sentinels import THIS
from worktoy.desc import AttriBox
from worktoy.dispatch import overload

from ....engineering.gui import CheckBox
from ....widgets import AbstractWidget
from .. import MARK_COUNTS, MARK_SHAPES, MARK_SIZES, BallDesign
from .._phrasebook import ENGLISH
from ._choice_row import ChoiceRow

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from PySide6.QtGui import QResizeEvent

  from .._phrasebook import Phrasebook

#  The phrase each kind of mark, each size and each shape goes by, here
#  and in the menu 'Balls'.
MARK_WORDS = {'none': 'balls.none', 'circles': 'balls.circles',
              'rectangles': 'balls.rectangles'}
SIZE_WORDS = ('balls.small', 'balls.medium', 'balls.large',
              'balls.huge')
SHAPE_WORDS = ('balls.square', 'balls.stout', 'balls.slim')
_ACROSS = 24  # pixels between the two halves, as between the selectors
_DOWN = 10  # pixels between the two rows
_BOX = 22  # pixels down the box for round corners, clear of the buttons


class MarkPanel(AbstractWidget):
  """
  MarkPanel subclasses 'AbstractWidget' and has every choice there is of
  the marks that show how the balls turn (the user: "The mark
  types/amounts must be in the colour menu as well"): 'kinds', none,
  circles or rectangles; 'counts', how many a ball; 'sizes'; and
  'shapes', of rectangles, with a box to tick for round corners,
  'rounding'. The marks are the same on all the balls, so all of it is
  there whatever ball is chosen beside it; what a kind has no use for is
  greyed out where it stands.

  'showDesign' shows a 'BallDesign' in the words of a 'Phrasebook', the
  size and shape nearest to its own lit, a shape only where the marks
  are rectangles. A choice changes nothing
  itself: 'designTaken' tells of the design as it would then be.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Private Variables
  __shown_design__: BallDesign = BallDesign()

  #  Public Variables
  kinds = AttriBox[ChoiceRow](THIS)
  counts = AttriBox[ChoiceRow](THIS)
  sizes = AttriBox[ChoiceRow](THIS)
  shapes = AttriBox[ChoiceRow](THIS)
  rounding = AttriBox[CheckBox](THIS)

  #  Signals
  designTaken = Signal(object)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PySide6 API  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def sizeHint(self, ) -> QSize:
    row = self.kinds.sizeHint()
    return QSize(2 * row.width() + _ACROSS, 2 * row.height() + _DOWN)

  def minimumSizeHint(self, ) -> QSize:
    return self.sizeHint()

  def resizeEvent(self, event: QResizeEvent) -> None:
    AbstractWidget.resizeEvent(self, event)
    self._place()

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
    self.kinds.offer(tuple(MARK_WORDS))
    self.counts.offer(MARK_COUNTS)
    self.sizes.offer(tuple(range(len(MARK_SIZES['rectangles']))))
    self.shapes.offer(tuple(range(len(MARK_SHAPES))))
    self.kinds.choiceTaken.connect(
      lambda kind: self.designTaken.emit(self.design().withKind(kind)))
    self.counts.choiceTaken.connect(
      lambda count: self.designTaken.emit(self.design().withCount(count)))
    self.sizes.choiceTaken.connect(
      lambda step: self.designTaken.emit(self.design().withSize(step)))
    self.shapes.choiceTaken.connect(
      lambda step: self.designTaken.emit(self.design().withShape(step)))
    self.rounding.toggled.connect(self._toggleRound)
    self.rounding.raise_()
    self.showDesign(self.design(), ENGLISH)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def design(self, ) -> BallDesign:
    """The 'design' method returns the design shown."""
    return self.__shown_design__

  def showDesign(self, design: BallDesign, book: Phrasebook) -> None:
    """The 'showDesign' method shows 'design', worded by 'book', and
    tells of nothing."""
    self.__shown_design__ = design
    self.kinds.wordChoices(book.said('balls.marks'), {
      kind: book.said(key) for kind, key in MARK_WORDS.items()})
    self.counts.wordChoices(book.said('balls.count'), {
      count: '%d' % count for count in MARK_COUNTS})
    self.sizes.wordChoices(book.said('balls.size'), {
      step: book.said(key) for step, key in enumerate(SIZE_WORDS)})
    self.shapes.wordChoices(book.said('balls.shape'), {
      step: book.said(key) for step, key in enumerate(SHAPE_WORDS)})
    self.kinds.showChoice(design.marks())
    self.counts.showChoice(design.count())
    self.sizes.showChoice(design.sizeStep())
    marked, barred = design.marks() != 'none', design.marks() == 'rectangles'
    self.shapes.showChoice(design.shapeStep() if barred else None)
    self.counts.setEnabled(marked)
    self.sizes.setEnabled(marked)
    self.shapes.setEnabled(barred)
    self.rounding.setEnabled(barred)
    self.rounding.checked = design.isRound()
    if self.rounding.text != book.said('balls.round'):
      self.rounding.text = book.said('balls.round')
      self._place()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _toggleRound(self, ticked: bool) -> None:
    """Heeds the box for round corners, 'ticked' or not, unless it only
    shows what the design has."""
    if ticked != self.design().isRound():
      self.designTaken.emit(self.design().withRound(ticked))

  def _place(self, ) -> None:
    """Lays the four rows out two by two, and the box at the right end
    of the line the shapes' title stands on."""
    half, row = (self.width() - _ACROSS) // 2, self.kinds.sizeHint()
    right, low = self.width() - half, row.height() + _DOWN
    for each, left, top in ((self.kinds, 0, 0), (self.counts, right, 0),
                            (self.sizes, 0, low),
                            (self.shapes, right, low)):
      each.setGeometry(left, top, half, row.height())
    wide = self.rounding.sizeHint().width()
    self.rounding.setGeometry(self.width() - wide, low, wide, _BOX)
