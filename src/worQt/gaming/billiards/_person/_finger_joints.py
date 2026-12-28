"""
finger_joints holds how a finger bends: three hinges in one plane, each as
far as a living one goes. Angles are radians, a finger's own plane told as
'x' ahead, the way the hand points, and 'y' down into the palm, mm from its
knuckle.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import math

#  How far the knuckle, the middle joint and the last one go, the least and
#  the most, degrees: the knuckle a little back, the others hardly; 'these
#  movements are more extensive between the first and second phalanges than
#  between the second and third' (Gray, 'Anatomy of the Human Body'). And
#  how far a finger goes aside. ROUND FIGURES of the usual ranges.
KNUCKLE, MIDDLE, LAST = (-20.0, 88.0), (4.0, 106.0), (2.0, 70.0)
ASIDE = 17.0
#  How much of the middle joint's bending the last one does with it, one
#  sinew pulling both, where nothing else is in its way.
COUPLED = 0.6
_STEPS = 24


def reached(x: float, y: float, bones: tuple) -> tuple:
  """The 'reached' function returns how the three joints bend for the
  fingertip to come to 'x', 'y', or as near as the 'bones', mm long,
  allow."""
  far = math.hypot(x, y)
  low, high = (math.radians(each) for each in MIDDLE)
  for _ in range(_STEPS):  # the nearer the tip, the more it is bent
    middle = 0.5 * (low + high)
    if math.hypot(*_endOf(bones, middle)) > far:
      low = middle
    else:
      high = middle
  middle = 0.5 * (low + high)
  ahead, down = _endOf(bones, middle)
  return _held(math.atan2(y, x) - math.atan2(down, ahead), middle,
               COUPLED * middle)


def wrapped(x: float, y: float, radius: float, bones: tuple) -> tuple:
  """The 'wrapped' function returns how the three joints bend for the
  finger to close round something round, its middle at 'x', 'y', its
  'radius' that at which the middle of the finger lies on it: each bone
  goes along it, as far as its joint lets it."""
  placeX = placeY = heading = 0.0
  out = []
  for bone, limits in zip(bones, (KNUCKLE, MIDDLE, LAST)):
    offX, offY = x - placeX, y - placeY
    apart = max(math.hypot(offX, offY), 1e-6)
    #  Past it on the outside, touching it.
    way = math.atan2(offY, offX) - math.asin(min(radius / apart, 1.0))
    bend = (way - heading + math.pi) % (2.0 * math.pi) - math.pi
    bend = min(max(bend, math.radians(limits[0])), math.radians(limits[1]))
    heading += bend
    placeX += bone * math.cos(heading)
    placeY += bone * math.sin(heading)
    out.append(bend)
  return tuple(out)


def _held(knuckle: float, middle: float, last: float) -> tuple:
  """Returns the three angles, each kept to what its joint gives."""
  return tuple(min(max(bend, math.radians(low)), math.radians(high))
               for bend, (low, high) in zip((knuckle, middle, last),
                                            (KNUCKLE, MIDDLE, LAST)))


def _endOf(bones: tuple, middle: float) -> tuple[float, float]:
  """Returns where the fingertip is, the knuckle straight, the middle
  joint bent by 'middle' and the last with it."""
  last = (1.0 + COUPLED) * middle
  return (bones[0] + bones[1] * math.cos(middle) + bones[2] * math.cos(last),
          bones[1] * math.sin(middle) + bones[2] * math.sin(last))
