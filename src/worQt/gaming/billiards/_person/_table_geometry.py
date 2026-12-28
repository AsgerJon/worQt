"""
TableGeometry is the table played at and the room round it as the game's
3D scene has them, and how the table's millimetres go into the scene's.

THE FRAMES. The TABLE's: 'x' across from the nose of the left cushion,
'y' along from the nose of the foot cushion, height from the cloth; the
cloth is 1420 by 2840 mm between the noses. The SCENE's, right-handed,
mm, 'y' up: the cloth's middle is its origin and the cloth its height
nought, 'x' across as the table's, 'z' along, the HEAD end at negative
'z'. A place goes over as (x - 710, height, 1420 - y), a way as (hx, up,
-hy). The table played at stands at the scene's origin whichever game
it is; the room is moved round it. A turn 'yaw' about the vertical, in
degrees, faces the head (negative 'z') at nought and turns to the left.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

import numpy

from ._convex_prism import ConvexPrism
from .._carom_table import CaromTable
from .._room import Room
from .._table_shapes import (
  APRON_DEPTH, APRON_INSET, BULLNOSE, GAP, PEDESTAL, RAIL_DEPTH,
  cornerProfile, cushionProfile, pedestalProfile, railProfile)

#  mm along the table from the cloth's middle to a pedestal's
#  ('carom.qml', 'pedestalPlace').
PEDESTAL_PLACE = 950.0
#  mm: points further than this from the table's own box are told only
#  about how far that box is: more than any limb of his is thick, which is
#  held against it.
_NEAR = 130.0

RIGHT, UP, FOOT = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)


class TableGeometry:
  """
  TableGeometry is the table of 'kind', 'carom' or 'kegler', in the
  scene, its wood and cloth as the game's own '_table_shapes' and
  '_carom_table' make them, and the room about it ('Room'). In mm:

  - the cloth at 0; its middle at (0, 0, 0); noses at x = +-710 and
    z = +-1420, 37 high; the cushions' tops slope to 45 where the rails
    begin, 50 back; the rails flat at 45, their outer edges, at x = +-890
    and z = +-1600, rounded by 40, down to -55;
  - the body under them to x = +-882, z = +-1592, from -55 down to -330;
  - two pedestals from there to the floor, 1000 across, about z = +-950,
    330 either way at the top and 230 at the floor;
  - the FLOOR at -800;
  - walls, 'walls()': played at three-cushion's table x from -2900 to
    7500, the other table's middle at x = +4600; at keglebillard's x from
    -7500 to 2900, the other at -4600; z = +-4600 either way;
  - 'chair', the 'ClubChair' by the wall of the table's own side.

  Left out: the slots over keglebillard's pockets, the cushions counted
  whole; the boards on the end walls, 50 mm thick; the rounding seen
  from above of the corner blocks is in, their tops' edges are square.
  """

  __slots__ = ('kind', 'table', 'room', 'prisms', 'floor', 'halfX',
               'halfZ', 'outerX', 'outerZ', 'otherX', 'chair')

  def __init__(self, kind: str) -> None:
    """The '__init__' method lays the table of 'kind' out; a kind the
    room has no table for raises."""
    room, table = Room(), CaromTable()
    if kind not in room.kinds():
      raise ValueError('the room has tables for %r, not for %r'
                       % (room.kinds(), kind))
    self.kind, self.table, self.room = kind, table, room
    self.floor = -table.bed
    self.halfX, self.halfZ = 0.5 * table.width, 0.5 * table.length
    out = table.cushion + table.rail
    self.outerX, self.outerZ = self.halfX + out, self.halfZ + out
    other = next(name for name in room.kinds() if name != kind)
    self.otherX = room.tableAt(other)[0] - room.tableAt(kind)[0]
    self.prisms = tuple(self._pieces())
    self.chair = room.chairAt(kind).movedBy(-room.tableAt(kind)[0])

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def scenePlace(self, x: float, y: float, height: float) -> tuple:
    """The 'scenePlace' method returns where 'x', 'y' on the table,
    'height' over the cloth, is in the scene."""
    return x - self.halfX, height, self.halfZ - y

  def tablePlace(self, x: float, z: float) -> tuple:
    """The 'tablePlace' method returns where the scene's 'x', 'z' is on
    the table."""
    return x + self.halfX, self.halfZ - z

  def outOf(self, x: float, z: float) -> float:
    """The 'outOf' method returns how far 'x', 'z' is outside the rails'
    outer edges, seen from above; below nought over the table."""
    outX, outZ = abs(x) - self.outerX, abs(z) - self.outerZ
    if outX <= 0.0 and outZ <= 0.0:
      return max(outX, outZ)
    return math.hypot(max(outX, 0.0), max(outZ, 0.0))

  def surfaceAt(self, x: float, z: float) -> float:
    """The 'surfaceAt' method returns how high the uppermost cloth or
    wood is at 'x', 'z', what a hand laid down there lies on: the cloth,
    a cushion's slope, a rail, or, past the table, the floor."""
    table = self.table
    out = max(abs(x) - self.halfX, abs(z) - self.halfZ)
    if out < 0.0:
      return 0.0
    if out < table.cushion:
      return table.nose + (table.top - table.nose) * out / table.cushion
    past = out - (table.cushion + table.rail - BULLNOSE)
    if past <= 0.0:
      return table.top
    if past <= BULLNOSE:
      return table.top - BULLNOSE + math.sqrt(
        max(BULLNOSE * BULLNOSE - past * past, 0.0))
    return self.floor

  def gapOver(self, out: float, high: float) -> float:
    """The 'gapOver' method returns how far a place 'high' over the cloth
    and 'out' from the rails' outer edges, 'outOf', is from cloth, cushion
    and rail, told by their cross-section: nought and less inside."""
    table, past = self.table, out + BULLNOSE
    if past > 0.0:  # by the rounded outer edge
      return math.hypot(past, max(high - table.top + BULLNOSE,
                                  0.0)) - BULLNOSE
    if out > -table.rail:
      return high - table.top
    inside = -out - table.rail - table.cushion
    if inside < 0.0:
      return high - table.nose + (table.top - table.nose) * (
        inside / table.cushion)
    return min(high, math.hypot(inside, max(high - table.nose, 0.0)))

  def walls(self, ) -> tuple[float, float, float, float]:
    """The 'walls' method returns where the walls are: the least and the
    greatest 'x', the least and the greatest 'z'."""
    shift = -self.room.tableAt(self.kind)[0]
    half, long = self.room.halfWidth, self.room.halfLength
    return shift - half, shift + half, -long, long

  def distances(self, points: numpy.ndarray) -> numpy.ndarray:
    """The 'distances' method returns how far each of 'points', a row a
    point, is from the table's wood and cloth, below nought inside; those
    more than some mm off the box it fits in are told how far that box
    is."""
    points = numpy.asarray(points, float)
    middle = 0.5 * (self.table.top + self.floor)
    reach = numpy.array((self.outerX, self.table.top - middle,
                         self.outerZ))
    over = numpy.abs(points - numpy.array((0.0, middle, 0.0))) - reach
    out = numpy.sqrt((numpy.maximum(over, 0.0) ** 2).sum(1))
    near = out < _NEAR
    if near.any():
      close = points[near]
      least = numpy.full(len(close), numpy.inf)
      for prism in self.prisms:
        least = numpy.minimum(least, prism.distances(close))
      out[near] = least
    return out

  def roomDistances(self, points: numpy.ndarray) -> numpy.ndarray:
    """The 'roomDistances' method returns how far each of 'points' is
    from the walls and from the other table, taken as one block from the
    floor to its rails' tops; below nought inside."""
    points = numpy.asarray(points, float)
    left, right, far, near = self.walls()
    x, y, z = points[:, 0], points[:, 1], points[:, 2]
    walls = numpy.minimum(numpy.minimum(x - left, right - x),
                          numpy.minimum(z - far, near - z))
    overX = numpy.abs(x - self.otherX) - self.outerX
    overZ = numpy.abs(z) - self.outerZ
    overY = y - self.table.top
    inside = numpy.minimum(
      numpy.maximum(numpy.maximum(overX, overZ), overY), 0.0)
    other = inside + numpy.sqrt(
      numpy.maximum(overX, 0.0) ** 2 + numpy.maximum(overY, 0.0) ** 2
      + numpy.maximum(overZ, 0.0) ** 2)
    return numpy.minimum(walls, other)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _pieces(self, ) -> list:
    """Returns the table's pieces, each a prism."""
    table = self.table
    back = table.cushion
    railX, railZ = self.halfX + back, self.halfZ + back
    apronX = self.outerX - APRON_INSET
    apronZ = self.outerZ - APRON_INSET
    low, high = -APRON_DEPTH, table.top - RAIL_DEPTH
    pieces = [
      _boxed('bed', railX, railZ, -40.0, 0.0),
      _boxed('body', apronX, apronZ, low, high),
    ]
    cushion, rail = cushionProfile(table), railProfile(table)
    corner, leg = cornerProfile(table), pedestalProfile(table)
    middleX, middleZ = (railX + 0.5 * table.rail, railZ + 0.5 * table.rail)
    level = 0.5 * (table.top + high)
    for side in (1.0, -1.0):
      across, along = (side, 0.0, 0.0), (0.0, 0.0, side)
      pieces += [
        ConvexPrism('long cushion', cushion, (side * self.halfX, 0.0, 0.0),
                    across, UP, FOOT, railZ),
        ConvexPrism('short cushion', cushion, (0.0, 0.0, side * self.halfZ),
                    along, UP, RIGHT, railX),
        ConvexPrism('long rail', rail, (side * railX, 0.0, 0.0), across,
                    UP, FOOT, railZ - GAP),
        ConvexPrism('short rail', rail, (0.0, 0.0, side * railZ), along,
                    UP, RIGHT, railX - GAP),
        ConvexPrism('pedestal', leg,
                    (0.0, self.floor, side * PEDESTAL_PLACE), FOOT, UP,
                    RIGHT, 0.5 * PEDESTAL[2])]
      for other in (1.0, -1.0):
        pieces.append(ConvexPrism(
          'corner', corner, (side * middleX, level, other * middleZ),
          across, (0.0, 0.0, other), UP, 0.5 * RAIL_DEPTH))
    return pieces


def _boxed(name: str, halfX: float, halfZ: float, low: float,
           high: float) -> ConvexPrism:
  """Returns a box about the vertical through the cloth's middle."""
  return ConvexPrism(name, [(-halfX, low), (halfX, low), (halfX, high),
                            (-halfX, high)], (0.0, 0.0, 0.0), RIGHT, UP,
                     FOOT, halfZ)
