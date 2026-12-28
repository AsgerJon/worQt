"""
RouteChoice picks the way over the floor that keeps out of the way of the
player's eye.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from typing import Callable

from ._vantage import STANDING, hidden
from ._walk_route import WalkRoute
from ._way_round import WayRound

#  CHOICES. mm he keeps from the eye where he can; and as he goes wide of
#  it, how far before and after he leaves his way, no less than the least.
ROOM, WIDE, LEAST = 1200.0, 1700.0, 350.0
#  What a second on his way costs, one he is in the way for, and coming
#  right up to the eye; and s he may wait first, for the eye to go by.
WALKED, IN_WAY, MET = 0.2, 1.5, 3.0
WAITS = 0.9
#  mm he keeps from the walls, from either table and from the chair, but
#  for the last of the way up to it.
WALL, RAIL, CHAIR, UP_TO = 330.0, 200.0, 480.0, 700.0
_LOOKS = 26  # moments of a walk looked at


class RouteChoice:
  """
  RouteChoice is told where the player's eye is, 'eyeAt', a function of the
  seconds on the walker's clock that returns its place in the scene: gliding
  to the table's camera and there. 'best' returns the walk out of those he
  might take that is least in its way, before it or near it: the shortest
  way, round the table by the other side, wide of the eye by either side,
  or a little later; the shortest where that is not in the way at all.
  """

  __slots__ = ('geometry', 'eyeAt')

  def __init__(self, geometry: object,
               eyeAt: Callable[[float], tuple]) -> None:
    """The '__init__' method takes the room and the eye."""
    self.geometry, self.eyeAt = geometry, eyeAt

  def best(self, made: Callable[[WayRound | None], WalkRoute]) -> WalkRoute:
    """The 'best' method returns the walk, 'made' the function that makes
    the one that goes by a 'WayRound', or the shortest for 'None'."""
    walk = made(None)
    cost, met = self._costOf(walk)
    if walk.long < 2.0 * LEAST or cost <= WALKED * walk.ends:
      return walk
    found = [(cost, 0, walk)]
    for other in (False, True):
      if other:
        walk = made(WayRound(True))
        cost, met = self._costOf(walk)
        found.append((cost, len(found), walk))
      for round_ in self._bows(walk, other, met):
        bowed = made(round_)
        found.append((self._costOf(bowed)[0], len(found), bowed))
    cost, _, walk = min(found)
    later = walk.delayed(WAITS)
    return later if self._costOf(later)[0] < cost else walk

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _costOf(self, walk: WalkRoute) -> tuple[float, float]:
    """Returns how ill 'walk' would serve, and when it is nearest to the
    eye."""
    step = walk.ends / _LOOKS
    cost, near, met = WALKED * walk.ends, math.inf, 0.0
    for k in range(_LOOKS + 1):
      seconds = step * k
      eye, place = self.eyeAt(seconds), walk.placeAt(seconds)
      if not self._free(place, walk):
        cost += 100.0
      apart = math.dist((eye[0], eye[2]), place)
      if apart < near:
        near, met = apart, seconds
      if apart < ROOM or hidden(self.geometry, eye, place, STANDING):
        cost += IN_WAY * step
    return cost + MET * max(ROOM - near, 0.0) / ROOM, met

  def _free(self, place: tuple, walk: WalkRoute) -> bool:
    """Tells whether there is floor for him at 'place' on 'walk'."""
    x, z = place
    geometry, chair = self.geometry, self.geometry.chair
    left, right, far, near = geometry.walls()
    if not (left + WALL < x < right - WALL and far + WALL < z < near - WALL):
      return False
    if geometry.outOf(x, z) < RAIL or geometry.outOf(
        x - geometry.otherX, z) < RAIL:
      return False
    return (math.dist(place, (chair.x, chair.z)) > CHAIR
            or math.dist(place, walk.placeAt(math.inf)) < UP_TO)

  def _bows(self, walk: WalkRoute, other: bool, met: float) -> list:
    """Returns the ways that go as 'walk', but wide of the eye where they
    meet it at 'met', by the one side of it and by the other."""
    middle, most = walk.partAt(met), WIDE / max(walk.long, 1.0)
    before, after = min(most, middle), min(most, 1.0 - middle)
    if min(before, after) * walk.long < LEAST:
      return []
    eye, (x, z) = self.eyeAt(met), walk.placeAt(met)
    (fromX, fromZ), (toX, toZ) = (walk.placeAt(met + off)
                                  for off in (-0.1, 0.1))
    long = math.hypot(toX - fromX, toZ - fromZ)
    if long < 1.0:
      return []
    outX, outZ = (toZ - fromZ) / long, (fromX - toX) / long
    has = (x - eye[0]) * outX + (z - eye[2]) * outZ
    return [WayRound(other, middle, before, after,
                     ((far - has) * outX, (far - has) * outZ))
            for far in (ROOM, -ROOM)]
