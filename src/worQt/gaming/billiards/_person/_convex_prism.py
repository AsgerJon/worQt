"""
ConvexPrism is a piece of wood or cloth, a convex cross-section run
along a straight way, and how far points are from it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy


class ConvexPrism:
  """
  ConvexPrism is a convex cross-section, 'profile', corners (a, b) going
  round anticlockwise, laid in the scene: 'a' runs along 'wayA' and 'b'
  along 'wayB' from 'origin', and the piece reaches 'half' mm either way
  along 'wayC'; the three ways are of length one and square to each
  other. 'distances' tells how far points are from it, below nought
  inside, exactly.
  """

  __slots__ = ('name', 'profile', 'origin', 'wayA', 'wayB', 'wayC', 'half')

  def __init__(self, name: str, profile: list, origin: tuple,
               wayA: tuple, wayB: tuple, wayC: tuple, half: float) -> None:
    """The '__init__' method keeps the piece; a cross-section going
    round clockwise raises."""
    self.name = name
    self.profile = numpy.array(profile, float)
    self.origin = numpy.array(origin, float)
    self.wayA = numpy.array(wayA, float)
    self.wayB = numpy.array(wayB, float)
    self.wayC = numpy.array(wayC, float)
    self.half = float(half)
    x, y = self.profile[:, 0], self.profile[:, 1]
    area = float((x * numpy.roll(y, -1) - numpy.roll(x, -1) * y).sum())
    if not area > 0.0:
      raise ValueError('a cross-section goes round anticlockwise, which '
                       'that of %r does not' % (name,))

  def distances(self, points: numpy.ndarray) -> numpy.ndarray:
    """The 'distances' method returns how far each of 'points', a row a
    point in the scene's mm, is from the piece, below nought inside."""
    off = points - self.origin
    flat = self._acrossOf(off @ self.wayA, off @ self.wayB)
    along = numpy.abs(off @ self.wayC) - self.half
    inside = numpy.minimum(numpy.maximum(flat, along), 0.0)
    return inside + numpy.hypot(numpy.maximum(flat, 0.0),
                                numpy.maximum(along, 0.0))

  def corners(self, ) -> tuple[numpy.ndarray, numpy.ndarray]:
    """The 'corners' method returns the corners of the two ends, a row a
    corner, in the scene's mm."""
    flat = (self.origin + self.profile[:, :1] * self.wayA
            + self.profile[:, 1:] * self.wayB)
    return flat - self.half * self.wayC, flat + self.half * self.wayC

  def _acrossOf(self, a: numpy.ndarray, b: numpy.ndarray) -> numpy.ndarray:
    """Returns how far 'a', 'b' are from the cross-section, below nought
    inside."""
    starts = self.profile
    ways = numpy.roll(starts, -1, 0) - starts
    lengths = numpy.hypot(ways[:, 0], ways[:, 1])
    ways = ways / lengths[:, None]
    offA = a[:, None] - starts[None, :, 0]
    offB = b[:, None] - starts[None, :, 1]
    over = offA * ways[None, :, 1] - offB * ways[None, :, 0]
    along = numpy.clip(offA * ways[None, :, 0] + offB * ways[None, :, 1],
                       0.0, lengths[None, :])
    apart = numpy.hypot(offA - along * ways[None, :, 0],
                        offB - along * ways[None, :, 1]).min(1)
    deepest = over.max(1)
    return numpy.where(deepest <= 0.0, deepest, apart)
