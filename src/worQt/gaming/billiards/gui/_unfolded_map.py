"""
UnfoldedMap subclasses 'PaintedWidget' and is the table unfolded, seen
from above: the table among its mirrored copies, the balls in each, and
the arc of the English across them.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy
from PySide6.QtCore import Qt, QPointF, QRectF, QSize, Signal
from PySide6.QtGui import QBrush, QFontMetricsF, QPainter, QPen, QPixmap
from PySide6.QtGui import QPolygonF
from PySide6.QtWidgets import QWidget
from worktoy.desc import AttriBox, Field
from worktoy.dispatch import overload

from ....paint_ops import AbstractPaintOp, PaintBoxModel
from ....utils import Color, WFont
from ....utils.font_nums import FontWeightNum, GenericFamilyNum
from ....utils.geom import InSets, Size
from ....widgets import PaintedWidget
from .. import Hit, Unfolded
from .._phrasebook import ENGLISH, Phrasebook

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from PySide6.QtGui import QMouseEvent, QPaintEvent

  from .. import Ball, Crossing, Fan, Run
  from .._unfolded import Way
  from ....utils import WPainter
  from ....utils.geom import Rect

_CENTRE = Qt.AlignmentFlag.AlignCenter
_WRAPPED = Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap
_MARGIN = 14  # pixels round the map
_CAPTION = 22  # pixels the words under the map take, a line of them
_BELOW = 4  # pixels under the words
_GLYPH = 8.0  # pixels across a crossing's number, half of it
_STRIDE = 3.0  # pixels at least between the arc's points as drawn


class PaintUnfoldedMap(AbstractPaintOp):
  """
  PaintUnfoldedMap subclasses 'AbstractPaintOp' and paints an
  'UnfoldedMap': the copies of the table, the table itself the
  brightest and rimmed; every cushion's line, its diamonds on it; the
  balls in every copy, mirrored as the copy is, the cue ball on the table
  itself ringed; on a fanned map, the fans of where the balls may go
  after the arc meets a ball, and a ghost of the cue ball there; the
  arc, each cushion it crosses numbered; and the words under it, wrapped
  where a line does not hold them.
  """

  #  Annotations
  widget: UnfoldedMap

  def paint(self, painter: WPainter, rect: Rect, e: QPaintEvent) -> Rect:
    """The 'paint' method paints the map."""
    widget = self.widget
    painter.fillRect(rect.Q, widget.paddingsColor.fillBrush)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.drawPixmap(0, 0, self._backdrop())
    if widget.runs():
      self._paintRuns(painter)
    else:
      self._paintFans(painter)
    self._paintArc(painter)
    painter.setFont(widget.font)
    painter.setPen(widget.font.color.Q)
    painter.drawText(widget.captionRect(), _WRAPPED, widget.caption())
    return rect

  def _backdrop(self, ) -> QPixmap:
    """Returns the copies, the diamonds and the balls: the balls painted
    over the copies and the diamonds once, for as long as the balls lie
    as they do and are coloured so: aiming paints only the arc and the
    fans over them, and a shot playing only the balls anew."""
    widget = self.widget
    still = self._still()
    key = widget.balls, widget.cueName
    kept = widget.__map_backdrop__
    if kept is not None and kept[0] is still and kept[1] == key:
      return kept[2]
    pixmap = QPixmap(still)
    painter = QPainter(pixmap)
    try:
      painter.setRenderHint(QPainter.RenderHint.Antialiasing)
      self._paintBalls(painter)
    finally:
      painter.end()
    widget.__map_backdrop__ = (still, key, pixmap)
    return pixmap

  def _still(self, ) -> QPixmap:
    """Returns the copies and the diamonds painted once, for as long as
    neither the map, where it lies on the widget nor its cloth
    changes."""
    widget = self.widget
    ratio = widget.devicePixelRatioF()
    key = (widget.unfolded, widget.width(), widget.height(), ratio,
           str(widget.clothColor),
           widget.rectOf(*widget.unfolded.bounds()).getRect())
    kept = widget.__map_still__
    if kept is not None and kept[0] == key:
      return kept[1]
    pixmap = QPixmap(max(int(widget.width() * ratio), 1),
                     max(int(widget.height() * ratio), 1))
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    try:
      painter.setRenderHint(QPainter.RenderHint.Antialiasing)
      self._paintCopies(painter)
      self._paintDiamonds(painter)
    finally:
      painter.end()
    widget.__map_still__ = (key, pixmap)
    return pixmap

  def _paintCopies(self, painter: WPainter) -> None:
    """Paints the copies, the table itself brightest and rimmed, and the
    cushions' lines between them."""
    widget = self.widget
    unfolded = widget.unfolded
    painter.setPen(QPen(widget.lineColor.Q, 1.0))
    for i, j in unfolded.copies():
      fill = widget.clothColor if (i, j) == (0, 0) else widget.copyColor
      painter.setBrush(QBrush(fill.Q))
      painter.drawRect(widget.rectOf(*unfolded.corners(i, j)))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(widget.rimColor.Q, 2.0))
    painter.drawRect(widget.rectOf(*unfolded.corners(0, 0)))

  def _paintDiamonds(self, painter: WPainter) -> None:
    """Paints the diamonds on every cushion's line of every copy, as
    round dots."""
    widget = self.widget
    unfolded, table = widget.unfolded, widget.unfolded.table
    reach = unfolded.reach()
    painter.setPen(QPen(widget.diamondColor.Q, 3.2, Qt.PenStyle.SolidLine,
                        Qt.PenCapStyle.RoundCap))
    places = [(reach, y) for y in _shares(table.length, 8)]
    places += [(table.width - reach, y) for y in _shares(table.length, 8)]
    places += [(x, reach) for x in _shares(table.width, 4)]
    places += [(x, table.length - reach) for x in _shares(table.width, 4)]
    dots = QPolygonF([widget.pointOf(*unfolded.imageOf(x, y, i, j))
                      for i, j in unfolded.copies() for x, y in places])
    painter.drawPoints(dots)

  def _paintBalls(self, painter: WPainter) -> None:
    """Paints the balls in every copy, mirrored as the copy is, fainter
    in the copies than on the table itself; the cue ball there
    ringed."""
    widget = self.widget
    unfolded = widget.unfolded
    copies = unfolded.copies()
    size = max(unfolded.table.radius * widget.scale(), 3.5)
    ring = QPen(widget.rimColor.Q, 1.5)
    edge = QPen(widget.ballEdgeColor.Q, 0.8)
    cueNameCache = widget.cueName
    for ball in widget.balls:
      color = widget.colorOf(ball.name)
      faint = color.Q
      faint.setAlphaF(0.7)
      bright, faint = QBrush(color.Q), QBrush(faint)
      images = widget.pointsOf(numpy.array([
        unfolded.imageOf(ball.x, ball.y, i, j) for i, j in copies]))
      for (i, j), (x, y) in zip(copies, images.tolist()):
        real = (i, j) == (0, 0)
        painter.setBrush(bright if real else faint)
        ringed = real and ball.name == cueNameCache
        painter.setPen(ring if ringed else edge)
        painter.drawEllipse(QPointF(x, y), size, size)

  def _paintRuns(self, painter: WPainter) -> None:
    """Paints the shot as the engine played it: on a fanned map, with
    the aim off to either side played too, each ball that moves filled
    faintly from its way off to either side to its way as aimed; the
    other balls' ways as aimed, each in its colour, a ring where it
    stops; and a ghost of the cue ball where it first meets a ball."""
    widget = self.widget
    runs = widget.runs()
    run = runs[0]
    painter.save()
    painter.setClipRect(widget.rectOf(*widget.unfolded.bounds()))
    moved = [name for name, _ in run.ways if run.moved(name)]
    if widget.fanned and len(runs) == 3:
      for name in moved:
        aimed = self._screenOf(run, name)
        fill = widget.colorOf(name).Q
        fill.setAlphaF(widget.__fan_alpha__)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(fill))
        for side in runs[1:]:
          edge = self._screenOf(side, name)
          painter.drawPolygon(_polygonOf(numpy.vstack((edge, aimed[::-1]))),
                              Qt.FillRule.WindingFill)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    for name in moved:
      if name == run.cue:
        continue
      aimed = self._screenOf(run, name)
      line = widget.colorOf(name).Q
      line.setAlphaF(0.9)
      painter.setPen(QPen(line, 2.0, Qt.PenStyle.SolidLine,
                          Qt.PenCapStyle.RoundCap))
      painter.drawPolyline(_polygonOf(aimed))
      painter.setBrush(QBrush(widget.paddingsColor.Q))
      painter.drawEllipse(QPointF(*aimed[-1]), 4.0, 4.0)
      painter.setBrush(Qt.BrushStyle.NoBrush)
    hit = widget.hit()
    if hit is not None:
      size = max(widget.unfolded.table.radius * widget.scale(), 3.5)
      ghost = widget.colorOf(widget.cueName).Q
      ghost.setAlphaF(0.35)
      painter.setBrush(QBrush(ghost))
      painter.setPen(QPen(widget.arcColor.Q, 1.0, Qt.PenStyle.DashLine))
      painter.drawEllipse(widget.pointOf(hit.x, hit.y), size, size)
    painter.restore()

  def _screenOf(self, run: Run, name: str) -> numpy.ndarray:
    """Returns the way of the ball 'name' in 'run' on the widget, from
    when it sets off, as '__run_points__' points evenly apart in time:
    a ball met lies on the table itself till then, not in the copy it
    is met in."""
    widget = self.widget
    way = run.wayOf(name)
    first = next((k for k, sample in enumerate(way) if sample[2] > 0.0), 0)
    way = way[first:]
    count = widget.__run_points__
    picks = numpy.linspace(0, len(way) - 1, count).round().astype(int)
    return widget.pointsOf(numpy.array([way[k][:2]
                                        for k in picks.tolist()]))

  def _paintFans(self, painter: WPainter) -> None:
    """Paints, where the arc meets a ball, a ghost of the cue ball, and
    the fans of where the two balls may go: each filled faintly from
    each of its ways one standard deviation off to the way as aimed (a
    cue ball near a half-ball hit, the 30 degree rule at its most, turns
    less either way, so both lie on one side), a way drawn half way
    between, the way as aimed bright."""
    widget = self.widget
    hit, fan = widget.hit(), widget.fan()
    if hit is None or fan is None:
      return
    painter.save()
    painter.setClipRect(widget.rectOf(*widget.unfolded.bounds()))
    for paths, name in ((fan.struck, hit.name), (fan.cue, widget.cueName)):
      one, aimed, other = (widget.pointsOf(numpy.array(path))
                           for path in paths)
      color = widget.colorOf(name)
      fill = color.Q
      fill.setAlphaF(widget.__fan_alpha__)
      painter.setPen(Qt.PenStyle.NoPen)
      painter.setBrush(QBrush(fill))
      for edge in (one, other):
        painter.drawPolygon(_polygonOf(numpy.vstack((edge, aimed[::-1]))),
                            Qt.FillRule.WindingFill)
      painter.setBrush(Qt.BrushStyle.NoBrush)
      for edge in (one, other):
        for share in (0.0, 0.5):
          line = color.Q
          line.setAlphaF(0.15 + 0.3 * share)
          painter.setPen(QPen(line, 1.2))
          painter.drawPolyline(_polygonOf(edge + share * (aimed - edge)))
      line = color.Q
      line.setAlphaF(0.9)
      painter.setPen(QPen(line, 1.8, Qt.PenStyle.SolidLine,
                          Qt.PenCapStyle.RoundCap))
      painter.drawPolyline(_polygonOf(aimed))
    painter.restore()
    size = max(widget.unfolded.table.radius * widget.scale(), 3.5)
    ghost = widget.colorOf(widget.cueName).Q
    ghost.setAlphaF(0.35)
    painter.setBrush(QBrush(ghost))
    painter.setPen(QPen(widget.arcColor.Q, 1.0, Qt.PenStyle.DashLine))
    painter.drawEllipse(widget.pointOf(hit.x, hit.y), size, size)

  def _paintArc(self, painter: WPainter) -> None:
    """Paints the arc from the cue ball, and each cushion it crosses
    numbered in order."""
    widget = self.widget
    points = widget.arc()
    if len(points) < 2:
      return
    apart = widget.unfolded.step * widget.scale()
    stride = max(1, int(_STRIDE / max(apart, 1e-9)))
    kept = list(points[::stride])
    if kept[-1] != points[-1]:
      kept.append(points[-1])
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(widget.arcColor.Q, 2.2, Qt.PenStyle.SolidLine,
                        Qt.PenCapStyle.RoundCap))
    painter.drawPolyline(_polygonOf(widget.pointsOf(numpy.array(kept))))
    end = points[-1]
    if (widget.hit() is None or widget.runs()) and _inside(
        widget.unfolded.bounds(), *end):
      painter.setBrush(QBrush(widget.paddingsColor.Q))
      painter.drawEllipse(widget.pointOf(*end), 4.5, 4.5)
    painter.setFont(widget.numberFont)
    for number, crossing in enumerate(widget.crossings(), 1):
      centre = widget.pointOf(crossing.x, crossing.y)
      painter.setPen(QPen(widget.arcColor.Q, 1.2))
      painter.setBrush(QBrush(widget.paddingsColor.Q))
      painter.drawEllipse(centre, _GLYPH, _GLYPH)
      painter.setPen(widget.numberFont.color.Q)
      painter.drawText(QRectF(centre.x() - _GLYPH, centre.y() - _GLYPH,
                              2.0 * _GLYPH, 2.0 * _GLYPH), _CENTRE,
                       str(number))


def _onMap(low: tuple, way: Way) -> tuple:
  """Returns the places of 'way' as far as the map 'low' holds them,
  the first past its edge kept."""
  places = []
  for x, y, _, _ in way:
    places.append((x, y))
    if not (low[0] <= x <= low[2] and low[1] <= y <= low[3]):
      break
  return tuple(places)


def _inside(low: tuple, x: float, y: float) -> bool:
  """Tells whether 'x', 'y' lies on the map 'low'."""
  return low[0] < x < low[2] and low[1] < y < low[3]


def _polygonOf(points: numpy.ndarray) -> QPolygonF:
  """Returns the places 'points', a row each, as a polygon."""
  return QPolygonF([QPointF(x, y) for x, y in points.tolist()])


def _shares(span: float, count: int) -> list[float]:
  """Returns the places dividing 'span' into 'count' equal parts, the
  ends left out."""
  return [span * k / count for k in range(1, count)]


class UnfoldedMap(PaintedWidget):
  """
  UnfoldedMap subclasses 'PaintedWidget' and is the table unfolded, as
  'Unfolded' has it, seen from above as the view from above has it: the
  table's length across, its head to the right. Each cushion's line is
  where the shot meets that cushion; the copies beyond show every ball
  mirrored as the copy is. How many copies it shows is its 'unfolded's;
  a full map shows 7 by 7. 'showShot' tells it the balls, the cue ball,
  and the aim, the point struck and the speed of the shot being set
  up: while there is an aim, the arc of the English leaves the cue ball
  along it, straight between the cushions' lines and turning at each
  the way of the English, each cushion it crosses numbered; each way
  ends where its ball would stop, a ring where the cue ball's does.
  Every ball's way is the engine's ('showRuns': the whole shot played
  on the table, unfolded, as aimed and with the aim off to either side;
  the user: "just calculate the main expected path", then "the fun
  comes from those paths on the full map to be accurate"), once it
  comes: the cue ball's the arc, its cushions numbered up to the second
  ball it meets, the other balls' in their colours, a ring where each
  stops. Till then the map shows the estimate 'Unfolded' makes, table
  by table, the caption saying so, or, once the engine is at it
  ('showWorking'), that the shot is being worked out. A drag on the map
  turns the aim about the cue ball by as much as the pointer turns
  about it from where it was pressed, told by 'aimDragged'; a press
  alone changes nothing. A 'fanned' map, the full one, shows where the
  balls may go after the first meeting, a ghost of the cue ball there:
  of the estimate, the arc ended at the ball it meets and the two balls'
  fans as 'Unfolded.fanOf' has them, filled from the ways one standard
  deviation off to the way as aimed, that drawn bright, the cue ball's
  roll as it meets the ball from how it was struck, 'top'; of the
  engine's runs, each moving ball filled from its ways with the aim off
  to either side to its way as aimed. The words under the map wrap
  where a line does not hold them, upwards into the room under the map,
  the map making room only where there is none.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  #  Fallback Variables
  __fallback_margins_dims__ = InSets(0, 0, 0, 0)
  __fallback_borders_dims__ = InSets(0, 0, 0, 0)
  __fallback_paddings_dims__ = InSets(0, 0, 0, 0)
  __fallback_paddings_color__ = Color(25, 26, 29)
  __fallback_cloth_color__ = Color(21, 147, 210)
  __fallback_copy_color__ = Color(14, 76, 110)
  __copy_shade__ = 0.52  # of the cloth's own light, a copy's
  __fallback_line_color__ = Color(201, 180, 138)
  __fallback_rim_color__ = Color(229, 192, 123)
  __fallback_diamond_color__ = Color(240, 214, 150)
  __fallback_arc_color__ = Color(255, 236, 180)
  __fallback_ball_edge_color__ = Color(20, 20, 22)
  __fan_alpha__ = 0.16  # how strongly a fan is filled
  __run_points__ = 360  # points a ball's way as the engine played it
  __ball_colors__ = {
    'white': Color(242, 236, 217),
    'yellow': Color(245, 178, 27),
    'red': Color(224, 38, 45),
  }

  #  Private Variables
  __map_unfolded__: Unfolded = Unfolded()
  __map_balls__: tuple = ()
  __map_kegler__: bool = False
  __map_book__: Phrasebook = ENGLISH
  __map_cue__: str = 'white'
  __map_aim__: tuple | None = None
  __map_top__: float = 0.0
  __map_side__: float = 0.0
  __map_fanned__: bool = False
  __map_figure__: tuple | None = None
  __map_runs__: tuple | None = None
  __map_working__: tuple | None = None
  __map_frame__: tuple | None = None
  __map_room__: tuple | None = None
  __map_still__: tuple | None = None
  __map_backdrop__: tuple | None = None
  __map_cloth__: Color | None = None
  __map_speed__: float = 3000.0
  __map_rise__: float = 0.0
  #  While dragging: the pointer's and the aim's angles as pressed.
  __map_grab__: tuple | None = None

  #  Public Variables
  boxModelOp = PaintBoxModel()
  mapOp = PaintUnfoldedMap()
  font = AttriBox[WFont](
      GenericFamilyNum.SANS,
      FontWeightNum.NORMAL,
      10,
      Color(170, 170, 170),
  )
  numberFont = AttriBox[WFont](
      GenericFamilyNum.SANS,
      FontWeightNum.BOLD,
      8,
      Color(255, 236, 180),
  )

  #  Virtual Variables
  unfolded: Field[Unfolded] = Field()
  balls: Field[tuple] = Field()
  cueName: Field[str] = Field()
  aim: Field[tuple] = Field()
  top: Field[float] = Field()
  side: Field[float] = Field()
  fanned: Field[bool] = Field()
  speed: Field[float] = Field()
  rise: Field[float] = Field()
  clothColor: Field[Color] = Field()
  copyColor: Field[Color] = Field()
  lineColor: Field[Color] = Field()
  rimColor: Field[Color] = Field()
  diamondColor: Field[Color] = Field()
  arcColor: Field[Color] = Field()
  ballEdgeColor: Field[Color] = Field()

  #  Signals
  aimDragged = Signal(float, float)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  GETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @unfolded.GET
  def _getUnfolded(self, ) -> Unfolded:
    """The 'unfolded' getter returns the table unfolded as the map
    shows it, how many copies each way."""
    return self.__map_unfolded__

  @balls.GET
  def _getBalls(self, ) -> tuple[Ball, ...]:
    """The 'balls' getter returns the balls as they lie."""
    return self.__map_balls__

  @cueName.GET
  def _getCueName(self, ) -> str:
    """The 'cueName' getter returns the cue ball's name."""
    return self.__map_cue__

  @aim.GET
  def _getAim(self, ) -> tuple[float, float] | None:
    """The 'aim' getter returns the way the shot is aimed, along the
    cloth as the table has it; 'None' while none is."""
    return self.__map_aim__

  @top.GET
  def _getTop(self, ) -> float:
    """The 'top' getter returns how far up from the middle the cue ball
    is struck, a share of the radius."""
    return self.__map_top__

  @fanned.GET
  def _getFanned(self, ) -> bool:
    """The 'fanned' getter tells whether the map shows where the balls
    may go after the arc meets a ball."""
    return self.__map_fanned__

  @side.GET
  def _getSide(self, ) -> float:
    """The 'side' getter returns how far right of the middle the cue
    ball is struck, a share of the radius."""
    return self.__map_side__

  @speed.GET
  def _getSpeed(self, ) -> float:
    """The 'speed' getter returns how fast the cue ball is sent, in
    mm/s."""
    return self.__map_speed__

  @rise.GET
  def _getRise(self, ) -> float:
    """The 'rise' getter returns how far the stick's butt is lifted for
    the shot, in degrees, nought for a level stick."""
    return self.__map_rise__

  @clothColor.GET
  def _getClothColor(self, ) -> Color:
    """The 'clothColor' getter returns the colour of the table itself:
    its cloth's, as told ('setClothColor')."""
    if self.__map_cloth__ is None:
      return self.__fallback_cloth_color__
    return self.__map_cloth__

  @copyColor.GET
  def _getCopyColor(self, ) -> Color:
    """The 'copyColor' getter returns the colour of the table's copies,
    its cloth's in the dark."""
    cloth = self.clothColor
    if str(cloth) == str(self.__fallback_cloth_color__):
      return self.__fallback_copy_color__
    return Color(*(round(self.__copy_shade__ * part) for part in (
      cloth.red, cloth.green, cloth.blue)))

  @lineColor.GET
  def _getLineColor(self, ) -> Color:
    return self.__fallback_line_color__

  @rimColor.GET
  def _getRimColor(self, ) -> Color:
    return self.__fallback_rim_color__

  @diamondColor.GET
  def _getDiamondColor(self, ) -> Color:
    return self.__fallback_diamond_color__

  @arcColor.GET
  def _getArcColor(self, ) -> Color:
    return self.__fallback_arc_color__

  @ballEdgeColor.GET
  def _getBallEdgeColor(self, ) -> Color:
    return self.__fallback_ball_edge_color__

  def _getRequiredSize(self, ) -> Size:
    """The content size for the box model: the whole view."""
    return Size(self.paintView.width, self.paintView.height)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  SETTERS  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @unfolded.SET
  def _setUnfolded(self, unfolded: Unfolded) -> None:
    """The 'unfolded' setter has the map show 'unfolded', as many
    copies each way as it has."""
    self.__map_unfolded__ = unfolded
    self._changed()

  @fanned.SET
  def _setFanned(self, fanned: bool) -> None:
    """The 'fanned' setter has the map show, or not, where the balls
    may go after the arc meets a ball."""
    self.__map_fanned__ = True if fanned else False
    self._changed()

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PySide6 API  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def sizeHint(self, ) -> QSize:
    return QSize(480, 440)

  def minimumSizeHint(self, ) -> QSize:
    return QSize(280, 260)

  def mousePressEvent(self, event: QMouseEvent) -> None:
    """A press takes hold of the aim, leaving it as it is."""
    if event.button() != Qt.MouseButton.LeftButton:
      return PaintedWidget.mousePressEvent(self, event)
    self.grabAt(event.position())

  def mouseMoveEvent(self, event: QMouseEvent) -> None:
    """A drag turns the aim as the pointer turns about the cue ball."""
    if self.__map_grab__ is None:
      return PaintedWidget.mouseMoveEvent(self, event)
    self.dragTo(event.position())

  def mouseReleaseEvent(self, event: QMouseEvent) -> None:
    """A release lets go of the aim."""
    if event.button() != Qt.MouseButton.LeftButton:
      return PaintedWidget.mouseReleaseEvent(self, event)
    self.__map_grab__ = None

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

  def showShot(self, balls: tuple[Ball, ...], cueName: str,
               aim: tuple[float, float] | None, top: float, side: float,
               speed: float, rise: float = 0.0) -> None:
    """The 'showShot' method shows 'balls', 'cueName' the cue ball, and
    the arc of a shot along 'aim', struck 'top' and 'side', at 'speed'
    mm/s, the butt lifted 'rise' degrees, or none while 'aim' is
    'None'; painted again only if any of it changed."""
    shot = (tuple(balls), cueName, aim, top, side, speed, rise)
    if shot == (self.__map_balls__, self.__map_cue__, self.__map_aim__,
                self.__map_top__, self.__map_side__, self.__map_speed__,
                self.__map_rise__):
      return
    (self.__map_balls__, self.__map_cue__, self.__map_aim__,
     self.__map_top__, self.__map_side__, self.__map_speed__,
     self.__map_rise__) = shot
    self._changed()

  def shotKey(self, ) -> tuple:
    """The 'shotKey' method returns what the shot shown is: the balls,
    the cue ball, the aim, the point struck, the speed and the stick's
    rise."""
    return (self.balls, self.cueName, self.aim, self.top, self.side,
            self.speed, self.rise)

  def showRuns(self, key: tuple, runs: tuple[Run, ...],
               words: str) -> None:
    """The 'showRuns' method has the map draw the shot 'key', as
    'shotKey' has it, as the engine played it: 'runs', the shot as
    aimed, then, once played, the aim off one standard deviation of the
    'spread' to the one side and to the other; 'words', the referee's
    call on the shot as aimed. Shown while the shot stays that."""
    self.__map_runs__ = (key, tuple(runs), words)
    self._changed()

  def showWorking(self, key: tuple) -> None:
    """The 'showWorking' method tells the map the engine is playing the
    shot 'key', as 'shotKey' has it: the caption says so meanwhile."""
    self.__map_working__ = key
    self._changed()

  def working(self, ) -> bool:
    """The 'working' method tells whether the engine is playing the
    shot shown, not yet played."""
    return (self.__map_working__ == self.shotKey()
            and self.engineWay() is None)

  def runs(self, ) -> tuple[Run, ...]:
    """The 'runs' method returns the shot shown as the engine played
    it, as aimed first, then off to either side once played; none while
    it is not known."""
    kept = self.__map_runs__
    if kept is None or self.aim is None or kept[0] != self.shotKey():
      return ()
    return kept[1]

  def engineWay(self, ) -> Way | None:
    """The 'engineWay' method returns the cue ball's way as the engine
    played the shot shown, 'None' while it is not known."""
    runs = self.runs()
    return runs[0].wayOf(runs[0].cue) if runs else None

  def cueBall(self, ) -> Ball | None:
    """The 'cueBall' method returns the cue ball, 'None' if it is not
    among the balls."""
    for ball in self.balls:
      if ball.name == self.cueName:
        return ball
    return None

  def figure(self, ) -> tuple[tuple, Hit | None, Fan | None, tuple]:
    """The 'figure' method returns what the map draws of the shot: the
    arc; on a fanned map, where it first meets a ball; the fan from
    there; and where the arc crosses a cushion's line inside the map.
    Of the estimate the arc ends at the ball it meets on a fanned map;
    of the shot as the engine played it the arc is the cue ball's whole
    way, there is no fan, and the cushions are those up to the second
    ball it meets. Reckoned again only when the shot, the map or the
    run shown of the shot as aimed changed: another run shown for the
    same shot is figured anew, the same one shown again is not."""
    key = (self.unfolded, self.balls, self.cueName, self.aim, self.top,
           self.side, self.speed, self.rise, self.fanned)
    run = next(iter(self.runs()), None)
    kept = self.__map_figure__
    if kept is not None and kept[0] == key and kept[1] is run:
      return kept[2]
    figure = self._figured()
    self.__map_figure__ = (key, run, figure)
    return figure

  def arc(self, ) -> tuple[tuple[float, float], ...]:
    """The 'arc' method returns the cue ball's way along the aim: as
    the engine played it once that is known, till then the arc of the
    English as 'Unfolded.arcOf' has it, on a fanned map ended where it
    meets a ball; empty while there is no aim or no cue ball."""
    return self.figure()[0]

  def hit(self, ) -> Hit | None:
    """The 'hit' method returns where the arc first meets a ball, on a
    fanned map; 'None' if it meets none, or the map is not fanned."""
    return self.figure()[1]

  def fan(self, ) -> Fan | None:
    """The 'fan' method returns where the balls may go after the hit,
    on a fanned map showing the estimate; 'None' without a hit, and
    once the shot as the engine played it is shown instead."""
    return self.figure()[2]

  def crossings(self, ) -> tuple[Crossing, ...]:
    """The 'crossings' method returns where the arc crosses a cushion's
    line, in order, inside the map."""
    return self.figure()[3]

  def setWords(self, book: Phrasebook) -> None:
    """The 'setWords' method has the caption speak 'book's
    language."""
    self.__map_book__ = book
    self._changed()

  def caption(self, ) -> str:
    """The 'caption' method returns the words under the map, their
    numbers written as the language writes them."""
    book = self.__map_book__
    if self.__map_kegler__:
      book = book.kegler()
    if self.aim is None or self.cueBall() is None:
      return book.said('map.empty')
    count = len(self.crossings())
    if self.engineWay() is None:
      if self.working():
        return book.said('map.working')
      return book.said('map.estimate')
    words = self.__map_runs__[2]
    if words:
      return words
    cushions = book.counted('count.cushion', count)
    hit = self.hit()
    if hit is not None:
      return book.said('map.meets', book.theBall(hit.name), cushions,
                       book.number(self.unfolded.spread, 2))
    side = self.side
    if abs(side) < 1e-9:
      english = book.said('map.straight')
    else:
      way = 'map.right' if side > 0.0 else 'map.left'
      english = book.said(way, book.number(abs(side), 2))
    return book.said('map.guide', english, cushions)

  def captionRoom(self, ) -> float:
    """The 'captionRoom' method returns how many pixels down the words
    under the map take, wrapped across the widget less its margins: a
    line's, and as much more as the lines past the first take; reckoned
    again only when the map was told something or its width changed."""
    kept = self.__map_room__
    if kept is not None and kept[0] == self.width():
      return kept[1]
    metrics, words = QFontMetricsF(self.font), self.caption()
    wide = max(self.width() - 2.0 * _MARGIN, 1.0)
    line = metrics.boundingRect(QRectF(0.0, 0.0, 1.0e5, 1.0e5), _CENTRE,
                                words)
    room = float(_CAPTION)
    if line.width() > wide:
      box = metrics.boundingRect(QRectF(0.0, 0.0, wide, 1.0e5), _WRAPPED,
                                 words)
      room += max(math.ceil(box.height() - line.height()), 0.0)
    self.__map_room__ = (self.width(), room)
    return room

  def captionRect(self, ) -> QRectF:
    """The 'captionRect' method returns where on the widget the words
    under the map are drawn, centred: as wide as the widget less its
    margins, as tall as 'captionRoom', at the bottom."""
    room = self.captionRoom()
    return QRectF(float(_MARGIN), self.height() - _BELOW - room,
                  max(self.width() - 2.0 * _MARGIN, 1.0), room)

  def colorOf(self, name: str) -> Color:
    """The 'colorOf' method returns the colour the ball 'name' is drawn
    in, as told ('setBallColors')."""
    return self.__ball_colors__.get(name, self.__fallback_arc_color__)

  def setBallColors(self, colours: dict) -> None:
    """The 'setBallColors' method draws the balls in 'colours', each
    by its name a 'Color' (the user: the balls' own colours to
    choose)."""
    if any(str(colour) != str(self.colorOf(name))
           for name, colour in colours.items()):
      self.__ball_colors__ = {**self.__ball_colors__, **colours}
      self.__map_backdrop__ = None
      self._changed()

  def setClothColor(self, colour: Color) -> None:
    """The 'setClothColor' method draws the table in 'colour', the cloth
    of the one played at, and its copies darker."""
    if str(colour) != str(self.clothColor):
      self.__map_cloth__ = colour
      self.__map_backdrop__ = None
      self._changed()

  def setKegler(self, kegler: bool) -> None:
    """The 'setKegler' method has the map speak of keglebillard's balls,
    'yellow' the marked white, or of three-cushion's."""
    self.__map_kegler__ = True if kegler else False
    self._changed()

  def scale(self, ) -> float:
    """The 'scale' method returns how many pixels a mm of the map takes,
    the whole map fitting inside the margins, the words under it."""
    return self._frame()[1]

  def pointOf(self, x: float, y: float) -> QPointF:
    """The 'pointOf' method returns where on the widget the place 'x'
    across and 'y' along the table unfolded is: along to the right,
    across downwards, the map in the middle."""
    low, scale, left, top = self._frame()
    return QPointF(left + (y - low[1]) * scale, top + (x - low[0]) * scale)

  def pointsOf(self, places: numpy.ndarray) -> numpy.ndarray:
    """The 'pointsOf' method returns where on the widget the places in
    'places' are, a row each, 'x' across and 'y' along the table
    unfolded: as 'pointOf' has each, to the right and down."""
    low, scale, left, top = self._frame()
    return numpy.column_stack((left + (places[:, 1] - low[1]) * scale,
                               top + (places[:, 0] - low[0]) * scale))

  def placeAt(self, point: QPointF) -> tuple[float, float]:
    """The 'placeAt' method returns the place on the table unfolded,
    'x' across and 'y' along, under 'point' on the widget."""
    low, scale, left, top = self._frame()
    return (low[0] + (point.y() - top) / scale,
            low[1] + (point.x() - left) / scale)

  def grabAt(self, point: QPointF) -> None:
    """The 'grabAt' method takes hold of the aim with the pointer at
    'point', leaving the aim as it is: what a drag on turns it from. Not
    while there is no aim, nor at the cue ball itself."""
    self.__map_grab__ = None
    aim, pointer = self.__map_aim__, self._pointerAngle(point)
    if aim is None or pointer is None:
      return
    self.__map_grab__ = (pointer, math.atan2(aim[1], aim[0]))

  def dragTo(self, point: QPointF) -> None:
    """The 'dragTo' method tells, by 'aimDragged', the aim taken hold
    of, turned about the cue ball by as much as the pointer has turned
    about it since, now at 'point'; a pointer pressed on the aim line
    and dragged onto any copy's image of a ball aims at that image."""
    grab, pointer = self.__map_grab__, self._pointerAngle(point)
    if grab is None or pointer is None:
      return
    turn = grab[1] + pointer - grab[0]
    self.aimDragged.emit(math.cos(turn), math.sin(turn))

  def rectOf(self, lowX: float, lowY: float, highX: float,
             highY: float) -> QRectF:
    """The 'rectOf' method returns where on the widget the stretch from
    'lowX', 'lowY' to 'highX', 'highY' of the map is."""
    return QRectF(self.pointOf(lowX, lowY), self.pointOf(highX, highY))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _pointerAngle(self, point: QPointF) -> float | None:
    """Returns the way from the cue ball to the place under 'point', an
    angle on the table; 'None' without a cue ball, or at it."""
    ball = self.cueBall()
    if ball is None:
      return None
    x, y = self.placeAt(point)
    if math.hypot(x - ball.x, y - ball.y) <= 1.0:
      return None
    return math.atan2(y - ball.y, x - ball.x)

  def _changed(self, ) -> None:
    """Has the map painted again, the room its words take reckoned
    anew: called whenever the map is told something."""
    self.__map_room__ = None
    self.update()

  def _frame(self, ) -> tuple[tuple, float, float, float]:
    """Returns the map's bounds, its pixels a mm, and where its top
    left corner is on the widget: the map fitted over a line of words,
    and, only where words wrapped onto more lines would come nearer its
    bottom than the margin, over them; reckoned again only when the
    map, the widget's size or the room the words take changed."""
    room = self.captionRoom()
    key = (self.__map_unfolded__, self.width(), self.height(), room)
    if self.__map_frame__ is not None and self.__map_frame__[0] == key:
      return self.__map_frame__[1]
    frame = self._framed(float(_CAPTION))
    low, scale, _, top = frame
    bottom = top + (low[2] - low[0]) * scale
    if room > _CAPTION and bottom > self.height() - _MARGIN - room:
      frame = self._framed(room)
    self.__map_frame__ = (key, frame)
    return frame

  def _framed(self, room: float) -> tuple[tuple, float, float, float]:
    """Returns the map's bounds, its pixels a mm, and where its top
    left corner is on the widget, the map in the middle of what the
    margins and 'room' pixels of words under it leave."""
    low = self.unfolded.bounds()
    width = max(self.width() - 2.0 * _MARGIN, 1.0)
    height = max(self.height() - 2.0 * _MARGIN - room, 1.0)
    scale = min(width / (low[3] - low[1]), height / (low[2] - low[0]))
    across, along = (low[2] - low[0]) * scale, (low[3] - low[1]) * scale
    left = 0.5 * (self.width() - along)
    top = _MARGIN + 0.5 * (self.height() - 2.0 * _MARGIN - room - across)
    return low, scale, left, top

  def _figuredRun(self, run: Run) -> tuple[tuple, Hit | None, None,
                                            tuple]:
    """Reckons the cue ball's way, its first hit and its crossings, up
    to the second ball it meets, from 'run', the shot as the engine
    played it."""
    unfolded = self.unfolded
    way = run.wayOf(run.cue)
    points = _onMap(unfolded.bounds(), way)
    upto = len(points)
    if len(run.meets) > 1:
      upto = min(upto, int(run.meets[1][0] * run.rate) + 1)
    crossings = unfolded.crossingsOf(points[:upto])
    hit = None
    if run.meets and self.fanned:
      k = min(int(run.meets[0][0] * run.rate), len(way) - 1)
      x, y = way[k][:2]
      hit = Hit(x, y, 0.0, 0.0, run.meets[0][1], x, y, 0.0, 0.0, k)
    low = unfolded.bounds()
    inside = tuple(crossing for crossing in crossings
                   if low[0] < crossing.x < low[2]
                   and low[1] < crossing.y < low[3])
    return points, hit, None, inside

  def _figured(self, ) -> tuple[tuple, Hit | None, Fan | None, tuple]:
    """Reckons the arc, the hit, the fan and the crossings, as 'figure'
    returns them: from the shot as the engine played it once it is
    known, till then the estimate."""
    ball, aim, unfolded = self.cueBall(), self.aim, self.unfolded
    if ball is None or aim is None:
      return (), None, None, ()
    runs = self.runs()
    if runs:
      return self._figuredRun(runs[0])
    state = unfolded.stateOf(self.top, self.side, self.speed, self.rise)
    points = unfolded.arcOf(ball.x, ball.y, aim[0], aim[1], self.side,
                            self.speed, state)
    hit, fan = None, None
    if self.fanned:
      hit = unfolded.hitOf(points, unfolded.imagesOf(self.balls,
                                                     self.cueName))
    if hit is not None:
      points = points[:hit.index] + ((hit.x, hit.y),)
    crossings = unfolded.crossingsOf(points)
    if hit is not None:
      met = unfolded.stateAfter(points, state)
      fan = unfolded.fanOf(hit, met, self.side, self.speed)
    low = unfolded.bounds()
    inside = tuple(crossing for crossing in crossings
                   if low[0] < crossing.x < low[2]
                   and low[1] < crossing.y < low[3])
    return points, hit, fan, inside
