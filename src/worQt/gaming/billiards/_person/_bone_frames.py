"""
bone_frames holds the sums the bones of the opponent's body are turned by,
each over many ways at once: rows of three numbers, however stacked.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy


def longOf(rows: numpy.ndarray) -> numpy.ndarray:
  """The 'longOf' function returns how long each row is, a number for
  each, kept as a row of one."""
  return numpy.sqrt((rows * rows).sum(-1, None, None, True))


def unitsOf(rows: numpy.ndarray) -> numpy.ndarray:
  """The 'unitsOf' function returns the rows, each of length one; one of
  no length stays so."""
  return rows / numpy.maximum(longOf(rows), 1e-9)


def crossed(one: numpy.ndarray, other: numpy.ndarray) -> numpy.ndarray:
  """The 'crossed' function returns the way square to each row of 'one'
  and its row of 'other', right-handed."""
  ax, ay, az = one[..., 0], one[..., 1], one[..., 2]
  bx, by, bz = other[..., 0], other[..., 1], other[..., 2]
  return numpy.stack((ay * bz - az * by, az * bx - ax * bz,
                      ax * by - ay * bx), -1)


def alongOf(one: numpy.ndarray, other: numpy.ndarray) -> numpy.ndarray:
  """The 'alongOf' function returns how far each row of 'one' goes along
  its row of 'other', a number for each, kept as a row of one."""
  return (one * other).sum(-1, None, None, True)


def squared(rows: numpy.ndarray, ways: numpy.ndarray) -> numpy.ndarray:
  """The 'squared' function returns what of each row is square to its row
  of 'ways', those of length one."""
  return rows - alongOf(rows, ways) * ways


def framesOf(along: numpy.ndarray, side: numpy.ndarray) -> numpy.ndarray:
  """The 'framesOf' function returns three axes for each row, as rows
  themselves: along 'along'; towards 'side', square to it; and the
  third."""
  first = unitsOf(along)
  second = unitsOf(squared(side, first))
  return numpy.stack((first, second, crossed(first, second)), -2)


def softly(shares: numpy.ndarray) -> numpy.ndarray:
  """The 'softly' function returns each of 'shares', kept from nought to
  one, eased in and out."""
  kept = numpy.minimum(numpy.maximum(shares, 0.0), 1.0)
  return kept * kept * (3.0 - 2.0 * kept)
