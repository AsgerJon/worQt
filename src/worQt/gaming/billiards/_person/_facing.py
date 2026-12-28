"""
facing holds how far a face turns from the chest under it.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

from ._vectors import cross, dot, less, plus, softened, swung, unit

#  Degrees, CHOICES: the face turns so far from the chest at most; and what
#  is so far behind him that he would have to look round over the other
#  shoulder he lets be, from the first on ever more.
FACED = 80.0
BEHIND = (125.0, 172.0)


def faceOf(joints: dict, wish: tuple, most: float = FACED) -> tuple:
  """The 'faceOf' function returns the way the face looks, of length one,
  that would look along 'wish': as far that way as a neck turns from the
  chest of 'joints', 'most' degrees, and straight ahead where that is right
  behind, so that it never goes from over the one shoulder to over the
  other at once."""
  up = unit(less(joints['neck'], joints['chest']))
  right = less(joints['rightShoulder'], joints['leftShoulder'])
  ahead = cross(up, unit(plus(right, up, -dot(right, up))))
  angle = math.degrees(math.acos(min(max(dot(wish, ahead), -1.0), 1.0)))
  if angle <= most:
    return wish
  first, last = BEHIND
  held = most * (1.0 - softened((angle - first) / (last - first)))
  return swung(ahead, wish, held / angle) if held > 0.0 else ahead
