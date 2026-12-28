"""
table_room holds what the walk, the feet and the stick ask of the table:
which way is out from it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._vectors import softened

#  CHOICES. mm of difference over which the one rail goes over into the
#  other at a corner, and no more than so many times as far as he must go
#  at all: one hardly too near is hardly moved.
GOES_OVER, OVER_SOON = 400.0, 6.0


def pushedOut(geometry: object, x: float, z: float,
              room: float) -> tuple[float, float]:
  """The 'pushedOut' function returns how far 'x', 'z' must go, (x, z), to
  be 'room' outside the rails, straight out over the nearest; at a corner
  the one rail goes over into the other, so that nothing jumps."""
  outX = abs(x) - geometry.outerX
  outZ = abs(z) - geometry.outerZ
  short = room - max(outX, outZ)
  if short <= 0.0:
    return 0.0, 0.0
  share = softened(0.5 + (outX - outZ) / min(GOES_OVER,
                                             OVER_SOON * short))
  return (math.copysign(share * max(room - outX, 0.0), x),
          math.copysign((1.0 - share) * max(room - outZ, 0.0), z))
