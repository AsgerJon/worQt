"""
TubeSet lays a number of bent, tapering tubes at once, as a body in
clothes is made of, needing no Qt.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy


class TubeSet:
  """
  TubeSet is tubes, each a row of rings of 'count' points. Every ring's
  middle is so much of each of some places, the same every time, and the
  way its breadth points so much of each of some ways; so 'laid(places,
  ways)' has the points of all of them, and the ways out of them there,
  in a handful of sums, sixty times a second.

  A tube is added with 'added': 'mix', a row a ring, how much of each of
  the places from 'first' on; 'wide' and 'deep', how far each ring
  reaches the way of its breadth and square to it; 'ways', a row a ring,
  how much of each way from 'firstWay' on. A ring drawn together to a
  point closes the tube. 'faces' are the triangles, counter-clockwise
  seen from outside.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('count', '_tubes', '_mix', '_ways', '_wide', '_deep',
               '_before', '_after', '_ends', '_turns', '_quarter')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, count: int) -> None:
    """The '__init__' method takes how many points a ring has."""
    self.count = count
    self._tubes = []
    turns = 2.0 * numpy.pi * numpy.arange(count) / count
    #  A ring's point is its middle and so much of either of its axes; how
    #  the point moves on round the ring is so much of the axes again.
    self._turns = numpy.stack((numpy.ones(count), numpy.cos(turns),
                               numpy.sin(turns)))
    self._quarter = numpy.stack((-numpy.sin(turns), numpy.cos(turns)))
    self._mix = None

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def added(self, mix: numpy.ndarray, first: int, wide: object,
            deep: object, ways: numpy.ndarray, firstWay: int) -> int:
    """The 'added' method adds a tube and returns the number of its first
    ring."""
    rings = sum(len(tube[0]) for tube in self._tubes)
    size = numpy.ones(len(mix))
    self._tubes.append((numpy.asarray(mix, float), first, wide * size,
                        deep * size, numpy.asarray(ways, float), firstWay))
    return rings

  def fixed(self, ) -> None:
    """The 'fixed' method works out, all tubes added, what never
    changes."""
    rings = sum(len(tube[0]) for tube in self._tubes)
    places = max(first + tube.shape[1]
                 for tube, first, *_ in self._tubes)
    ways = max(first + tube.shape[1] for *_, tube, first in self._tubes)
    self._mix = numpy.zeros((rings, places))
    self._ways = numpy.zeros((rings, ways))
    self._wide = numpy.concatenate([tube[2] for tube in self._tubes])
    self._deep = numpy.concatenate([tube[3] for tube in self._tubes])
    self._before = numpy.arange(rings) - 1
    self._after = numpy.arange(rings) + 1
    self._ends, at = [], 0
    for mix, first, wide, _, turned, firstWay in self._tubes:
      past = at + len(mix)
      self._mix[at:past, first:first + mix.shape[1]] = mix
      self._ways[at:past, firstWay:firstWay + turned.shape[1]] = turned
      self._before[at], self._after[past - 1] = at, past - 1
      if wide[0] == 0.0:
        self._ends.append((at, -1.0))
      if wide[-1] == 0.0:
        self._ends.append((past - 1, 1.0))
      at = past

  def corners(self, ) -> int:
    """The 'corners' method returns how many points there are."""
    return len(self._mix) * self.count

  def faces(self, first: int) -> numpy.ndarray:
    """The 'faces' method returns the triangles, their corners numbered
    from 'first', ring after ring."""
    out, at = [], first
    for mix, *_ in self._tubes:
      out.append(gridFaces(len(mix), self.count, at))
      at += len(mix) * self.count
    return numpy.concatenate(out)

  def laid(self, places: numpy.ndarray,
           ways: numpy.ndarray) -> tuple[numpy.ndarray, numpy.ndarray]:
    """The 'laid' method returns the points, ring after ring, and the way
    out of the tube at each, of length one."""
    middles = self._mix @ places
    along = middles[self._after] - middles[self._before]
    along /= _long(along)
    wide = self._ways @ ways
    wide -= (wide * along).sum(1)[:, None] * along
    wide *= self._wide[:, None] / _long(wide)
    deep = _crossed(along, wide)
    #  As 'along' and 'wide' are square to each other, 'deep' is as long
    #  as 'wide' is; a ring drawn to a point has neither.
    deep *= (self._deep / numpy.maximum(self._wide, 1e-9))[:, None]
    axes = numpy.stack((middles, wide, deep), 2)
    points = numpy.swapaxes(axes @ self._turns, 1, 2)
    round_ = numpy.swapaxes(axes[:, :, 1:] @ self._quarter, 1, 2)
    onward = points[self._after] - points[self._before]
    out = _crossed(round_, onward)
    for ring, sign in self._ends:
      out[ring] = sign * along[ring]
    out /= _long(out)
    return points.reshape(-1, 3), out.reshape(-1, 3)


def gridFaces(rings: int, count: int, first: int) -> numpy.ndarray:
  """The 'gridFaces' function returns the triangles joining 'rings' rings
  of 'count' points, numbered ring after ring from 'first', each
  counter-clockwise seen from outside."""
  ring = numpy.arange(rings - 1)[:, None]
  here = numpy.arange(count)[None, :]
  after = (here + 1) % count
  one = first + ring * count + here
  two = first + ring * count + after
  three, four = two + count, one + count
  return numpy.stack((one, two, three, one, three, four),
                     -1).reshape(-1, 3)


def gridNormals(points: numpy.ndarray) -> numpy.ndarray:
  """The 'gridNormals' function returns the ways out of 'points', rings by
  points by three, going round as a 'TubeSet' has them; at a ring drawn
  together to a point, the way its neighbours face together."""
  round_ = numpy.roll(points, -1, 1) - numpy.roll(points, 1, 1)
  onward = numpy.empty_like(points)
  onward[1:-1] = points[2:] - points[:-2]
  onward[0], onward[-1] = points[1] - points[0], points[-1] - points[-2]
  out = _crossed(round_, onward)
  out /= _long(out)
  for end, beside in ((0, 1), (-1, -2)):
    if numpy.abs(round_[end]).max() < 1e-6:
      whole = out[beside].sum(0)
      out[end] = whole / numpy.sqrt((whole * whole).sum())
  return out


def bendWeights(places: object, first: float, second: float,
                near: float) -> numpy.ndarray:
  """The 'bendWeights' function returns, a row for each of 'places', mm
  along a limb from its first joint, how much of the first, the middle
  and the last joint make up that place, the limb 'first' and 'second' mm
  long either side of the middle joint and rounding it from 'near' mm
  before it to as far after. Before the first joint and past the last it
  goes straight on."""
  rows = []
  for place in places:
    if place <= first - near:
      rows.append((1.0 - place / first, place / first, 0.0))
    elif place >= first + near:
      far = (place - first) / second
      rows.append((0.0, 1.0 - far, far))
    else:
      share = (place - first + near) / (2.0 * near)
      start, end = (1.0 - share) ** 2, share ** 2
      middle = 2.0 * share * (1.0 - share)
      before, after = near / first, near / second
      rows.append((start * before,
                   middle + start * (1.0 - before) + end * (1.0 - after),
                   end * after))
  return numpy.array(rows, float)


def arcWeights(shares: object) -> numpy.ndarray:
  """The 'arcWeights' function returns, a row for each of 'shares', how
  much of its start, of the place it bends towards and of its end make up
  that share of a bow."""
  share = numpy.asarray(shares, float)
  return numpy.stack(((1.0 - share) ** 2, 2.0 * share * (1.0 - share),
                      share ** 2), 1)


def _long(ways: numpy.ndarray) -> numpy.ndarray:
  """Returns how long 'ways' are, never nought, to divide them by."""
  x, y, z = ways[..., 0], ways[..., 1], ways[..., 2]
  return numpy.sqrt(x * x + y * y + z * z + 1e-18)[..., None]


def _crossed(one: numpy.ndarray, two: numpy.ndarray) -> numpy.ndarray:
  """Returns the ways square to 'one' and 'two', in a third of the time
  'numpy.cross' takes."""
  x, y, z = one[..., 0], one[..., 1], one[..., 2]
  u, v, w = two[..., 0], two[..., 1], two[..., 2]
  out = numpy.empty_like(one)
  out[..., 0] = y * w - z * v
  out[..., 1] = z * u - x * w
  out[..., 2] = x * v - y * u
  return out
