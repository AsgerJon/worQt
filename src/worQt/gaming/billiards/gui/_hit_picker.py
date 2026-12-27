"""
HitPicker subclasses 'PaintedWidget' and is the cue ball's face as the
cue sees it, the point to strike chosen on it with the mouse.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QPointF, QSize, Signal
from PySide6.QtGui import QBrush, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget
from worktoy.desc import Field
from worktoy.dispatch import overload

from ....paint_ops import AbstractPaintOp, PaintBoxModel
from ....utils import Color
from ....utils.geom import InSets, Size
from ....widgets import PaintedWidget
from .. import Cue

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from PySide6.QtGui import QMouseEvent, QPaintEvent

  from ....utils import WPainter
  from ....utils.geom import Rect


class PaintHitPicker(AbstractPaintOp):
  """
  PaintHitPicker subclasses 'AbstractPaintOp' and paints a 'HitPicker':
  the cue ball's face, lit from above; a dashed ring where a tip would
  miscue; a faint mark where it rolls at once, lower the more the butt
  is lifted; the point chosen, a chalk blue spot; and, while the butt
  is lifted, the stick's rise as an angle drawn in the corner, the part
  of it a cushion behind the ball forces filled in under it.
  """

  #  Annotations
  widget: HitPicker

  def paint(self, painter: WPainter, rect: Rect, e: QPaintEvent) -> Rect:
    """The 'paint' method paints the face and the point."""
    widget = self.widget
    painter.fillRect(rect.Q, widget.paddingsColor.fillBrush)
    centre, radius = widget.faceCentre(), widget.faceRadius()
    light = QPointF(centre.x() - 0.35 * radius, centre.y() - 0.4 * radius)
    shade = QRadialGradient(light, 1.5 * radius)
    shade.setColorAt(0.0, widget.ballColor.Q.lighter(115))
    shade.setColorAt(1.0, widget.ballColor.Q.darker(160))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(shade))
    painter.drawEllipse(centre, radius, radius)
    ring = QPen(widget.ringColor.Q, 1.0, Qt.PenStyle.DashLine)
    painter.setPen(ring)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    limit = Cue().limit * radius
    painter.drawEllipse(centre, limit, limit)
    painter.drawLine(QPointF(centre.x() - radius, centre.y()),
                     QPointF(centre.x() + radius, centre.y()))
    painter.drawLine(QPointF(centre.x(), centre.y() - radius),
                     QPointF(centre.x(), centre.y() + radius))
    roll = widget.pointOf(widget.rollTop(), 0.0)
    painter.setPen(QPen(widget.ringColor.Q, 1.5))
    painter.drawEllipse(roll, 3.0, 3.0)
    if widget.rise > 0.0:
      self._paintRise(painter)
    spot = widget.pointOf(widget.top, widget.side)
    painter.setPen(QPen(widget.spotEdgeColor.Q, 1.5))
    painter.setBrush(QBrush(widget.spotColor.Q))
    size = 0.09 * radius
    painter.drawEllipse(spot, size, size)
    return rect

  def _paintRise(self, painter: WPainter) -> None:
    """Paints the stick's rise in the widget's lower left corner, as an
    angle is drawn: the cloth's line, and the stick's line lifted off
    it by the rise, its butt to the left; under it, filled in, the
    angle a cushion behind the ball takes up, which the stick cannot
    lie in ('least')."""
    widget = self.widget
    arm = 0.3 * widget.faceRadius()
    foot = QPointF(4.0 + arm, widget.height() - 5.0)
    lean = math.radians(widget.rise)
    if widget.least > 0.0:
      barred = math.radians(widget.least)
      painter.setPen(Qt.PenStyle.NoPen)
      painter.setBrush(QBrush(widget.ringColor.Q))
      painter.drawPolygon([foot, QPointF(foot.x() - arm, foot.y()),
                           QPointF(foot.x() - arm * math.cos(barred),
                                   foot.y() - arm * math.sin(barred))])
      painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(widget.ringColor.Q, 1.5))
    painter.drawLine(foot, QPointF(foot.x() - arm, foot.y()))
    painter.setPen(QPen(widget.spotColor.Q, 2.5))
    painter.drawLine(foot, QPointF(foot.x() - arm * math.cos(lean),
                                   foot.y() - arm * math.sin(lean)))


class HitPicker(PaintedWidget):
  """
  HitPicker subclasses 'PaintedWidget' and is the cue ball's face as the
  cue sees it, the shooter's right to the right: a click or a drag
  chooses the point to strike, 'top' up from the middle and 'side' to the
  right, each a share of the radius, kept where the cue would not
  miscue; 'hitChanged' tells of each change, top first. 'centre' takes
  the middle again. The face is painted 'ballColor'. It also holds how
  far the stick's butt is lifted, 'rise', in degrees: as far as the
  player lifted it, 'lifted' ('setRise', 'level'), and never less than
  a cushion behind the ball makes it, 'least' ('setLeast', told by
  whoever knows the table: the lower the point, the more); 'forced'
  tells that the cushion is what holds it up. 'riseChanged' tells of
  each change of 'rise'. The mark where the ball rolls at once moves
  with it ('rollTop'), reckoned as the rise changes, never in a paint.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Fallback Variables
  __fallback_margins_dims__ = InSets(0, 0, 0, 0)
  __fallback_borders_dims__ = InSets(0, 0, 0, 0)
  __fallback_paddings_dims__ = InSets(0, 0, 0, 0)
  __fallback_paddings_color__ = Color(37, 38, 42)
  __fallback_ring_color__ = Color(120, 110, 95)
  __fallback_spot_color__ = Color(47, 111, 208)
  __fallback_spot_edge_color__ = Color(20, 40, 80)
  __fallback_ball_color__ = Color(242, 236, 217)
  __fallback_size__ = 180  # pixels across

  #  Private Variables
  __hit_top__: float = 0.0
  __hit_side__: float = 0.0
  __hit_rise__: float = 0.0
  __hit_least__: float = 0.0
  __hit_roll__: float | None = None
  __hit_color__: Color | None = None

  #  Public Variables
  boxModelOp = PaintBoxModel()
  pickerOp = PaintHitPicker()

  #  Virtual Variables
  top: Field[float] = Field()
  side: Field[float] = Field()
  rise: Field[float] = Field()
  lifted: Field[float] = Field()
  least: Field[float] = Field()
  forced: Field[bool] = Field()
  ballColor: Field[Color] = Field()
  ringColor: Field[Color] = Field()
  spotColor: Field[Color] = Field()
  spotEdgeColor: Field[Color] = Field()

  #  Signals
  hitChanged = Signal(float, float)
  riseChanged = Signal(float)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @top.GET
  def _getTop(self, ) -> float:
    """The 'top' getter returns how far up from the middle the point
    is, a share of the radius."""
    return self.__hit_top__

  @side.GET
  def _getSide(self, ) -> float:
    """The 'side' getter returns how far right of the middle the point
    is, a share of the radius."""
    return self.__hit_side__

  @rise.GET
  def _getRise(self, ) -> float:
    """The 'rise' getter returns how far the stick's butt is lifted, in
    degrees, nought for a level stick: as far as the player lifted it,
    and no less than a cushion behind the ball makes it."""
    return max(self.__hit_rise__, self.__hit_least__)

  @lifted.GET
  def _getLifted(self, ) -> float:
    """The 'lifted' getter returns how far the player lifted the
    stick's butt, in degrees, whatever a cushion makes of it."""
    return self.__hit_rise__

  @least.GET
  def _getLeast(self, ) -> float:
    """The 'least' getter returns how far a cushion behind the ball
    makes the stick's butt be lifted, in degrees, nought where a level
    stick passes."""
    return self.__hit_least__

  @forced.GET
  def _getForced(self, ) -> bool:
    """The 'forced' getter tells whether a cushion is what holds the
    stick's butt up: lifted further than the player lifted it."""
    return self.__hit_least__ > self.__hit_rise__

  @ballColor.GET
  def _getBallColor(self, ) -> Color:
    """The 'ballColor' getter returns the face's colour."""
    if self.__hit_color__ is None:
      return self.__fallback_ball_color__
    return self.__hit_color__

  @ringColor.GET
  def _getRingColor(self, ) -> Color:
    return self.__fallback_ring_color__

  @spotColor.GET
  def _getSpotColor(self, ) -> Color:
    return self.__fallback_spot_color__

  @spotEdgeColor.GET
  def _getSpotEdgeColor(self, ) -> Color:
    return self.__fallback_spot_edge_color__

  def _getRequiredSize(self, ) -> Size:
    """The content size for the box model: the whole view."""
    return Size(self.paintView.width, self.paintView.height)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  SETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @ballColor.SET
  def _setBallColor(self, color: Color) -> None:
    """The 'ballColor' setter paints the face 'color', if it is not
    already."""
    if str(color) != str(self.ballColor):
      self.__hit_color__ = color
      self.update()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PySide6 API  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def sizeHint(self, ) -> QSize:
    size = self.__fallback_size__
    return QSize(size, size)

  def minimumSizeHint(self, ) -> QSize:
    return QSize(120, 120)

  def mousePressEvent(self, event: QMouseEvent) -> None:
    """A press chooses the point under it."""
    if event.button() != Qt.MouseButton.LeftButton:
      return PaintedWidget.mousePressEvent(self, event)
    self.choose(event.position())

  def mouseMoveEvent(self, event: QMouseEvent) -> None:
    """A drag moves the point along."""
    if not event.buttons() & Qt.MouseButton.LeftButton:
      return PaintedWidget.mouseMoveEvent(self, event)
    self.choose(event.position())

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

  def faceCentre(self, ) -> QPointF:
    """The 'faceCentre' method returns where the face's middle is."""
    return QPointF(0.5 * self.width(), 0.5 * self.height())

  def faceRadius(self, ) -> float:
    """The 'faceRadius' method returns the face's radius in pixels."""
    return 0.5 * min(self.width(), self.height()) - 6.0

  def pointOf(self, top: float, side: float) -> QPointF:
    """The 'pointOf' method returns where on the widget the point 'top'
    and 'side' is."""
    centre, radius = self.faceCentre(), self.faceRadius()
    return QPointF(centre.x() + side * radius, centre.y() - top * radius)

  def hitAt(self, point: QPointF) -> tuple[float, float]:
    """The 'hitAt' method returns the point to strike, 'top' and
    'side', under 'point' on the widget, kept where the cue would not
    miscue."""
    centre, radius = self.faceCentre(), self.faceRadius()
    side = (point.x() - centre.x()) / radius
    top = (centre.y() - point.y()) / radius
    return Cue().hitOf(top, side)

  def choose(self, point: QPointF) -> None:
    """The 'choose' method chooses the point under 'point'."""
    self.setHit(*self.hitAt(point))

  def setHit(self, top: float, side: float) -> None:
    """The 'setHit' method chooses the point 'top' and 'side', kept
    where the cue would not miscue, and tells of it."""
    top, side = Cue().hitOf(top, side)
    if (top, side) == (self.__hit_top__, self.__hit_side__):
      return
    self.__hit_top__, self.__hit_side__ = top, side
    self.update()
    self.hitChanged.emit(top, side)

  def centre(self, ) -> None:
    """The 'centre' method chooses the middle again."""
    self.setHit(0.0, 0.0)

  def setRise(self, rise: float) -> None:
    """The 'setRise' method has the player lift the stick's butt
    'rise' degrees, from nought, level, to ninety, and tells of it if
    the stick's rise changes, which a cushion may hold higher
    ('least'); a rise outside that raises, as the cue refuses it."""
    self._lay(_degrees(rise), self.__hit_least__)

  def setLeast(self, least: float) -> None:
    """The 'setLeast' method tells how far a cushion behind the ball
    makes the stick's butt be lifted, 'least' degrees, nought where a
    level stick passes, and tells of it if the stick's rise changes; a
    rise outside nought to ninety raises."""
    self._lay(self.__hit_rise__, _degrees(least))

  def level(self, ) -> None:
    """The 'level' method lays the stick level again, as level as a
    cushion behind the ball lets it lie."""
    self.setRise(0.0)

  def rollTop(self, ) -> float:
    """The 'rollTop' method returns how far up the middle the ball is
    struck to roll at once with the stick as it is lifted
    ('Cue.rollHeight'), kept until the rise changes; reckoned at the
    rise to the nearest whole degree, near enough for a mark and no
    new reckoning for every tenth a cushion lifts the stick."""
    if self.__hit_roll__ is None:
      self.__hit_roll__ = Cue().rollHeight(float(round(self.rise)))
    return self.__hit_roll__

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _lay(self, lifted: float, least: float) -> None:
    """Keeps how far the player lifted the stick's butt and how far a
    cushion makes it be lifted, and tells of the stick's rise if it
    changed."""
    if (lifted, least) == (self.__hit_rise__, self.__hit_least__):
      return
    before = self.rise
    self.__hit_rise__, self.__hit_least__ = lifted, least
    self.update()
    if self.rise != before:
      self.__hit_roll__ = None
      self.riseChanged.emit(self.rise)


def _degrees(rise: float) -> float:
  """Returns 'rise' as the degrees a stick's butt is lifted; raises
  outside nought to ninety, as the cue refuses it."""
  rise = float(rise)
  if not 0.0 <= rise <= 90.0:
    raise ValueError("a cue's 'rise' is from nought to ninety "
                     "degrees, not %r" % (rise,))
  return rise
