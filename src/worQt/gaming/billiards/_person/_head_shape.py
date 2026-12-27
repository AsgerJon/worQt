"""
HeadShape is the opponent's head and hair as triangles would have them:
nobody's in particular.
"""
#  Apache-2.0 license
#  Copyright (c) 2026 Asger Jon Vistisen
from __future__ import annotations

import numpy

from ._tube_set import gridNormals

#  The skull's half axes, mm: across, up, and the way the face looks.
SKULL = (76.0, 113.0, 97.0)
FACE_RINGS, FACE_POINTS = 46, 60
HAIR_RINGS, HAIR_POINTS = 14, 60
EAR_RINGS, EAR_POINTS = 7, 12
#  Where the hair begins, by how far round from the face's middle, in
#  degrees: how high on the skull, a share of its half height.
_HAIRLINE = ((0.0, 0.68), (12.0, 0.685), (26.0, 0.67), (38.0, 0.61),
             (48.0, 0.50), (57.0, 0.33), (65.0, 0.12), (72.0, -0.06),
             (80.0, -0.13), (90.0, -0.12), (100.0, -0.02), (110.0, -0.05),
             (122.0, -0.22), (138.0, -0.40), (155.0, -0.49),
             (180.0, -0.52))
_THICK = 8.0  # mm the hair stands off the skull


class HeadShape:
  """
  HeadShape is a head about its middle, in mm: 'x' to the right, 'y' up,
  'z' the way the face looks. 'face' is the skin, rings from under the
  chin to the crown; 'hair' from the hairline to the crown; 'ears' the
  two, the right first; each with its 'normals'. An egg with a jaw, a
  brow, sockets, a nose, lips and a chin pushed out of it: every number
  A CHOICE, a grown person's as they mostly are.
  """

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  NAMESPACE  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  __slots__ = ('face', 'hair', 'ears', 'faceNormals', 'hairNormals',
               'earNormals')

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  CONSTRUCTORS   # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  def __init__(self, ) -> None:
    """The '__init__' method shapes the head. Right, up and ahead are a
    left hand's axes, so the ways 'gridNormals' tells are turned over."""
    self.face = self._faceGrid()
    self.faceNormals = -gridNormals(self.face)
    self.hair = self._hairGrid()
    self.hairNormals = -gridNormals(self.hair)
    self.ears = self._earGrids()
    self.earNormals = -numpy.stack([gridNormals(ear) for ear in self.ears])

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PUBLIC METHODS   # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @staticmethod
  def surfaceAt(ways: numpy.ndarray) -> numpy.ndarray:
    """The 'surfaceAt' method returns where the skin is the ways 'ways'
    from the head's middle, their last axis across, up and ahead, of
    length one."""
    x, y, z = ways[..., 0], ways[..., 1], ways[..., 2]
    aside = numpy.abs(x)
    front = _step(-0.10, 0.35, z)
    low = _step(0.05, 0.95, -y)
    wide = 1.0 - 0.21 * low - 0.05 * _step(0.35, 1.0, y)
    back = 1.0 - 0.42 * _step(0.15, 0.85, -y) * _step(0.0, 0.7, -z)
    px, py = SKULL[0] * x * wide, SKULL[1] * y
    pz = SKULL[2] * z * back
    #  The chin and the jaw stand out from the egg.
    pz = pz + front * (15.0 * _hill(y, -0.80, 0.30) * _hill(x, 0.0, 0.40)
                       + 6.0 * _hill(y, -0.52, 0.25))
    pz = pz - 6.0 * front * _hill(y, -0.61, 0.055) * _hill(x, 0.0, 0.30)
    #  The nose: a ridge from between the eyes to its tip, broader there.
    ridge = _step(0.20, -0.17, y) * _step(-0.27, -0.19, y)
    broad = 0.075 + 0.085 * _step(0.0, -0.18, y)
    pz = pz + front * 25.0 * ridge * numpy.exp(-(x / broad) ** 2)
    pz = pz + front * (
      4.5 * _hill(aside, 0.30, 0.26) * _hill(y, 0.235, 0.07)
      - 9.0 * _hill(aside, 0.36, 0.16) * _hill(y, 0.09, 0.085)
      + 4.0 * _hill(aside, 0.52, 0.20) * _hill(y, -0.12, 0.16)
      + 4.0 * _hill(x, 0.0, 0.22) * _hill(y, -0.455, 0.055))
    return numpy.stack((px, py, pz), -1)

  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  #  PRIVATE METHODS  # # # # # # # # # # # # # # # # # # # # # # # # # # # #
  # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

  @staticmethod
  def _turns(count: int) -> numpy.ndarray:
    """Returns how far round from the face's middle 'count' points lie,
    to the left of the one looked at first, in radians, closest together
    on the face."""
    share = 2.0 * numpy.arange(count) / count - 1.0
    return numpy.pi * (0.42 * share + 0.58 * share ** 3)

  def _faceGrid(self, ) -> numpy.ndarray:
    """Returns the skin, rings by points by three."""
    turns = self._turns(FACE_POINTS)
    up = numpy.linspace(-0.5 * numpy.pi, 0.5 * numpy.pi, FACE_RINGS)
    ways = _waysOf(up[:, None], turns[None, :])
    return self.surfaceAt(ways)

  def _hairGrid(self, ) -> numpy.ndarray:
    """Returns the hair, its first ring in the skin along the hairline,
    the next standing off it, the last at the crown."""
    turns = self._turns(HAIR_POINTS)
    starts = numpy.interp(numpy.degrees(numpy.abs(turns)),
                          *numpy.array(_HAIRLINE).T)
    starts = numpy.arcsin(starts)
    share = numpy.linspace(0.0, 1.0, HAIR_RINGS - 1) ** 1.2
    share = numpy.concatenate(((0.0,), share))
    up = starts + share[:, None] * (0.5 * numpy.pi - starts)
    skin = self.surfaceAt(_waysOf(up, numpy.broadcast_to(turns, up.shape)))
    off = _THICK * (0.12 + 0.88 * _step(0.0, 0.42, share))
    off[0] = -2.0
    out = skin / numpy.sqrt((skin * skin).sum(-1))[..., None]
    return skin + off[:, None, None] * out

  @staticmethod
  def _earGrids() -> numpy.ndarray:
    """Returns the ears, two grids of rings from the lobe up."""
    up = numpy.linspace(-0.5 * numpy.pi, 0.5 * numpy.pi, EAR_RINGS)
    turns = 2.0 * numpy.pi * numpy.arange(EAR_POINTS) / EAR_POINTS
    ways = _waysOf(up[:, None], turns[None, :])
    lean = 0.22 * ways[..., 1]
    both = []
    for side in (1.0, -1.0):
      x = side * (SKULL[0] - 1.0) + 9.0 * ways[..., 0] \
          + side * 5.0 * _step(-0.2, 0.9, -ways[..., 2])
      z = -12.0 + 18.0 * (ways[..., 2] - lean)
      both.append(numpy.stack((x, 6.0 + 32.0 * ways[..., 1], z), -1))
    return numpy.stack(both)


def _waysOf(up: numpy.ndarray, turns: numpy.ndarray) -> numpy.ndarray:
  """Returns the ways 'up' radians over the level and 'turns' round from
  straight ahead, the points of a ring going round so that a grid's ways
  are out ('gridNormals')."""
  flat = numpy.cos(up)
  return numpy.stack((-flat * numpy.sin(turns), numpy.sin(up)
                      * numpy.ones_like(turns), flat * numpy.cos(turns)),
                     -1)


def _step(low: float, high: float, value: numpy.ndarray) -> numpy.ndarray:
  """Returns nought where 'value' is at 'low', one where it is at 'high'
  and beyond, going over smoothly."""
  share = numpy.clip((value - low) / (high - low), 0.0, 1.0)
  return share * share * (3.0 - 2.0 * share)


def _hill(value: numpy.ndarray, middle: float,
          wide: float) -> numpy.ndarray:
  """Returns one where 'value' is 'middle', falling off either side of it
  by 'wide'."""
  return numpy.exp(-((value - middle) / wide) ** 2)
