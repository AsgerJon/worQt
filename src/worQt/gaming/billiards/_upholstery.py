"""
The leather of a chair as triangles, needing no Qt: 'upholstered' makes a
cushion, a block with all its edges and corners rounded.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy

_STEPS = 4  # from the flat of a side to the next round an edge


def upholstered(size: tuple[float, float, float],
                round_: float) -> numpy.ndarray:
  """The 'upholstered' function returns the triangles of a cushion 'size'
  mm along x, y and z, about nought, its edges rounded by 'round_': a row
  a corner, its place then its normal, three rows a triangle, each
  counter-clockwise seen from outside, as '_table_shapes' makes them."""
  half = 0.5 * numpy.array(size, float)
  if not 0.0 < round_ <= half.min():
    raise ValueError('a cushion %r mm is not rounded by %r'
                     % (size, round_))
  inner, rows = half - round_, []
  for axis in range(3):
    for side in (1.0, -1.0):
      rows.append(_side(inner, round_, axis, side))
  return numpy.concatenate(rows).astype(numpy.float32)


def _side(inner: numpy.ndarray, round_: float, axis: int,
          side: float) -> numpy.ndarray:
  """Returns the triangles of the side of the cushion facing along
  'axis', with half the rounding all round it: each corner is so far out
  from the block 'inner' as the rounding is."""
  one, other = (axis + 1) % 3, (axis + 2) % 3
  angles = numpy.linspace(0.0, 0.25 * numpy.pi, _STEPS + 1)
  over = numpy.tan(angles)

  def along(half: float) -> tuple:
    """Returns the lines across this side, each where on the block it is
    and how far it leans out."""
    held = numpy.concatenate((numpy.full(_STEPS + 1, -half),
                              numpy.full(_STEPS + 1, half)))
    return held, numpy.concatenate((-over[::-1], over))

  heldA, leanA = along(inner[one])
  heldB, leanB = along(inner[other])
  count = len(heldA)
  places = numpy.zeros((count, count, 3))
  ways = numpy.zeros((count, count, 3))
  places[:, :, axis] = side * inner[axis]
  places[:, :, one] = heldA[:, None]
  places[:, :, other] = heldB[None, :]
  ways[:, :, axis] = side
  ways[:, :, one] = leanA[:, None]
  ways[:, :, other] = leanB[None, :]
  ways /= numpy.linalg.norm(ways, None, 2)[:, :, None]
  corners = numpy.concatenate((places + round_ * ways, ways), 2)
  a, b = corners[:-1, :-1], corners[1:, :-1]
  c, d = corners[1:, 1:], corners[:-1, 1:]
  if side < 0.0:
    b, d = d, b
  rows = numpy.stack((a, b, c, a, c, d), 2)
  return rows.reshape(-1, 6)
