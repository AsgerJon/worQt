"""
WalkRoute is one walk over the floor, from a place to a place round the
table, and when he is where on it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math
from bisect import bisect_right
from copy import copy

from ._vectors import softened
from ._way_round import WayRound

#  CHOICES. mm outside the rails he walks round at, clear of the wood and
#  of the player's eye, which is 1100 out, and how wide he takes a corner;
#  mm/s of his walk, a common figure for a grown person; s to get going
#  and to stop.
RING, BENT = 480.0, 900.0
PACE, STROLLING = 1280.0, 1080.0  # to his stroke; as he thinks
NARROW = 235.0  # mm from the rails, the nearest he walks past them
RAMP = 0.40
TURNED = math.radians(140.0)  # a second, how fast he turns, evened out
ASIDE = 500.0  # mm: so short a way he goes sideways, not turning into it
_SAMPLES = 72
_BLEND = 850.0  # mm over which he comes onto the ring and leaves it


class WalkRoute:
  """
  WalkRoute is the way from 'start' to 'end', places (x, z) on the floor,
  begun at 'begins' seconds. Where the straight way is clear of the table
  he goes straight, else round it by the shorter side, 'RING' out, the
  corners taken wide. He turns from the way he faces, 'startYaw', into the
  walk, and out of it to 'endYaw', angles in radians, nought towards the
  head and the left above nought; 'turning' false keeps him facing on,
  stepping back or aside. 'pace' is how fast he goes at most, mm/s,
  'late' how many seconds after the end he has turned out of the walk: he
  is there and turns about on the spot; 'turned' how fast he turns out of
  it, radians a second, evened out; and 'round_', if told, where he does
  not go the shortest way.

  'placeAt', 'yawAt' and 'speedAt' tell of any moment, before he begins
  and after 'ends' too. The angle never jumps by a whole turn.
  """

  __slots__ = ('begins', 'ends', 'long', 'startYaw', 'turning', '_geometry',
               '_start', '_end', '_inner', '_around', '_ring', '_marks',
               '_yaws', '_ramp',
               '_pace', '_offs', '_share', '_turns', '_late', '_round')

  def __init__(self, geometry: object, start: tuple, startYaw: float,
               end: tuple, endYaw: float, begins: float,
               turning: bool, pace: float = PACE, late: float = 0.0,
               turned: float = TURNED, round_: WayRound = None) -> None:
    """The '__init__' method lays the way and its times."""
    self._geometry, self._start, self._end = geometry, start, end
    self.begins, self.startYaw = begins, startYaw
    self.turning = True if turning else False
    self._round = round_
    #  Where the ring's corners' middles are, inside the table's own, and
    #  how long it is.
    off = RING - BENT
    self._inner = geometry.outerX + off, geometry.outerZ + off
    self._around = 4.0 * sum(self._inner) + 2.0 * math.pi * BENT
    other = round_ is not None and round_.other
    self._ring = None if self._clear() and not other else self._ringed()
    places = [self._at(k / _SAMPLES) for k in range(_SAMPLES + 1)]
    marks, yaws = [0.0], []
    for one, other in zip(places, places[1:]):
      marks.append(marks[-1] + math.dist(one, other))
      if marks[-1] - marks[-2] > 1e-9:
        yaw = math.atan2(one[0] - other[0], one[1] - other[1])
      else:
        yaw = yaws[-1] if yaws else startYaw
      if yaws:
        yaw = yaws[-1] + _wrapped(yaw - yaws[-1])
      yaws.append(yaw)
    for _ in range(7):  # he turns more evenly than his way bends
      yaws = [yaws[0]] + [0.25 * a + 0.5 * b + 0.25 * c for a, b, c in
                          zip(yaws, yaws[1:], yaws[2:])] + [yaws[-1]]
    self.long, self._marks = marks[-1], marks
    shift = startYaw + _wrapped(yaws[0] - startYaw) - yaws[0]
    self._yaws = [yaw + shift for yaw in yaws]
    #  How far he turns into the walk at all: a step aside he does not.
    self._share = softened((self.long - ASIDE) / 750.0) if turning else 0.0
    first = startYaw + self._share * (self._yaws[0] - startYaw)
    last = startYaw + self._share * (self._yaws[-1] - startYaw)
    self._offs = (startYaw, last + self._turnOut(endYaw - last, last))
    self._turns = (abs(first - startYaw) / TURNED,
                   abs(self._offs[1] - last) / turned)
    full = pace * RAMP
    self._ramp = RAMP * math.sqrt(min(self.long / full, 1.0))
    self._pace = min(self.long / max(self._ramp, 1e-6), pace)
    walks = self.long / max(self._pace, 1e-6) + self._ramp
    self._late = late
    whole = max(walks, sum(self._turns) - late)
    if self.long > 1.0 and whole > walks:  # slower, to have turned in time
      self._ramp *= whole / walks
      self._pace *= walks / whole
    self.ends = begins + whole

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def placeAt(self, seconds: float) -> tuple[float, float]:
    """The 'placeAt' method returns where he is, (x, z)."""
    return self._at(self.partAt(seconds))

  def partAt(self, seconds: float) -> float:
    """The 'partAt' method returns the share of the way he has gone, in the
    way's own measure, as 'WayRound' tells of it."""
    return self._partOf(self._goneAt(seconds))

  def yawAt(self, seconds: float) -> float:
    """The 'yawAt' method returns the way he faces, in radians: along the
    walk, but for the time it takes to turn into it and out of it."""
    first, last = self._offs
    into, out = self._turns
    here = softened((seconds - self.begins) / max(into, 0.01))
    left = self.ends + self._late - seconds
    there = softened(left / max(out, 0.01))
    if self.long < 1.0 or not self._share:
      return last + there * (first - last)
    along = self._partOf(self._goneAt(seconds)) * _SAMPLES - 0.5
    at = min(max(int(along), 0), _SAMPLES - 2)
    part = min(max(along - at, 0.0), 1.0)
    walked = self._yaws[at] + part * (self._yaws[at + 1] - self._yaws[at])
    walked = first + self._share * (walked - first)
    return (walked + (1.0 - here) * (first - walked)
            + (1.0 - there) * (last - walked))

  def speedAt(self, seconds: float) -> float:
    """The 'speedAt' method returns how fast he goes, mm/s."""
    since, left = seconds - self.begins, self.ends - seconds
    ramp = max(self._ramp, 1e-6)
    return self._pace * softened(min(since, left) / ramp) \
        if self.long > 1.0 else 0.0

  def delayed(self, seconds: float) -> WalkRoute:
    """The 'delayed' method returns the same walk begun so much later."""
    out = copy(self)
    out.begins, out.ends = self.begins + seconds, self.ends + seconds
    return out

  def continued(self, seconds: float) -> WalkRoute:
    """The 'continued' method returns the same walk as told on a clock
    that begins at 'seconds' of this one; one not begun by then he does
    not go: he stands where it was to begin."""
    if self.begins >= seconds:
      return WalkRoute(self._geometry, self._start, self.startYaw,
                       self._start, self.startYaw, 0.0, False)
    out = copy(self)
    out.begins, out.ends = self.begins - seconds, self.ends - seconds
    return out

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def _turnOut(self, turn: float, last: float) -> float:
    """Returns 'turn', radians, by the shorter way, but one nearly right
    about by way of facing the table."""
    turn = _wrapped(turn)
    if abs(turn) < 2.1:
      return turn
    middle, (x, z) = last + 0.5 * turn, self._end
    if math.sin(middle) * x + math.cos(middle) * z >= 0.0:
      return turn
    return turn - math.copysign(2.0 * math.pi, turn)

  def _goneAt(self, seconds: float) -> float:
    """Returns how far along the way he is, mm."""
    since, whole = seconds - self.begins, self.ends - self.begins
    if since <= 0.0 or self.long < 1e-6:
      return 0.0
    if since >= whole:
      return self.long
    ramp = self._ramp

    def ramped(gone: float) -> float:
      """Returns how far he is 'gone' seconds after starting."""
      share = min(gone / ramp, 1.0)
      return self._pace * (ramp * (share ** 3 - 0.5 * share ** 4)
                           + max(gone - ramp, 0.0))

    if since > 0.5 * whole:
      return self.long - ramped(whole - since)
    return ramped(since)

  def _partOf(self, gone: float) -> float:
    """Returns the share of the way's own measure at 'gone' mm."""
    marks = self._marks
    if gone <= 0.0:
      return 0.0
    if gone >= marks[-1]:
      return 1.0
    at = bisect_right(marks, gone) - 1
    span = marks[at + 1] - marks[at]
    return (at + (gone - marks[at]) / max(span, 1e-9)) / _SAMPLES

  def _at(self, part: float) -> tuple[float, float]:
    """Returns the place 'part' of the way along, nought to one."""
    x, z = self._shortest(part)
    if self._round is None:
      return x, z
    offX, offZ = self._round.aside(part)
    return x + offX, z + offZ

  def _shortest(self, part: float) -> tuple[float, float]:
    """Returns the same, no bow in the way."""
    start, end = self._start, self._end
    if self._ring is None:
      return (start[0] + part * (end[0] - start[0]),
              start[1] + part * (end[1] - start[1]))
    begin, way, first, last = self._ring
    gone, long = part * abs(way), abs(way)
    x, z = self._ringAt(begin + part * way)
    span = min(_BLEND, long)
    here = 1.0 - softened(gone / span)
    there = softened((gone - long + span) / span)
    return self._pushed(
      x + here * (start[0] - first[0]) + there * (end[0] - last[0]),
      z + here * (start[1] - first[1]) + there * (end[1] - last[1]),
      min(4.0 * part, 4.0 * (1.0 - part), 1.0))

  def _pushed(self, x: float, z: float, share: float) -> tuple:
    """Returns a place on the way pushed out from the table, softly, where
    he would brush it: by 'share' of it."""
    halfX, halfZ = self._geometry.outerX, self._geometry.outerZ
    offX = x - min(max(x, -halfX), halfX)
    offZ = z - min(max(z, -halfZ), halfZ)
    out = math.hypot(offX, offZ)
    if not 1.0 < out < NARROW + 70.0:
      return x, z
    there = NARROW + 70.0 * math.exp((out - NARROW - 70.0) / 70.0)
    push = share * (there - out) / out
    return x + push * offX, z + push * offZ

  def _clear(self, ) -> bool:
    """Returns whether the straight way keeps clear of the table."""
    start, end = self._start, self._end
    least = min(self._geometry.outOf(*start), self._geometry.outOf(*end),
                240.0) - 1.0
    for k in range(1, 16):
      part = k / 16.0
      if self._geometry.outOf(start[0] + part * (end[0] - start[0]),
                              start[1] + part * (end[1] - start[1])) < least:
        return False
    return True

  def _ringed(self, ) -> tuple[float, float, tuple, tuple]:
    """Returns where on the ring he comes onto it and how far along he
    goes, the shorter way, or the other where he is to; and those two
    places, (x, z)."""
    around = self._around
    begin, end = self._ringOf(self._start), self._ringOf(self._end)
    ahead = (end - begin) % around
    shorter = ahead <= 0.5 * around
    if self._round is not None and self._round.other:
      shorter = not shorter
    way = ahead if shorter else ahead - around
    return begin, way, self._ringAt(begin), self._ringAt(begin + way)

  def _ringAt(self, along: float) -> tuple[float, float]:
    """Returns the place 'along' the ring: four straight sides, 'RING'
    out, and a quarter circle round each corner."""
    halfX, halfZ = self._inner
    along %= self._around
    bend = 0.5 * math.pi * BENT
    #  Right side towards the foot, the foot, the left, the head.
    for signX, signZ, long in ((1.0, 1.0, halfZ), (-1.0, 1.0, halfX),
                               (-1.0, -1.0, halfZ), (1.0, -1.0, halfX)):
      upright = long == halfZ and signX == signZ
      if along < 2.0 * long:
        gone = along - long
        if upright:
          return signX * (halfX + BENT), signX * gone
        return -signZ * gone, signZ * (halfZ + BENT)
      along -= 2.0 * long
      if along < bend:
        angle = along / BENT
        ahead, aside = math.sin(angle), math.cos(angle)
        if upright:
          return (signX * (halfX + BENT * aside),
                  signX * (halfZ + BENT * ahead))
        return (-signZ * (halfX + BENT * ahead),
                signZ * (halfZ + BENT * aside))
      along -= bend
    return halfX + BENT, -halfZ

  def _ringOf(self, place: tuple) -> float:
    """Returns how far along the ring the point nearest 'place' is."""
    halfX, halfZ = self._inner
    x, z = place
    bend = 0.5 * math.pi * BENT
    nearX, nearZ = min(max(x, -halfX), halfX), min(max(z, -halfZ), halfZ)
    offX, offZ = x - nearX, z - nearZ
    first = 2.0 * halfZ + bend
    second = first + 2.0 * halfX + bend
    third = second + 2.0 * halfZ + bend
    if offX and offZ:
      ahead, aside = abs(offZ), abs(offX)
      if offX > 0.0 and offZ > 0.0:
        return 2.0 * halfZ + BENT * math.atan2(ahead, aside)
      if offX < 0.0 < offZ:
        return first + 2.0 * halfX + BENT * math.atan2(aside, ahead)
      if offX < 0.0:
        return second + 2.0 * halfZ + BENT * math.atan2(ahead, aside)
      return third + 2.0 * halfX + BENT * math.atan2(aside, ahead)
    if halfX - abs(nearX) < halfZ - abs(nearZ) if not (offX or offZ) \
        else offX != 0.0:
      return nearZ + halfZ if x > 0.0 else second + halfZ - nearZ
    return first + halfX - nearX if z > 0.0 else third + nearX + halfX


def _wrapped(angle: float) -> float:
  """Returns 'angle', radians, turned to within half a turn of nought."""
  return (angle + math.pi) % (2.0 * math.pi) - math.pi
