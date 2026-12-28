"""
Descent is the way a ball that left the table goes, over the rail and
down to the room's floor, for the eye and the ear alone.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import TYPE_CHECKING

from ._carom_table import Ball, isParked
from ._cloth import turned
from ._table_shapes import APRON_DEPTH, PEDESTAL

if TYPE_CHECKING:  # pragma: no cover, no mutate
  from ._carom_table import CaromTable
  from ._club_chair import ClubChair
  from ._recorder import Recording
  from ._room import Room

#  THE NUMBERS ARE CHOICES (the builder's, 2026-12-27), made for how it
#  looks; nothing the game counts hangs on them.
#  The share of its speed into wood or stone a ball comes back with: from
#  the table's height a bounce of a hand's breadth, then one of a thumb's.
_BOUNCE = 0.4
#  How well the floor's stone grips a ball sliding, a share of what
#  presses it on, and how fast a ball rolling over it slows, mm/s a
#  second: quicker than on real stone, so that it lies within a few
#  seconds. The rail, a hand's breadth of polished wood, does neither:
#  whatever its spin, a ball there goes on out, and falls.
_GRIP = 0.3
_DRAG = 900.0
#  mm: a bounce lower than this is none, seen or heard.
_LEAST_HOP = 2.0
#  mm/s a second, the pull of the earth, the cloth's own ('Cloth').
_FALL = 9810.0
#  Seconds a step of the way takes, and the most a ball is followed: it
#  then lies where it is.
_STEP = 0.002
_LONGEST = 10.0
#  mm along the table from its middle to the middle of either pedestal,
#  as the scene has them ('carom.qml', 'pedestalPlace').
_PEDESTAL_PLACE = 950.0
#  mm: how far the floor and the walls are followed out of the room.
_THICK = 1000.0


class Descent:
  """
  Descent is where a ball goes that left the table: over the rail, down
  to the room's floor, 'bed' below the cloth, a bounce or two, and
  rolling out, off the walls, the tables' feet and the chairs, till it
  lies. It is reckoned on from the 'ball' as its shot last had it on its
  way, 'began' seconds into the shot, a rigid ball against the 'solids',
  the first of them the floor, each a box (its least 'x', 'y' and height
  over the cloth, its greatest, and the way its own 'x' runs, (x, y): a
  chair stands turned), by sums simpler than the table's own engine's and
  with numbers chosen for the eye: LOOKS ONLY. The shot is over for the
  ball as it leaves the table, the game has it laid aside ('isParked') and
  no rule hangs on this.

  'ballAt(seconds)' returns the ball at a moment of the shot, its 'z'
  the height over where it lies on the cloth, so far below nought on the
  floor; 'lies(seconds)' tells whether it has come to lie; and
  'landingsIn(start, end)' how hard it struck wood or stone in between,
  for the ear. The way is followed no further than it is asked for, two
  thousandths of a second a step, and kept: a replay asks it again.

  'Descent.of' takes it from a recording; 'solidsOf' returns what there
  is to fall on round a table in the room.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('began', 'radius', 'solids', '__way_balls__',
               '__way_knocks__', '__way_over__')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, ball: Ball, began: float, radius: float,
               solids: tuple) -> None:
    """The '__init__' method keeps the 'ball', of 'radius' mm, as it is
    'began' seconds into its shot, and the 'solids' it falls among;
    nothing of its way is followed yet."""
    self.began = float(began)
    self.radius = float(radius)
    self.solids = tuple(solids)
    self.__way_balls__ = [ball]
    self.__way_knocks__ = []
    self.__way_over__ = False

  @staticmethod
  def of(recording: Recording, name: str, left: float, radius: float,
         solids: tuple) -> Descent:
    """The 'of' method returns the way of the ball 'name' of
    'recording', which went off the table 'left' seconds into it: on
    from the last sample that has it on its way, before it is laid
    aside."""
    row = recording.names.index(name)

    def onItsWay(index: int) -> bool:
      """Whether sample 'index' has the ball not yet laid aside."""
      return not isParked(*recording.stateOf(index)[row, :2])

    index = min(int(left * recording.rate), recording.count() - 1)
    while index > 0 and not onItsWay(index):
      index -= 1
    while index + 1 < recording.count() and onItsWay(index + 1):
      index += 1
    when = index / recording.rate
    return Descent(recording.ballsAt(when)[row], when, radius, solids)

  @staticmethod
  def solidsOf(table: CaromTable, room: Room, kind: str) -> tuple:
    """The 'solidsOf' method returns what there is to fall on in 'room'
    round the 'table' of the game 'kind', where that table has its own
    'x', 'y' and heights: the floor, the four walls, every table of the
    room, its woodwork from the rails' tops down and its two pedestals,
    and every chair, its seat, its back and its legs. Nobody sits in it,
    as far as the ball knows."""
    middle, along = 0.5 * table.width, 0.5 * table.length
    here = room.tableAt(kind)[0]
    low = middle - here - room.halfWidth, along - room.halfLength
    high = middle - here + room.halfWidth, along + room.halfLength
    floor, far = -room.floor, 10.0 * room.floor
    solids = [
      ((low[0] - _THICK, low[1] - _THICK, floor - _THICK),
       (high[0] + _THICK, high[1] + _THICK, floor)),
      ((low[0] - _THICK, low[1], floor), (low[0], high[1], far)),
      ((high[0], low[1], floor), (high[0] + _THICK, high[1], far)),
      ((low[0], low[1] - _THICK, floor), (high[0], low[1], far)),
      ((low[0], high[1], floor), (high[0], high[1] + _THICK, far))]
    out = table.cushion + table.rail
    thick = 0.5 * (PEDESTAL[0] + PEDESTAL[1])
    for other in room.kinds():
      x = middle + room.tableAt(other)[0] - here
      solids.append(((x - middle - out, -out, -APRON_DEPTH),
                     (x + middle + out, table.length + out, table.top)))
      for side in (-_PEDESTAL_PLACE, _PEDESTAL_PLACE):
        solids.append(((x - 0.5 * PEDESTAL[2], along + side - thick, floor),
                       (x + 0.5 * PEDESTAL[2], along + side + thick,
                        -APRON_DEPTH)))
    square = tuple((*solid, (1.0, 0.0)) for solid in solids)
    return square + tuple(
      solid for other in room.kinds()
      for solid in _chairSolids(room.chairAt(other).movedBy(-here), middle,
                                along))

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def ballAt(self, seconds: float) -> Ball:
    """The 'ballAt' method returns the ball 'seconds' into the shot,
    between two steps of its way in a straight line; as it left before
    it did, as it lies once it lies."""
    self._followed(seconds)
    way = self.__way_balls__
    place = max((seconds - self.began) / _STEP, 0.0)
    index = min(int(place), len(way) - 1)
    ball, share = way[index], place - index
    if index + 1 >= len(way) or share <= 0.0:
      return ball
    later = way[index + 1]
    x, y, z = (one + share * (other - one) for one, other in (
      (ball.x, later.x), (ball.y, later.y), (ball.z, later.z)))
    return Ball(ball.name, x, y, ball.turn, *ball[4:10], z, ball.vz)

  def lies(self, seconds: float) -> bool:
    """The 'lies' method tells whether the ball has come to lie by
    'seconds' into the shot."""
    self._followed(seconds)
    last = self.began + (len(self.__way_balls__) - 1) * _STEP
    return self.__way_over__ and seconds >= last

  def landingsIn(self, start: float, end: float) -> tuple[float, ...]:
    """The 'landingsIn' method returns how hard, in mm/s, the ball
    struck wood or stone each time it did after 'start' and by 'end', in
    seconds of the shot; a bounce too low to see tells of none."""
    self._followed(end)
    return tuple(speed for when, speed in self.__way_knocks__
                 if start < when <= end)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _followed(self, seconds: float) -> None:
    """Follows the ball's way on till it has a step past 'seconds' into
    the shot, or it lies."""
    way = self.__way_balls__
    wanted = (min(seconds - self.began, _LONGEST)) / _STEP
    while not self.__way_over__ and len(way) <= wanted + 1.0:
      way.append(self._stepped(way[-1], self.began + len(way) * _STEP))
      if len(way) > _LONGEST / _STEP:
        self.__way_over__ = True

  def _stepped(self, ball: Ball, when: float) -> Ball:
    """Returns 'ball' a step on, 'when' seconds into the shot: fallen on
    freely, then put clear of each solid it is in and sent back from it,
    on the floor gripped where it slides and slowed where it rolls. One
    slower there than it is slowed in a step lies."""
    place = [ball.x + _STEP * ball.vx, ball.y + _STEP * ball.vy,
             ball.z + self.radius + _STEP * (ball.vz - _STEP * _FALL)]
    speed = [ball.vx, ball.vy, ball.vz - _STEP * _FALL]
    spin, borne = [ball.wx, ball.wy, ball.wz], False
    for solid in self.solids:
      low, high, (cosine, sine) = solid
      x, y, z = place
      own = cosine * x + sine * y, cosine * y - sine * x, z
      off = [here - min(max(here, least), most)
             for here, least, most in zip(own, low, high)]
      gap = math.sqrt(sum(part * part for part in off))
      if gap >= self.radius:
        continue
      away = (cosine * off[0] - sine * off[1],
              cosine * off[1] + sine * off[0], off[2])
      #  A middle inside a solid comes out by its top.
      out = [part / gap for part in away] if gap > 0.0 else [0.0, 0.0, 1.0]
      gap = gap if gap > 0.0 else place[2] - high[2]
      place = [here + (self.radius - gap) * way
               for here, way in zip(place, out)]
      into = -sum(one * way for one, way in zip(speed, out))
      if into <= 0.0:
        continue
      hops = into * into > 2.0 * _FALL * _LEAST_HOP
      if hops:
        self.__way_knocks__.append((when, into))
      push = into * (1.0 + _BOUNCE) if hops else into
      speed = [one + push * way for one, way in zip(speed, out)]
      #  Off a chair it rolls by itself: the floor alone holds it.
      if out[2] > 0.5 and solid is self.solids[0]:
        speed, spin = self._gripped(speed, spin, out, _GRIP * push)
        borne = True
    if borne:
      fast = math.hypot(*speed)
      left = max(1.0 - _DRAG * _STEP / fast, 0.0) if fast > 0.0 else 0.0
      speed = [left * one for one in speed]
      spin = [left * one for one in spin]
      if not left:
        self.__way_over__ = True
    turn = turned(ball.turn, *(_STEP * one for one in spin))
    return Ball(ball.name, place[0], place[1], turn, speed[0], speed[1],
                *spin, False, place[2] - self.radius, speed[2])

  def _gripped(self, speed: list, spin: list, out: list,
               most: float) -> tuple[list, list]:
    """Returns the 'speed' and the 'spin' of a ball on the floor, 'out'
    the way out of it, once its slide over it has been stopped, or
    lessened by as much as a push of 'most' mm/s does."""
    ox, oy, oz = out
    wx, wy, wz = (self.radius * one for one in spin)
    slide = [speed[0] - (wy * oz - wz * oy), speed[1] - (wz * ox - wx * oz),
             speed[2] - (wx * oy - wy * ox)]
    along = sum(one * way for one, way in zip(slide, out))
    slide = [one - along * way for one, way in zip(slide, out)]
    fast = math.hypot(*slide)
    if fast <= 0.0:
      return speed, spin
    #  A solid ball stops sliding for two sevenths of its slide.
    share = min(2.0 / 7.0, most / fast)
    px, py, pz = (-share * one for one in slide)
    turn = -2.5 / self.radius
    return ([speed[0] + px, speed[1] + py, speed[2] + pz],
            [spin[0] + turn * (oy * pz - oz * py),
             spin[1] + turn * (oz * px - ox * pz),
             spin[2] + turn * (ox * py - oy * px)])


def _chairSolids(chair: ClubChair, middle: float, along: float) -> tuple:
  """Returns the boxes of 'chair', as the scene of a table has it whose
  cloth's middle is at 'middle', 'along' on that table, as solids."""
  cosine, sine = chair.right[0], -chair.right[2]
  x, y = middle + chair.x, along - chair.z
  right, ahead = cosine * x + sine * y, cosine * y - sine * x
  return tuple(
    ((right + low[0], ahead + low[2], chair.floor + low[1]),
     (right + high[0], ahead + high[2], chair.floor + high[1]),
     (cosine, sine)) for low, high in chair.boxes())
