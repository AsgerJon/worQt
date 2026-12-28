"""
Vantage finds the places in the room from which a turn at the table is
well seen.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._table_geometry import TableGeometry

#  mm, and shares, ALL CHOICES.
EYE = 850.0  # over the cloth: a standing man's, 'Room.eye' over the floor
#  How far outside the rails: a step or two back from the table.
OUT = (900.0, 1150.0, 1400.0)
ALONG = 260.0  # from one place to the next, round the table
AIR = 1300.0  # kept from the opponent wherever he goes
BESIDE = 900.0  # and from him and his stick on the way there
WALL = 380.0  # kept from the walls and from the other table
BEST = 2700.0  # from him, as he strikes
LINE = 650.0  # kept by him from the line between the eye and the ball
REACH = 900.0  # behind the ball, where a player's middle is
#  Kept from him in his chair: from a place this far ahead of its middle.
CHAIR, LAP = 1000.0, 100.0
#  Over the cloth, the top of one standing and of one in the chair; and how
#  far he takes up before and behind his middle.
STANDING, SITTING = 950.0, 565.0
DEEP = 250.0


class Vantage:
  """
  Vantage is the ring of places round the table of 'geometry' where the
  player's eye may be taken, all in the scene's mm at a standing man's
  eye height, a step or two out from the rails, clear of the walls, of the
  other table and of the chair he waits in. 'seeing' picks the one that
  shows the opponent's turn best, 'onto' the one that shows a ball falling
  to the floor.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('geometry', 'places')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, geometry: TableGeometry) -> None:
    """The '__init__' method lays the places out."""
    self.geometry = geometry
    self.places = tuple(place for out in OUT for place in self._ring(out)
                        if self._clear(*place))
    if not self.places:
      raise ValueError('there is no room round the table to stand in')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def seeing(self, eye: tuple, his: tuple, strokes: tuple,
             here: tuple = None,
             nears: Callable[[tuple], float] = None) -> tuple:
    """The 'seeing' method returns the place, (x, y, z), from which the
    opponent is best seen: at 'his' places, each (x, z), now and to come,
    he is given room; each of 'strokes', (ball, aim), a ball's place and
    a way along the cloth, he may play is seen from his front or his
    side, never past his back, the ball not hidden behind him; and near
    to where the player's 'eye' is, the way there not through him. 'here'
    is where the eye has been taken already: it is left there unless
    another place is a good deal better. 'nears' tells how near to him the
    eye comes on its way to a place, (x, y, z); not told, the way is a
    straight line past where he is now."""
    def straight(place: tuple) -> float:
      """Returns how near a straight line to 'place' comes to him now."""
      return _apart(his[0], (eye[0], eye[2]), (place[0], place[2]))

    nears = straight if nears is None else nears
    least, best = math.inf, None
    for cost, place in sorted((self._costOf(place, eye, his, strokes), place)
                              for place in self.places):
      if cost >= least:
        break  # the way there only adds to it
      place = place[0], EYE, place[1]
      cost += _wayCost(nears(place))
      if cost < least:
        least, best = cost, place
    if here is not None and self._clear(here[0], here[2]):
      cost = self._costOf((here[0], here[2]), here, his, strokes)
      if cost + _wayCost(nears(here)) <= least + 0.8:
        return here
    return best

  def onto(self, eye: tuple, ways: tuple) -> tuple:
    """The 'onto' method returns the place, (x, y, z), from which a ball
    going to the floor through the places 'ways', (x, z) each, is seen
    all the way: on the side of the table it falls, off its way, and near
    to where the player's 'eye' is."""
    best, least = None, math.inf
    for place in self.places:
      near = min(math.dist(place, way) for way in ways)
      cost = 6.0 * max(1200.0 - near, 0.0) / 1000.0
      cost += 0.35 * math.dist(place, (eye[0], eye[2])) / 1000.0
      for way in ways:
        cost += 3.0 * self._under(place, way) / len(ways)
      last = math.dist(place, ways[-1])
      cost += 0.5 * abs(last - 2200.0) / 1000.0
      if cost < least:
        best, least = place, cost
    return best[0], EYE, best[1]

  def hides(self, eye: tuple, him: tuple, high: float = STANDING) -> bool:
    """The 'hides' method tells whether one at 'him', (x, z), reaching
    'high' over the cloth, 'STANDING' or 'SITTING', is in the way of the
    eye at 'eye', (x, y, z), 'hidden'."""
    return hidden(self.geometry, eye, him, high)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _ring(self, out: float) -> list:
    """Returns places 'out' from the rails all the way round, rounding the
    corners."""
    geometry, places = self.geometry, []
    halfX, halfZ = geometry.outerX, geometry.outerZ
    bow = 0.5 * math.pi * out
    parts = ((2.0 * halfZ, halfX, halfZ, 0.0, -1.0, 0.0),
             (bow, halfX, -halfZ, 0.0, 0.0, 0.0),
             (2.0 * halfX, halfX, -halfZ, -1.0, 0.0, 0.5),
             (bow, -halfX, -halfZ, 0.0, 0.0, 0.5),
             (2.0 * halfZ, -halfX, -halfZ, 0.0, 1.0, 1.0),
             (bow, -halfX, halfZ, 0.0, 0.0, 1.0),
             (2.0 * halfX, -halfX, halfZ, 1.0, 0.0, 1.5),
             (bow, halfX, halfZ, 0.0, 0.0, 1.5))
    for long, x, z, wayX, wayZ, turn in parts:
      count = max(round(long / ALONG), 1)
      for k in range(count):
        gone = long * k / count
        angle = math.pi * turn
        if wayX == wayZ == 0.0:
          angle += gone / out
        places.append((x + wayX * gone + out * math.cos(angle),
                       z + wayZ * gone - out * math.sin(angle)))
    return places

  def _clear(self, x: float, z: float) -> bool:
    """Tells whether 'x', 'z' is clear of the walls, of the other table,
    of the chair and of this table."""
    geometry = self.geometry
    lap = geometry.chair.at(0.0, 0.0, LAP)
    if math.dist((x, z), (lap[0], lap[2])) < CHAIR:
      return False
    left, right, far, near = geometry.walls()
    if not (left + WALL < x < right - WALL
            and far + WALL < z < near - WALL):
      return False
    offX = abs(x - geometry.otherX) - geometry.outerX
    if offX < WALL and abs(z) - geometry.outerZ < WALL:
      return False
    return geometry.outOf(x, z) >= WALL

  def _costOf(self, place: tuple, eye: tuple, his: tuple,
              strokes: tuple) -> float:
    """Returns how ill 'place' would serve, 'seeing's reasons added but for
    the way there."""
    near = min(math.dist(place, one) for one in his)
    cost = 12.0 * max(AIR - near, 0.0) / 1000.0
    cost += 0.30 * math.dist(place, (eye[0], eye[2])) / 1000.0
    for ball, aim in strokes:
      cost += self._strokeCost(place, ball, aim) / len(strokes)
    return cost

  def _strokeCost(self, place: tuple, ball: tuple, aim: tuple) -> float:
    """Returns how ill the stroke along 'aim' at 'ball' would be seen
    from 'place'."""
    himX, himZ = ball[0] - REACH * aim[0], ball[2] - REACH * aim[2]
    x, z = place[0] - himX, place[1] - himZ
    apart = max(math.hypot(x, z), 1.0)
    facing = (x * aim[0] + z * aim[2]) / apart
    cost = 0.5 * abs(apart - BEST) / 1000.0
    #  Past his back nothing is seen; dead ahead the stick is a point.
    cost += 5.0 * max(0.15 - facing, 0.0) + 3.0 * max(facing - 0.93, 0.0)
    past = _apart((himX, himZ), place, (ball[0], ball[2]))
    return cost + 5.0 * max(LINE - past, 0.0) / LINE

  def _under(self, place: tuple, way: tuple) -> float:
    """Returns how much of the sight from 'place' to a ball on the floor
    at 'way' is taken by the table: nought, or up to one."""
    taken = 0
    for k in range(1, 12):
      share = k / 12.0
      x = place[0] + share * (way[0] - place[0])
      z = place[1] + share * (way[1] - place[1])
      high = EYE + share * (self.geometry.floor - EYE)
      taken += 1 if self.geometry.outOf(x, z) < 30.0 and high < 60.0 else 0
    return min(0.5 * taken, 1.0)


def hidden(geometry: TableGeometry, eye: tuple, him: tuple,
           high: float) -> bool:
  """The 'hidden' function tells whether one at 'him' reaching 'high' over
  the cloth is in the way of the eye at 'eye': close before it, or between
  it and the table of 'geometry'. An eye above him sees the table over
  him."""
  x, z = him[0] - eye[0], him[1] - eye[2]
  apart = max(math.hypot(x, z), 1e-6)
  if math.hypot(apart, max(eye[1] - high, 0.0)) < 1000.0:
    return True
  top, most = geometry.table.top, math.inf
  if eye[1] > high:  # just over him the sight comes down so far off
    most = (apart + DEEP) * (eye[1] - top) / (eye[1] - high)
  #  On past him: does the sight come over the table?
  for k in range(1, 40):
    far = apart + 90.0 * k
    if far > most:
      return False
    if geometry.outOf(eye[0] + far * x / apart,
                      eye[2] + far * z / apart) < 0.0:
      return True
  return False


def _wayCost(near: float) -> float:
  """Returns how ill a way coming so 'near' to him is, mm."""
  return 4.0 * max(BESIDE - near, 0.0) / BESIDE


def _apart(point: tuple, start: tuple, end: tuple) -> float:
  """Returns how far 'point' is from the line between 'start' and 'end',
  all (x, z)."""
  wayX, wayZ = end[0] - start[0], end[1] - start[1]
  long = wayX * wayX + wayZ * wayZ
  offX, offZ = point[0] - start[0], point[1] - start[1]
  share = 0.0 if long < 1.0 else min(max(
    (offX * wayX + offZ * wayZ) / long, 0.0), 1.0)
  return math.hypot(offX - share * wayX, offZ - share * wayZ)
